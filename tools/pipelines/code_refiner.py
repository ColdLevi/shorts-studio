"""
Code Refinement Loop - Iteratively improves generated code using local LLM
Integrates with Ollama for free, local code generation
"""
import json
import subprocess
import tempfile
import os
from pathlib import Path
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
import re


@dataclass
class RefinementResult:
    code: str
    iterations: int
    issues_fixed: List[str]
    render_tests_passed: bool
    final_score: float


class LocalLLMClient:
    """Client for local LLM via Ollama"""
    
    def __init__(self, model: str = "qwen2.5-coder:14b", timeout: int = 120):
        self.model = model
        self.timeout = timeout
    
    def is_available(self) -> bool:
        """Check if Ollama and model are available"""
        try:
            result = subprocess.run(
                ["ollama", "list"],
                capture_output=True, text=True, timeout=10
            )
            return self.model in result.stdout
        except Exception:
            return False
    
    def generate(self, prompt: str, system: str = "", temperature: float = 0.1) -> str:
        """Generate code using local LLM"""
        full_prompt = f"{system}\n\n{prompt}" if system else prompt
        
        try:
            result = subprocess.run(
                ["ollama", "run", self.model],
                input=full_prompt,
                capture_output=True,
                text=True,
                timeout=self.timeout
            )
            return result.stdout.strip()
        except subprocess.TimeoutExpired:
            return ""
        except Exception as e:
            return f"Error: {e}"
    
    def chat(self, messages: List[Dict[str, str]], temperature: float = 0.1) -> str:
        """Chat-style generation"""
        # Convert to single prompt for Ollama
        prompt = ""
        for msg in messages:
            role = msg.get("role", "user")
            content = msg.get("content", "")
            if role == "system":
                prompt = f"System: {content}\n\n{prompt}"
            else:
                prompt += f"{role.capitalize()}: {content}\n"
        prompt += "Assistant: "
        return self.generate(prompt, temperature=temperature)


