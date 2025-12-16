"""Voice Activity Detection (VAD) for auto-segmentation."""

#--------------------- Interface functions for VAD ---------------------#
#                                                                       #
#   VADSegmenter(aggressiveness: int = 2, frame_duration_ms: int = 30)  #
#   detect_voice_activity(                                              #
#                         audio_data: np.ndarray,                       #
#                         sample_rate: int,                             #
#                         min_segment_duration: float = 0.1             #
#                        ) -> List[Tuple[float, float]]                 #
#   simple_energy_vad(                                                  #
#                         audio_data: np.ndarray,                       #
#                         sample_rate: int,                             #
#                         frame_duration: float = 0.025,                #
#                         threshold: float = 0.01,                      #
#                         min_segment_duration: float = 0.1             #
#                         ) -> List[Tuple[float, float]]                #
#-----------------------------------------------------------------------#

import numpy as np
from typing import List, Tuple, Optional
try:
    import webrtcvad
except ImportError:
    webrtcvad = None

from ..utils.logging_config import get_logger

logger = get_logger(__name__)


class VADSegmenter:
    """Voice Activity Detection segmenter using webrtcvad."""

    def __init__(self, aggressiveness: int = 2, frame_duration_ms: int = 30):
        """
        Initialize VAD segmenter.

        Args:
            aggressiveness: VAD aggressiveness (0-3, higher = more aggressive)
            frame_duration_ms: Frame duration in milliseconds (10, 20, or 30)
        """
        if webrtcvad is None:
            raise ImportError("webrtcvad is required for VAD. Install with: pip install webrtcvad")

        if frame_duration_ms not in [10, 20, 30]:
            raise ValueError("frame_duration_ms must be 10, 20, or 30")

        self.vad = webrtcvad.Vad(aggressiveness)
        self.frame_duration_ms = frame_duration_ms
        self.frame_size = int(16000 * frame_duration_ms / 1000)  # For 16kHz audio

    def detect_voice_activity(
        self, audio_data: np.ndarray, sample_rate: int, min_segment_duration: float = 0.1
    ) -> List[Tuple[float, float]]:
        """
        Detect voice activity segments in audio.

        Args:
            audio_data: Audio data as numpy array
            sample_rate: Sample rate in Hz (must be 8000, 16000, 32000, or 48000)
            min_segment_duration: Minimum segment duration in seconds

        Returns:
            List of (start, end) tuples in seconds
        """
        if sample_rate not in [8000, 16000, 32000, 48000]:
            logger.warning(
                f"Sample rate {sample_rate} not supported by webrtcvad. "
                "Resampling to 16kHz..."
            )
            # Resample to 16kHz
            from scipy import signal

            audio_data = signal.resample(audio_data, int(len(audio_data) * 16000 / sample_rate))
            sample_rate = 16000

        # Convert to int16
        if audio_data.dtype != np.int16:
            audio_data = (audio_data * 32767).astype(np.int16)

        # Frame size for current sample rate
        frame_size = int(sample_rate * self.frame_duration_ms / 1000)
        frame_shift = frame_size

        # Detect voice activity frame by frame
        is_speech = []
        for i in range(0, len(audio_data) - frame_size, frame_shift):
            frame = audio_data[i : i + frame_size]
            if len(frame) < frame_size:
                frame = np.pad(frame, (0, frame_size - len(frame)), mode="constant")

            try:
                is_speech.append(self.vad.is_speech(frame.tobytes(), sample_rate))
            except Exception as e:
                logger.error(f"VAD error at frame {i}: {e}")
                is_speech.append(False)

        # Convert frame indices to time segments
        segments = []
        in_segment = False
        segment_start = 0.0

        for i, speech in enumerate(is_speech):
            time_pos = i * self.frame_duration_ms / 1000.0

            if speech and not in_segment:
                # Start of speech segment
                segment_start = time_pos
                in_segment = True
            elif not speech and in_segment:
                # End of speech segment
                segment_end = time_pos
                duration = segment_end - segment_start

                if duration >= min_segment_duration:
                    segments.append((segment_start, segment_end))

                in_segment = False

        # Handle case where segment continues to end
        if in_segment:
            duration = (len(audio_data) / sample_rate) - segment_start
            if duration >= min_segment_duration:
                segments.append((segment_start, len(audio_data) / sample_rate))

        logger.info(f"Detected {len(segments)} voice activity segments")
        return segments


def simple_energy_vad(
    audio_data: np.ndarray,
    sample_rate: int,
    frame_duration: float = 0.025,
    threshold: float = 0.01,
    min_segment_duration: float = 0.1,
) -> List[Tuple[float, float]]:
    """
    Simple energy-based VAD (fallback when webrtcvad is not available).

    Args:
        audio_data: Audio data as numpy array
        sample_rate: Sample rate in Hz
        frame_duration: Frame duration in seconds
        threshold: Energy threshold (0-1)
        min_segment_duration: Minimum segment duration in seconds

    Returns:
        List of (start, end) tuples in seconds
    """
    frame_size = int(sample_rate * frame_duration)
    segments = []
    in_segment = False
    segment_start = 0.0

    for i in range(0, len(audio_data) - frame_size, frame_size):
        frame = audio_data[i : i + frame_size]
        energy = np.mean(np.abs(frame))

        time_pos = i / sample_rate

        if energy > threshold and not in_segment:
            segment_start = time_pos
            in_segment = True
        elif energy <= threshold and in_segment:
            segment_end = time_pos
            duration = segment_end - segment_start

            if duration >= min_segment_duration:
                segments.append((segment_start, segment_end))

            in_segment = False

    if in_segment:
        duration = (len(audio_data) / sample_rate) - segment_start
        if duration >= min_segment_duration:
            segments.append((segment_start, len(audio_data) / sample_rate))

    logger.info(f"Detected {len(segments)} segments using energy-based VAD")
    return segments

