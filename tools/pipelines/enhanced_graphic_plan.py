"""
Enhanced Graphic Plan - Integrates prompt library, code refiner, and style enforcer
Produces higher-quality Remotion component code for code-first pipeline
"""
import os
import hashlib
import random
import time
from typing import Dict, Any, List, Optional

# Import existing graphic_plan functions
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
import graphic_plan
from .prompts import build_prompt, GRAPHIC_PLAN_EXAMPLES
from .code_refiner import refine_generated_code, create_refiner
from .style_enforcer import enforce_style, LEMO_CSS_VARIABLES


class EnhancedGraphicPlan:
    """Enhanced graphic plan generator with quality improvements"""
    
    def __init__(self, use_refinement: bool = True, model: str = "qwen2.5-coder:14b"):
        self.use_refinement = use_refinement
        self.refiner = create_refiner(model) if use_refinement else None
        self.quality_scores: List[float] = []
    
    def pick_graphic(self, 
                     narration: str, 
                     beat_index: int = 0, 
                     topic: str = "", 
                     seed=None,
                     project_path: Optional[str] = None) -> Dict[str, Any]:
        """Enhanced graphic picking with quality improvements"""
        
        # Use existing logic for graphic type selection
        spec = graphic_plan.pick_graphic(narration, beat_index, topic, seed)
        
        # Enhance the spec with quality improvements
        enhanced_spec = self._enhance_spec(spec, narration, beat_index, topic, project_path)
        
        return enhanced_spec
    
    def _enhance_spec(self, 
                      spec: Dict[str, Any], 
                      narration: str,
                      beat_index: int,
                      topic: str,
                      project_path: Optional[str]) -> Dict[str, Any]:
        """Add quality enhancements to graphic spec"""
        
        enhanced = spec.copy()
        
        # Add style tokens reference
        enhanced["style_tokens"] = "lemo-code-first"
        enhanced["css_variables"] = LEMO_CSS_VARIABLES
        
        # Add quality metadata
        enhanced["quality"] = {
            "enhanced": True,
            "refinement_enabled": self.use_refinement,
            "style_enforced": True
        }
        
        # Add component generation hints
        enhanced["component_hints"] = self._generate_component_hints(spec, narration, topic)
        
        return enhanced
    
    def _generate_component_hints(self, 
                                  spec: Dict[str, Any], 
                                  narration: str, 
                                  topic: str) -> Dict[str, Any]:
        """Generate hints for component code generation"""
        gtype = spec.get("type", "unknown")
        
        hints = {
            "component_name": self._to_component_name(gtype, spec),
            "props_interface": self._generate_props_interface(gtype, spec),
            "style_notes": self._get_style_notes(gtype),
            "animation_config": self._get_animation_config(gtype),
            "example_code": self._get_example_code(gtype, narration, topic)
        }
        
        return hints
    
    def _to_component_name(self, gtype: str, spec: Dict[str, Any]) -> str:
        """Convert graphic type to PascalCase component name"""
        base = gtype.replace("-", " ").replace("_", " ").title().replace(" ", "")
        return f"{base}Graphic"
    
    def _generate_props_interface(self, gtype: str, spec: Dict[str, Any]) -> str:
        """Generate TypeScript props interface"""
        common_props = """  animate?: boolean;
  duration?: number;
  delay?: number;
  className?: string;"""
        
        type_props = {
            "stats": """  value: number;
  unit?: string;
  label: string;
  accent?: string;""",
            "bars": """  data: Array<{label: string; value: number; color?: string}>;
  horizontal?: boolean;
  showValues?: boolean;""",
            "lines": """  data: Array<{x: number; y: number; label?: string}>;
  smooth?: boolean;
  showPoints?: boolean;""",
            "comparison": """  left: {label: string; value: string; color: string; details?: string[]};
  right: {label: string; value: string; color: string; details?: string[]};
  title?: string;""",
            "timeline": """  events: Array<{time: string; label: string; description?: string}>;
  orientation?: 'horizontal' | 'vertical';""",
            "flow": """  steps: Array<{label: string; description?: string; icon?: string}>;
  direction?: 'vertical' | 'horizontal';""",
            "code": """  code: string;
  language?: string;
  highlightLines?: number[];""",
            "terminal": """  commands: Array<{prompt: string; command: string; output?: string}>;""",
            "quote": """  text: string;
  author?: string;
  icon?: string;""",
            "counter": """  start: number;
  end: number;
  duration: number;
  unit?: string;
  label?: string;"""
        }
        
        props = type_props.get(gtype, "")
        return f"interface {self._to_component_name(gtype, spec)}Props {{\n{props}\n{common_props}\n}}"
    
    def _get_style_notes(self, gtype: str) -> List[str]:
        """Get style notes for component"""
        base_notes = [
            "Use var(--font-mono) for all text",
            "Use var(--accent) for highlights",
            "Use var(--bg) and var(--card) for backgrounds",
            "Apply easeOutExpo easing for all animations",
            "Respect safe zones: 10% horizontal, 15% vertical"
        ]
        
        type_notes = {
            "stats": ["Large animated number", "Label below in muted text"],
            "bars": ["Horizontal bars with labels", "Accent color for primary bar"],
            "lines": ["Smooth curves", "Data points on hover"],
            "comparison": ["Side-by-side cards", "Green for good, red for bad"],
            "timeline": ["Horizontal line with markers", "Current time highlight"],
            "flow": ["Vertical flow with connectors", "Step numbers"],
            "code": ["Syntax highlighting", "Copy button"],
            "terminal": ["Monospace font", "Green prompt"],
            "quote": ["Large quote marks", "Author in accent"],
            "counter": ["Smooth number animation", "Comma formatting"]
        }
        
        return base_notes + type_notes.get(gtype, [])
    
    def _get_animation_config(self, gtype: str) -> Dict[str, Any]:
        """Get animation configuration"""
        return {
            "easing": "easeOutExpo",
            "duration": {"fast": 200, "normal": 400, "slow": 600},
            "stagger": 100,
            "enter_animation": "fade-slide-up",
            "exit_animation": "fade-slide-down"
        }
    
    def _get_example_code(self, gtype: str, narration: str, topic: str) -> str:
        """Get example code from prompt library"""
        for ex in GRAPHIC_PLAN_EXAMPLES:
            if ex["input"]["topic"] == topic or any(
                kw in ex["input"]["narration"].lower() 
                for kw in narration.lower().split()[:5]
            ):
                return ex["output"]
        return ""
    
    def generate_component_code(self, spec: Dict[str, Any]) -> str:
        """Generate actual Remotion component code from spec"""
        
        gtype = spec.get("type", "stats")
        hints = spec.get("component_hints", {})
        
        # Build prompt for LLM
        prompt = self._build_generation_prompt(spec, hints)
        
        if self.refiner and self.refiner.llm.is_available():
            # Use LLM to generate
            code = self.refiner.llm.generate(prompt, temperature=0.1)
            code = self._extract_code(code)
            
            # Refine
            code = refine_generated_code(code, "code_first", "graphic_plan", 
                                       {"narration": spec.get("narration", "")}, 
                                       Path(project_path) if project_path else None)
        else:
            # Fallback to template
            code = self._generate_from_template(spec, hints)
        
        # Enforce style
        code, violations = enforce_style(code, "code_first")
        
        return code
    
    def _build_generation_prompt(self, spec: Dict, hints: Dict) -> str:
        """Build prompt for component code generation"""
        gtype = spec.get("type", "stats")
        
        prompt = f"""Generate a Remotion component for a {gtype} graphic.

SPEC:
{spec}

HINTS:
- Component name: {hints.get('component_name', 'GraphicComponent')}
- Props interface:
{hints.get('props_interface', '')}
- Style notes:
{chr(10).join(f'  - {note}' for note in hints.get('style_notes', []))}
- Animation config:
{hints.get('animation_config', {})}

REQUIREMENTS:
- TypeScript/TSX
- Use style tokens (var(--accent), var(--font-mono), etc.)
- easeOutExpo easing
- Safe zone compliant
- No hardcoded colors
- Export default component"""
        
        if hints.get("example_code"):
            prompt += f"\n\nREFERENCE EXAMPLE:\n{hints['example_code']}"
        
        return prompt
    
    def _extract_code(self, response: str) -> str:
        """Extract code from LLM response"""
        import re
        
        # Try markdown code blocks
        match = re.search(r'```(?:typescript|tsx|javascript|js)?\n(.*?)\n```', response, re.DOTALL)
        if match:
            return match.group(1).strip()
        
        # Try plain code
        return response.strip()
    
    def _generate_from_template(self, spec: Dict, hints: Dict) -> str:
        """Generate component from template (fallback)"""
        gtype = spec.get("type", "stats")
        comp_name = hints.get("component_name", "GraphicComponent")
        
        template = f'''import React from 'react';
import {{ useAnimation, interpolate }} from 'remotion';

interface {comp_name}Props {{
  animate?: boolean;
  duration?: number;
  delay?: number;
  className?: string;
}}

export const {comp_name}: React.FC<{comp_name}Props> = (props) => {{
  const {{ animate = true, duration = 400, delay = 0, className }} = props;
  
  const animateFrame = useAnimation();
  
  const progress = interpolate(animateFrame, [delay, delay + duration], [0, 1], {{
    extrapolationLeft: 'clamp',
    extrapolationRight: 'clamp'
  }});
  
  return (
    <div 
      className={className}
      style={{
        fontFamily: 'var(--font-mono)',
        color: 'var(--text)',
        backgroundColor: 'var(--card)',
        borderRadius: 'var(--radius-md)',
        padding: 'var(--space-4)',
        border: '1px solid var(--border)',
        opacity: progress,
        transform: `translateY(${{interpolate(progress, [0, 1], [20, 0])}}px)`,
        transition: 'all 400ms cubic-bezier(0.19, 1, 0.22, 1)'
      }}
    >
      {{"/* " + gtype + " component - implement based on spec */"}}
      <div style={{ fontSize: 'clamp(1.5rem, 5vw, 3rem)', fontWeight: 700, color: 'var(--accent)' }}>
        {spec.get('value', spec.get('data', 'Content'))}
      </div>
      <div style={{ fontSize: 'clamp(0.875rem, 2vw, 1rem)', color: 'var(--text-muted)', marginTop: 'var(--space-2)' }}>
        {spec.get('label', spec.get('title', 'Label'))}
      </div>
    </div>
  );
}};

export default {comp_name};
'''
        return template


# Integration with existing graphic_plan
def enhanced_pick_graphic(narration: str, beat_index: int = 0, topic: str = "", seed=None, 
                          project_path: Optional[str] = None, use_llm: bool = False) -> Dict[str, Any]:
    """Drop-in replacement for graphic_plan.pick_graphic with enhancements"""
    
    enhancer = EnhancedGraphicPlan(use_refinement=use_llm)
    return enhancer.pick_graphic(narration, beat_index, topic, seed, project_path)


# Export for use in lemo_style.py
__all__ = ['enhanced_pick_graphic', 'EnhancedGraphicPlan']