"""Tests for audio I/O functionality."""

import pytest
import numpy as np
import tempfile
from pathlib import Path

try:
    import soundfile as sf
    SOUNDFILE_AVAILABLE = True
except ImportError:
    SOUNDFILE_AVAILABLE = False

from src.meitei_annotator.audio.io import (
    create_audio_file_model,
    get_audio_info,
    scan_directory,
)


@pytest.fixture
def sample_wav_file():
    """Create a sample WAV file for testing."""
    if not SOUNDFILE_AVAILABLE:
        pytest.skip("soundfile not available")

    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
        # Create a simple audio signal
        sample_rate = 44100
        duration = 1.0  # 1 second
        t = np.linspace(0, duration, int(sample_rate * duration))
        audio_data = np.sin(2 * np.pi * 440 * t).astype(np.float32)  # 440 Hz sine wave

        sf.write(f.name, audio_data, sample_rate)

        yield Path(f.name)

    # Cleanup
    Path(f.name).unlink(missing_ok=True)


@pytest.mark.skipif(not SOUNDFILE_AVAILABLE, reason="soundfile not available")
def test_get_audio_info(sample_wav_file):
    """Test getting audio file information."""
    duration, sample_rate, channels = get_audio_info(str(sample_wav_file))

    assert duration > 0
    assert sample_rate == 44100
    assert channels == 1


@pytest.mark.skipif(not SOUNDFILE_AVAILABLE, reason="soundfile not available")
def test_create_audio_file_model(sample_wav_file):
    """Test creating AudioFile model from file."""
    audio_file = create_audio_file_model(str(sample_wav_file))

    assert audio_file.path == str(sample_wav_file)
    assert audio_file.filename == sample_wav_file.name
    assert audio_file.duration > 0
    assert audio_file.sample_rate == 44100


@pytest.mark.skipif(not SOUNDFILE_AVAILABLE, reason="soundfile not available")
def test_scan_directory(sample_wav_file):
    """Test scanning directory for WAV files."""
    # Create a temporary directory with some WAV files
    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir_path = Path(tmpdir)

        # Copy sample file to temp directory
        import shutil
        test_file1 = tmpdir_path / "test1.wav"
        test_file2 = tmpdir_path / "test2.wav"
        shutil.copy(sample_wav_file, test_file1)
        shutil.copy(sample_wav_file, test_file2)

        # Scan directory
        wav_files = scan_directory(tmpdir)

        assert len(wav_files) == 2
        assert str(test_file1) in wav_files
        assert str(test_file2) in wav_files


@pytest.mark.skipif(not SOUNDFILE_AVAILABLE, reason="soundfile not available")
def test_scan_directory_nonexistent():
    """Test scanning nonexistent directory."""
    with pytest.raises(ValueError):
        scan_directory("/nonexistent/path/12345")


def test_model_validation():
    """Test AudioFile and Segment model validation."""
    from src.meitei_annotator.core.model import Segment, AudioFile

    # Test invalid segment (end <= start)
    with pytest.raises(ValueError):
        Segment(start=5.0, end=3.0)

    # Test valid segment
    segment = Segment(start=0.0, end=2.0, text_raw="Test")
    assert segment.duration() == 2.0

    # Test segment bounds validation
    audio_file = AudioFile(
        path="/test/audio.wav",
        filename="audio.wav",
        duration=10.0,
        sample_rate=44100,
    )

    # Valid segment
    segment1 = Segment(start=0.0, end=2.0)
    audio_file.add_segment(segment1)

    # Invalid segment (out of bounds)
    segment2 = Segment(start=0.0, end=15.0)
    with pytest.raises(ValueError):
        audio_file.add_segment(segment2)

