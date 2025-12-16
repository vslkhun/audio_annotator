"""Custom UI widgets for MeiteiAnnotator."""

#----------------------- Widget classes --------------------------------------#
#                                                                             #
#   WaveformWidget                                                            #
#          setup_ui()                                                         #
#          load_audio(audio_data: np.ndarray, sample_rate: int)               #
#          set_segments(segments: list[Segment])                              #
#          show_selection(start: float | None, end: float | None)             #
#          clear_selection()                                                  #
#          clear_segments()                                                   #
#          select_segment(index: int)                                         #
#          set_position(position: float)                                      #
#          create_segment(start: float, end: float)                           #
#          on_mouse_clicked(evt)                                              #
#          on_mouse_moved(pos)                                                #
#          on_region_changed(index: int, region: pg.LinearRegionItem)         #
#          on_region_finished(index: int, region: pg.LinearRegionItem)        #
#   SpectrogramWidget                                                         #
#          setup_ui()                                                         #   
#          load_audio(audio_data: np.ndarray, sample_rate: int)               #
#   SegmentListWidget                                                         #
#          set_segments(segments: list[Segment])                              #
#          on_row_changed(row: int)                                           #
#   TranscriptEditor                                                          #
#          setup_ui()                                                         #
#          set_text(text: str)                                                #
#          get_text() -> str                                                  #
#          get_normalized() -> str                                            #
#          on_text_changed()                                                  #
#-----------------------------------------------------------------------------#


import numpy as np
import pyqtgraph as pg
from PyQt6.QtCore import Qt, pyqtSignal, QTimer
from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QPushButton,
    QSlider,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QTextEdit,
    QLineEdit,
    QGroupBox,
    QSplitter,
    QScrollArea,
)
from PyQt6.QtGui import QColor, QFont, QKeySequence

from ..core.model import Segment
from ..core.normalization import get_normalizer
from ..utils.logging_config import get_logger

logger = get_logger(__name__)


