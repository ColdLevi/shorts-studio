"""
Unified Pipeline Interface for Shorts Studio
Supports multiple rendering pipelines: code-first (current) and 2.5D animation (kisalora)
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from enum import Enum
import json


class PipelineType(Enum):
    CODE_FIRST = "code_first"          # Current: grounded graphics, data-driven
    ANIMATION_2_5D = "animation_2_5d"  # Kisalora: character-driven 2.5D cartoon
    HYBRID = "hybrid"                   # Mix of both


class PipelineStage(Enum):
    SPEC_PARSED = "spec_parsed"
    CHARACTER_READY = "character_ready"
    SCRIPT_READY = "script_ready"
    VOICE_READY = "voice_ready"
    TIMELINE_READY = "timeline_ready"
    STORYBOARD_READY = "storyboard_ready"
    ANIMATION_READY = "animation_ready"
    AUDIO_READY = "audio_ready"
    QC_PASSED = "qc_passed"
    RENDERED = "rendered"
    DELIVERED = "delivered"


@dataclass
class VideoSpec:
    """Unified video specification that both pipelines can understand"""
    title: str
    topic: str
    style: str = "lemo-code-first"
    music: str = "ambient-pad"
    duration_target: Optional[float] = None  # seconds
    beats: List[Dict[str, Any]] = field(default_factory=list)
    # Animation-specific fields
    character_brief: Optional[str] = None
    voice_file: Optional[str] = None
    loop_video: bool = False
    # Metadata
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    @classmethod
    def from_json(cls, data: Dict[str, Any]) -> "VideoSpec":
        return cls(
            title=data.get("title", "Untitled"),
            topic=data.get("topic", ""),
            style=data.get("style", "lemo-code-first"),
            music=data.get("music", "ambient-pad"),
            duration_target=data.get("duration_target"),
            beats=data.get("beats", []),
            character_brief=data.get("character_brief"),
            voice_file=data.get("voice_file"),
            loop_video=data.get("loop_video", False),
            metadata=data.get("metadata", {})
        )
    
    def to_json(self) -> Dict[str, Any]:
        return {
            "title": self.title,
            "topic": self.topic,
            "style": self.style,
            "music": self.music,
            "duration_target": self.duration_target,
            "beats": self.beats,
            "character_brief": self.character_brief,
            "voice_file": self.voice_file,
            "loop_video": self.loop_video,
            "metadata": self.metadata
        }


@dataclass
class PipelineResult:
    """Result from a pipeline execution"""
    success: bool
    pipeline_type: PipelineType
    project_path: str
    stages_completed: List[PipelineStage] = field(default_factory=list)
    output_files: Dict[str, str] = field(default_factory=dict)  # stage -> file path
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)


class BasePipeline(ABC):
    """Abstract base class for all video pipelines"""
    
    def __init__(self, project_root: str):
        self.project_root = project_root
        self.spec: Optional[VideoSpec] = None
        self.project_path: Optional[str] = None
    
    @abstractmethod
    def get_pipeline_type(self) -> PipelineType:
        """Return the pipeline type identifier"""
        pass
    
    @abstractmethod
    def analyze_spec(self, spec: VideoSpec) -> float:
        """
        Analyze how well this pipeline fits the spec.
        Returns a score 0.0-1.0 (1.0 = perfect fit)
        """
        pass
    
    @abstractmethod
    def create_project(self, spec: VideoSpec) -> PipelineResult:
        """Initialize a new project from spec"""
        pass
    
    @abstractmethod
    def execute_stage(self, stage: PipelineStage, **kwargs) -> PipelineResult:
        """Execute a specific pipeline stage"""
        pass
    
    @abstractmethod
    def run_full(self, spec: VideoSpec, **kwargs) -> PipelineResult:
        """Run the complete pipeline"""
        pass
    
    @abstractmethod
    def get_status(self) -> Dict[str, Any]:
        """Get current project status"""
        pass
    
    @abstractmethod
    def cleanup(self) -> None:
        """Clean up temporary resources"""
        pass


class PipelineRegistry:
    """Registry for managing available pipelines"""
    
    def __init__(self):
        self._pipelines: Dict[PipelineType, BasePipeline] = {}
        self._default_pipeline: Optional[PipelineType] = None
    
    def register(self, pipeline: BasePipeline, is_default: bool = False) -> None:
        """Register a pipeline"""
        ptype = pipeline.get_pipeline_type()
        self._pipelines[ptype] = pipeline
        if is_default or self._default_pipeline is None:
            self._default_pipeline = ptype
    
    def get(self, ptype: PipelineType) -> Optional[BasePipeline]:
        """Get a pipeline by type"""
        return self._pipelines.get(ptype)
    
    def get_default(self) -> Optional[BasePipeline]:
        """Get the default pipeline"""
        if self._default_pipeline:
            return self._pipelines.get(self._default_pipeline)
        return None
    
    def list_available(self) -> List[PipelineType]:
        """List all registered pipeline types"""
        return list(self._pipelines.keys())
    
    def find_best_fit(self, spec: VideoSpec) -> tuple[PipelineType, float]:
        """Find the best pipeline for a spec"""
        best_type = self._default_pipeline
        best_score = 0.0
        
        for ptype, pipeline in self._pipelines.items():
            score = pipeline.analyze_spec(spec)
            if score > best_score:
                best_score = score
                best_type = ptype
        
        return best_type, best_score


# Global registry instance
registry = PipelineRegistry()

# Import pipeline implementations to trigger auto-registration
try:
    from . import code_first
except ImportError:
    pass

try:
    from . import animation_2_5d
except ImportError:
    pass

try:
    from . import smart_director
    from .smart_director import director
except ImportError:
    pass

try:
    from . import runner
    from .runner import PipelineRunner, run_pipeline, run_pipeline_from_dict
except ImportError:
    pass

# Export all public API
__all__ = [
    'PipelineType', 'PipelineStage', 'VideoSpec', 'PipelineResult', 'BasePipeline',
    'PipelineRegistry', 'registry',
    'director', 'PipelineRunner', 'run_pipeline', 'run_pipeline_from_dict',
]