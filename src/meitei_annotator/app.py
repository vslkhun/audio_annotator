"""Main application window for MeiteiAnnotator."""

#----------------------- MainWindow class -----------------------# 
#                                                                #
#   MainWindow(QMainWindow)                                      #
#          setup_ui()                                            #
#          setup_menu_bar()                                      #
#          create_left_panel()                                   #
#          create_center_panel()                                 #
#          create_right_panel()                                  #
#          setup_status_bar()                                    #
#          setup_shortcuts()                                     #
#          setup_autosave()                                      #
#          connect_signals()                                     #
#          open_folder()                                         #
#          load_folder(folder_path: str)                         #
#          load_file(index: int)                                 #
#          on_file_selected(item: QListWidgetItem)               #
#          on_file_clicked(item: QListWidgetItem)                #
#          toggle_play_pause()                                   #
#          stop_playback()                                       #
#          toggle_loop()                                         #
#          seek_relative(seconds: float)                         #
#          next_file()                                           #
#          prev_file()                                           #
#          add_segment()                                         #
#          unset_selection()                                     #
#          preview_selection()                                   #
#          save_state()                                          #
#          update_segments_display()                             #
#          delete_segment()                                      #
#          set_segment_start()                                   #
#          set_segment_end()                                     #
#          trim_selection()                                      #
#          save_and_next()                                       #
#          autosave()                                            #
#          undo()                                                #
#          redo()                                                #
#          split_segment()                                       #
#          merge_segments()                                      #
#          clear_segments()                                      #
#          run_vad_segmentation()                                #
#          run_asr_prefill()                                     #
#          run_mfa_alignment()                                   #
#          toggle_spectrogram()                                  #
#          on_segment_selected(start: float, end: float)         #
#          on_segment_created(start: float, end: float)          #
#          on_position_changed(position: float)                  #
#          on_segment_updated(index: int, segment: Segment)      #
#          on_segment_activated(index: int)                      #
#          on_transcript_changed(text: str)                      #
#          on_player_position_changed(position: float)           #
#          on_playback_finished()                                #
#----------------------------------------------------------------#

import json
from pathlib import Path
from typing import Optional, List
import numpy as np
from PyQt6.QtCore import Qt, QTimer, pyqtSlot
from PyQt6.QtWidgets import (
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QPushButton,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QSplitter,
    QStatusBar,
    QFileDialog,
    QMessageBox,
    QGroupBox,
    QMenuBar,
    QMenu,
    QStackedWidget,
    QCheckBox,
    QDialog,
)
from PyQt6.QtGui import QKeySequence, QAction, QShortcut

from .core.model import AudioFile, Segment, AnnotationProject
from .core.export import CSVExporter, JSONExporter, TextGridExporter, PerUtteranceExporter
from .core.normalization import get_normalizer
from .audio.io import load_audio_file, scan_directory, create_audio_file_model
from .audio.player import AudioPlayer
from .audio.vad import VADSegmenter, simple_energy_vad
from .ui.widgets import (
    WaveformWidget,
    SpectrogramWidget,
    SegmentListWidget,
    TranscriptEditor,
)
from .ui.dialogs import (
    FolderDialog,
    ExportDialog,
    VADDialog,
    show_error,
    show_info,
    show_warning,
)
from .utils.logging_config import get_logger
from .utils.threads import WorkerThread

logger = get_logger(__name__)


