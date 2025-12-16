"""Data models for MeiteiAnnotator."""

#----------------------- Data model classes -------------------------------------#
#                                                                                #
#   Segment                                                                      #
#          duration()->float                                                     #
#          to_dict()->Dict[str, Any]                                             #
#          from_dict(data: Dict[str, Any])->Segment                              #
#   AudioFile                                                                    #
#          add_segment(segment: Segment)                                         #
#          remove_segment(index: int)                                            #
#          update_segment(index: int, segment: Segment)                          #
#          to_dict()->Dict[str, Any]                                             #
#          from_dict(data: Dict[str, Any])->AudioFile                            #
#   AnnotationProject                                                            #
#          add_audio_file(audio_file: AudioFile)                                 #
#          get_audio_file(path: str)->Optional[AudioFile]                        #
#          remove_audio_file(path: str)                                          #
#          to_dict()->Dict[str, Any]                                             #
#          to_json()->str                                                        #
#          from_dict(data: Dict[str, Any])->AnnotationProject                    #
#          from_json(json_str: str)->AnnotationProject                           #
#          save(filepath: str)                                                   #
#          load(filepath: str)->AnnotationProject                                #
#--------------------------------------------------------------------------------#

from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any
from datetime import datetime
import json


@dataclass
class Segment:
    """Represents an audio segment with transcription."""

    start: float
    end: float
    text_raw: str = ""
    text_norm: str = ""
    speaker: str = ""
    tags: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        """Validate segment data."""
        if self.end <= self.start:
            raise ValueError(f"Segment end ({self.end}) must be greater than start ({self.start})")

    def duration(self) -> float:
        """Get segment duration."""
        return self.end - self.start

    def to_dict(self) -> Dict[str, Any]:
        """Convert segment to dictionary."""
        return {
            "start": self.start,
            "end": self.end,
            "text_raw": self.text_raw,
            "text_norm": self.text_norm,
            "speaker": self.speaker,
            "tags": self.tags,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Segment":
        """Create segment from dictionary."""
        return cls(
            start=data.get("start", 0.0),
            end=data.get("end", 0.0),
            text_raw=data.get("text_raw", ""),
            text_norm=data.get("text_norm", ""),
            speaker=data.get("speaker", ""),
            tags=data.get("tags", {}),
        )


@dataclass
class AudioFile:
    """Represents an audio file with its segments."""

    path: str
    filename: str
    duration: float = 0.0
    sample_rate: int = 0
    segments: List[Segment] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    last_modified: Optional[datetime] = None

    def __post_init__(self):
        """Initialize filename from path if not set."""
        if not self.filename:
            from pathlib import Path

            self.filename = Path(self.path).name

    def add_segment(self, segment: Segment):
        """Add a segment to this audio file."""
        # Validate segment bounds
        if segment.start < 0 or segment.end > self.duration:
            raise ValueError(
                f"Segment bounds ({segment.start}-{segment.end}) "
                f"must be within audio duration (0-{self.duration})"
            )
        self.segments.append(segment)
        self._sort_segments()

    def remove_segment(self, index: int):
        """Remove a segment by index."""
        if 0 <= index < len(self.segments):
            del self.segments[index]

    def update_segment(self, index: int, segment: Segment):
        """Update a segment at the given index."""
        if 0 <= index < len(self.segments):
            self.segments[index] = segment
            self._sort_segments()

    def _sort_segments(self):
        """Sort segments by start time."""
        self.segments.sort(key=lambda s: s.start)

    def to_dict(self) -> Dict[str, Any]:
        """Convert audio file to dictionary."""
        return {
            "path": self.path,
            "filename": self.filename,
            "duration": self.duration,
            "sample_rate": self.sample_rate,
            "segments": [s.to_dict() for s in self.segments],
            "metadata": self.metadata,
            "last_modified": (
                self.last_modified.isoformat() if self.last_modified else None
            ),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AudioFile":
        """Create audio file from dictionary."""
        last_modified = None
        if data.get("last_modified"):
            last_modified = datetime.fromisoformat(data["last_modified"])

        return cls(
            path=data.get("path", ""),
            filename=data.get("filename", ""),
            duration=data.get("duration", 0.0),
            sample_rate=data.get("sample_rate", 0),
            segments=[Segment.from_dict(s) for s in data.get("segments", [])],
            metadata=data.get("metadata", {}),
            last_modified=last_modified,
        )


class AnnotationProject:
    """Represents the entire annotation project."""

    def __init__(self, project_path: Optional[str] = None):
        """
        Initialize annotation project.

        Args:
            project_path: Path to project directory
        """
        self.project_path = project_path
        self.audio_files: Dict[str, AudioFile] = {}
        self.project_metadata: Dict[str, Any] = {
            "created": datetime.now().isoformat(),
            "version": "1.0",
        }

    def add_audio_file(self, audio_file: AudioFile):
        """Add an audio file to the project."""
        self.audio_files[audio_file.path] = audio_file

    def get_audio_file(self, path: str) -> Optional[AudioFile]:
        """Get an audio file by path."""
        return self.audio_files.get(path)

    def remove_audio_file(self, path: str):
        """Remove an audio file from the project."""
        if path in self.audio_files:
            del self.audio_files[path]

    def to_dict(self) -> Dict[str, Any]:
        """Convert project to dictionary."""
        return {
            "project_path": self.project_path,
            "project_metadata": self.project_metadata,
            "audio_files": {path: af.to_dict() for path, af in self.audio_files.items()},
        }

    def to_json(self) -> str:
        """Export project to JSON string."""
        return json.dumps(self.to_dict(), indent=2, ensure_ascii=False)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AnnotationProject":
        """Create project from dictionary."""
        project = cls(project_path=data.get("project_path"))
        project.project_metadata = data.get("project_metadata", {})
        project.audio_files = {
            path: AudioFile.from_dict(af_data)
            for path, af_data in data.get("audio_files", {}).items()
        }
        return project

    @classmethod
    def from_json(cls, json_str: str) -> "AnnotationProject":
        """Load project from JSON string."""
        data = json.loads(json_str)
        return cls.from_dict(data)

    def save(self, filepath: str):
        """Save project to JSON file."""
        from pathlib import Path

        path = Path(filepath)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(self.to_json(), encoding="utf-8")

    @classmethod
    def load(cls, filepath: str) -> "AnnotationProject":
        """Load project from JSON file."""
        from pathlib import Path

        path = Path(filepath)
        if not path.exists():
            raise FileNotFoundError(f"Project file not found: {filepath}")

        json_str = path.read_text(encoding="utf-8")
        project = cls.from_json(json_str)
        project.project_path = str(path.parent)
        return project