class WaveformWidget(QWidget):
    """Interactive waveform display widget using pyqtgraph."""

    segment_selected = pyqtSignal(int)  # Emitted when segment is selected
    segment_created = pyqtSignal(float, float)  # Emitted when new segment is created
    position_changed = pyqtSignal(float)  # Emitted when playhead position changes
    segment_updated = pyqtSignal(int, float, float)  # Emitted when segment bounds change

    def __init__(self, parent=None):
        """Initialize waveform widget."""
        super().__init__(parent)
        self.audio_data: np.ndarray = None
        self.sample_rate: int = 44100
        self.segments: list[Segment] = []
        self.selected_segment_idx: int = -1
        self.current_position: float = 0.0
        # Pending selection visuals (start/end markers and region)
        self.pending_region: pg.LinearRegionItem | None = None
        self.pending_line: pg.InfiniteLine | None = None

        self.setup_ui()

    def setup_ui(self):
        """Setup UI components."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        # Create pyqtgraph plot widget
        self.plot_widget = pg.PlotWidget()
        self.plot_widget.setLabel("left", "Amplitude")
        self.plot_widget.setLabel("bottom", "Time (s)")
        self.plot_widget.showGrid(x=True, y=True, alpha=0.3)
        self.plot_widget.setMouseEnabled(x=True, y=False)
        self.plot_widget.enableAutoRange(axis="y")

        # Waveform curve
        self.waveform_curve = self.plot_widget.plot([], [], pen="w", name="Waveform")

        # Playhead line
        self.playhead_line = pg.InfiniteLine(
            angle=90, movable=False, pen=pg.mkPen("r", width=2)
        )
        self.plot_widget.addItem(self.playhead_line)

        # Segment regions
        self.segment_regions: list[pg.LinearRegionItem] = []

        # Mouse interaction
        self.plot_widget.scene().sigMouseClicked.connect(self.on_mouse_clicked)
        self.plot_widget.scene().sigMouseMoved.connect(self.on_mouse_moved)

        layout.addWidget(self.plot_widget)

    def load_audio(self, audio_data: np.ndarray, sample_rate: int):
        """
        Load audio data for display.

        Args:
            audio_data: Audio data as numpy array
            sample_rate: Sample rate in Hz
        """
        self.audio_data = audio_data
        self.sample_rate = sample_rate

        # Compute time axis
        duration = len(audio_data) / sample_rate
        time_axis = np.linspace(0, duration, len(audio_data))

        # Downsample for display (keep max 10000 points for performance)
        if len(audio_data) > 10000:
            step = len(audio_data) // 10000
            audio_display = audio_data[::step]
            time_display = time_axis[::step]
        else:
            audio_display = audio_data
            time_display = time_axis

        # Update waveform
        self.waveform_curve.setData(time_display, audio_display)
        self.plot_widget.setXRange(0, duration)

        # Clear existing segments
        self.clear_segments()

    def set_segments(self, segments: list[Segment]):
        """
        Set segments to display.

        Args:
            segments: List of Segment objects
        """
        # Clear existing regions
        self.clear_segments()
        # Make a copy to avoid shared reference issues
        self.segments = list(segments)

        # Create regions for each segment
        colors = [
            QColor(0, 255, 0, 80),
            QColor(255, 255, 0, 80),
            QColor(0, 255, 255, 80),
            QColor(255, 0, 255, 80),
        ]

        for i, segment in enumerate(segments):
            region = pg.LinearRegionItem(
                values=[segment.start, segment.end],
                brush=colors[i % len(colors)],
                movable=True,
            )
            region.sigRegionChanged.connect(
                lambda r, idx=i: self.on_region_changed(idx, r)
            )
            region.sigRegionChangeFinished.connect(
                lambda r, idx=i: self.on_region_finished(idx, r)
            )

            self.plot_widget.addItem(region)
            self.segment_regions.append(region)

        # Select first segment if any
        if segments:
            self.select_segment(0)

    def show_selection(self, start: float | None, end: float | None):
        """Show a pending selection on the waveform.

        - If both start and end provided and start < end: draw a translucent red region.
        - If only one bound provided: draw a thin red line at that position.
        """
        # Remove previous pending visuals
        if self.pending_region is not None:
            try:
                self.plot_widget.removeItem(self.pending_region)
            except Exception:
                pass
            self.pending_region = None

        if self.pending_line is not None:
            try:
                self.plot_widget.removeItem(self.pending_line)
            except Exception:
                pass
            self.pending_line = None

        duration = len(self.audio_data) / self.sample_rate if self.audio_data is not None else 0

        if start is None and end is None:
            return

        if start is not None and end is not None and end > start:
            # Draw region
            brush = QColor(255, 0, 0, 60)  # translucent red
            region = pg.LinearRegionItem(values=[start, end], brush=brush, movable=False)
            self.plot_widget.addItem(region)
            self.pending_region = region
        else:
            # Show a vertical red line at whichever bound is present
            pos = start if start is not None else end
            if pos is None:
                return
            pos = max(0.0, min(duration, pos))
            line = pg.InfiniteLine(angle=90, movable=False, pen=pg.mkPen(QColor(255, 0, 0, 180), width=2))
            line.setPos(pos)
            self.plot_widget.addItem(line)
            self.pending_line = line

    def clear_selection(self):
        """Clear any pending selection visuals."""
        if self.pending_region is not None:
            try:
                self.plot_widget.removeItem(self.pending_region)
            except Exception:
                pass
            self.pending_region = None

        if self.pending_line is not None:
            try:
                self.plot_widget.removeItem(self.pending_line)
            except Exception:
                pass
            self.pending_line = None

    def clear_segments(self):
        """Clear all segments from display."""
        for region in self.segment_regions:
            self.plot_widget.removeItem(region)
        self.segment_regions.clear()
        self.segments.clear()

    def select_segment(self, index: int):
        """
        Select a segment by index.

        Args:
            index: Segment index
        """
        if 0 <= index < len(self.segment_regions):
            self.selected_segment_idx = index
            # Highlight selected region
            for i, region in enumerate(self.segment_regions):
                if i == index:
                    region.setBrush(QColor(255, 255, 0, 120))
                else:
                    region.setBrush(QColor(0, 255, 0, 80))

            self.segment_selected.emit(index)

    def set_position(self, position: float):
        """
        Set playhead position.

        Args:
            position: Position in seconds
        """
        self.current_position = position
        self.playhead_line.setPos(position)

    def create_segment(self, start: float, end: float):
        """
        Create a new segment.

        Args:
            start: Start time in seconds
            end: End time in seconds
        """
        if self.audio_data is None:
            return

        duration = len(self.audio_data) / self.sample_rate
        start = max(0.0, min(start, duration))
        end = max(start, min(end, duration))

        segment = Segment(start=start, end=end)
        self.segments.append(segment)

        # Create region
        region = pg.LinearRegionItem(
            values=[start, end], brush=QColor(0, 255, 0, 80), movable=True
        )
        idx = len(self.segments) - 1
        region.sigRegionChanged.connect(lambda r, idx=idx: self.on_region_changed(idx, r))
        region.sigRegionChangeFinished.connect(
            lambda r, idx=idx: self.on_region_finished(idx, r)
        )

        self.plot_widget.addItem(region)
        self.segment_regions.append(region)
        self.select_segment(idx)

        self.segment_created.emit(start, end)

    def on_mouse_clicked(self, evt):
        """Handle mouse click on waveform."""
        if evt.button() == Qt.MouseButton.LeftButton:
            # Get click position in plot coordinates
            pos = self.plot_widget.plotItem.vb.mapSceneToView(evt.scenePos())
            x_pos = pos.x()

            if self.audio_data is not None:
                duration = len(self.audio_data) / self.sample_rate
                x_pos = max(0.0, min(x_pos, duration))
                self.position_changed.emit(x_pos)

    def on_mouse_moved(self, pos):
        """Handle mouse movement."""
        # Could add hover effects here
        pass

    def on_region_changed(self, index: int, region: pg.LinearRegionItem):
        """Handle region bounds change."""
        if 0 <= index < len(self.segments):
            start, end = region.getRegion()
            self.segments[index].start = start
            self.segments[index].end = end

    def on_region_finished(self, index: int, region: pg.LinearRegionItem):
        """Handle region bounds change completion."""
        if 0 <= index < len(self.segments):
            start, end = region.getRegion()
            self.segments[index].start = start
            self.segments[index].end = end
            self.segment_updated.emit(index, start, end)


class SpectrogramWidget(QWidget):
    """Spectrogram display widget."""

    def __init__(self, parent=None):
        """Initialize spectrogram widget."""
        super().__init__(parent)
        self.audio_data: np.ndarray = None
        self.sample_rate: int = 44100

        self.setup_ui()

    def setup_ui(self):
        """Setup UI components."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self.plot_widget = pg.PlotWidget()
        self.plot_widget.setLabel("left", "Frequency (Hz)")
        self.plot_widget.setLabel("bottom", "Time (s)")
        self.plot_widget.showGrid(x=True, y=True, alpha=0.3)

        self.image_item = pg.ImageItem()
        self.plot_widget.addItem(self.image_item)

        layout.addWidget(self.plot_widget)

    def load_audio(self, audio_data: np.ndarray, sample_rate: int):
        """
        Load audio and compute spectrogram.

        Args:
            audio_data: Audio data as numpy array
            sample_rate: Sample rate in Hz
        """
        self.audio_data = audio_data
        self.sample_rate = sample_rate

        # Compute spectrogram using librosa
        try:
            import librosa

            # Compute STFT
            n_fft = 2048
            hop_length = 512
            stft = librosa.stft(audio_data, n_fft=n_fft, hop_length=hop_length)
            magnitude = np.abs(stft)

            # Convert to dB
            spectrogram = librosa.power_to_db(magnitude ** 2, ref=np.max)

            # Flip for display (low freq at bottom)
            spectrogram = np.flipud(spectrogram)

            # Set image
            self.image_item.setImage(spectrogram, autoLevels=False, levels=(-80, 0))

            # Set axes
            duration = len(audio_data) / sample_rate
            freq_bins = n_fft // 2 + 1
            freq_max = sample_rate / 2

            self.plot_widget.setXRange(0, duration)
            self.plot_widget.setYRange(0, freq_max)

            # Set transform for correct scaling
            try:
                from PyQt6.QtGui import QTransform
                tr = QTransform()
                tr.scale(duration / spectrogram.shape[1], freq_max / spectrogram.shape[0])
                self.image_item.setTransform(tr)
            except ImportError:
                # Fallback if QTransform not available
                pass

        except ImportError:
            logger.error("librosa not available for spectrogram")


