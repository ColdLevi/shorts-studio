"""
Unified Pipeline Runner - Main entry point for the bot
Takes a spec, runs smart director, executes the chosen pipeline
"""
import sys
import json
import time
from pathlib import Path
from typing import Dict, Any, Optional, List

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from . import (
    VideoSpec, PipelineResult, PipelineType, PipelineStage, registry, BasePipeline
)
from .smart_director import director, DirectorDecision


class PipelineRunner:
    """Main entry point for running video pipelines"""
    
    def __init__(self, project_root: str):
        self.project_root = Path(project_root)
        self.results_history: List[PipelineResult] = []
        from . import registry
        self.registry = registry
    
    def run_from_spec(self, spec_data: Dict[str, Any], force_pipeline: Optional[str] = None) -> PipelineResult:
        """Run pipeline from spec dictionary (JSON or parsed Markdown)"""
        spec = VideoSpec.from_json(spec_data)
        return self.run(spec, force_pipeline)
    
    def run_from_file(self, spec_file: str, force_pipeline: Optional[str] = None) -> PipelineResult:
        """Run pipeline from spec file (JSON or Markdown)"""
        path = Path(spec_file)
        
        if path.suffix == ".md":
            spec = self._parse_markdown_spec(path)
        else:
            with open(path) as f:
                spec_data = json.load(f)
            spec = VideoSpec.from_json(spec_data)
        
        return self.run(spec, force_pipeline)
    
    def _parse_markdown_spec(self, path: Path) -> VideoSpec:
        """Parse Markdown spec format"""
        content = path.read_text()
        
        # Extract front matter and beats
        lines = content.strip().split('\n')
        
        title = ""
        topic = ""
        style = "lemo-code-first"
        music = "ambient-pad"
        beats = []
        character_brief = None
        
        current_section = None
        for line in lines:
            line = line.strip()
            if line.startswith("# "):
                title = line[2:].strip()
            elif line.startswith("**Topic:**"):
                topic = line.replace("**Topic:**", "").strip()
            elif line.startswith("**Style:**"):
                style = line.replace("**Style:**", "").strip()
            elif line.startswith("**Music:**"):
                music = line.replace("**Music:**", "").strip()
            elif line.startswith("**Character:**"):
                character_brief = line.replace("**Character:**", "").strip()
            elif line.startswith("**Beats:**") or line == "Beats:":
                current_section = "beats"
            elif current_section == "beats" and line:
                # Parse beat: "1. Narration text"
                if line[0].isdigit() and ". " in line:
                    narration = line.split(". ", 1)[1]
                    beats.append({"narration": narration, "image_prompt": ""})
        
        return VideoSpec(
            title=title or "Untitled",
            topic=topic,
            style=style,
            music=music,
            beats=beats,
            character_brief=character_brief
        )
    
    def run(self, spec: VideoSpec, force_pipeline: Optional[str] = None) -> PipelineResult:
        """Run the pipeline with smart director routing"""
        print(f"\n{'='*60}")
        print(f"🎬 Starting video production: {spec.title}")
        print(f"📝 Topic: {spec.topic}")
        print(f"🎨 Style: {spec.style}")
        print(f"🎵 Music: {spec.music}")
        print(f"📊 Beats: {len(spec.beats)}")
        if spec.character_brief:
            print(f"👤 Character: {spec.character_brief[:80]}...")
        print(f"{'='*60}\n")
        
        # If pipeline forced, use it directly
        if force_pipeline:
            pipeline_type = PipelineType(force_pipeline)
            pipeline = self.registry.get(pipeline_type)
            if not pipeline:
                return PipelineResult(
                    success=False,
                    pipeline_type=pipeline_type,
                    project_path="",
                    errors=[f"Pipeline {force_pipeline} not available"]
                )
            print(f"🔧 Forced pipeline: {force_pipeline}")
            result = pipeline.run_full(spec)
            self.results_history.append(result)
            return result
        
        # Smart director analysis
        print("🧠 Smart Director analyzing spec...")
        analysis = director.analyze(spec)
        
        print(f"📊 Pipeline Scores:")
        for ptype, score in analysis.pipeline_scores.items():
            print(f"   {ptype.value}: {score:.2f}")
        
        print(f"\n🎯 Decision: {analysis.decision.value}")
        print(f"📈 Confidence: {analysis.confidence:.0%}")
        print(f"💭 Reasoning:")
        for reason in analysis.reasoning:
            print(f"   • {reason}")
        
        # Create execution plan
        plan = director.create_execution_plan(analysis, spec)
        print(f"\n📋 Execution Plan: {len(plan['stages'])} stages")
        for i, stage in enumerate(plan['stages'], 1):
            print(f"   {i}. {stage['pipeline']} → {stage['stage']}")
        
        if plan.get("hybrid_details"):
            print(f"\n🔀 Hybrid Details:")
            for k, v in plan["hybrid_details"].items():
                print(f"   {k}: {v}")
        
        print(f"\n{'='*60}")
        
        # Execute plan
        return self._execute_plan(plan, spec)
    
    def _execute_plan(self, plan: Dict[str, Any], spec: VideoSpec) -> PipelineResult:
        """Execute the planned pipeline stages"""
        final_result = None
        project_paths = {}
        
        for i, stage_plan in enumerate(plan["stages"]):
            pipeline_name = stage_plan["pipeline"]
            stage_name = stage_plan["stage"]
            
            print(f"\n▶️  Stage {i+1}/{len(plan['stages'])}: {pipeline_name} → {stage_name}")
            
            pipeline = self.registry.get(PipelineType(pipeline_name))
            if not pipeline:
                return PipelineResult(
                    success=False,
                    pipeline_type=PipelineType(pipeline_name),
                    project_path="",
                    errors=[f"Pipeline {pipeline_name} not registered"]
                )
            
            # Convert stage name to PipelineStage enum
            try:
                stage_enum = PipelineStage(stage_name)
            except ValueError:
                # Handle special stages
                if stage_name == "create_project":
                    result = pipeline.create_project(spec)
                    project_paths[pipeline_name] = pipeline.project_path
                else:
                    result = PipelineResult(
                        success=False,
                        pipeline_type=PipelineType(pipeline_name),
                        project_path="",
                        errors=[f"Unknown stage: {stage_name}"]
                    )
            else:
                if stage_name == "create_project":
                    result = pipeline.create_project(spec)
                    project_paths[pipeline_name] = pipeline.project_path
                else:
                    result = pipeline.execute_stage(stage_enum)
            
            if not result.success:
                print(f"❌ Stage failed: {result.errors}")
                return result
            
            print(f"✅ Stage completed")
            if result.output_files:
                for k, v in result.output_files.items():
                    print(f"   📄 {k}: {v}")
            
            final_result = result
        
        # Merge project paths if hybrid
        if len(project_paths) > 1:
            final_result.metadata["hybrid_project_paths"] = project_paths
        
        print(f"\n{'='*60}")
        print(f"🎉 Pipeline execution complete!")
        print(f"📁 Final project: {final_result.project_path}")
        if final_result.output_files.get("video"):
            print(f"🎥 Video: {final_result.output_files['video']}")
        elif final_result.output_files.get("timeline"):
            print(f"📋 Timeline: {final_result.output_files['timeline']}")
        print(f"{'='*60}\n")
        
        self.results_history.append(final_result)
        return final_result
    
    def get_history(self) -> List[PipelineResult]:
        """Get execution history"""
        return self.results_history
    
    def list_pipelines(self) -> List[str]:
        """List available pipelines"""
        return [pt.value for pt in self.registry.list_available()]


