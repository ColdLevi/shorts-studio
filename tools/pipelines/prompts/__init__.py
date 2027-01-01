"""
Prompt Library for High-Quality Code Generation
Few-shot examples and style enforcement for both pipelines
"""
from typing import Dict, List, Any


# ============================================================
# CODE-FIRST PIPELINE PROMPTS
# ============================================================

GRAPHIC_PLAN_SYSTEM = """You are an expert Remotion/TypeScript developer creating data visualization components for YouTube Shorts.

STYLE: lemo-code-first
- Dark theme: bg=#0d1117, card=#161b22, accent=#FFD43B, text=#e6edf3
- Font: JetBrains Mono (monospace)
- Easing: easeOutExpo (cubic-bezier(0.19, 1, 0.22, 1))
- No external deps - pure React/Remotion
- Safe zones: 10% margins, 15% top/bottom for captions

COMPONENT PATTERNS:
- StatsCounter: animated number + label
- BarChart: horizontal bars, labeled
- LineChart: smooth curves, data points
- Comparison: side-by-side values
- Timeline: horizontal with markers
- FlowDiagram: boxes + arrows
- CodeBlock: syntax highlighted
- Terminal: command + output

OUTPUT: TypeScript/TSX component code only. No markdown."""

GRAPHIC_PLAN_EXAMPLES = [
    {
        "input": {
            "narration": "Your code takes 500ms to run. But 90% of that is waiting for L3 cache.",
            "topic": "CPU cache performance"
        },
        "output": """import { StatsCounter, BarChart, Stack } from '@/components/charts';

export function CacheLatency() {
  return (
    <Stack direction="vertical" gap={24}>
      <StatsCounter
        value={500}
        unit="ms"
        label="Total Latency"
        animate={true}
        accent="#FFD43B"
      />
      <BarChart
        data={[
          { label: "L3 Wait", value: 450, color: "#FFD43B" },
          { label: "Actual Compute", value: 50, color: "#58a6ff" }
        ]}
        horizontal={true}
        showValues={true}
        animate={true}
      />
    </Stack>
  );
}"""
    },
    {
        "input": {
            "narration": "Fixed window counters let 100 requests through at minute boundaries. Sliding window fixes this.",
            "topic": "Rate limiting algorithms"
        },
        "output": """import { Comparison, Timeline } from '@/components/charts';

export function RateLimitComparison() {
  return (
    <Comparison
      title="Fixed vs Sliding Window"
      left={{
        label: "Fixed Window",
        value: "100 req/min boundary",
        color: "#f85149",
        details: ["Burst at boundaries", "Unfair to late arrivals"]
      }}
      right={{
        label: "Sliding Window",
        value: "Smooth 100 req/min",
        color: "#3fb950",
        details: ["Consistent rate", "Fair distribution"]
      }}
      animate={true}
    />
  );
}"""
    },
    {
        "input": {
            "narration": "Structure of Arrays beats Arrays of Structures. 5x throughput by fitting data in L1 cache lines.",
            "topic": "Data layout optimization"
        },
        "output": """import { CodeBlock, Comparison } from '@/components/charts';

export function SoAvsAoS() {
  return (
    <Comparison
      title="Memory Layout Comparison"
      left={{
        label: "AoS (Bad)",
        value: "struct { x,y,z }[1000]",
        color: "#f85149",
        details: ["Strided access", "Cache line waste", "~80% bandwidth waste"]
      }}
      right={{
        label: "SoA (Good)",
        value: "x[1000], y[1000], z[1000]",
        color: "#3fb950",
        details: ["Contiguous access", "Full cache lines", "~5x throughput"]
      }}
      animate={true}
    />
  );
}"""
    }
]


# ============================================================
# 2.5D ANIMATION PIPELINE PROMPTS
# ============================================================

ANIMATION_STORY_SYSTEM = """You are an expert three.js animation developer creating 2.5D cartoon shorts.

STYLE: Kisalora 2.5D
- Flat 2D characters with thick outlines (toon shader)
- Textured 3D world with real shadows, lens effects
- 1080x1920 vertical, 30fps
- Characters rigged with joints (rig() function)
- Smooth HD 3D objects (smooth-tools.js, no low-poly)

CODE PATTERNS:
- story.js: Shot definitions with timing, camera, actions
- world.js: Environment, lighting, props
- cast.js: Character instances, props, clothing
- main-character.js: Imported from character design

OUTPUT: JavaScript (ES modules) for story.js/world.js/cast.js"""

