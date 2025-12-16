"""Audio playback functionality for MeiteiAnnotator."""

#--------------------- Interface Classes and functions for player ------------------#
#                                                                                   #
#   class AudioPlayer(QObject)                                                      #
#       load_audio(audio_data: np.ndarray, sample_rate: int)                        #
#       set_playback_range(start: float, end: float)                                #
#       clear_playback_range()                                                      #
#       play(start_pos: Optional[float] = None, loop: bool = False)                 #
#       pause()                                                                     #
#       resume()                                                                    #
#       stop()                                                                      #
#       seek(position: float)                                                       #
#       set_speed(speed: float)                                                     #
#       toggle_play_pause()                                                         #
#       cleanup()                                                                   #
#-----------------------------------------------------------------------------------#

import sounddevice as sd
import numpy as np
import time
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
        self.playback_buffer: Optional[np.ndarray] = None  # Original full audio
        self._playback_chunk: Optional[np.ndarray] = None  # Current chunk being played
        self.play_pos: int = 0  # current sample index in _playback_chunk
        self._playback_start_sample: int = 0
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
        # Prepare playback buffer (mono expected) - keep as original for all subsequent plays
        if self.audio_data is not None:
            # Ensure float32
            self.playback_buffer = np.asarray(self.audio_data, dtype=np.float32)
        else:
            self.playback_buffer = None
        self.current_position = 0.0
        self.play_pos = 0
        self._playback_start_sample = 0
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

    def clear_playback_range(self):
        """Clear any explicit playback range so playback uses the full buffer.

        Use this before normal (non-preview) play to ensure playback continues
        to the end of the audio instead of stopping at a previously-set end.
        """
        self.playback_start_pos = 0.0
        self.playback_end_pos = 0.0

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

        # Prepare chunk according to playback range (LOCAL buffer for this playback only)
        if self.playback_buffer is None:
            logger.warning("No playback buffer available")
            return

        start_sample = int(self.current_position * self.sample_rate)
        # Respect an explicitly set playback_end_pos regardless of loop flag.
        if self.playback_end_pos > 0:
            end_sample = int(self.playback_end_pos * self.sample_rate)
        else:
            end_sample = len(self.playback_buffer)

        start_sample = max(0, min(start_sample, len(self.playback_buffer)))
        end_sample = max(start_sample, min(end_sample, len(self.playback_buffer)))

        # Extract local chunk for playback (don't reassign self.playback_buffer!)
        audio_chunk = self.playback_buffer[start_sample:end_sample].copy()

        if audio_chunk.size == 0:
            logger.warning("Empty audio chunk")
            return

        # Apply playback speed (try resampling, fallback to adjusting sample rate)
        actual_sr = self.sample_rate
        if abs(self.playback_speed - 1.0) > 0.01:
            try:
                from scipy import signal

                new_length = int(len(audio_chunk) / self.playback_speed)
                resampled = signal.resample(audio_chunk, new_length)
                # Handle tuple return from resample in older scipy versions
                audio_chunk = np.asarray(resampled, dtype=np.float32)
                actual_sr = self.sample_rate
            except Exception as e:
                logger.warning(f"Resampling failed: {e}, using samplerate adjustment instead")
                # Fallback: adjust samplerate (may change pitch depending on backend)
                actual_sr = int(self.sample_rate * self.playback_speed)

        # Stop previous stream and set up new playback position
        self._stop_stream(reset_position=False)
        
        # Store reference to playback chunk and reset position
        self._playback_chunk = audio_chunk
        self.play_pos = 0
        self._playback_start_sample = start_sample

        try:
            channels = 1 if self._playback_chunk.ndim == 1 else self._playback_chunk.shape[1]

            # Create OutputStream with callback
            self.stream = sd.OutputStream(
                samplerate=actual_sr,
                channels=channels,
                dtype='float32',
                callback=self._stream_callback,
            )
            self.stream.start()
            self.playback_start_time = time.monotonic()
            self.is_playing = True
            self.is_paused = False
            self.timer.start()

            logger.info(f"Playing audio: start={self.current_position:.3f}, loop={loop}")

        except Exception as e:
            logger.error(f"Error starting playback: {e}")
            self.playback_error.emit(str(e))
            self.is_playing = False

    def pause(self):
        """Pause playback."""
        if self.is_playing and not self.is_paused:
            # Stop stream but keep position for resume
            self.is_paused = True
            self._stop_stream(reset_position=False)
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
        self._stop_stream(reset_position=True)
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
            # Stop current stream and start from new position
            self._stop_stream(reset_position=False)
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
                # Update position based on play_pos and playback start sample
                if self._playback_chunk is not None and self.sample_rate > 0:
                    # current position relative to original audio
                    self.current_position = (
                        (self._playback_start_sample + self.play_pos) / float(self.sample_rate)
                    )

                    # If playback reached end of buffer handle looping or finish
                    if self.play_pos >= len(self._playback_chunk):
                        if self.is_looping:
                            # restart buffer playback
                            self.play(self.playback_start_pos, loop=True)
                            return
                        else:
                            self.stop()
                            self.playback_finished.emit()
                            return

                    self.position_changed.emit(self.current_position)

            except Exception as e:
                logger.error(f"Error updating position: {e}")

    def _stop_stream(self, reset_position: bool = True):
        """Internal: stop and close the sounddevice stream."""
        try:
            if self.stream is not None:
                try:
                    self.stream.stop()
                except Exception:
                    pass
                try:
                    self.stream.close()
                except Exception:
                    pass
                self.stream = None
        finally:
            if reset_position:
                self.play_pos = 0
            # Fallback global stop
            try:
                sd.stop()
            except Exception:
                pass

    def _stream_callback(self, outdata, frames, time_info, status):
        """sounddevice OutputStream callback to feed audio frames."""
        try:
            if self._playback_chunk is None:
                outdata.fill(0)
                return

            remaining = len(self._playback_chunk) - self.play_pos
            if remaining <= 0:
                outdata.fill(0)
                # No more data: stop or loop
                if self.is_looping:
                    self.play_pos = 0
                else:
                    raise sd.CallbackStop()
                return

            to_copy = min(frames, remaining)

            # Prepare chunk
            chunk = self._playback_chunk[self.play_pos : self.play_pos + to_copy]

            # Fill outdata depending on channels
            if outdata.ndim == 2 and outdata.shape[1] == 1:
                outdata[:to_copy, 0] = chunk
                if to_copy < frames:
                    outdata[to_copy:, :] = 0
            else:
                # Mono buffer into multi-channel output: duplicate
                if outdata.shape[1] == 1:
                    outdata[:to_copy, 0] = chunk
                    if to_copy < frames:
                        outdata[to_copy:, :] = 0
                else:
                    # stereo or multi-channel: try to reshape if possible
                    try:
                        out_chunk = np.reshape(chunk, (to_copy, outdata.shape[1]))
                        outdata[:to_copy, :] = out_chunk
                        if to_copy < frames:
                            outdata[to_copy:, :] = 0
                    except Exception:
                        # Fallback: duplicate mono to all channels
                        for ch in range(outdata.shape[1]):
                            outdata[:to_copy, ch] = chunk
                        if to_copy < frames:
                            outdata[to_copy:, :] = 0

            self.play_pos += to_copy

            # If we've exhausted buffer and not looping, stop callback
            if self.play_pos >= len(self._playback_chunk) and not self.is_looping:
                raise sd.CallbackStop()

        except sd.CallbackStop:
            # Let stream stop gracefully
            raise
        except Exception as e:
            logger.error(f"Stream callback error: {e}")
            raise

    def cleanup(self):
        """Clean up resources."""
        self.stop()
        sd.stop()  # Stop any playing audio
        self.stream = None

