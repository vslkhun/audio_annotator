"""Audio I/O utilities for MeiteiAnnotator."""

#-------------------- Interface functions for audio I/O --------------------#
#                                                                           #
#   load_audio_file(filepath: str) -> Tuple[np.ndarray, int]                #   
#   get_audio_info(filepath: str) -> Tuple[float, int, int]                 #
#   create_audio_file_model(filepath: str) -> AudioFile                     #
#   scan_directory(directory: str) -> list[str]                             #
#---------------------------------------------------------------------------#

import soundfile as sf
import numpy as np
from pathlib import Path
from typing import Tuple, Optional
from ..core.model import AudioFile
from ..utils.logging_config import get_logger

logger = get_logger(__name__)


def load_audio_file(filepath: str) -> Tuple[np.ndarray, int]:
    """
    Load audio file and return data and sample rate.

    Args:
        filepath: Path to audio file

    Returns:
        Tuple of (audio_data, sample_rate)
    """
    try:
        data, sample_rate = sf.read(filepath, dtype="float32")
        # Convert to mono if stereo
        if len(data.shape) > 1:
            data = np.mean(data, axis=1)
        logger.info(f"Loaded audio: {filepath}, shape: {data.shape}, sr: {sample_rate}")
        return data, sample_rate
    except Exception as e:
        logger.error(f"Error loading audio file {filepath}: {e}")
        raise


def get_audio_info(filepath: str) -> Tuple[float, int, int]:
    """
    Get audio file information without loading full data.

    Args:
        filepath: Path to audio file

    Returns:
        Tuple of (duration, sample_rate, channels)
    """
    try:
        with sf.SoundFile(filepath) as f:
            duration = len(f) / f.samplerate
            sample_rate = f.samplerate
            channels = f.channels
        return duration, sample_rate, channels
    except Exception as e:
        logger.error(f"Error getting audio info for {filepath}: {e}")
        raise


def create_audio_file_model(filepath: str) -> AudioFile:
    """
    Create an AudioFile model from a file path.

    Args:
        filepath: Path to audio file

    Returns:
        AudioFile instance
    """
    path = Path(filepath)
    if not path.exists():
        raise FileNotFoundError(f"Audio file not found: {filepath}")

    duration, sample_rate, channels = get_audio_info(str(filepath))

    return AudioFile(
        path=str(filepath),
        filename=path.name,
        duration=duration,
        sample_rate=sample_rate,
        metadata={"channels": channels},
    )


def scan_directory(directory: str) -> list[str]:
    """
    Scan directory for WAV files.

    Args:
        directory: Directory path to scan

    Returns:
        List of WAV file paths
    """
    path = Path(directory)
    if not path.exists() or not path.is_dir():
        raise ValueError(f"Directory does not exist: {directory}")

    # Collect files into a set to avoid duplicates (especially on
    # case-insensitive filesystems like Windows where patterns can
    # match the same file multiple times).
    found = set()
    # Use rglob to include subdirectories; iterate both lowercase
    # and uppercase patterns to be robust on filesystems that
    # distinguish case.
    for pattern in ("*.wav", "*.WAV"):
        for p in path.rglob(pattern):
            try:
                # Use the absolute path string for uniqueness
                found.add(str(p.resolve()))
            except Exception:
                # Fallback to the string form if resolve fails
                found.add(str(p))

    return sorted(found)