class SegmentListWidget(QListWidget):
    """List widget for displaying segments."""

    segment_activated = pyqtSignal(int)  # Emitted when segment is activated

    def __init__(self, parent=None):
        """Initialize segment list widget."""
        super().__init__(parent)
        self.segments: list[Segment] = []
        # Connect row change signal to handler
        self.currentRowChanged.connect(self.on_row_changed)

    def set_segments(self, segments: list[Segment]):
        """
        Set segments to display.

        Args:
            segments: List of Segment objects
        """
        # Make a copy to avoid shared reference issues
        self.segments = list(segments)
        self.clear()

        for i, segment in enumerate(segments):
            duration = segment.duration()
            text = f"[{i:03d}] {segment.start:.3f}-{segment.end:.3f} ({duration:.3f}s)"
            if segment.text_norm:
                text += f": {segment.text_norm[:30]}..."
            elif segment.text_raw:
                text += f": {segment.text_raw[:30]}..."

            item = QListWidgetItem(text)
            item.setData(Qt.ItemDataRole.UserRole, i)
            self.addItem(item)

        self.repaint()
        self.update()

    def on_row_changed(self, row: int):
        """Handle row selection change."""
        if 0 <= row < len(self.segments):
            self.segment_activated.emit(row)


class TranscriptEditor(QWidget):
    """Transcript editor with normalization preview."""

    text_changed = pyqtSignal(str, str)  # Emitted with (raw, normalized) text

    def __init__(self, parent=None):
        """Initialize transcript editor."""
        super().__init__(parent)
        self.normalizer = get_normalizer()
        self.setup_ui()

    def setup_ui(self):
        """Setup UI components."""
        layout = QVBoxLayout(self)

        # Raw text input
        raw_label = QLabel("Raw Transcription:")
        self.raw_text_edit = QTextEdit()
        self.raw_text_edit.setPlaceholderText("Enter transcription text here...")
        self.raw_text_edit.textChanged.connect(self.on_text_changed)

        # Normalized preview
        norm_label = QLabel("Normalized Preview:")
        self.norm_text_edit = QTextEdit()
        self.norm_text_edit.setReadOnly(True)
        self.norm_text_edit.setStyleSheet("background-color: #f0f0f0;")

        # Diff label
        self.diff_label = QLabel("No changes")
        self.diff_label.setStyleSheet("color: gray; font-style: italic;")

        layout.addWidget(raw_label)
        layout.addWidget(self.raw_text_edit)
        layout.addWidget(norm_label)
        layout.addWidget(self.norm_text_edit)
        layout.addWidget(self.diff_label)

    def set_text(self, text: str):
        """Set raw text."""
        # Block signals to prevent on_text_changed from firing
        self.raw_text_edit.blockSignals(True)
        self.raw_text_edit.setPlainText(text)
        self.raw_text_edit.blockSignals(False)
        # Now manually trigger update for normalized preview only
        self.on_text_changed()

    def get_text(self) -> str:
        """Get raw text."""
        return self.raw_text_edit.toPlainText()

    def get_normalized(self) -> str:
        """Get normalized text."""
        return self.norm_text_edit.toPlainText()

    def on_text_changed(self):
        """Handle text change."""
        raw_text = self.raw_text_edit.toPlainText()
        normalized, diff = self.normalizer.preview(raw_text, preserve_tags=True)

        self.norm_text_edit.setPlainText(normalized)

        if diff["changed"]:
            changes = len(diff["changes"])
            self.diff_label.setText(f"Changes: {changes} ({diff['raw']} → {diff['normalized']})")
            self.diff_label.setStyleSheet("color: orange;")
        else:
            self.diff_label.setText("No changes")
            self.diff_label.setStyleSheet("color: gray; font-style: italic;")

        self.text_changed.emit(raw_text, normalized)

