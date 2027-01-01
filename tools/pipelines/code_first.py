"""
Code-First Pipeline Adapter
Wraps the existing Shorts Studio pipeline (build_short.py, lemo_style.py, etc.)
"""
import os
import sys
import json
import subprocess
import tempfile
from pathlib import Path
from typing import Dict, Any, List, Optional

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from . import (
    BasePipeline, VideoSpec, PipelineResult, PipelineType, PipelineStage, registry
)


class CodeFirstPipeline(BasePipeline):
    """Adapter for the existing code-first grounded graphics pipeline"""
    
    def __init__(self, project_root: str):
        super().__init__(project_root)
        self.tools_dir = Path(project_root) / "tools"
        self.media_dir = Path(project_root) / "media"
        self._temp_spec_file: Optional[Path] = None
    
    def get_pipeline_type(self) -> PipelineType:
        return PipelineType.CODE_FIRST
    
    def analyze_spec(self, spec: VideoSpec) -> float:
        """Score how well code-first pipeline fits the spec"""
        score = 0.0
        
        # Strong indicators for code-first
        if spec.style in ("lemo-code-first", "lemo-dev-educator", "lemo-incident-postmortem"):
            score += 0.4
        
        # Data/tech topics score higher
        tech_keywords = ["code", "api", "database", "algorithm", "performance", 
                        "cache", "memory", "latency", "throughput", "rate limit",
                        "architecture", "system design", "debugging", "optimization"]
        topic_lower = spec.topic.lower()
        for kw in tech_keywords:
            if kw in topic_lower:
                score += 0.05
        
        # Beats with numbers/statistics
        for beat in spec.beats:
            narration = beat.get("narration", "").lower()
            if any(c.isdigit() for c in narration):
                score += 0.05
            if any(kw in narration for kw in ["percent", "%", "ms", "seconds", "bytes", "requests"]):
                score += 0.05
        
        # No character brief = not animation-focused
        if not spec.character_brief:
            score += 0.2
        
        # Has voice file but no character = code-first with narration
        if spec.voice_file and not spec.character_brief:
            score += 0.1
        
        return min(score, 1.0)
    
    def create_project(self, spec: VideoSpec) -> PipelineResult:
        """Create a new project by writing spec file and running build_short.py"""
        self.spec = spec
        
        # Create project directory
        safe_title = "".join(c if c.isalnum() or c in "-_" else "-" for c in spec.title.lower())
        safe_title = safe_title[:50].strip("-")
        import time
        project_id = f"{safe_title}-{int(time.time())}"
        self.project_path = self.media_dir / "projects" / project_id
        self.project_path.mkdir(parents=True, exist_ok=True)
        
        # Write spec as JSON for build_short.py
        spec_file = self.project_path / "spec.json"
        with open(spec_file, "w") as f:
            json.dump(spec.to_json(), f, indent=2)
        
        self._temp_spec_file = spec_file
        
        return PipelineResult(
            success=True,
            pipeline_type=self.get_pipeline_type(),
            project_path=str(self.project_path),
            stages_completed=[PipelineStage.SPEC_PARSED],
            output_files={"spec": str(spec_file)},
            metadata={"project_id": project_id}
        )
    
    def execute_stage(self, stage: PipelineStage, **kwargs) -> PipelineResult:
        """Execute a specific stage of the code-first pipeline"""
        if not self.project_path:
            return PipelineResult(
                success=False,
                pipeline_type=self.get_pipeline_type(),
                project_path="",
                errors=["Project not initialized"]
            )
        
        try:
            if stage == PipelineStage.VOICE_READY:
                return self._generate_voice()
            elif stage == PipelineStage.TIMELINE_READY:
                return self._generate_timeline()
            elif stage == PipelineStage.RENDERED:
                return self._render_video()
            else:
                return PipelineResult(
                    success=False,
                    pipeline_type=self.get_pipeline_type(),
                    project_path=str(self.project_path),
                    errors=[f"Stage {stage.value} not directly executable in code-first pipeline"]
                )
        except Exception as e:
            return PipelineResult(
                success=False,
                pipeline_type=self.get_pipeline_type(),
                project_path=str(self.project_path),
                errors=[str(e)]
            )
    
    def _generate_voice(self) -> PipelineResult:
        """Generate voice narration using edge-tts"""
        # This is handled by build_short.py internally
        return PipelineResult(
            success=True,
            pipeline_type=self.get_pipeline_type(),
            project_path=str(self.project_path),
            stages_completed=[PipelineStage.VOICE_READY],
            metadata={"note": "Voice generated during timeline creation"}
        )
    
    def _generate_timeline(self) -> PipelineResult:
        """Run build_short.py to generate timeline and voice"""
        if not self._temp_spec_file:
            return PipelineResult(
                success=False,
                pipeline_type=self.get_pipeline_type(),
                project_path=str(self.project_path),
                errors=["No spec file found"]
            )
        
        # Run build_short.py
        cmd = [
            sys.executable, 
            str(self.tools_dir / "build_short.py"),
            str(self._temp_spec_file)
        ]
        
        env = os.environ.copy()
        env["PYTHONPATH"] = str(self.tools_dir.parent)
        
        result = subprocess.run(
            cmd, 
            cwd=self.project_root,
            capture_output=True,
            text=True,
            timeout=300,
            env=env
        )
        
        if result.returncode != 0:
            return PipelineResult(
                success=False,
                pipeline_type=self.get_pipeline_type(),
                project_path=str(self.project_path),
                errors=[f"build_short.py failed: {result.stderr}"]
            )
        
        # Find the generated timeline.json
        timeline_files = list(self.project_path.glob("timeline*.json"))
        if not timeline_files:
            # Check media/projects for the actual project
            timeline_files = list(self.media_dir.glob(f"projects/{self.project_path.name}/timeline*.json"))
        
        timeline_file = timeline_files[0] if timeline_files else None
        
        return PipelineResult(
            success=True,
            pipeline_type=self.get_pipeline_type(),
            project_path=str(self.project_path),
            stages_completed=[PipelineStage.VOICE_READY, PipelineStage.TIMELINE_READY],
            output_files={"timeline": str(timeline_file)} if timeline_file else {},
            metadata={"stdout": result.stdout[-2000:]}  # Last 2000 chars
        )
    
    def _render_video(self) -> PipelineResult:
        """Render the final video (requires Remotion/Chrome)"""
        # This would typically be done via GitHub Actions or local Remotion
        return PipelineResult(
            success=False,
            pipeline_type=self.get_pipeline_type(),
            project_path=str(self.project_path),
            errors=["Video rendering requires Remotion/Chrome environment. Use GitHub Actions or local render."],
            warnings=["Timeline and voice generated. Render separately."]
        )
    
    def run_full(self, spec: VideoSpec, **kwargs) -> PipelineResult:
        """Run the complete code-first pipeline"""
        result = self.create_project(spec)
        if not result.success:
            return result
        
        result = self.execute_stage(PipelineStage.TIMELINE_READY)
        return result
    
    def get_status(self) -> Dict[str, Any]:
        """Get current project status"""
        if not self.project_path:
            return {"status": "not_initialized"}
        
        timeline_files = list(self.project_path.glob("timeline*.json"))
        voice_files = list(self.project_path.glob("voice*"))
        
        return {
            "project_path": str(self.project_path),
            "has_timeline": len(timeline_files) > 0,
            "has_voice": len(voice_files) > 0,
            "timeline_file": str(timeline_files[0]) if timeline_files else None,
            "pipeline_type": self.get_pipeline_type().value
        }
    
    def cleanup(self) -> None:
        """Clean up temporary resources"""
        if self._temp_spec_file and self._temp_spec_file.exists():
            self._temp_spec_file.unlink(missing_ok=True)


# Auto-register when imported
code_first_pipeline = CodeFirstPipeline("/data/user/0/ai.antigem/files/home/YT Video Automation Studio/shorts-studio")
registry.register(code_first_pipeline, is_default=True)