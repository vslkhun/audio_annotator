# MeiteiAnnotator - Project Summary

## Repository Structure

```
MeiteiAnnotator/
├── README.md                    # Main documentation
├── LICENSE                      # MIT License
├── CONTRIBUTING.md              # Contribution guidelines
├── PROJECT_SUMMARY.md           # This file
├── .gitignore                   # Git ignore patterns
├── pyproject.toml              # Python project configuration
├── requirements.txt            # Python dependencies
├── environment.yml             # Conda environment file
├── run_dev.sh                  # Development runner script
│
├── build/
│   └── pyinstaller.spec        # PyInstaller build specification
│
├── data/                       # Data directory (sample files)
│   └── .gitkeep
│
├── resources/                  # Application resources
│   ├── fonts/                  # Font files
│   │   └── .gitkeep
│   └── icons/                  # Icon files
│       └── .gitkeep
│
├── src/
│   └── meitei_annotator/       # Main application package
│       ├── __init__.py
│       ├── main.py             # Application entry point
│       ├── app.py              # Main window and application logic
│       ├── assets.py           # Asset path management
│       │
│       ├── core/               # Core functionality
│       │   ├── model.py        # Data models (Segment, AudioFile, Project)
│       │   ├── normalization.py # Text normalization
│       │   └── export.py       # Export functionality (CSV, JSON, TextGrid)
│       │
│       ├── audio/              # Audio processing
│       │   ├── io.py           # Audio file I/O
│       │   ├── player.py       # Audio playback
│       │   └── vad.py          # Voice Activity Detection
│       │
│       ├── ui/                 # User interface
│       │   ├── widgets.py      # Custom widgets (Waveform, Spectrogram, etc.)
│       │   └── dialogs.py      # Dialog windows
│       │
│       └── utils/              # Utilities
│           ├── logging_config.py # Logging setup
│           └── threads.py      # Threading utilities
│
├── tests/                      # Test suite
│   ├── __init__.py
│   ├── test_normalization.py  # Normalization tests
│   ├── test_export.py         # Export tests
│   └── test_audio_io.py       # Audio I/O tests
│
└── docs/                       # Documentation
    ├── NORMALIZATION_POLICY.md # Normalization policy documentation
    └── UI_MOCKUP.md           # UI layout description
```

## Implementation Status

### ✅ Completed Features

#### Core Features (MVP)
- [x] Project structure and configuration files
- [x] Audio file loading (WAV format via soundfile)
- [x] Interactive waveform visualization (pyqtgraph)
- [x] Audio playback with play/pause/loop/seek controls
- [x] Segment creation and editing with start/end markers
- [x] Unicode transcription input per segment
- [x] Export to multiple formats:
  - [x] CSV (metadata.csv)
  - [x] JSON manifest
  - [x] Praat TextGrid (via praatio)
  - [x] Per-utterance text files

#### Extended Features
- [x] Spectrogram view toggle (librosa-based)
- [x] Text normalization with NFC, punctuation mapping, whitespace collapse
- [x] Normalization preview with diff display
- [x] Keyboard shortcuts (Space, S, E, Ctrl+Enter, etc.)
- [x] Autosave functionality (every 30 seconds)
- [x] Undo/redo system
- [x] VAD auto-segmentation (webrtcvad + fallback energy-based)
- [x] MFA integration button (placeholder - ready for integration)
- [x] ASR prefill button (placeholder - ready for integration)

#### Code Quality
- [x] Comprehensive test suite
- [x] Code structure with proper separation of concerns
- [x] Logging system
- [x] Error handling
- [x] Documentation

### 🔄 Optional/Placeholder Features

- [ ] ASR prefill integration (UI ready, requires ASR model integration)
- [ ] MFA forced alignment (UI ready, requires MFA installation)
- [ ] Custom icon/font resources (directories ready)

## Installation & Setup

### Prerequisites
- Python 3.10 or higher
- pip or conda

### Install Dependencies

**Using pip:**
```bash
pip install -r requirements.txt
```

**Using conda:**
```bash
conda env create -f environment.yml
conda activate meitei-annotator
```

### Optional Dependencies

**For VAD auto-segmentation:**
```bash
pip install webrtcvad
```

**For ASR prefill (when implemented):**
```bash
# whisper.cpp or vosk can be added here
```

## Running the Application

### Development Mode

