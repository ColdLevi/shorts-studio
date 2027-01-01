"""
Smart Director - Analyzes specs and routes to the best pipeline(s)
Can also create hybrid pipelines that combine code-first + animation
"""
import json
import re
from typing import Dict, Any, List, Tuple, Optional
from dataclasses import dataclass
from enum import Enum

from . import (
    VideoSpec, PipelineType, PipelineStage, PipelineResult, registry, BasePipeline
)


class DirectorDecision(Enum):
    CODE_FIRST = "code_first"
    ANIMATION_2_5D = "animation_2_5d"
    HYBRID_SEQUENTIAL = "hybrid_sequential"      # Animation intro + code-first body
    HYBRID_PARALLEL = "hybrid_parallel"          # Character presents data graphics
    HYBRID_ANIMATED_DATA = "hybrid_animated_data" # Animated character in data scenes


@dataclass
class DirectorAnalysis:
    """Analysis result from the smart director"""
    decision: DirectorDecision
    confidence: float  # 0.0-1.0
    reasoning: List[str]
    pipeline_scores: Dict[PipelineType, float]
    hybrid_plan: Optional[Dict[str, Any]] = None


class SmartDirector:
    """Intelligent pipeline router and hybrid planner"""
    
    def __init__(self):
        self.registry = registry
    
    def analyze(self, spec: VideoSpec) -> DirectorAnalysis:
        """Analyze spec and decide on pipeline strategy"""
        # Get scores from all pipelines
        pipeline_scores = {}
        for ptype in self.registry.list_available():
            pipeline = self.registry.get(ptype)
            if pipeline:
                pipeline_scores[ptype] = pipeline.analyze_spec(spec)
        
        # Determine best single pipeline
        best_pipeline, best_score = self.registry.find_best_fit(spec)
        
        # Analyze for hybrid opportunities
        hybrid_analysis = self._analyze_hybrid_potential(spec, pipeline_scores)
        
        # Make final decision
        decision, confidence, reasoning = self._make_decision(
            spec, pipeline_scores, best_pipeline, best_score, hybrid_analysis
        )
        
        return DirectorAnalysis(
            decision=decision,
            confidence=confidence,
            reasoning=reasoning,
            pipeline_scores=pipeline_scores,
            hybrid_plan=hybrid_analysis if decision.value.startswith("hybrid") else None
        )
    
    def _analyze_hybrid_potential(self, spec: VideoSpec, scores: Dict[PipelineType, float]) -> Dict[str, Any]:
        """Analyze if a hybrid approach would be beneficial"""
        code_first_score = scores.get(PipelineType.CODE_FIRST, 0)
        animation_score = scores.get(PipelineType.ANIMATION_2_5D, 0)
        
        # Hybrid indicators
        has_character = bool(spec.character_brief)
        has_data_beats = any(
            any(c.isdigit() for c in beat.get("narration", "")) or
            any(kw in beat.get("narration", "").lower() for kw in ["percent", "%", "chart", "graph", "data", "statistics"])
            for beat in spec.beats
        )
        has_narrative_beats = any(
            any(kw in beat.get("narration", "").lower() for kw in [
                "story", "character", "walked", "said", "suddenly", "meanwhile",
                "drew", "draw", "explains", "explained", "presents", "showed",
                "told", "asked", "replied", "shouted", "whispered", "ran",
                "jumped", "looked", "smiled", "once upon a time", "later",
            ])
            for beat in spec.beats
        )
        duration_long = spec.duration_target and spec.duration_target > 45
        
        hybrid_potential = 0.0
        hybrid_type = None
        hybrid_reasons = []
        
        if has_character and has_data_beats:
            hybrid_potential += 0.4
            hybrid_type = DirectorDecision.HYBRID_ANIMATED_DATA
            hybrid_reasons.append("Character brief + data beats = animated presenter for data")
        
        if has_character and has_narrative_beats and has_data_beats:
            hybrid_potential += 0.3
            hybrid_type = DirectorDecision.HYBRID_SEQUENTIAL
            hybrid_reasons.append("Narrative intro with character, data-driven body")
        
        if has_character and not has_data_beats and duration_long:
            hybrid_potential += 0.2
            hybrid_type = DirectorDecision.ANIMATION_2_5D
            hybrid_reasons.append("Pure character-driven story")
        
        if not has_character and has_data_beats:
            hybrid_potential += 0.1
            hybrid_type = DirectorDecision.CODE_FIRST
            hybrid_reasons.append("Pure data-driven, no character needed")
        
        return {
            "potential": hybrid_potential,
            "suggested_type": hybrid_type,
            "reasons": hybrid_reasons,
            "has_character": has_character,
            "has_data_beats": has_data_beats,
            "has_narrative_beats": has_narrative_beats
        }
    
    def _make_decision(
        self, 
        spec: VideoSpec, 
        scores: Dict[PipelineType, float],
        best_pipeline: PipelineType,
        best_score: float,
        hybrid: Dict[str, Any]
    ) -> Tuple[DirectorDecision, float, List[str]]:
        """Make final routing decision"""
        reasoning = []
        
        # If strong hybrid potential, use hybrid
        if hybrid["potential"] > 0.5 and hybrid["suggested_type"]:
            decision = hybrid["suggested_type"]
            confidence = min(0.9, hybrid["potential"] + 0.2)
            reasoning.append(f"Hybrid approach recommended: {hybrid['suggested_type'].value}")
            reasoning.extend(hybrid["reasons"])
            return decision, confidence, reasoning
        
        # Otherwise use best single pipeline
        if best_score >= 0.5:
            if best_pipeline == PipelineType.CODE_FIRST:
                decision = DirectorDecision.CODE_FIRST
            else:
                decision = DirectorDecision.ANIMATION_2_5D
            confidence = best_score
            reasoning.append(f"Best pipeline: {decision.value} (score: {best_score:.2f})")
            return decision, confidence, reasoning
        
        # Default to code-first with low confidence
        reasoning.append(f"No strong match. Defaulting to code-first. Scores: {scores}")
        return DirectorDecision.CODE_FIRST, 0.4, reasoning
    
    def create_execution_plan(self, analysis: DirectorAnalysis, spec: VideoSpec) -> Dict[str, Any]:
        """Create detailed execution plan based on analysis"""
        plan = {
            "decision": analysis.decision.value,
            "confidence": analysis.confidence,
            "reasoning": analysis.reasoning,
            "pipeline_scores": {k.value: v for k, v in analysis.pipeline_scores.items()},
            "stages": [],
            "hybrid_details": None
        }
        
        if analysis.decision == DirectorDecision.CODE_FIRST:
            plan["stages"] = [
                {"pipeline": "code_first", "stage": "create_project"},
                {"pipeline": "code_first", "stage": "timeline_ready"},
                {"pipeline": "code_first", "stage": "rendered"}
            ]
        
        elif analysis.decision == DirectorDecision.ANIMATION_2_5D:
            plan["stages"] = [
                {"pipeline": "animation_2_5d", "stage": "create_project"},
                {"pipeline": "animation_2_5d", "stage": "character_ready"},
                {"pipeline": "animation_2_5d", "stage": "script_ready"},
                {"pipeline": "animation_2_5d", "stage": "voice_ready"},
                {"pipeline": "animation_2_5d", "stage": "timeline_ready"},
                {"pipeline": "animation_2_5d", "stage": "storyboard_ready"},
                {"pipeline": "animation_2_5d", "stage": "animation_ready"},
                {"pipeline": "animation_2_5d", "stage": "audio_ready"},
                {"pipeline": "animation_2_5d", "stage": "qc_passed"},
                {"pipeline": "animation_2_5d", "stage": "rendered"}
            ]
        
        elif analysis.decision == DirectorDecision.HYBRID_ANIMATED_DATA:
            plan["stages"] = [
                {"pipeline": "animation_2_5d", "stage": "create_project"},
                {"pipeline": "animation_2_5d", "stage": "character_ready"},
                {"pipeline": "animation_2_5d", "stage": "script_ready"},
                {"pipeline": "animation_2_5d", "stage": "voice_ready"},
                {"pipeline": "animation_2_5d", "stage": "timeline_ready"},
                {"pipeline": "code_first", "stage": "create_project"},  # For data graphics
                {"pipeline": "animation_2_5d", "stage": "storyboard_ready"},
                {"pipeline": "animation_2_5d", "stage": "animation_ready"},
                {"pipeline": "animation_2_5d", "stage": "audio_ready"},
                {"pipeline": "animation_2_5d", "stage": "qc_passed"},
                {"pipeline": "animation_2_5d", "stage": "rendered"}
            ]
            plan["hybrid_details"] = {
                "character_pipeline": "animation_2_5d",
                "data_graphics_pipeline": "code_first",
                "integration": "Character presents data graphics in scenes"
            }
        
        elif analysis.decision == DirectorDecision.HYBRID_SEQUENTIAL:
            plan["stages"] = [
                {"pipeline": "animation_2_5d", "stage": "create_project"},
                {"pipeline": "animation_2_5d", "stage": "character_ready"},
                {"pipeline": "animation_2_5d", "stage": "script_ready"},
                {"pipeline": "animation_2_5d", "stage": "voice_ready"},
                {"pipeline": "animation_2_5d", "stage": "timeline_ready"},
                {"pipeline": "animation_2_5d", "stage": "storyboard_ready"},
                {"pipeline": "animation_2_5d", "stage": "animation_ready"},  # Intro
                {"pipeline": "code_first", "stage": "create_project"},      # Data sections
                {"pipeline": "code_first", "stage": "timeline_ready"},
                {"pipeline": "animation_2_5d", "stage": "audio_ready"},
                {"pipeline": "animation_2_5d", "stage": "qc_passed"},
                {"pipeline": "animation_2_5d", "stage": "rendered"}
            ]
            plan["hybrid_details"] = {
                "intro_pipeline": "animation_2_5d",
                "body_pipeline": "code_first",
                "outro_pipeline": "animation_2_5d",
                "integration": "Animated intro/outro, data-driven middle"
            }
        
        return plan


# Global director instance
director = SmartDirector()