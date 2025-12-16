# UI Mockup Description

MeiteiAnnotator uses a three-panel layout optimized for efficient audio annotation workflow.

## Layout Overview

```
┌─────────────────────────────────────────────────────────────────┐
│ File  Edit  Tools  View                                         │
├──────────────┬──────────────────────────────┬───────────────────┤
│              │                              │                   │
│  Audio Files │    Waveform / Spectrogram    │  Segments         │
│              │                              │                   │
│  - file1.wav │  ┌────────────────────────┐  │   [001] 0.0-2.0s  │
│  - file2.wav │  │                        │  │   [002] 2.5-5.0s  │
│  - file3.wav │  │     Waveform View      │  │   [003] 6.0-8.0s  │
│              │  │                        │  │                   │
│              │  └────────────────────────┘  │   [Add] [Delete]  │
│              │                              │   [Start] [End]   │
│              │  ┌────────────────────────┐  │                   │
│              │  │                        │  │   Transcription   │
│              │  │  Playback Controls     │  │                   │
│              │  │  [◄◄] [▶] [■] [↻] [►►]│  │   Raw:            │
│              │  │  00:15 / 02:30         │  │  ┌───────────┐    │
│              │  └────────────────────────┘  │  │           │    │
│              │                              │  └───────────┘    │
│              │  [ ] Show Spectrogram        │                   │
│              │                              │   Normalized:     │
│              │                              │  ┌───────────┐    │
│              │                              │  │           │    │
│              │                              │  └───────────┘    │
│              │                              │                   │
├──────────────┴──────────────────────────────┴───────────────────┤
│ Status: Loaded 10 files | Autosaved 2 minutes ago               │
└─────────────────────────────────────────────────────────────────┘
```

## Panel Descriptions

### Left Panel: File List
- Displays all WAV files in the loaded folder
- Double-click to load a file
- Shows currently active file with highlight
- Supports keyboard navigation

### Center Panel: Waveform/Spectrogram
- **Waveform View** (default):
  - Interactive waveform display using pyqtgraph
  - Click to seek
  - Drag to create segments
  - Visual segment regions with color coding
  - Playhead indicator (red line)

- **Spectrogram View** (toggle):
  - Frequency-time representation
  - Useful for phonetic analysis
  - Color-coded magnitude

- **Playback Controls**:
  - Previous/Next file buttons
  - Play/Pause button
  - Stop button
  - Loop toggle
  - Position display (current time / total duration)

### Right Panel: Segments & Transcription
- **Segment List**:
  - Displays all segments with index, time range, and preview text
  - Click to select segment
  - Highlighted segment corresponds to waveform selection

- **Segment Controls**:
  - Add Segment: Create new segment at current position
  - Delete: Remove selected segment
  - Set Start: Set segment start to current playhead position
  - Set End: Set segment end to current playhead position

- **Transcription Editor**:
  - Raw text input field
  - Normalized preview field (read-only)
  - Diff indicator showing normalization changes
  - Real-time normalization preview

## Keyboard Shortcuts

- `Space`: Play/Pause
- `Shift+Space`: Toggle loop
- `S`: Set segment start
- `E`: Set segment end
- `←` `→`: Seek backward/forward
- `N`: Next file
- `P`: Previous file
- `Ctrl+Enter`: Save & Next
- `Ctrl+K`: Split segment
- `Ctrl+M`: Merge segments
- `Ctrl+Z`: Undo
- `Ctrl+Y`: Redo

## Color Scheme

- Waveform: White on dark background
- Playhead: Red line
- Segments: Color-coded regions (green, yellow, cyan, magenta)
- Selected segment: Yellow highlight
- Normalized preview: Light gray background

## Responsive Design

- Panels are resizable using splitters
- Layout adapts to window size
- Maintains aspect ratios where appropriate

