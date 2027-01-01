"""
Unified Pipeline CLI - Main entry point
Usage: python -m tools.pipelines <spec_file> [options]
"""
import sys
import argparse
from pathlib import Path

# Add parent to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from .runner import run_pipeline, PipelineRunner


def main():
    parser = argparse.ArgumentParser(description="Shorts Studio Unified Pipeline Runner")
    parser.add_argument("spec", help="Path to spec file (JSON or Markdown)")
    parser.add_argument("--pipeline", choices=["code_first", "animation_2_5d"], 
                       help="Force specific pipeline (default: smart director decides)")
    parser.add_argument("--analyze-only", action="store_true",
                       help="Only run smart director analysis, don't execute")
    parser.add_argument("--list-pipelines", action="store_true",
                       help="List available pipelines and exit")
    
    args = parser.parse_args()
    
    runner = PipelineRunner("/data/user/0/ai.antigem/files/home/YT Video Automation Studio/shorts-studio")
    
    if args.list_pipelines:
        print("Available pipelines:")
        for p in runner.list_pipelines():
            print(f"  • {p}")
        return 0
    
    if not Path(args.spec).exists():
        print(f"Error: Spec file not found: {args.spec}")
        return 1
    
    if args.analyze_only:
        # Just run analysis
        with open(args.spec) as f:
            if args.spec.endswith(".md"):
                from . import VideoSpec
                spec = runner._parse_markdown_spec(Path(args.spec))
            else:
                import json
                spec = VideoSpec.from_json(json.load(f))
        
        from .smart_director import director
        analysis = director.analyze(spec)
        
        print(f"\n📊 Analysis for: {spec.title}")
        print(f"Pipeline Scores:")
        for ptype, score in analysis.pipeline_scores.items():
            print(f"  {ptype.value}: {score:.2f}")
        print(f"\nDecision: {analysis.decision.value} (confidence: {analysis.confidence:.0%})")
        print("Reasoning:")
        for r in analysis.reasoning:
            print(f"  • {r}")
        return 0
    
    # Run pipeline
    result = run_pipeline(args.spec, args.pipeline)
    return 0 if result.success else 1


if __name__ == "__main__":
    sys.exit(main())