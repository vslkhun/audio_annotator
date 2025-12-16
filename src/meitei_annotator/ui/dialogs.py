"""Dialog windows for MeiteiAnnotator."""

#----------------------- Dialog classes and utilities --------------------------#
#                                                                               #
#   FolderDialog                                                                #
#          setup_ui()                                                           #
#          browse_folder()                                                      #
#          get_folder_path()                                                    #
#   ExportDialog                                                                #
#          setup_ui()                                                           #
#          on_format_changed()                                                  #
#          browse_output()                                                      #
#          get_export_options()                                                 #
#   VADDialog                                                                   #
#          setup_ui()                                                           #
#          get_settings()                                                       #
#   show_error(parent, title: str, message: str)                                #  
#   show_info(parent, title: str, message: str)                                 #
#   show_warning(parent, title: str, message: str)                              #
#-------------------------------------------------------------------------------#

from pathlib import Path
from PyQt6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QPushButton,
    QFileDialog,
    QLabel,
    QMessageBox,
    QLineEdit,
    QFormLayout,
    QDialogButtonBox,
    QComboBox,
    QSpinBox,
    QDoubleSpinBox,
)

from ..utils.logging_config import get_logger

logger = get_logger(__name__)


class FolderDialog(QDialog):
    """Dialog for selecting a folder."""

    def __init__(self, parent=None):
        """Initialize folder dialog."""
        super().__init__(parent)
        self.selected_path: str = ""
        self.setup_ui()

    def setup_ui(self):
        """Setup UI components."""
        self.setWindowTitle("Select Folder")
        layout = QVBoxLayout(self)

        # Path selection
        path_layout = QHBoxLayout()
        self.path_edit = QLineEdit()
        self.path_edit.setPlaceholderText("Select folder containing WAV files...")
        browse_btn = QPushButton("Browse...")
        browse_btn.clicked.connect(self.browse_folder)

        path_layout.addWidget(self.path_edit)
        path_layout.addWidget(browse_btn)

        # Buttons
        button_box = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)

        layout.addLayout(path_layout)
        layout.addWidget(button_box)

    def browse_folder(self):
        """Open folder browser."""
        folder = QFileDialog.getExistingDirectory(self, "Select Folder")
        if folder:
            self.path_edit.setText(folder)
            self.selected_path = folder

    def get_folder_path(self) -> str:
        """Get selected folder path."""
        return self.path_edit.text()


class ExportDialog(QDialog):
    """Dialog for export options."""

    def __init__(self, parent=None):
        """Initialize export dialog."""
        super().__init__(parent)
        self.export_format: str = "csv"
        self.output_path: str = ""
        self.setup_ui()

    def setup_ui(self):
        """Setup UI components."""
        self.setWindowTitle("Export Annotations")
        layout = QVBoxLayout(self)

        form = QFormLayout()

        # Format selection
        self.format_combo = QComboBox()
        self.format_combo.addItems(["CSV (metadata.csv)", "JSON Manifest", "TextGrid", "Per-Utterance TXT"])
        self.format_combo.currentIndexChanged.connect(self.on_format_changed)
        form.addRow("Format:", self.format_combo)

        # Output path
        path_layout = QHBoxLayout()
        self.path_edit = QLineEdit()
        browse_btn = QPushButton("Browse...")
        browse_btn.clicked.connect(self.browse_output)
        path_layout.addWidget(self.path_edit)
        path_layout.addWidget(browse_btn)
        form.addRow("Output:", path_layout)

        # Buttons
        button_box = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)

        layout.addLayout(form)
        layout.addWidget(button_box)

    def on_format_changed(self, index: int):
        """Handle format selection change."""
        formats = ["csv", "json", "textgrid", "txt"]
        if 0 <= index < len(formats):
            self.export_format = formats[index]

    def browse_output(self):
        """Browse for output file/directory."""
        if self.export_format == "csv":
            file_path, _ = QFileDialog.getSaveFileName(
                self, "Save CSV", "", "CSV Files (*.csv)"
            )
            if file_path:
                self.path_edit.setText(file_path)
        elif self.export_format == "json":
            file_path, _ = QFileDialog.getSaveFileName(
                self, "Save JSON", "", "JSON Files (*.json)"
            )
            if file_path:
                self.path_edit.setText(file_path)
        elif self.export_format == "textgrid":
            dir_path = QFileDialog.getExistingDirectory(self, "Select Output Directory")
            if dir_path:
                self.path_edit.setText(dir_path)
        elif self.export_format == "txt":
            dir_path = QFileDialog.getExistingDirectory(self, "Select Output Directory")
            if dir_path:
                self.path_edit.setText(dir_path)

    def get_export_options(self) -> dict:
        """Get export options."""
        return {
            "format": self.export_format,
            "output_path": self.path_edit.text(),
        }


class VADDialog(QDialog):
    """Dialog for VAD auto-segmentation settings."""

    def __init__(self, parent=None):
        """Initialize VAD dialog."""
        super().__init__(parent)
        self.aggressiveness: int = 2
        self.min_segment_duration: float = 0.1
        self.setup_ui()

    def setup_ui(self):
        """Setup UI components."""
        self.setWindowTitle("Voice Activity Detection")
        layout = QVBoxLayout(self)

        form = QFormLayout()

        # Aggressiveness
        self.aggressiveness_spin = QSpinBox()
        self.aggressiveness_spin.setRange(0, 3)
        self.aggressiveness_spin.setValue(2)
        self.aggressiveness_spin.setToolTip("0=least aggressive, 3=most aggressive")
        form.addRow("Aggressiveness:", self.aggressiveness_spin)

        # Min segment duration
        self.min_duration_spin = QDoubleSpinBox()
        self.min_duration_spin.setRange(0.01, 10.0)
        self.min_duration_spin.setSingleStep(0.05)
        self.min_duration_spin.setValue(0.1)
        self.min_duration_spin.setSuffix(" s")
        self.min_duration_spin.setToolTip("Minimum segment duration in seconds")
        form.addRow("Min Duration:", self.min_duration_spin)

        # Buttons
        button_box = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)

        layout.addLayout(form)
        layout.addWidget(button_box)

    def get_settings(self) -> dict:
        """Get VAD settings."""
        return {
            "aggressiveness": self.aggressiveness_spin.value(),
            "min_segment_duration": self.min_duration_spin.value(),
        }


def show_error(parent, title: str, message: str):
    """Show error message dialog."""
    QMessageBox.critical(parent, title, message)


def show_info(parent, title: str, message: str):
    """Show info message dialog."""
    QMessageBox.information(parent, title, message)


def show_warning(parent, title: str, message: str):
    """Show warning message dialog."""
    QMessageBox.warning(parent, title, message)

