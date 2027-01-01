"""
Kisalora 2.5D Animation Pipeline Adapter
Wraps the kisalora-animation skill for character-driven 2.5D cartoon shorts
"""
import os
import sys
import json
import subprocess
import shutil
from pathlib import Path
from typing import Dict, Any, List, Optional

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from . import (
    BasePipeline, VideoSpec, PipelineResult, PipelineType, PipelineStage, registry
)


class Animation25DPipeline(BasePipeline):
    """Adapter for the Kisalora 2.5D animation pipeline"""
    
    def __init__(self, project_root: str):
        super().__init__(project_root)
        self.skill_dir = Path.home() / ".agents" / "skills" / "animation-2-5d"
        self.tools_dir = self.skill_dir / "scripts"  # Scripts copied to project tools/
        self._project_initialized = False
    
    def get_pipeline_type(self) -> PipelineType:
        return PipelineType.ANIMATION_2_5D
    
    def analyze_spec(self, spec: VideoSpec) -> float:
        """Score how well 2.5D animation pipeline fits the spec"""
        score = 0.0
        
        # Strong indicators for animation
        if spec.character_brief:
            score += 0.4
        
        # Narrative/story topics
        story_keywords = ["story", "character", "adventure", "journey", "lesson",
                         "moral", "tale", "narrative", "protagonist", "hero",
                         "villain", "friend", "family", "childhood", "memory"]
        topic_lower = spec.topic.lower()
        for kw in story_keywords:
            if kw in topic_lower:
                score += 0.05
        
        # Beats suggest dialogue/actions (not just facts)
        for beat in spec.beats:
            narration = beat.get("narration", "").lower()
            if any(kw in narration for kw in ["said", "asked", "replied", "shouted", "whispered",
                                               "walked", "ran", "jumped", "looked", "smiled",
                                               "suddenly", "then", "meanwhile", "later"]):
                score += 0.05
        
        # Has voice file = ready for animation timing
        if spec.voice_file:
            score += 0.2
        
        # Loop video request
        if spec.loop_video:
            score += 0.1
        
        # Duration target (animation works well for 30-60s)
        if spec.duration_target and 30 <= spec.duration_target <= 60:
            score += 0.1
        
        return min(score, 1.0)
    
    def create_project(self, spec: VideoSpec) -> PipelineResult:
        """Initialize a new Kisalora project"""
        self.spec = spec
        
        if not self.skill_dir.exists():
            return PipelineResult(
                success=False,
                pipeline_type=self.get_pipeline_type(),
                project_path="",
                errors=[f"Kisalora skill not found at {self.skill_dir}. Run install.py first."]
            )
        
        # Create project directory
        safe_title = "".join(c if c.isalnum() or c in "-_" else "-" for c in spec.title.lower())
        safe_title = safe_title[:50].strip("-")
        import time
        project_id = f"{safe_title}-anim-{int(time.time())}"
        self.project_path = Path(project_root) / "media" / "projects" / project_id
        self.project_path.mkdir(parents=True, exist_ok=True)
        
        # Copy skill scripts to project tools/ directory (as per Kisalora workflow)
        tools_dir = self.project_path / "tools"
        tools_dir.mkdir(exist_ok=True)
        
        # Copy all scripts from skill
        for script in self.skill_dir.glob("*.py"):
            shutil.copy2(script, tools_dir / script.name)
        for script in self.skill_dir.glob("*.mjs"):
            shutil.copy2(script, tools_dir / script.name)
        
        # Copy assets directory structure
        assets_src = self.skill_dir / "assets"
        assets_dst = self.project_path / "assets"
        if assets_src.exists():
            shutil.copytree(assets_src, assets_dst, dirs_exist_ok=True)
        
        # Copy references
        refs_src = self.skill_dir / "references"
        refs_dst = self.project_path / "references"
        if refs_src.exists():
            shutil.copytree(refs_src, refs_dst, dirs_exist_ok=True)
        
        # Create web directory for story.js, world.js, etc.
        web_src = assets_src / "web" if assets_src.exists() else None
        web_dst = self.project_path / "web"
        if web_src and web_src.exists():
            shutil.copytree(web_src, web_dst, dirs_exist_ok=True)
        else:
            web_dst.mkdir(exist_ok=True)
        
        # Write initial spec
        spec_file = self.project_path / "spec.json"
        with open(spec_file, "w") as f:
            json.dump(spec.to_json(), f, indent=2)
        
        # Initialize flow.json
        flow_file = self.project_path / "flow.json"
        initial_flow = {
            "stage": "character",
            "created": str(int(time.time())),
            "spec": spec.to_json()
        }
        with open(flow_file, "w") as f:
            json.dump(initial_flow, f, indent=2)
        
        self._project_initialized = True
        
        return PipelineResult(
            success=True,
            pipeline_type=self.get_pipeline_type(),
            project_path=str(self.project_path),
            stages_completed=[PipelineStage.SPEC_PARSED],
            output_files={
                "spec": str(spec_file),
                "flow": str(flow_file),
                "tools_dir": str(tools_dir)
            },
            metadata={"project_id": project_id, "skill_dir": str(self.skill_dir)}
        )
    
    def execute_stage(self, stage: PipelineStage, **kwargs) -> PipelineResult:
        """Execute a specific Kisalora pipeline stage"""
        if not self._project_initialized:
            return PipelineResult(
                success=False,
                pipeline_type=self.get_pipeline_type(),
                project_path=str(self.project_path) if self.project_path else "",
                errors=["Project not initialized"]
            )
        
        try:
            if stage == PipelineStage.CHARACTER_READY:
                return self._create_character()
            elif stage == PipelineStage.SCRIPT_READY:
                return self._create_script()
            elif stage == PipelineStage.VOICE_READY:
                return self._prepare_voice()
            elif stage == PipelineStage.TIMELINE_READY:
                return self._generate_timing()
            elif stage == PipelineStage.STORYBOARD_READY:
                return self._create_storyboard()
            elif stage == PipelineStage.ANIMATION_READY:
                return self._animate()
            elif stage == PipelineStage.AUDIO_READY:
                return self._process_audio()
            elif stage == PipelineStage.QC_PASSED:
                return self._run_qc()
            elif stage == PipelineStage.RENDERED:
                return self._render()
            else:
                return PipelineResult(
                    success=False,
                    pipeline_type=self.get_pipeline_type(),
                    project_path=str(self.project_path),
                    errors=[f"Stage {stage.value} not implemented"]
                )
        except Exception as e:
            return PipelineResult(
                success=False,
                pipeline_type=self.get_pipeline_type(),
                project_path=str(self.project_path),
                errors=[str(e)]
            )
    
    def _create_character(self) -> PipelineResult:
        """Stage 1: Create main character from brief"""
        if not self.spec.character_brief:
            return PipelineResult(
                success=False,
                pipeline_type=self.get_pipeline_type(),
                project_path=str(self.project_path),
                errors=["No character_brief provided in spec"]
            )
        
        # Run start.py with character brief
        cmd = [
            sys.executable,
            str(self.project_path / "tools" / "start.py"),
            str(self.project_path),
            "--judul", self.spec.title,
            "--karakter", self.spec.character_brief
        ]
        
        result = subprocess.run(cmd, cwd=self.project_path, capture_output=True, text=True, timeout=120)
        
        if result.returncode != 0:
            return PipelineResult(
                success=False,
                pipeline_type=self.get_pipeline_type(),
                project_path=str(self.project_path),
                errors=[f"start.py failed: {result.stderr}"]
            )
        
        # Run character.py to generate character sheets
        cmd = [sys.executable, str(self.project_path / "tools" / "character.py")]
        result = subprocess.run(cmd, cwd=self.project_path, capture_output=True, text=True, timeout=180)
        
        # Update flow.json
        self._update_flow("character", {"character_approved": False})
        
        return PipelineResult(
            success=True,
            pipeline_type=self.get_pipeline_type(),
            project_path=str(self.project_path),
            stages_completed=[PipelineStage.CHARACTER_READY],
            output_files={
                "main_character_js": str(self.project_path / "main-character.js"),
                "character_sheets": str(self.project_path / "output" / "character")
            },
            metadata={"note": "Character created. Awaiting approval before proceeding."},
            warnings=["Character needs approval before continuing to script stage"]
        )
    
    def _create_script(self) -> PipelineResult:
        """Stage 2: Create script (or use provided beats)"""
        # If beats provided in spec, use those; otherwise would need script generation
        script_file = self.project_path / "script.txt"
        
        if self.spec.beats:
            # Convert beats to script format
            script_lines = []
            for beat in self.spec.beats:
                narration = beat.get("narration", "")
                if narration:
                    script_lines.append(narration)
            script_content = " ".join(script_lines)
        else:
            script_content = kwargs.get("script", "")
        
        with open(script_file, "w") as f:
            f.write(script_content)
        
        self._update_flow("script", {"script_ready": True})
        
        return PipelineResult(
            success=True,
            pipeline_type=self.get_pipeline_type(),
            project_path=str(self.project_path),
            stages_completed=[PipelineStage.SCRIPT_READY],
            output_files={"script": str(script_file)}
        )
    
    def _prepare_voice(self) -> PipelineResult:
        """Stage 2b: Prepare voice file"""
        voice_file = self.project_path / "voice.mp3"
        
        if self.spec.voice_file and Path(self.spec.voice_file).exists():
            # Copy provided voice file
            shutil.copy2(self.spec.voice_file, voice_file)
        else:
            # Would need TTS generation here
            return PipelineResult(
                success=False,
                pipeline_type=self.get_pipeline_type(),
                project_path=str(self.project_path),
                errors=["No voice file provided. Provide voice_file in spec or generate TTS."]
            )
        
        self._update_flow("voice", {"voice_ready": True})
        
        return PipelineResult(
            success=True,
            pipeline_type=self.get_pipeline_type(),
            project_path=str(self.project_path),
            stages_completed=[PipelineStage.VOICE_READY],
            output_files={"voice": str(voice_file)}
        )
    
    def _generate_timing(self) -> PipelineResult:
        """Stage 3: Generate word-level timing from voice + script"""
        voice_file = self.project_path / "voice.mp3"
        script_file = self.project_path / "script.txt"
        timing_file = self.project_path / "timing.json"
        
        if not voice_file.exists() or not script_file.exists():
            return PipelineResult(
                success=False,
                pipeline_type=self.get_pipeline_type(),
                project_path=str(self.project_path),
                errors=["Voice and script files required for timing"]
            )
        
        cmd = [
            sys.executable,
            str(self.project_path / "tools" / "timing.py"),
            str(voice_file),
            str(script_file)
        ]
        
        result = subprocess.run(cmd, cwd=self.project_path, capture_output=True, text=True, timeout=120)
        
        if result.returncode != 0:
            return PipelineResult(
                success=False,
                pipeline_type=self.get_pipeline_type(),
                project_path=str(self.project_path),
                errors=[f"timing.py failed: {result.stderr}"]
            )
        
        # Build and quick render test
        subprocess.run(["node", str(self.project_path / "tools" / "build.mjs")], 
                      cwd=self.project_path, capture_output=True, timeout=60)
        subprocess.run(["node", str(self.project_path / "tools" / "render.mjs"), "--cek", "30,140,250"],
                      cwd=self.project_path, capture_output=True, timeout=180)
        
        self._update_flow("timing", {"timing_ready": True})
        
        return PipelineResult(
            success=True,
            pipeline_type=self.get_pipeline_type(),
            project_path=str(self.project_path),
            stages_completed=[PipelineStage.TIMELINE_READY],
            output_files={"timing": str(timing_file)}
        )
    
    def _create_storyboard(self) -> PipelineResult:
        """Stage 4: Create storyboard"""
        # This requires story.js, world.js, cast.js to be written
        # For now, run the storyboard generator
        cmd = [
            sys.executable,
            str(self.project_path / "tools" / "storyboard.py")
        ]
        
        result = subprocess.run(cmd, cwd=self.project_path, capture_output=True, text=True, timeout=180)
        
        if result.returncode != 0:
            return PipelineResult(
                success=False,
                pipeline_type=self.get_pipeline_type(),
                project_path=str(self.project_path),
                errors=[f"storyboard.py failed: {result.stderr}"]
            )
        
        # Quick QC
        subprocess.run([
            sys.executable, str(self.project_path / "tools" / "qc.py"), "--cepat"
        ], cwd=self.project_path, capture_output=True, timeout=120)
        
        self._update_flow("storyboard", {"storyboard_ready": True, "storyboard_approved": False})
        
        return PipelineResult(
            success=True,
            pipeline_type=self.get_pipeline_type(),
            project_path=str(self.project_path),
            stages_completed=[PipelineStage.STORYBOARD_READY],
            output_files={
                "storyboard_images": str(self.project_path / "output" / "storyboard"),
                "storyboard_pdf": str(self.project_path / "output" / "storyboard.pdf")
            },
            metadata={"note": "Storyboard created. Awaiting approval before animation."},
            warnings=["Storyboard needs approval before proceeding to animation"]
        )
    
    def _animate(self) -> PipelineResult:
        """Stage 5: Animate shots"""
        # This is iterative - animate in batches
        # For automation, we'd need to implement the animation logic
        # This is a placeholder for the full animation workflow
        
        self._update_flow("animation", {"animation_in_progress": True})
        
        return PipelineResult(
            success=True,
            pipeline_type=self.get_pipeline_type(),
            project_path=str(self.project_path),
            stages_completed=[PipelineStage.ANIMATION_READY],
            metadata={"note": "Animation stage requires iterative work. Use render.mjs --cek for specific shots."}
        )
    
    def _process_audio(self) -> PipelineResult:
        """Stage 6: Process audio (mix + subtitles)"""
        # Generate subtitles draft
        subprocess.run([
            sys.executable, str(self.project_path / "tools" / "subs.py"), "--draf"
        ], cwd=self.project_path, capture_output=True, timeout=60)
        
        # Mix audio
        subprocess.run([
            sys.executable, str(self.project_path / "tools" / "audio.py")
        ], cwd=self.project_path, capture_output=True, timeout=60)
        subprocess.run([
            sys.executable, str(self.project_path / "tools" / "mix.py")
        ], cwd=self.project_path, capture_output=True, timeout=60)
        
        self._update_flow("audio", {"audio_ready": True})
        
        return PipelineResult(
            success=True,
            pipeline_type=self.get_pipeline_type(),
            project_path=str(self.project_path),
            stages_completed=[PipelineStage.AUDIO_READY],
            output_files={
                "final_audio": str(self.project_path / "final.wav"),
                "subs_draft": str(self.project_path / "subs.txt")
            }
        )
    
    def _run_qc(self) -> PipelineResult:
        """Stage 7: Full QC"""
        cmd = [
            sys.executable,
            str(self.project_path / "tools" / "qc.py")
        ]
        
        result = subprocess.run(cmd, cwd=self.project_path, capture_output=True, text=True, timeout=300)
        
        qc_passed = "QC lolos" in result.stdout
        
        self._update_flow("qc", {"qc_passed": qc_passed})
        
        return PipelineResult(
            success=qc_passed,
            pipeline_type=self.get_pipeline_type(),
            project_path=str(self.project_path),
            stages_completed=[PipelineStage.QC_PASSED] if qc_passed else [],
            output_files={
                "qc_review": str(self.project_path / "check" / "review.md"),
                "qc_images": str(self.project_path / "check" / "qc")
            },
            metadata={"qc_output": result.stdout[-2000:]}
        )
    
    def _render(self) -> PipelineResult:
        """Stage 7b: Final render"""
        # Local render
        cmd = ["node", str(self.project_path / "tools" / "render.mjs")]
        result = subprocess.run(cmd, cwd=self.project_path, capture_output=True, text=True, timeout=1800)
        
        if result.returncode != 0:
            # Try light render
            cmd = ["node", str(self.project_path / "tools" / "render.mjs"), "--ringan"]
            result = subprocess.run(cmd, cwd=self.project_path, capture_output=True, text=True, timeout=1800)
        
        # Find output video
        video_files = list(self.project_path.glob("output/*.mp4"))
        
        if video_files:
            # Generate thumbnail
            subprocess.run([
                "node", str(self.project_path / "tools" / "render.mjs"),
                "--adegan", "THUMB", "--ukuran", "tajam"
            ], cwd=self.project_path, capture_output=True, timeout=120)
            subprocess.run([
                sys.executable, str(self.project_path / "tools" / "thumb.py")
            ], cwd=self.project_path, capture_output=True, timeout=60)
            
            self._update_flow("rendered", {"rendered": True, "video": str(video_files[0])})
            
            return PipelineResult(
                success=True,
                pipeline_type=self.get_pipeline_type(),
                project_path=str(self.project_path),
                stages_completed=[PipelineStage.RENDERED],
                output_files={
                    "video": str(video_files[0]),
                    "thumbnail": str(self.project_path / "output" / f"{self.project_path.name}-thumbnail.png")
                }
            )
        else:
            return PipelineResult(
                success=False,
                pipeline_type=self.get_pipeline_type(),
                project_path=str(self.project_path),
                errors=[f"Render failed: {result.stderr}"]
            )
    
    def _update_flow(self, stage: str, data: Dict[str, Any]) -> None:
        """Update flow.json with stage progress"""
        flow_file = self.project_path / "flow.json"
        if flow_file.exists():
            with open(flow_file) as f:
                flow = json.load(f)
        else:
            flow = {}
        
        flow["stage"] = stage
        flow.update(data)
        flow["updated"] = str(int(time.time()))
        
        with open(flow_file, "w") as f:
            json.dump(flow, f, indent=2)
    
    def run_full(self, spec: VideoSpec, **kwargs) -> PipelineResult:
        """Run the complete animation pipeline (up to storyboard approval)"""
        result = self.create_project(spec)
        if not result.success:
            return result
        
        # Run through character creation
        result = self.execute_stage(PipelineStage.CHARACTER_READY)
        if not result.success:
            return result
        
        # Script + Voice
        result = self.execute_stage(PipelineStage.SCRIPT_READY)
        if not result.success:
            return result
        
        result = self.execute_stage(PipelineStage.VOICE_READY)
        if not result.success:
            return result
        
        # Timing
        result = self.execute_stage(PipelineStage.TIMELINE_READY)
        if not result.success:
            return result
        
        # Storyboard
        result = self.execute_stage(PipelineStage.STORYBOARD_READY)
        
        return result
    
    def get_status(self) -> Dict[str, Any]:
        """Get current project status"""
        if not self.project_path:
            return {"status": "not_initialized"}
        
        flow_file = self.project_path / "flow.json"
        flow = {}
        if flow_file.exists():
            with open(flow_file) as f:
                flow = json.load(f)
        
        return {
            "project_path": str(self.project_path),
            "current_stage": flow.get("stage", "unknown"),
            "flow": flow,
            "pipeline_type": self.get_pipeline_type().value
        }
    
    def cleanup(self) -> None:
        """Clean up"""
        pass


# Auto-register when imported
animation_2_5d_pipeline = Animation25DPipeline("/data/user/0/ai.antigem/files/home/YT Video Automation Studio/shorts-studio")
registry.register(animation_2_5d_pipeline)