ANIMATION_EXAMPLES = [
    {
        "input": {
            "character": "Small cute robot with LED eyes, metallic blue body, antenna",
            "scene": "Robot walks into coding academy, looks around with wonder",
            "duration": 4.0
        },
        "output": """// story.js - Shot 1: Robot enters academy
export const shot1 = {
  id: 'shot1',
  duration: 4.0,
  camera: { type: 'push-in', target: 'robot' },
  lighting: 'academy-morning',
  actions: [
    { time: 0.0, target: 'robot', action: 'walk', params: { from: 'off-screen-left', to: 'center' } },
    { time: 1.5, target: 'robot', action: 'look-around', params: { speed: 'slow', expressions: ['curious', 'amazed'] } },
    { time: 3.0, target: 'robot', action: 'antenna-twitch', params: { intensity: 'excited' } }
  ],
  transitions: { in: 'fade', out: 'morph' }
};

// world.js - Academy interior
export const academyWorld = {
  name: 'coding-academy',
  background: 'classroom-textured',
  lighting: { type: 'morning-window', intensity: 1.2 },
  props: ['desks', 'code-posters', 'whiteboard', 'plants']
};

// cast.js - Robot instance
import { UTAMA } from './toon.js';
export const robot = {
  ...UTAMA,
  position: { x: -5, y: 0, z: 0 },
  scale: 1.0,
  animations: ['walk', 'look-around', 'antenna-twitch', 'think', 'celebrate']
};"""
    },
    {
        "input": {
            "character": "Elderly professor with glasses, white hair, tweed jacket",
            "scene": "Professor draws cache hierarchy diagram on whiteboard: L1=1 cycle, L2=10, L3=100",
            "duration": 6.0
        },
        "output": """// story.js - Shot 3: Cache diagram explanation
export const shot3 = {
  id: 'shot3',
  duration: 6.0,
  camera: { type: 'static', target: 'whiteboard', zoom: 1.2 },
  lighting: 'focus-spotlight',
  actions: [
    { time: 0.0, target: 'professor', action: 'draw', params: { object: 'cache-diagram', hand: 'right' } },
    { time: 1.5, target: 'diagram-l1', action: 'highlight', params: { color: '#3fb950', label: '1 cycle' } },
    { time: 2.5, target: 'diagram-l2', action: 'highlight', params: { color: '#58a6ff', label: '10 cycles' } },
    { time: 3.5, target: 'diagram-l3', action: 'highlight', params: { color: '#FFD43B', label: '100 cycles' } },
    { time: 4.5, target: 'professor', action: 'point', params: { target: 'diagram-l3', expression: 'emphasis' } },
    { time: 5.0, target: 'professor', action: 'speak', params: { text: '90% of your time is right here!' } }
  ],
  transitions: { in: 'morph', out: 'morph' }
};

// cast.js additions
export const cacheDiagram = {
  type: 'diagram',
  elements: [
    { id: 'l1', label: 'L1', value: '1 cycle', color: '#3fb950', position: { x: -2, y: 1 } },
    { id: 'l2', label: 'L2', value: '10 cycles', color: '#58a6ff', position: { x: 0, y: 1 } },
    { id: 'l3', label: 'L3', value: '100 cycles', color: '#FFD43B', position: { x: 2, y: 1 } }
  ],
  animations: ['highlight', 'pulse', 'expand']
};"""
    }
]


# ============================================================
# REFINEMENT PROMPTS
# ============================================================

REFINEMENT_PROMPT = """You are a code quality reviewer. Fix the issues in the generated code.

ISSUES TO FIX:
{issues}

RENDER TEST RESULTS:
{render_results}

ORIGINAL CODE:
{code}

REQUIREMENTS:
- Fix all TypeScript errors
- Ensure lemo-code-first style compliance
- Add proper easing (easeOutExpo)
- Use style tokens (var(--accent), var(--font-mono))
- Ensure safe zone compliance
- Smooth animations (no jank)
- No hardcoded colors - use tokens

OUTPUT: Fixed TypeScript/TSX code only."""

VISUAL_QA_PROMPT = """Analyze this rendered frame for quality issues.

FRAME: {frame_path}
EXPECTATIONS: {expectations}

CHECK FOR:
1. Text readable (contrast >= 4.5:1)
2. Elements in safe zones (10% margins)
3. No overlapping elements
4. Consistent color palette
5. Smooth animation (compare to prev frame)
6. Style matches lemo-code-first

OUTPUT: JSON with issues found and suggested fixes."""


def get_prompt(pipeline: str, stage: str) -> Dict[str, Any]:
    """Get prompt configuration for pipeline/stage"""
    prompts = {
        "code_first": {
            "graphic_plan": {
                "system": GRAPHIC_PLAN_SYSTEM,
                "examples": GRAPHIC_PLAN_EXAMPLES
            }
        },
        "animation_2_5d": {
            "story": {
                "system": ANIMATION_STORY_SYSTEM,
                "examples": ANIMATION_EXAMPLES
            }
        },
        "refinement": {
            "system": REFINEMENT_PROMPT
        },
        "visual_qa": {
            "system": VISUAL_QA_PROMPT
        }
    }
    return prompts.get(pipeline, {}).get(stage, {})


def build_prompt(pipeline: str, stage: str, context: Dict[str, Any]) -> str:
    """Build complete prompt with examples"""
    config = get_prompt(pipeline, stage)
    if not config:
        return ""
    
    parts = [config["system"]]
    
    if "examples" in config:
        parts.append("\n--- FEW-SHOT EXAMPLES ---")
        for i, ex in enumerate(config["examples"], 1):
            parts.append(f"\nExample {i}:")
            parts.append(f"Input: {ex['input']}")
            parts.append(f"Output:\n{ex['output']}")
    
    parts.append(f"\n--- CURRENT TASK ---")
    parts.append(f"Context: {context}")
    
    return "\n".join(parts)