"""Export functionality for MeiteiAnnotator."""

#------------------------- Exporter classes for various formats ------------------------------------#
#                                                                                                   #
#   CSVExporter                                                                                     #
#              checks_praatio()                                                                     #
#   JSONExporter                                                                                    #
#              export(self, audio_files: List[AudioFile], output_path: str)                         #
#   TextGridExporter                                                                                #
#              export(self, audio_file: AudioFile, output_path: Optional[str] = None)               #
#              export_multiple(self, audio_files: List[AudioFile], output_dir: str)                 #
#   PerUtteranceExporter                                                                            #
#              export(self, audio_file: AudioFile, output_dir: str, use_normalized: bool = True)    #
#---------------------------------------------------------------------------------------------------#


import csv
import json
from pathlib import Path
from typing import List, Optional, Dict, Any

try:
    from praatio import textgrid
except ImportError:
    textgrid = None  # Will be handled gracefully

from .model import AudioFile, Segment


class Exporter:
    """Handles exporting annotations to various formats."""

    def __init__(self):
        """Initialize exporter."""
        self.check_praatio()

    @staticmethod
    def check_praatio():
        """Check if praatio is available."""
        if textgrid is None:
            print("Warning: praatio not available. TextGrid export disabled.")


class CSVExporter(Exporter):
    """Export to CSV format (metadata.csv)."""

    def export(
        self,
        audio_files: List[AudioFile],
        output_path: str,
        include_raw: bool = True,
        include_norm: bool = True,
    ):
        """
        Export annotations to CSV file.

        Args:
            audio_files: List of audio files with annotations
            output_path: Path to output CSV file
            include_raw: Include raw text column
            include_norm: Include normalized text column
        """
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)

        fieldnames = ["file", "start", "end", "duration", "speaker"]
        if include_raw:
            fieldnames.append("text_raw")
        if include_norm:
            fieldnames.append("text_norm")
        fieldnames.append("tags")

        with open(output_file, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()

            for audio_file in audio_files:
                for segment in audio_file.segments:
                    row = {
                        "file": audio_file.filename,
                        "start": f"{segment.start:.6f}",
                        "end": f"{segment.end:.6f}",
                        "duration": f"{segment.duration():.6f}",
                        "speaker": segment.speaker,
                    }
                    if include_raw:
                        row["text_raw"] = segment.text_raw
                    if include_norm:
                        row["text_norm"] = segment.text_norm
                    row["tags"] = json.dumps(segment.tags, ensure_ascii=False)
                    writer.writerow(row)


class JSONExporter(Exporter):
    """Export to JSON manifest format."""

    def export(self, audio_files: List[AudioFile], output_path: str):
        """
        Export annotations to JSON manifest.

        Args:
            audio_files: List of audio files with annotations
            output_path: Path to output JSON file
        """
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)

        manifest = {
            "version": "1.0",
            "files": [],
        }

        for audio_file in audio_files:
            file_entry = {
                "file": audio_file.filename,
                "path": audio_file.path,
                "duration": audio_file.duration,
                "sample_rate": audio_file.sample_rate,
                "segments": [],
            }

            for segment in audio_file.segments:
                segment_entry = {
                    "start": segment.start,
                    "end": segment.end,
                    "text_raw": segment.text_raw,
                    "text_norm": segment.text_norm,
                    "speaker": segment.speaker,
                    "tags": segment.tags,
                }
                file_entry["segments"].append(segment_entry)

            manifest["files"].append(file_entry)

        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(manifest, f, indent=2, ensure_ascii=False)


class TextGridExporter(Exporter):
    """Export to Praat TextGrid format."""

    def export(self, audio_file: AudioFile, output_path: Optional[str] = None):
        """
        Export annotations to TextGrid format.

        Args:
            audio_file: Audio file with annotations
            output_path: Optional output path (default: same as audio file with .TextGrid extension)
        """
        if textgrid is None:
            raise ImportError("praatio library is required for TextGrid export")

        if output_path is None:
            audio_path = Path(audio_file.path)
            output_path = str(audio_path.with_suffix(".TextGrid"))

        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)

        # Create TextGrid
        tg = textgrid.Textgrid()

        # Create interval tier for transcriptions
        tier_name = "transcription"
        intervals = []

        for segment in audio_file.segments:
            intervals.append(
                textgrid.Interval(segment.start, segment.end, segment.text_norm or segment.text_raw)
            )

        # Sort intervals by start time (should already be sorted)
        intervals.sort(key=lambda x: x.start)

        tier = textgrid.IntervalTier(tier_name, intervals, 0, audio_file.duration)
        tg.addTier(tier)

        # Save TextGrid
        tg.save(output_path, format="short_textgrid", includeBlankSpaces=False)

    def export_multiple(self, audio_files: List[AudioFile], output_dir: str):
        """
        Export multiple audio files to TextGrid format.

        Args:
            audio_files: List of audio files
            output_dir: Output directory for TextGrid files
        """
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        for audio_file in audio_files:
            audio_path = Path(audio_file.path)
            output_file = output_path / audio_path.with_suffix(".TextGrid").name
            self.export(audio_file, str(output_file))


class PerUtteranceExporter(Exporter):
    """Export each segment to a separate text file."""

    def export(self, audio_file: AudioFile, output_dir: str, use_normalized: bool = True):
        """
        Export segments to individual text files.

        Args:
            audio_file: Audio file with segments
            output_dir: Output directory for text files
            use_normalized: Use normalized text if True, raw text otherwise
        """
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        base_name = Path(audio_file.filename).stem

        for i, segment in enumerate(audio_file.segments):
            text = segment.text_norm if use_normalized and segment.text_norm else segment.text_raw
            filename = f"{base_name}_{i:04d}_{segment.start:.3f}-{segment.end:.3f}.txt"
            filepath = output_path / filename

            filepath.write_text(text, encoding="utf-8")