class MainWindow(QMainWindow):
    """Main application window."""

    def __init__(self):
        """Initialize main window."""
        super().__init__()
        self.project: Optional[AnnotationProject] = None
        self.current_audio_file: Optional[AudioFile] = None
        self.current_audio_data: Optional = None
        self.current_index: int = -1
        self.file_list: List[str] = []
        self.autosave_timer: Optional[QTimer] = None
        self.undo_stack: List[dict] = []
        self.redo_stack: List[dict] = []
        # Pending segment bounds for new segment creation
        self.pending_segment_start: Optional[float] = None
        self.pending_segment_end: Optional[float] = None

        self.normalizer = get_normalizer()
        self.audio_player = AudioPlayer(self)
        self.setup_ui()
        self.setup_shortcuts()
        self.setup_autosave()
        self.load_project_settings()

    def setup_ui(self):
        """Setup UI components."""
        self.setWindowTitle("MeiteiAnnotator - Audio Annotation Tool")
        self.setGeometry(100, 100, 1400, 900)

        # Central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)

        # Menu bar
        self.setup_menu_bar()

        # Main splitter (horizontal)
        main_splitter = QSplitter(Qt.Orientation.Horizontal)

        # Left panel: File list
        left_panel = self.create_left_panel()
        main_splitter.addWidget(left_panel)
        main_splitter.setStretchFactor(0, 1)

        # Center panel: Waveform/spectrogram and controls
        center_panel = self.create_center_panel()
        main_splitter.addWidget(center_panel)
        main_splitter.setStretchFactor(1, 3)

        # Right panel: Segments and transcription
        right_panel = self.create_right_panel()
        main_splitter.addWidget(right_panel)
        main_splitter.setStretchFactor(2, 2)

        main_layout.addWidget(main_splitter)

        # Status bar
        self.setup_status_bar()

        # Connect signals
        self.connect_signals()

    def setup_menu_bar(self):
        """Setup menu bar."""
        menubar = self.menuBar()

        # File menu
        file_menu = menubar.addMenu("File")
        
        # file_menu.addAction("Open Folder...", self.open_folder, QKeySequence("Ctrl+O"))
        file_menu.addAction("Open Folder...", QKeySequence("Ctrl+O"), self.open_folder)
        # file_menu.addAction("Save Project...", self.save_project, QKeySequence("Ctrl+S"))
        file_menu.addAction("Save Project...", QKeySequence("Ctrl+S"), self.save_project)
        # file_menu.addAction("Load Project...", self.load_project, QKeySequence("Ctrl+L"))
        file_menu.addAction("Load Project...", QKeySequence("Ctrl+L"), self.load_project)
        
        file_menu.addSeparator()
        # file_menu.addAction("Export...", self.export_annotations, QKeySequence("Ctrl+E"))
        file_menu.addAction("Export...", QKeySequence("Ctrl+E"), self.export_annotations)
        file_menu.addSeparator()
        # file_menu.addAction("Exit", self.close, QKeySequence("Ctrl+Q"))
        file_menu.addAction("Exit", QKeySequence("Ctrl+Q"), self.close)

        # Edit menu
        edit_menu = menubar.addMenu("Edit")
        edit_menu.addAction("Undo", QKeySequence("Ctrl+Z"), self.undo)
        edit_menu.addAction("Redo", QKeySequence("Ctrl+Y"), self.redo)
        edit_menu.addSeparator()
        edit_menu.addAction("Split Segment", QKeySequence("Ctrl+K"), self.split_segment)
        edit_menu.addAction("Merge Segments", QKeySequence("Ctrl+M"), self.merge_segments)
        edit_menu.addSeparator()
        edit_menu.addAction("Clear All Segments", QKeySequence("Ctrl+Shift+C"), self.clear_segments)

        # Tools menu
        tools_menu = menubar.addMenu("Tools")
        tools_menu.addAction("VAD Auto-Segmentation", self.run_vad_segmentation)
        tools_menu.addAction("ASR Prefill", self.run_asr_prefill)
        tools_menu.addAction("MFA Forced Alignment", self.run_mfa_alignment)

        # Add crop action under Edit for quick access
        edit_menu.addSeparator()
        edit_menu.addAction("Trim Selection", QKeySequence("Ctrl+X"), self.trim_selection)

        # View menu
        view_menu = menubar.addMenu("View")
        self.show_spectrogram_action = view_menu.addAction(
            "Show Spectrogram", self.toggle_spectrogram
        )
        self.show_spectrogram_action.setCheckable(True)

    def create_left_panel(self) -> QWidget:
        """Create left panel with file list."""
        panel = QWidget()
        layout = QVBoxLayout(panel)

        # File list label
        file_label = QLabel("Audio Files:")
        layout.addWidget(file_label)

        # File list widget
        self.file_list_widget = QListWidget()
        self.file_list_widget.itemDoubleClicked.connect(self.on_file_selected)
        self.file_list_widget.itemClicked.connect(self.on_file_clicked)
        layout.addWidget(self.file_list_widget)

        return panel

    def create_center_panel(self) -> QWidget:
        """Create center panel with waveform/spectrogram and controls."""
        panel = QWidget()
        layout = QVBoxLayout(panel)

        # View toggle
        view_layout = QHBoxLayout()
        self.spectrogram_checkbox = QCheckBox("Show Spectrogram")
        self.spectrogram_checkbox.toggled.connect(self.toggle_spectrogram)
        view_layout.addWidget(self.spectrogram_checkbox)
        view_layout.addStretch()
        layout.addLayout(view_layout)

        # Stacked widget for waveform/spectrogram
        self.view_stack = QStackedWidget()
        self.waveform_widget = WaveformWidget()
        self.spectrogram_widget = SpectrogramWidget()
        self.view_stack.addWidget(self.waveform_widget)
        self.view_stack.addWidget(self.spectrogram_widget)
        layout.addWidget(self.view_stack)

        # Playback controls
        controls_group = QGroupBox("Playback Controls")
        controls_layout = QVBoxLayout()

        # Buttons
        button_layout = QHBoxLayout()
        self.play_pause_btn = QPushButton("Play")
        self.stop_btn = QPushButton("Stop")
        self.trim_btn = QPushButton("Trim")
        self.preview_btn = QPushButton("Preview")
        self.loop_btn = QPushButton("Loop")
        self.loop_btn.setCheckable(True)
        self.prev_btn = QPushButton("◄◄")
        self.next_btn = QPushButton("►►")

        self.play_pause_btn.clicked.connect(self.toggle_play_pause)
        self.stop_btn.clicked.connect(self.stop_playback)
        self.trim_btn.clicked.connect(self.trim_selection)
        self.preview_btn.clicked.connect(self.preview_selection)
        self.loop_btn.clicked.connect(self.toggle_loop)
        self.prev_btn.clicked.connect(self.prev_file)
        self.next_btn.clicked.connect(self.next_file)

        button_layout.addWidget(self.prev_btn)
        button_layout.addWidget(self.play_pause_btn)
        button_layout.addWidget(self.stop_btn)
        button_layout.addWidget(self.trim_btn)
        button_layout.addWidget(self.preview_btn)
        button_layout.addWidget(self.loop_btn)
        button_layout.addWidget(self.next_btn)
        button_layout.addStretch()

        # Position slider
        self.position_slider = QLabel("00:00 / 00:00")

        controls_layout.addLayout(button_layout)
        controls_layout.addWidget(self.position_slider)
        controls_group.setLayout(controls_layout)

        layout.addWidget(controls_group)

        return panel

    def create_right_panel(self) -> QWidget:
        """Create right panel with segments and transcription."""
        panel = QWidget()
        layout = QVBoxLayout(panel)

        # Segments list
        segments_label = QLabel("Segments:")
        layout.addWidget(segments_label)

        self.segment_list_widget = SegmentListWidget()
        layout.addWidget(self.segment_list_widget)

        # Segment controls
        segment_controls = QHBoxLayout()
        self.add_segment_btn = QPushButton("Add Segment")
        self.delete_segment_btn = QPushButton("Delete")
        self.set_start_btn = QPushButton("Set Start (S)")
        self.set_end_btn = QPushButton("Set End (E)")
        self.unset_btn = QPushButton("Unset")

        self.add_segment_btn.clicked.connect(self.add_segment)
        self.delete_segment_btn.clicked.connect(self.delete_segment)
        self.set_start_btn.clicked.connect(self.set_segment_start)
        self.set_end_btn.clicked.connect(self.set_segment_end)
        self.unset_btn.clicked.connect(self.unset_selection)

        segment_controls.addWidget(self.add_segment_btn)
        segment_controls.addWidget(self.delete_segment_btn)
        segment_controls.addWidget(self.set_start_btn)
        segment_controls.addWidget(self.set_end_btn)
        segment_controls.addWidget(self.unset_btn)
        layout.addLayout(segment_controls)

        # Transcription editor
        transcript_group = QGroupBox("Transcription")
        transcript_layout = QVBoxLayout()
        self.transcript_editor = TranscriptEditor()
        transcript_layout.addWidget(self.transcript_editor)

        # Speaker field
        speaker_layout = QHBoxLayout()
        speaker_layout.addWidget(QLabel("Speaker:"))
        self.speaker_edit = QLabel("")  # Will be replaced with QLineEdit if needed
        speaker_layout.addWidget(self.speaker_edit)
        transcript_layout.addLayout(speaker_layout)

        transcript_group.setLayout(transcript_layout)
        layout.addWidget(transcript_group)

        return panel

    def setup_status_bar(self):
        """Setup status bar."""
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Ready")

    def setup_shortcuts(self):
        """Setup keyboard shortcuts."""
        # Playback
        QShortcut(QKeySequence("Space"), self, self.toggle_play_pause)
        QShortcut(QKeySequence("Shift+Space"), self, self.toggle_loop)
        QShortcut(QKeySequence("Left"), self, lambda: self.seek_relative(-0.5))
        QShortcut(QKeySequence("Right"), self, lambda: self.seek_relative(0.5))

        # Segments
        QShortcut(QKeySequence("S"), self, self.set_segment_start)
        QShortcut(QKeySequence("E"), self, self.set_segment_end)
        QShortcut(QKeySequence("N"), self, self.next_file)
        QShortcut(QKeySequence("P"), self, self.prev_file)

        # Save & Next
        QShortcut(QKeySequence("Ctrl+Return"), self, self.save_and_next)
        # Crop
        QShortcut(QKeySequence("Ctrl+X"), self, self.trim_selection)

    def setup_autosave(self):
        """Setup autosave timer."""
        self.autosave_timer = QTimer(self)
        self.autosave_timer.timeout.connect(self.autosave)
        self.autosave_timer.start(30000)  # Autosave every 30 seconds

    def connect_signals(self):
        """Connect widget signals."""
        # Waveform signals
        self.waveform_widget.segment_selected.connect(self.on_segment_selected)
        self.waveform_widget.segment_created.connect(self.on_segment_created)
        self.waveform_widget.position_changed.connect(self.on_position_changed)
        self.waveform_widget.segment_updated.connect(self.on_segment_updated)

        # Segment list signals
        self.segment_list_widget.segment_activated.connect(self.on_segment_activated)

        # Transcript editor signals
        self.transcript_editor.text_changed.connect(self.on_transcript_changed)

        # Audio player signals
        self.audio_player.position_changed.connect(self.on_player_position_changed)
        self.audio_player.playback_finished.connect(self.on_playback_finished)

    # Menu actions
    def open_folder(self):
        """Open folder dialog and load WAV files."""
        dialog = FolderDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            folder_path = dialog.get_folder_path()
            if folder_path:
                self.load_folder(folder_path)

    def load_folder(self, folder_path: str):
        """Load WAV files from folder."""
        try:
            self.file_list = scan_directory(folder_path)
            self.file_list_widget.clear()

            if not self.file_list:
                show_warning(self, "No Files", "No WAV files found in the selected folder.")
                return

            # Initialize project
            self.project = AnnotationProject(project_path=folder_path)

            # Populate file list
            for file_path in self.file_list:
                item = QListWidgetItem(Path(file_path).name)
                item.setData(Qt.ItemDataRole.UserRole, file_path)
                self.file_list_widget.addItem(item)

            self.status_bar.showMessage(f"Loaded {len(self.file_list)} files from {folder_path}")

            # Load first file
            if self.file_list:
                self.load_file(0)

        except Exception as e:
            logger.error(f"Error loading folder: {e}")
            show_error(self, "Error", f"Failed to load folder: {str(e)}")

    def load_file(self, index: int):
        """Load audio file at index."""
        if not 0 <= index < len(self.file_list):
            return

        try:
            file_path = self.file_list[index]
            self.current_index = index

            # Load audio data
            audio_data, sample_rate = load_audio_file(file_path)

            # Create or get AudioFile model
            if self.project:
                audio_file = self.project.get_audio_file(file_path)
                if not audio_file:
                    audio_file = create_audio_file_model(file_path)
                    self.project.add_audio_file(audio_file)

                self.current_audio_file = audio_file
            else:
                self.current_audio_file = create_audio_file_model(file_path)

            self.current_audio_data = audio_data

            # Update UI
            self.waveform_widget.load_audio(audio_data, sample_rate)
            self.spectrogram_widget.load_audio(audio_data, sample_rate)
            self.audio_player.load_audio(audio_data, sample_rate)
            # Make copies of the segments list to avoid shared reference issues
            self.waveform_widget.set_segments(list(self.current_audio_file.segments))
            self.segment_list_widget.set_segments(list(self.current_audio_file.segments))

            # Select file in list
            self.file_list_widget.setCurrentRow(index)

            # Reset position
            self.audio_player.seek(0.0)

            self.status_bar.showMessage(f"Loaded: {Path(file_path).name}")

        except Exception as e:
            logger.error(f"Error loading file: {e}")
            show_error(self, "Error", f"Failed to load file: {str(e)}")

    def on_file_selected(self, item: QListWidgetItem):
        """Handle file selection."""
        file_path = item.data(Qt.ItemDataRole.UserRole)
        if file_path in self.file_list:
            index = self.file_list.index(file_path)
            self.load_file(index)

    def on_file_clicked(self, item: QListWidgetItem):
        """Handle file click."""
        pass  # Can be used for preview

    # Playback controls
    def toggle_play_pause(self):
        """Toggle play/pause."""
        if self.current_audio_data is None:
            return

        if self.audio_player.is_playing and not self.audio_player.is_paused:
            self.audio_player.pause()
            self.play_pause_btn.setText("Play")
        elif self.audio_player.is_paused:
            self.audio_player.resume()
            self.play_pause_btn.setText("Pause")
        else:
            # Start playing from current position or selected segment
            segment_idx = self.segment_list_widget.currentRow()
            if (
                0 <= segment_idx < len(self.current_audio_file.segments)
                and self.loop_btn.isChecked()
            ):
                segment = self.current_audio_file.segments[segment_idx]
                self.audio_player.set_playback_range(segment.start, segment.end)
                self.audio_player.play(segment.start, loop=True)
            else:
                # Ensure normal Play is not constrained by a previous Preview playback range
                try:
                    self.audio_player.clear_playback_range()
                except Exception:
                    pass
                self.audio_player.play(self.audio_player.current_position, loop=False)
            self.play_pause_btn.setText("Pause")

    def stop_playback(self):
        """Stop playback."""
        self.audio_player.stop()
        self.play_pause_btn.setText("Play")

    def toggle_loop(self):
        """Toggle loop mode."""
        if self.loop_btn.isChecked():
            segment_idx = self.segment_list_widget.currentRow()
            if 0 <= segment_idx < len(self.current_audio_file.segments):
                segment = self.current_audio_file.segments[segment_idx]
                self.audio_player.set_playback_range(segment.start, segment.end)

    def seek_relative(self, seconds: float):
        """Seek relative to current position."""
        if self.current_audio_data is None:
            return

        new_pos = self.audio_player.current_position + seconds
        self.audio_player.seek(new_pos)

    def next_file(self):
        """Move to next file."""
        if self.current_index < len(self.file_list) - 1:
            self.load_file(self.current_index + 1)

    def prev_file(self):
        """Move to previous file."""
        if self.current_index > 0:
            self.load_file(self.current_index - 1)

    # Segment management
    def add_segment(self):
        """Add new segment at current position or using marked bounds."""
        if self.current_audio_file is None:
            return

        # Use pending bounds if both are set, otherwise use current position
        if self.pending_segment_start is not None and self.pending_segment_end is not None:
            start = min(self.pending_segment_start, self.pending_segment_end)
            end = max(self.pending_segment_start, self.pending_segment_end)
            # Clear pending bounds after use
            self.pending_segment_start = None
            self.pending_segment_end = None
        else:
            # Default: 1 second segment at current position
            pos = self.audio_player.current_position
            duration = len(self.current_audio_data) / self.audio_player.sample_rate
            start = pos
            end = min(pos + 1.0, duration)

        segment = Segment(start=start, end=end)
        self.save_state()
        self.current_audio_file.add_segment(segment)
        self.update_segments_display()
        # Clear any pending selection visuals after adding segment
        try:
            self.waveform_widget.clear_selection()
        except Exception:
            pass

    def unset_selection(self):
        """Clear any pending S/E selection and visuals."""
        self.pending_segment_start = None
        self.pending_segment_end = None
        try:
            self.waveform_widget.clear_selection()
        except Exception:
            pass
        self.status_bar.showMessage("Selection cleared", 1500)

    def preview_selection(self):
        """Play the selected segment once when Preview is clicked.

        If a segment row is selected, preview that; otherwise if pending
        S/E bounds exist, preview that region.
        """
        if self.current_audio_data is None:
            show_warning(self, "No Audio", "No audio loaded to preview.")
            return

        idx = self.segment_list_widget.currentRow()
        sr = int(self.audio_player.sample_rate)

        if 0 <= idx < len(self.current_audio_file.segments):
            seg = self.current_audio_file.segments[idx]
            start, end = seg.start, seg.end
        elif self.pending_segment_start is not None and self.pending_segment_end is not None:
            start = min(self.pending_segment_start, self.pending_segment_end)
            end = max(self.pending_segment_start, self.pending_segment_end)
        else:
            show_warning(self, "No Selection", "Please select a segment or mark S/E to preview.")
            return

        # Sanity checks
        if end <= start:
            show_warning(self, "Invalid Selection", "End must be greater than start.")
            return

        # Stop any current playback and play selection once
        try:
            if self.audio_player.is_playing:
                self.audio_player.stop()
        except Exception:
            pass

        # Set playback range and play once
        try:
            self.audio_player.set_playback_range(start, end)
            self.audio_player.play(start, loop=False)
            self.play_pause_btn.setText("Pause")
        except Exception as e:
            logger.error(f"Preview failed: {e}")
            show_error(self, "Preview Error", f"Failed to preview: {e}")

    def delete_segment(self):
        """Delete selected segment."""
        if self.current_audio_file is None:
            return

        index = self.segment_list_widget.currentRow()
        if 0 <= index < len(self.current_audio_file.segments):
            self.save_state()
            self.current_audio_file.remove_segment(index)
            self.update_segments_display()

    def set_segment_start(self):
        """Mark segment start position for next segment creation."""
        if self.current_audio_file is None:
            return

        pos = self.audio_player.current_position
        self.pending_segment_start = pos
        self.status_bar.showMessage(f"Segment start marked: {pos:.2f}s", 2000)
        # Show pending selection on waveform (may have only start)
        try:
            self.waveform_widget.show_selection(self.pending_segment_start, self.pending_segment_end)
        except Exception:
            pass

    def set_segment_end(self):
        """Mark segment end position for next segment creation."""
        if self.current_audio_file is None:
            return

        pos = self.audio_player.current_position
        self.pending_segment_end = pos
        self.status_bar.showMessage(f"Segment end marked: {pos:.2f}s", 2000)
        # Show pending selection on waveform (may have only end)
        try:
            self.waveform_widget.show_selection(self.pending_segment_start, self.pending_segment_end)
        except Exception:
            pass

    def split_segment(self):
        """Split segment at current position."""
        if self.current_audio_file is None:
            return

        index = self.segment_list_widget.currentRow()
        if 0 <= index < len(self.current_audio_file.segments):
            pos = self.audio_player.current_position
            segment = self.current_audio_file.segments[index]

            if segment.start < pos < segment.end:
                self.save_state()
                # Create new segment
                new_segment = Segment(
                    start=pos,
                    end=segment.end,
                    text_raw=segment.text_raw,
                    text_norm=segment.text_norm,
                    speaker=segment.speaker,
                    tags=segment.tags.copy(),
                )
                # Update current segment
                segment.end = pos
                # Add new segment
                self.current_audio_file.add_segment(new_segment)
                self.update_segments_display()

    def trim_selection(self):
        """Trim (remove) the audio region marked by pending start/end.

        Uses `pending_segment_start` and `pending_segment_end` which are set
        by the existing S/E shortcuts. Removes the selected audio and
        shifts segments that occur after the trimmed region. Any segments
        overlapping the trimmed region are removed. This is the 'Trim'
        action exposed to users (previously called 'Crop').
        """
        if self.current_audio_file is None or self.current_audio_data is None:
            show_warning(self, "No Audio", "No audio file loaded to trim.")
            return

        if self.pending_segment_start is None or self.pending_segment_end is None:
            show_warning(self, "No Selection", "Please mark start (S) and end (E) before trimming.")
            return

        start = min(self.pending_segment_start, self.pending_segment_end)
        end = max(self.pending_segment_start, self.pending_segment_end)
        sr = int(self.audio_player.sample_rate)

        if end <= start:
            show_warning(self, "Invalid Selection", "End must be greater than start.")
            return

        # Convert to sample indices
        start_i = int(max(0, min(len(self.current_audio_data), int(start * sr))))
        end_i = int(max(0, min(len(self.current_audio_data), int(end * sr))))

        if end_i - start_i <= 0:
            show_warning(self, "Invalid Selection", "Selection too small to trim.")
            return

        # Confirm if trimming large portion
        total_dur = len(self.current_audio_data) / float(sr)
        removed_dur = end - start
        if removed_dur / max(1e-6, total_dur) > 0.5:
            reply = QMessageBox.question(
                self,
                "Confirm Trim",
                f"You are about to remove {removed_dur:.2f}s ({removed_dur/total_dur*100:.1f}% of file). Continue?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if reply != QMessageBox.StandardButton.Yes:
                return

        # Save undo state
        self.save_state()

        # Perform trim
        try:
            new_data = np.concatenate([self.current_audio_data[:start_i], self.current_audio_data[end_i:]])
        except Exception as e:
            logger.error(f"Trim failed: {e}")
            show_error(self, "Trim Error", f"Failed to trim audio: {e}")
            return

        # Update current audio buffer and player/widgets
        self.current_audio_data = new_data
        self.audio_player.load_audio(self.current_audio_data, sr)
        self.waveform_widget.load_audio(self.current_audio_data, sr)
        self.spectrogram_widget.load_audio(self.current_audio_data, sr)

        # Update model duration / sample rate
        self.current_audio_file.duration = len(self.current_audio_data) / float(sr)
        self.current_audio_file.sample_rate = sr

        # Adjust segments: keep those entirely before selection; shift those entirely after; drop overlapping ones
        new_segments = []
        shift = removed_dur
        for seg in self.current_audio_file.segments:
            if seg.end <= start:
                new_segments.append(seg)
            elif seg.start >= end:
                # Shift segment left
                seg.start = seg.start - shift
                seg.end = seg.end - shift
                # Clip to remaining duration
                seg.start = max(0.0, seg.start)
                seg.end = max(seg.start, seg.end)
                new_segments.append(seg)
            else:
                # overlapping segment: drop
                continue

        self.current_audio_file.segments = new_segments

        # Clear pending bounds and update UI
        self.pending_segment_start = None
        self.pending_segment_end = None
        try:
            self.waveform_widget.clear_selection()
        except Exception:
            pass
        self.update_segments_display()
        self.status_bar.showMessage(f"Trimmed {removed_dur:.2f}s from audio", 3000)

    def merge_segments(self):
        """Merge selected segment with next segment."""
        if self.current_audio_file is None:
            return

        index = self.segment_list_widget.currentRow()
        if 0 <= index < len(self.current_audio_file.segments) - 1:
            self.save_state()
            seg1 = self.current_audio_file.segments[index]
            seg2 = self.current_audio_file.segments[index + 1]

            # Merge
            seg1.end = seg2.end
            if seg1.text_norm and seg2.text_norm:
                seg1.text_norm += " " + seg2.text_norm
            elif seg2.text_norm:
                seg1.text_norm = seg2.text_norm

            # Remove second segment
            self.current_audio_file.remove_segment(index + 1)
            self.update_segments_display()

    def clear_segments(self):
        """Clear all segments."""
        if self.current_audio_file is None:
            return

        reply = QMessageBox.question(
            self,
            "Clear Segments",
            "Are you sure you want to clear all segments?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )

        if reply == QMessageBox.StandardButton.Yes:
            self.save_state()
            self.current_audio_file.segments.clear()
            self.update_segments_display()

    def update_segments_display(self):
        """Update segment display in UI."""
        if self.current_audio_file:
            # Make copies of the segments list to avoid shared reference issues
            segments_copy = list(self.current_audio_file.segments)
            self.waveform_widget.set_segments(segments_copy)
            # Block signals to prevent cascading segment selection
            self.segment_list_widget.blockSignals(True)
            self.segment_list_widget.set_segments(list(self.current_audio_file.segments))
            # Always select the first segment if any
            if self.current_audio_file.segments:
                self.segment_list_widget.setCurrentRow(0)
            self.segment_list_widget.blockSignals(False)
            # Manually trigger handler to restore transcript after unblocking
            if self.current_audio_file.segments:
                self.on_segment_activated(0)

    def on_segment_selected(self, index: int):
        """Handle segment selection."""
        if self.current_audio_file and 0 <= index < len(self.current_audio_file.segments):
            segment = self.current_audio_file.segments[index]
            self.transcript_editor.set_text(segment.text_raw)
            self.segment_list_widget.setCurrentRow(index)

    def on_segment_created(self, start: float, end: float):
        """Handle segment creation."""
        segment = Segment(start=start, end=end)
        self.save_state()
        self.current_audio_file.add_segment(segment)
        self.update_segments_display()
        self.segment_list_widget.setCurrentRow(len(self.current_audio_file.segments) - 1)

    def on_segment_updated(self, index: int, start: float, end: float):
        """Handle segment update from waveform region drag."""
        if self.current_audio_file and 0 <= index < len(self.current_audio_file.segments):
            self.save_state()
            # Update the model segment to match the widget
            segment = self.current_audio_file.segments[index]
            segment.start = start
            segment.end = end
            self.current_audio_file._sort_segments()
            self.update_segments_display()

    def on_segment_activated(self, index: int):
        """Handle segment activation."""
        logger.debug(f"on_segment_activated: index={index}")
        if self.current_audio_file and 0 <= index < len(self.current_audio_file.segments):
            segment = self.current_audio_file.segments[index]
            logger.debug(f"on_segment_activated: segment text_raw='{segment.text_raw[:30] if segment.text_raw else 'EMPTY'}'")
            # Block signals to prevent cascading updates
            self.segment_list_widget.blockSignals(True)
            self.transcript_editor.set_text(segment.text_raw)
            self.waveform_widget.select_segment(index)
            # Seek to segment start
            self.audio_player.seek(segment.start)
            self.segment_list_widget.blockSignals(False)
        else:
            logger.debug(f"on_segment_activated: index {index} out of range")

    def on_transcript_changed(self, raw: str, normalized: str):
        """Handle transcript change."""
        index = self.segment_list_widget.currentRow()
        logger.debug(f"on_transcript_changed: index={index}, current_audio_file={self.current_audio_file is not None}")
        if self.current_audio_file:
            logger.debug(f"on_transcript_changed: segments count={len(self.current_audio_file.segments)}, text_len={len(raw)}")
        if self.current_audio_file and 0 <= index < len(self.current_audio_file.segments):
            segment = self.current_audio_file.segments[index]
            segment.text_raw = raw
            segment.text_norm = normalized
            logger.debug(f"on_transcript_changed: saved to segment {index}: raw='{raw[:30]}...'")
            # Update the segment list display text WITHOUT triggering selection changes
            # Block signals to prevent cascading updates
            self.segment_list_widget.blockSignals(True)
            self.segment_list_widget.set_segments(list(self.current_audio_file.segments))
            self.segment_list_widget.setCurrentRow(index)  # Restore selection
            self.segment_list_widget.blockSignals(False)
        else:
            logger.debug(f"on_transcript_changed: no valid segment selected (index={index})")

    def on_position_changed(self, position: float):
        """Handle position change from waveform."""
        self.audio_player.seek(position)

    def on_player_position_changed(self, position: float):
        """Handle position change from player."""
        self.waveform_widget.set_position(position)
        # Update position label
        duration = len(self.current_audio_data) / self.audio_player.sample_rate if self.current_audio_data is not None else 0
        pos_str = f"{int(position // 60):02d}:{int(position % 60):02d}"
        dur_str = f"{int(duration // 60):02d}:{int(duration % 60):02d}"
        self.position_slider.setText(f"{pos_str} / {dur_str}")

    def on_playback_finished(self):
        """Handle playback finished."""
        self.play_pause_btn.setText("Play")

    def toggle_spectrogram(self, checked: bool):
        """Toggle spectrogram view."""
        if checked:
            self.view_stack.setCurrentWidget(self.spectrogram_widget)
        else:
            self.view_stack.setCurrentWidget(self.waveform_widget)

    # Project management
    def save_project(self):
        """Save project to file."""
        if not self.project:
            show_warning(self, "No Project", "No project loaded. Please open a folder first.")
            return

        file_path, _ = QFileDialog.getSaveFileName(
            self, "Save Project", "", "JSON Files (*.json)"
        )

        if file_path:
            try:
                self.project.save(file_path)
                self.status_bar.showMessage(f"Project saved to {file_path}")
                show_info(self, "Saved", "Project saved successfully.")
            except Exception as e:
                logger.error(f"Error saving project: {e}")
                show_error(self, "Error", f"Failed to save project: {str(e)}")

    def load_project(self):
        """Load project from file."""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Load Project", "", "JSON Files (*.json)"
        )

        if file_path:
            try:
                self.project = AnnotationProject.load(file_path)
                self.file_list = list(self.project.audio_files.keys())

                # Update file list widget
                self.file_list_widget.clear()
                for file_path in self.file_list:
                    item = QListWidgetItem(Path(file_path).name)
                    item.setData(Qt.ItemDataRole.UserRole, file_path)
                    self.file_list_widget.addItem(item)

                if self.file_list:
                    self.load_file(0)

                self.status_bar.showMessage(f"Project loaded from {file_path}")
                show_info(self, "Loaded", "Project loaded successfully.")

            except Exception as e:
                logger.error(f"Error loading project: {e}")
                show_error(self, "Error", f"Failed to load project: {str(e)}")

    def autosave(self):
        """Autosave project."""
        if self.project and self.current_audio_file:
            try:
                # Save to temporary location
                project_dir = Path(self.project.project_path or ".")
                autosave_path = project_dir / ".meitei_annotator_autosave.json"
                self.project.save(str(autosave_path))
                self.status_bar.showMessage("Autosaved", 2000)
            except Exception as e:
                logger.warning(f"Autosave failed: {e}")

    def load_project_settings(self):
        """Load project settings from autosave if available."""
        pass  # Can be implemented to auto-load autosave

    # Export
    def export_annotations(self):
        """Export annotations."""
        if not self.project or not self.project.audio_files:
            show_warning(self, "No Data", "No annotations to export.")
            return

        dialog = ExportDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            options = dialog.get_export_options()
            try:
                audio_files = list(self.project.audio_files.values())

                if options["format"] == "csv":
                    exporter = CSVExporter()
                    exporter.export(audio_files, options["output_path"])

                elif options["format"] == "json":
                    exporter = JSONExporter()
                    exporter.export(audio_files, options["output_path"])

                elif options["format"] == "textgrid":
                    exporter = TextGridExporter()
                    exporter.export_multiple(audio_files, options["output_path"])

                elif options["format"] == "txt":
                    exporter = PerUtteranceExporter()
                    for audio_file in audio_files:
                        exporter.export(audio_file, options["output_path"])

                self.status_bar.showMessage(f"Exported to {options['output_path']}")
                show_info(self, "Export", "Export completed successfully.")

            except Exception as e:
                logger.error(f"Export error: {e}")
                show_error(self, "Export Error", f"Failed to export: {str(e)}")

    # Tools
    def run_vad_segmentation(self):
        """Run VAD auto-segmentation."""
        if self.current_audio_data is None:
            show_warning(self, "No Audio", "No audio file loaded.")
            return

        dialog = VADDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            settings = dialog.get_settings()
            try:
                # Try using webrtcvad
                try:
                    vad = VADSegmenter(
                        aggressiveness=settings["aggressiveness"],
                        frame_duration_ms=30,
                    )
                    segments = vad.detect_voice_activity(
                        self.current_audio_data,
                        self.audio_player.sample_rate,
                        min_segment_duration=settings["min_segment_duration"],
                    )
                except ImportError:
                    # Fallback to energy-based VAD
                    segments = simple_energy_vad(
                        self.current_audio_data,
                        self.audio_player.sample_rate,
                        threshold=0.01,
                        min_segment_duration=settings["min_segment_duration"],
                    )

                # Create segments
                self.save_state()
                self.current_audio_file.segments.clear()
                for start, end in segments:
                    segment = Segment(start=start, end=end)
                    self.current_audio_file.segments.append(segment)

                self.update_segments_display()
                show_info(self, "VAD", f"Detected {len(segments)} segments.")

            except Exception as e:
                logger.error(f"VAD error: {e}")
                show_error(self, "VAD Error", f"Failed to run VAD: {str(e)}")

    def run_asr_prefill(self):
        """Run ASR prefill (optional - can be no-op in MVP)."""
        show_info(
            self,
            "ASR Prefill",
            "ASR prefill is not yet implemented. This feature requires ASR model integration.",
        )

    def run_mfa_alignment(self):
        """Run MFA forced alignment (optional)."""
        show_info(
            self,
            "MFA Alignment",
            "MFA alignment is not yet implemented. This feature requires MFA installation.",
        )

    # Undo/Redo
    def save_state(self):
        """Save current state for undo/redo."""
        if self.current_audio_file:
            # Capture segments and current audio buffer for undo
            state = {
                "segments": [
                    {
                        "start": s.start,
                        "end": s.end,
                        "text_raw": s.text_raw,
                        "text_norm": s.text_norm,
                        "speaker": s.speaker,
                        "tags": s.tags.copy(),
                    }
                    for s in self.current_audio_file.segments
                ],
                "audio_buffer": None,
                "sample_rate": None,
            }
            # Include a copy of the audio buffer if present
            if self.current_audio_data is not None:
                try:
                    state["audio_buffer"] = np.asarray(self.current_audio_data).copy()
                    state["sample_rate"] = int(self.audio_player.sample_rate)
                except Exception:
                    state["audio_buffer"] = None
                    state["sample_rate"] = None

            self.undo_stack.append(state)
            self.redo_stack.clear()  # Clear redo stack when new action is performed

    def undo(self):
        """Undo last action."""
        if not self.undo_stack or not self.current_audio_file:
            return

        # Save current state to redo stack
        current_state = {
            "segments": [
                {
                    "start": s.start,
                    "end": s.end,
                    "text_raw": s.text_raw,
                    "text_norm": s.text_norm,
                    "speaker": s.speaker,
                    "tags": s.tags.copy(),
                }
                for s in self.current_audio_file.segments
            ],
            "audio_buffer": None,
            "sample_rate": None,
        }
        if self.current_audio_data is not None:
            try:
                current_state["audio_buffer"] = np.asarray(self.current_audio_data).copy()
                current_state["sample_rate"] = int(self.audio_player.sample_rate)
            except Exception:
                current_state["audio_buffer"] = None
                current_state["sample_rate"] = None
        self.redo_stack.append(current_state)

        # Restore previous state
        prev_state = self.undo_stack.pop()

        # Restore audio buffer if present
        audio_buf = prev_state.get("audio_buffer")
        sr = prev_state.get("sample_rate")
        if audio_buf is not None and sr:
            try:
                self.current_audio_data = np.asarray(audio_buf).copy()
                # update audio player and displays
                self.audio_player.load_audio(self.current_audio_data, sr)
                self.waveform_widget.load_audio(self.current_audio_data, sr)
                self.spectrogram_widget.load_audio(self.current_audio_data, sr)
                # update model duration/sample_rate
                self.current_audio_file.duration = len(self.current_audio_data) / float(sr)
                self.current_audio_file.sample_rate = int(sr)
            except Exception as e:
                logger.warning(f"Failed to restore audio buffer on undo: {e}")

        # Restore segments
        self.current_audio_file.segments.clear()
        for seg_data in prev_state["segments"]:
            segment = Segment(
                start=seg_data["start"],
                end=seg_data["end"],
                text_raw=seg_data["text_raw"],
                text_norm=seg_data["text_norm"],
                speaker=seg_data["speaker"],
                tags=seg_data["tags"],
            )
            self.current_audio_file.segments.append(segment)

        self.update_segments_display()
        self.status_bar.showMessage("Undo", 1000)

    def redo(self):
        """Redo last undone action."""
        if not self.redo_stack or not self.current_audio_file:
            return

        # Save current state to undo stack
        current_state = {
            "segments": [
                {
                    "start": s.start,
                    "end": s.end,
                    "text_raw": s.text_raw,
                    "text_norm": s.text_norm,
                    "speaker": s.speaker,
                    "tags": s.tags.copy(),
                }
                for s in self.current_audio_file.segments
            ],
            "audio_buffer": None,
            "sample_rate": None,
        }
        if self.current_audio_data is not None:
            try:
                current_state["audio_buffer"] = np.asarray(self.current_audio_data).copy()
                current_state["sample_rate"] = int(self.audio_player.sample_rate)
            except Exception:
                current_state["audio_buffer"] = None
                current_state["sample_rate"] = None

        self.undo_stack.append(current_state)

        # Restore redo state
        redo_state = self.redo_stack.pop()

        # Restore audio buffer if present
        audio_buf = redo_state.get("audio_buffer")
        sr = redo_state.get("sample_rate")
        if audio_buf is not None and sr:
            try:
                self.current_audio_data = np.asarray(audio_buf).copy()
                # update audio player and displays
                self.audio_player.load_audio(self.current_audio_data, sr)
                self.waveform_widget.load_audio(self.current_audio_data, sr)
                self.spectrogram_widget.load_audio(self.current_audio_data, sr)
                # update model duration/sample_rate
                self.current_audio_file.duration = len(self.current_audio_data) / float(sr)
                self.current_audio_file.sample_rate = int(sr)
            except Exception as e:
                logger.warning(f"Failed to restore audio buffer on redo: {e}")

        # Restore segments
        self.current_audio_file.segments.clear()
        for seg_data in redo_state["segments"]:
            segment = Segment(
                start=seg_data["start"],
                end=seg_data["end"],
                text_raw=seg_data["text_raw"],
                text_norm=seg_data["text_norm"],
                speaker=seg_data["speaker"],
                tags=seg_data["tags"],
            )
            self.current_audio_file.segments.append(segment)

        self.update_segments_display()
        self.status_bar.showMessage("Redo", 1000)

    def save_and_next(self):
        """Save and move to next file."""
        self.autosave()
        self.next_file()

    def closeEvent(self, event):
        """Handle window close event."""
        # Autosave before closing
        self.autosave()
        # Cleanup audio player
        self.audio_player.cleanup()
        event.accept()

