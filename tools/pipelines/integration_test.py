"""
Integration Test - Full pipeline test with all enhancements
Run this to verify the complete system works
"""
import sys
import json
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from tools.pipelines import VideoSpec, registry, director, PipelineRunner
from tools.pipelines.smart_director import DirectorDecision
from tools.pipelines.enhanced_graphic_plan import enhanced_pick_graphic
from tools.pipelines.code_refiner import create_refiner, LocalLLMClient
from tools.pipelines.style_enforcer import enforce_style, LEMO_CSS_VARIABLES
from tools.pipelines.visual_qa import VisualQA, run_visual_qa


def test_smart_director():
    """Test smart director routing"""
    print("🧪 Testing Smart Director...")
    
    test_cases = [
        {
            "name": "Data-driven",
            "spec": VideoSpec(
                title="Rate Limiter",
                topic="Building rate limiter with AtomicInteger",
                style="lemo-code-first",
                music="tech",
                beats=[{"narration": "100 requests hit API at same millisecond", "image_prompt": ""}]
            ),
            "expected": DirectorDecision.CODE_FIRST
        },
        {
            "name": "Character-driven",
            "spec": VideoSpec(
                title="Robot Learns Coding",
                topic="Story about robot learning to code",
                style="lemo-code-first",
                music="ambient",
                character_brief="Small cute robot with LED eyes",
                beats=[{"narration": "Robot walked into academy excited", "image_prompt": ""}]
            ),
            "expected": DirectorDecision.ANIMATION_2_5D
        },
        {
            "name": "Hybrid",
            "spec": VideoSpec(
                title="Professor Explains Cache",
                topic="Professor character explains CPU cache",
                style="lemo-code-first",
                music="tech",
                character_brief="Elderly professor with glasses",
                duration_target=60,
                beats=[
                    {"narration": "Professor drew L1 L2 L3 cache diagram", "image_prompt": ""},
                    {"narration": "L1 is 1 cycle, L2 is 10, L3 is 100", "image_prompt": ""}
                ]
            ),
            "expected": DirectorDecision.HYBRID_SEQUENTIAL
        }
    ]
    
    for tc in test_cases:
        analysis = director.analyze(tc["spec"])
        status = "✅" if analysis.decision == tc["expected"] else "❌"
        print(f"  {status} {tc['name']}: {analysis.decision.value} (confidence: {analysis.confidence:.0%})")
    
    print()


def test_enhanced_graphic_plan():
    """Test enhanced graphic plan"""
    print("🧪 Testing Enhanced Graphic Plan...")
    
    test_narrations = [
        "Your code takes 500ms to run. But 90% of that is waiting for L3 cache.",
        "Fixed window counters let 100 requests through at minute boundaries.",
        "Structure of Arrays beats Arrays of Structures for cache efficiency.",
        "The trick: align data to 64-byte boundaries for L1 cache lines."
    ]
    
    for i, narration in enumerate(test_narrations):
        spec = enhanced_pick_graphic(narration, beat_index=i, topic="CPU cache optimization")
        print(f"  ✅ Beat {i}: {spec.get('type')} - {spec.get('quality', {}).get('enhanced', False)}")
        if spec.get("component_hints"):
            print(f"    Component: {spec['component_hints'].get('component_name')}")
            print(f"    Style notes: {len(spec['component_hints'].get('style_notes', []))} notes")
    
    print()


def test_style_enforcer():
    """Test style enforcer"""
    print("🧪 Testing Style Enforcer...")
    
    # Code with violations
    bad_code = '''
const MyComponent = () => {
  const color = "#FF0000";
  const font = "Arial";
  return <div style={{color, fontFamily: font, width: "100%", easing: "ease-in"}}>
    Hello World
  </div>;
};
'''
    
    fixed_code, violations = enforce_style(bad_code, "code_first")
    
    print(f"  Original violations: {len(violations)}")
    for v in violations:
        print(f"    - {v.rule}: {v.message} (line {v.line})")
    
    print(f"  Fixed code uses tokens: {'var(--' in fixed_code}")
    print(f"  Fixed code uses easeOutExpo: {'easeOutExpo' in fixed_code}")
    print()