# Convenience function for direct use
def run_pipeline(spec_file: str, force_pipeline: Optional[str] = None) -> PipelineResult:
    """Quick function to run pipeline from file"""
    runner = PipelineRunner("/data/user/0/ai.antigem/files/home/YT Video Automation Studio/shorts-studio")
    return runner.run_from_file(spec_file, force_pipeline)


def run_pipeline_from_dict(spec_data: Dict[str, Any], force_pipeline: Optional[str] = None) -> PipelineResult:
    """Quick function to run pipeline from dict"""
    runner = PipelineRunner("/data/user/0/ai.antigem/files/home/YT Video Automation Studio/shorts-studio")
    return runner.run_from_spec(spec_data, force_pipeline)


if __name__ == "__main__":
    # CLI usage
    if len(sys.argv) < 2:
        print("Usage: python -m tools.pipelines.runner <spec_file> [--pipeline code_first|animation_2_5d]")
        sys.exit(1)
    
    spec_file = sys.argv[1]
    force_pipeline = None
    if "--pipeline" in sys.argv:
        idx = sys.argv.index("--pipeline")
        if idx + 1 < len(sys.argv):
            force_pipeline = sys.argv[idx + 1]
    
    result = run_pipeline(spec_file, force_pipeline)
    sys.exit(0 if result.success else 1)