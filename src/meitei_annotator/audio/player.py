"""Audio playback functionality for MeiteiAnnotator."""

import sounddevice as sd
import numpy as np
from typing import Optional
from PyQt6.QtCore import QObject, pyqtSignal, QTimer

from ..utils.logging_config import get_logger

logger = get_logger(__name__)


class AudioPlayer(QObject):
    """Audio player with playback control and position tracking."""

    # Signals
    position_changed = pyqtSignal(float)  # Current playback position in seconds
    playback_finished = pyqtSignal()
    playback_error = pyqtSignal(str)

    def __init__(self, parent=None):
        """
        Initialize audio player.

        Args:
            parent: Parent QObject
        """
        super().__init__(parent)
        self.audio_data: Optional[np.ndarray] = None
        self.sample_rate: int = 44100
        self.is_playing: bool = False
        self.is_paused: bool = False
        self.is_looping: bool = False
        self.playback_start_pos: float = 0.0
        self.playback_end_pos: float = 0.0
        self.current_position: float = 0.0
        self.playback_speed: float = 1.0

        self.stream: Optional[object] = None  # sounddevice playback stream
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._update_position)
        self.timer.setInterval(50)  # Update every 50ms

    def load_audio(self, audio_data: np.ndarray, sample_rate: int):
        """
        Load audio data for playback.

        Args:
            audio_data: Audio data as numpy array
            sample_rate: Sample rate in Hz
        """
        self.stop()
        self.audio_data = audio_data
        self.sample_rate = sample_rate
        self.current_position = 0.0
        logger.info(f"Loaded audio: shape={audio_data.shape}, sr={sample_rate}")

    def set_playback_range(self, start: float, end: float):
        """
        Set playback range (for looping segments).

        Args:
            start: Start time in seconds
            end: End time in seconds
        """
        if self.audio_data is None:
            return

        duration = len(self.audio_data) / self.sample_rate
        self.playback_start_pos = max(0.0, min(start, duration))
        self.playback_end_pos = max(start, min(end, duration))

    def play(self, start_pos: Optional[float] = None, loop: bool = False):
        """
        Start playback.

        Args:
            start_pos: Optional start position in seconds
            loop: If True, loop the current segment
        """
        if self.audio_data is None:
            logger.warning("No audio data loaded")
            return

        if self.is_playing and not self.is_paused:
            self.pause()

        self.is_looping = loop

        if start_pos is not None:
            self.current_position = start_pos

        self.is_paused = False
        self.is_playing = True

        # Calculate start sample
        start_sample = int(self.current_position * self.sample_rate)
        start_sample = max(0, min(start_sample, len(self.audio_data)))

        # Calculate end sample
        if loop and self.playback_end_pos > 0:
            end_sample = int(self.playback_end_pos * self.sample_rate)
        else:
            end_sample = len(self.audio_data)

        # Extract audio chunk
        audio_chunk = self.audio_data[start_sample:end_sample]

        if len(audio_chunk) == 0:
            logger.warning("Empty audio chunk")
            return

        try:
            # Resample if speed is not 1.0
            if abs(self.playback_speed - 1.0) > 0.01:
                from scipy import signal

                new_length = int(len(audio_chunk) / self.playback_speed)
                audio_chunk = signal.resample(audio_chunk, new_length)
                actual_sr = int(self.sample_rate * self.playback_speed)
            else:
                actual_sr = self.sample_rate

            # Start playback
            self.stream = sd.play(
                audio_chunk, samplerate=actual_sr, blocking=False
            )
            self.playback_start_time = self.current_position

            # Start position update timer
            self.timer.start()

            logger.info(f"Playing audio: start={self.current_position:.3f}, loop={loop}")

        except Exception as e:
            logger.error(f"Error starting playback: {e}")
            self.playback_error.emit(str(e))
            self.is_playing = False

    def pause(self):
        """Pause playback."""
        if self.is_playing and not self.is_paused:
            self.is_paused = True
            if self.stream is not None:
                sd.stop()
            self.timer.stop()
            logger.debug("Playback paused")

    def resume(self):
        """Resume playback."""
        if self.is_paused:
            self.play(self.current_position, loop=self.is_looping)

    def stop(self):
        """Stop playback."""
        self.is_playing = False
        self.is_paused = False
        if self.stream is not None:
            sd.stop()
        self.timer.stop()
        self.current_position = 0.0
        logger.debug("Playback stopped")

    def seek(self, position: float):
        """
        Seek to position.

        Args:
            position: Position in seconds
        """
        if self.audio_data is None:
            return

        duration = len(self.audio_data) / self.sample_rate
        self.current_position = max(0.0, min(position, duration))

        if self.is_playing and not self.is_paused:
            self.stop()
            self.play(self.current_position, loop=self.is_looping)
        else:
            self.position_changed.emit(self.current_position)

    def set_speed(self, speed: float):
        """
        Set playback speed.

        Args:
            speed: Playback speed multiplier (1.0 = normal)
        """
        self.playback_speed = max(0.25, min(2.0, speed))

    def toggle_play_pause(self):
        """Toggle play/pause state."""
        if self.is_playing and not self.is_paused:
            self.pause()
        elif self.is_paused:
            self.resume()
        else:
            self.play()

    def _update_position(self):
        """Update current playback position."""
        if self.is_playing and not self.is_paused:
            try:
                # Check if playback is still active
                if self.stream is not None:
                    # Check if sounddevice is still playing
                    if not sd.get_stream().active if hasattr(sd, 'get_stream') else True:
                        # Playback finished
                        if self.is_looping and self.playback_end_pos > 0:
                            self.play(self.playback_start_pos, loop=True)
                            return
                        else:
                            self.stop()
                            self.playback_finished.emit()
                            return

                # Estimate position based on time (simplified)
                # In a real implementation, we'd track playback start time
                if self.audio_data is not None:
                    duration = len(self.audio_data) / self.sample_rate
                    # Simple time-based estimation (can be improved with actual timing)
                    self.current_position += 0.05 * self.playback_speed  # 50ms timer interval

                    # Handle looping
                    if self.is_looping and self.playback_end_pos > 0:
                        if self.current_position >= self.playback_end_pos:
                            self.current_position = self.playback_start_pos
                            self.play(self.current_position, loop=True)
                            return
                    elif self.current_position >= duration:
                        if self.is_looping:
                            self.current_position = 0.0
                            self.play(0.0, loop=True)
                            return
                        else:
                            self.stop()
                            self.playback_finished.emit()
                            return

                    self.position_changed.emit(self.current_position)

            except Exception as e:
                logger.error(f"Error updating position: {e}")

    def cleanup(self):
        """Clean up resources."""
        self.stop()
        sd.stop()  # Stop any playing audio
        self.stream = None