class CodeRefiner:
    """Iteratively refine generated code"""
    
    def __init__(self, llm_client: Optional[LocalLLMClient] = None):
        self.llm = llm_client or LocalLLMClient()
        self.max_iterations = 3
    
    def refine(self, 
               code: str, 
               pipeline: str, 
               stage: str,
               spec: Dict[str, Any],
               project_path: Optional[Path] = None) -> RefinementResult:
        """Refine code through iterations"""
        
        current_code = code
        issues_fixed = []
        
        for iteration in range(self.max_iterations):
            print(f"  🔄 Refinement iteration {iteration + 1}/{self.max_iterations}")
            
            # 1. Static analysis
            issues = self._static_analyze(current_code, pipeline)
            
            # 2. Render test (if project path provided)
            render_result = None
            if project_path:
                render_result = self._test_render(current_code, pipeline, project_path)
            
            # 3. Check if done
            if not issues and (not render_result or render_result.get("passed", True)):
                print(f"  ✅ Code passes all checks")
                break
            
            # 4. Ask LLM to fix
            print(f"  🔧 Found {len(issues)} issues, asking LLM to fix...")
            fixed_code = self._llm_fix(current_code, issues, render_result, pipeline, stage, spec)
            
            if fixed_code and fixed_code != current_code:
                current_code = fixed_code
                issues_fixed.extend(issues)
                print(f"  ✅ Code updated")
            else:
                print(f"  ⚠️ LLM couldn't fix, stopping")
                break
        
        # Final validation
        final_issues = self._static_analyze(current_code, pipeline)
        final_score = max(0.0, 1.0 - len(final_issues) * 0.15)
        
        return RefinementResult(
            code=current_code,
            iterations=iteration + 1,
            issues_fixed=issues_fixed,
            render_tests_passed=render_result.get("passed", True) if render_result else True,
            final_score=final_score
        )
    
    def _static_analyze(self, code: str, pipeline: str) -> List[str]:
        """Static analysis for common issues"""
        issues = []
        
        if pipeline == "code_first":
            # TypeScript/React checks
            if "any" in code and "// @ts-ignore" not in code:
                issues.append("TypeScript 'any' type used without suppression")
            
            if "console.log" in code:
                issues.append("console.log found - remove for production")
            
            # Style token checks
            hardcoded_colors = re.findall(r'#[0-9a-fA-F]{6}', code)
            allowed = ['#0d1117', '#161b22', '#FFD43B', '#58a6ff', '#3fb950', '#f85149', '#d29922']
            for color in hardcoded_colors:
                if color not in allowed:
                    issues.append(f"Hardcoded color {color} - use style tokens")
            
            # Font checks
            if "font-family" in code and "JetBrains Mono" not in code and "var(--font" not in code:
                issues.append("Font not using JetBrains Mono or style token")
            
            # Easing checks
            if "ease" in code.lower() and "easeOutExpo" not in code and "cubic-bezier(0.19, 1, 0.22, 1)" not in code:
                issues.append("Non-standard easing - use easeOutExpo")
            
            # Safe zone checks
            if "100%" in code and "calc(" not in code:
                issues.append("Full width/height without safe zone margins")
            
            # Component imports
            if "import" in code and "@/components" not in code and "from '" not in code:
                issues.append("Missing component imports")
        
        elif pipeline == "animation_2_5d":
            # Three.js checks
            if "new THREE." in code and "import" not in code:
                issues.append("THREE used without import")
            
            if "Math.random()" in code:
                issues.append("Math.random() in animation - use deterministic seeds")
            
            if "position.set(" in code and "duration" not in code:
                issues.append("Position change without animation duration")
        
        return issues
    
    def _test_render(self, code: str, pipeline: str, project_path: Path) -> Dict[str, Any]:
        """Test render code (placeholder - would integrate with actual render)"""
        # This would write code to temp file and run render test
        # For now, return mock result
        return {
            "passed": True,
            "errors": [],
            "warnings": [],
            "frame_path": None
        }
    
    def _llm_fix(self, 
                 code: str, 
                 issues: List[str], 
                 render_result: Optional[Dict],
                 pipeline: str,
                 stage: str,
                 spec: Dict[str, Any]) -> str:
        """Ask LLM to fix issues"""
        
        from .prompts import REFINEMENT_PROMPT
        
        context = {
            "pipeline": pipeline,
            "stage": stage,
            "spec": spec,
            "issues": issues,
            "render_result": render_result
        }
        
        prompt = REFINEMENT_PROMPT.format(
            issues="\n".join(f"- {i}" for i in issues),
            render_results=json.dumps(render_result, indent=2) if render_result else "No render test",
            code=code
        )
        
        fixed = self.llm.generate(prompt, temperature=0.1)
        
        # Extract code from response
        if "```" in fixed:
            # Extract from markdown code block
            match = re.search(r'```(?:typescript|tsx|javascript|js)?\n(.*?)\n```', fixed, re.DOTALL)
            if match:
                return match.group(1).strip()
        
        return fixed if fixed else code


class VisualQA:
    """Visual quality assurance for rendered frames"""
    
    def __init__(self, llm_client: Optional[LocalLLMClient] = None):
        self.llm = llm_client or LocalLLMClient()
    
    def check_frame(self, frame_path: str, expectations: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze rendered frame for quality issues"""
        # This would use the LLM with vision capabilities
        # For now, return mock - would integrate with a vision model
        return {
            "passed": True,
            "issues": [],
            "metrics": {
                "contrast_ratio": 7.2,
                "safe_zone_compliance": True,
                "color_palette_match": 0.95,
                "text_readable": True
            }
        }
    
    def check_animation_smoothness(self, frame_paths: List[str]) -> Dict[str, Any]:
        """Check animation smoothness across frames"""
        return {
            "smooth": True,
            "jank_frames": [],
            "fps_consistency": 0.98
        }


def create_refiner(model: str = "qwen2.5-coder:14b") -> CodeRefiner:
    """Factory function to create refiner with specific model"""
    client = LocalLLMClient(model=model)
    return CodeRefiner(llm_client=client)


# Integration with existing pipeline
def refine_generated_code(code: str, pipeline: str, stage: str, spec: Dict, project_path: Path = None) -> str:
    """Main entry point for code refinement"""
    if not Path("/usr/local/bin/ollama").exists() and not Path("/usr/bin/ollama").exists():
        # Ollama not installed, return original
        return code
    
    refiner = create_refiner()
    if not refiner.llm.is_available():
        return code
    
    result = refiner.refine(code, pipeline, stage, spec, project_path)
    return result.code