**Unix/Linux/macOS:**
```bash
./run_dev.sh
```

**Windows:**
```bash
python -m src.meitei_annotator.main
```

**Or directly:**
```bash
python -m src.meitei_annotator.main
```

## Testing

Run the test suite:
```bash
pytest tests/ -v
```

Run with coverage:
```bash
pytest tests/ --cov=src.meitei_annotator --cov-report=html
```

## Building Executable

### Using PyInstaller

```bash
pyinstaller build/pyinstaller.spec
```

The executable will be created in `dist/MeiteiAnnotator`.

### Manual Build

```bash
pyinstaller --name=MeiteiAnnotator \
    --add-data "resources;resources" \
    --windowed \
    src/meitei_annotator/main.py
```

## Key Components

### 1. Core Models (`src/meitei_annotator/core/model.py`)
- `Segment`: Represents an audio segment with transcription
- `AudioFile`: Represents an audio file with multiple segments
- `AnnotationProject`: Manages the entire annotation project

### 2. Normalization (`src/meitei_annotator/core/normalization.py`)
- NFC Unicode normalization
- Punctuation mapping
- Zero-width character removal
- Whitespace collapse
- Tag preservation

### 3. Audio Processing (`src/meitei_annotator/audio/`)
- `io.py`: Audio file loading and directory scanning
- `player.py`: Audio playback with position tracking
- `vad.py`: Voice Activity Detection for auto-segmentation

### 4. UI Components (`src/meitei_annotator/ui/`)
- `widgets.py`: Custom widgets (Waveform, Spectrogram, TranscriptEditor)
- `dialogs.py`: Dialog windows (Folder, Export, VAD)

### 5. Export (`src/meitei_annotator/core/export.py`)
- CSV export (metadata.csv format)
- JSON manifest export
- TextGrid export (Praat format)
- Per-utterance text file export

## Keyboard Shortcuts

| Shortcut | Action |
|----------|--------|
| `Space` | Play/Pause |
| `Shift+Space` | Toggle loop |
| `S` | Set segment start |
| `E` | Set segment end |
| `←` `→` | Seek backward/forward |
| `N` | Next file |
| `P` | Previous file |
| `Ctrl+Enter` | Save & Next |
| `Ctrl+K` | Split segment |
| `Ctrl+M` | Merge segments |
| `Ctrl+Z` | Undo |
| `Ctrl+Y` | Redo |
| `Ctrl+O` | Open folder |
| `Ctrl+S` | Save project |
| `Ctrl+E` | Export |

## Usage Workflow

1. **Load a folder**: File → Open Folder (or Ctrl+O)
2. **Select a file**: Click on a file in the left panel
3. **Play audio**: Press Space or click Play button
4. **Create segments**:
   - Press `S` to mark start, `E` to mark end
   - Or click and drag on the waveform
5. **Add transcription**: Select a segment and type in the transcript editor
6. **Review normalization**: Check the normalized preview
7. **Export**: File → Export (or Ctrl+E) and choose format

## File Statistics

- **Total Python files**: 18
- **Core modules**: 3
- **Audio modules**: 3
- **UI modules**: 2
- **Utility modules**: 2
- **Test files**: 3
- **Documentation files**: 4

## Known Limitations & Future Work

1. **Audio format**: Currently supports WAV only (can be extended)
2. **ASR integration**: UI ready, requires model integration
3. **MFA integration**: UI ready, requires MFA installation and configuration
4. **Real-time playback position**: Simplified implementation (can be improved with actual timing)
5. **Resource files**: Icon and font directories are placeholders

## Dependencies

### Core Dependencies
- PyQt6: GUI framework
- pyqtgraph: Waveform visualization
- soundfile: Audio file I/O
- sounddevice: Audio playback
- numpy: Numerical operations
- librosa: Audio processing (spectrograms)
- praatio: TextGrid export

### Development Dependencies
- pytest: Testing framework
- black: Code formatting
- flake8: Linting

### Optional Dependencies
- webrtcvad: Voice activity detection
- whisper.cpp / vosk: ASR prefill (when implemented)

## Notes

- The application is designed to be modular and extensible
- All export formats support Unicode text
- Normalization can be customized by modifying the `Normalizer` class
- Threading is used for background tasks to keep UI responsive
- Autosave creates `.meitei_annotator_autosave.json` in the project directory

## License

MIT License - see LICENSE file for details