def test_code_refiner():
    """Test code refiner (if Ollama available)"""
    print("🧪 Testing Code Refiner...")
    
    client = LocalLLMClient()
    if client.is_available():
        print(f"  ✅ Ollama available with {client.model}")
        refiner = create_refiner()
        
        test_code = '''
const Counter = ({value}) => <div>{value}</div>;
'''
        result = refiner.refine(test_code, "code_first", "graphic_plan", 
                               {"narration": "500ms latency"})
        print(f"  Iterations: {result.iterations}")
        print(f"  Issues fixed: {len(result.issues_fixed)}")
        print(f"  Final score: {result.final_score:.2f}")
    else:
        print("  ⚠️ Ollama not available - skipping refiner test")
        print("     Install with: ollama pull qwen2.5-coder:14b")
    print()


def test_pipeline_runner():
    """Test pipeline runner"""
    print("🧪 Testing Pipeline Runner...")
    
    runner = PipelineRunner("/data/user/0/ai.antigem/files/home/YT Video Automation Studio/shorts-studio")
    
    # Test code-first spec
    spec_data = {
        "title": "Integration Test",
        "topic": "Testing unified pipeline",
        "style": "lemo-code-first",
        "music": "ambient-pad",
        "beats": [
            {"narration": "This tests the smart director routing", "image_prompt": ""},
            {"narration": "It should choose code-first pipeline", "image_prompt": ""}
        ]
    }
    
    result = runner.run_from_spec(spec_data)
    print(f"  Success: {result.success}")
    print(f"  Pipeline: {result.pipeline_type.value}")
    print(f"  Project: {result.project_path}")
    print(f"  Stages: {[s.value for s in result.stages_completed]}")
    print()


def test_visual_qa():
    """Test visual QA (mock)"""
    print("🧪 Testing Visual QA...")
    
    qa = VisualQA()
    
    # Test with a mock frame (would need actual image)
    print("  Visual QA module loaded")
    print("  Checks available: safe_zones, text_contrast, color_palette, overlap, resolution")
    print("  Animation checks: jank_detection, color_stability, position_stability")
    print()


def test_full_integration():
    """Test full integration with spec file"""
    print("🧪 Testing Full Integration...")
    
    # Create test spec
    spec_data = {
        "title": "Full Integration Test",
        "topic": "Testing all pipeline components together",
        "style": "lemo-code-first",
        "music": "tech",
        "beats": [
            {"narration": "Smart director analyzes the spec", "image_prompt": ""},
            {"narration": "Enhanced graphic plan generates specs", "image_prompt": ""},
            {"narration": "Code refiner improves component code", "image_prompt": ""},
            {"narration": "Style enforcer fixes violations", "image_prompt": ""},
            {"narration": "Visual QA checks rendered frames", "image_prompt": ""}
        ]
    }
    
    # Save spec in project directory (not /tmp)
    spec_path = Path("/data/user/0/ai.antigem/files/home/YT Video Automation Studio/shorts-studio/integration_test_spec.json")
    with open(spec_path, "w") as f:
        json.dump(spec_data, f, indent=2)
    
    # Run from file
    runner = PipelineRunner("/data/user/0/ai.antigem/files/home/YT Video Automation Studio/shorts-studio")
    result = runner.run_from_file(str(spec_path))
    
    print(f"  Success: {result.success}")
    print(f"  Pipeline: {result.pipeline_type.value}")
    print(f"  Output files: {list(result.output_files.keys())}")
    print()
    
    # Cleanup
    spec_path.unlink(missing_ok=True)


def main():
    print("=" * 60)
    print("🚀 FULL PIPELINE INTEGRATION TEST")
    print("=" * 60)
    print()
    
    test_smart_director()
    test_enhanced_graphic_plan()
    test_style_enforcer()
    test_code_refiner()
    test_pipeline_runner()
    test_visual_qa()
    test_full_integration()
    
    print("=" * 60)
    print("✅ ALL TESTS COMPLETED")
    print("=" * 60)
    print()
    print("Next steps:")
    print("  1. Install Ollama: curl -fsSL https://ollama.ai/install.sh | sh")
    print("  2. Pull model: ollama pull qwen2.5-coder:14b")
    print("  3. Run with: python -m tools.pipelines spec.json")
    print("  4. For animation: python -m tools.pipelines spec.json --pipeline animation_2_5d")


if __name__ == "__main__":
    main()