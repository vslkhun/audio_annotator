"""Tests for export functionality."""

import pytest
import tempfile
import json
import csv
from pathlib import Path

from src.meitei_annotator.core.model import AudioFile, Segment
from src.meitei_annotator.core.export import (
    CSVExporter,
    JSONExporter,
    TextGridExporter,
    PerUtteranceExporter,
)


@pytest.fixture
def sample_audio_file():
    """Create a sample audio file for testing."""
    audio_file = AudioFile(
        path="/test/audio.wav",
        filename="audio.wav",
        duration=10.0,
        sample_rate=44100,
    )

    # Add some segments
    segments = [
        Segment(start=0.0, end=2.0, text_raw="Hello", text_norm="Hello", speaker="spk1"),
        Segment(start=2.5, end=5.0, text_raw="World", text_norm="World", speaker="spk1"),
        Segment(start=6.0, end=8.0, text_raw="Test", text_norm="Test", speaker="spk2"),
    ]

    for segment in segments:
        audio_file.add_segment(segment)

    return audio_file


def test_csv_export(sample_audio_file):
    """Test CSV export."""
    exporter = CSVExporter()

    with tempfile.TemporaryDirectory() as tmpdir:
        output_path = Path(tmpdir) / "metadata.csv"

        exporter.export([sample_audio_file], str(output_path))

        # Check file exists
        assert output_path.exists()

        # Read and verify CSV
        with open(output_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            rows = list(reader)

        assert len(rows) == len(sample_audio_file.segments)
        assert rows[0]["file"] == "audio.wav"
        assert rows[0]["start"] == "0.000000"
        assert rows[0]["text_raw"] == "Hello"


def test_json_export(sample_audio_file):
    """Test JSON export."""
    exporter = JSONExporter()

    with tempfile.TemporaryDirectory() as tmpdir:
        output_path = Path(tmpdir) / "manifest.json"

        exporter.export([sample_audio_file], str(output_path))

        # Check file exists
        assert output_path.exists()

        # Read and verify JSON
        with open(output_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        assert "version" in data
        assert "files" in data
        assert len(data["files"]) == 1
        assert data["files"][0]["file"] == "audio.wav"
        assert len(data["files"][0]["segments"]) == len(sample_audio_file.segments)


def test_per_utterance_export(sample_audio_file):
    """Test per-utterance text export."""
    exporter = PerUtteranceExporter()

    with tempfile.TemporaryDirectory() as tmpdir:
        exporter.export(sample_audio_file, tmpdir, use_normalized=True)

        # Check files exist
        files = list(Path(tmpdir).glob("*.txt"))
        assert len(files) == len(sample_audio_file.segments)

        # Check content
        first_file = files[0]
        content = first_file.read_text(encoding="utf-8")
        assert len(content) > 0


def test_textgrid_export(sample_audio_file):
    """Test TextGrid export (if praatio is available)."""
    try:
        exporter = TextGridExporter()

        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = Path(tmpdir) / "audio.TextGrid"

            exporter.export(sample_audio_file, str(output_path))

            # Check file exists
            assert output_path.exists()

    except ImportError:
        pytest.skip("praatio not available")


def test_export_multiple_files(sample_audio_file):
    """Test exporting multiple files."""
    # Create another audio file
    audio_file2 = AudioFile(
        path="/test/audio2.wav",
        filename="audio2.wav",
        duration=5.0,
        sample_rate=44100,
    )
    audio_file2.add_segment(Segment(start=0.0, end=2.0, text_raw="Test2", text_norm="Test2"))

    exporter = CSVExporter()

    with tempfile.TemporaryDirectory() as tmpdir:
        output_path = Path(tmpdir) / "metadata.csv"

        exporter.export([sample_audio_file, audio_file2], str(output_path))

        # Check file exists
        assert output_path.exists()

        # Read and verify CSV
        with open(output_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            rows = list(reader)

        assert len(rows) == len(sample_audio_file.segments) + len(audio_file2.segments)

