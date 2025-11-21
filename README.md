# MeiteiAnnotator

A full-featured PyQt6 audio annotation application for creating and editing audio segments with Unicode transcriptions.

## Features

### Core Features (MVP)
- Load and browse folders of WAV files
- Interactive waveform visualization with pyqtgraph
- Audio playback with play/pause/loop/seek controls
- Create and edit segments with start/end markers
- Unicode transcription input per segment
- Export to multiple formats:
  - `metadata.csv` (standard CSV format)
  - JSON manifest (structured data)
  - Praat TextGrid (phonetic annotation format)

### Extended Features
- Spectrogram view toggle
- Normalization preview with NFC normalization
- Keyboard shortcuts for efficient workflow
- Autosave functionality
- Undo/redo system
- VAD (Voice Activity Detection) auto-segmentation
- Optional ASR prefill integration
- MFA (Montreal Forced Alignment) integration button

## Installation

### Prerequisites
- Python 3.10 or higher
- pip or conda

### Using pip

```bash
pip install -r requirements.txt
```

### Using conda

```bash
conda env create -f environment.yml
conda activate meitei-annotator
```

## Running

### Development mode

```bash
# On Unix/Linux/macOS
./run_dev.sh

# On Windows
python -m src.meitei_annotator.main
```

### Direct execution

```bash
python -m src.meitei_annotator.main
```

## Keyboard Shortcuts

| Shortcut | Action |
|----------|--------|
| `Space` | Play/Pause |
| `Shift+Space` | Loop current segment |
| `S` | Set segment start |
| `E` | Set segment end |
| `Ctrl+Enter` | Save & move to next file |
| `Ctrl+K` | Split segment at cursor |
| `Ctrl+M` | Merge selected segments |
| `Ctrl+Z` | Undo |
| `Ctrl+Y` | Redo |
| `←` `→` | Seek backward/forward |
| `N` | Next file |
| `P` | Previous file |

## Usage

1. **Load a folder**: Use File → Open Folder to select a directory containing WAV files
2. **Select a file**: Click on a file in the left panel to load it
3. **Play audio**: Use Space or the play button to start playback
4. **Create segments**: 
   - Press `S` to mark segment start
   - Press `E` to mark segment end
   - Or click and drag on the waveform
5. **Add transcription**: Click on a segment in the list and type your transcription in the editor
6. **Export**: Use File → Export to save your annotations

## Normalization

The application applies Unicode normalization (NFC) and text cleaning:
- NFC normalization for consistent character representation
- Punctuation mapping and standardization
- Whitespace collapse
- Zero-width character removal
- Tag preservation for metadata

View normalization preview in the transcript editor panel.

## Testing

Run the test suite:

```bash
pytest tests/
```

Run with coverage:

```bash
pytest --cov=src.meitei_annotator tests/
```

## Building

### Using PyInstaller

```bash
pyinstaller build/pyinstaller.spec
```

The executable will be created in `dist/MeiteiAnnotator`.

### Manual build

```bash
pyinstaller --name=MeiteiAnnotator \
    --add-data "resources;resources" \
    --windowed \
    src/meitei_annotator/main.py
```

## Project Structure

```
MeiteiAnnotator/
├── src/meitei_annotator/     # Main application code
├── tests/                     # Test suite
├── resources/                 # Icons, fonts, assets
├── data/                      # Sample data directory
├── build/                     # Build configuration
└── docs/                      # Documentation
```

## Dependencies

### Core
- PyQt6: GUI framework
- pyqtgraph: Waveform visualization
- soundfile: Audio file I/O
- sounddevice: Audio playback
- numpy: Numerical operations
- librosa: Audio processing (spectrograms)

### Export
- praatio: TextGrid export (or textgrid library)

### Optional
- webrtcvad: Voice activity detection
- whisper.cpp / Vosk: ASR prefill

## License

MIT License - see LICENSE file for details

## Contributing

1. Follow PEP 8 style guidelines
2. Use black for code formatting
3. Run flake8 for linting
4. Write tests for new features
5. Ensure all tests pass before submitting

## Troubleshooting

### Audio playback issues
- Check that sounddevice backend is available
- Verify audio file format (WAV only)
- Check system audio permissions

### Export errors
- Ensure write permissions in export directory
- Check file paths don't contain invalid characters

### UI scaling issues
- Adjust system DPI settings
- Use Qt scaling environment variables: `QT_SCALE_FACTOR=1.5`

