# Contributing to MeiteiAnnotator

Thank you for your interest in contributing to MeiteiAnnotator!

## Development Setup

1. Clone the repository:
```bash
git clone <repository-url>
cd MeiteiAnnotator
```

2. Create a virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Install development dependencies:
```bash
pip install pytest pytest-cov black flake8
```

## Code Style

We follow PEP 8 style guidelines. Please use:

- **black** for code formatting:
```bash
black src/ tests/
```

- **flake8** for linting:
```bash
flake8 src/ tests/
```

## Testing

Run tests with:
```bash
pytest tests/ -v
```

Run tests with coverage:
```bash
pytest tests/ --cov=src.meitei_annotator --cov-report=html
```

## Code Structure

- `src/meitei_annotator/`: Main application code
  - `core/`: Data models, normalization, export
  - `audio/`: Audio I/O and playback
  - `ui/`: UI widgets and dialogs
  - `utils/`: Utility functions

- `tests/`: Test suite
- `docs/`: Documentation
- `resources/`: Icons, fonts, assets

## Making Changes

1. Create a feature branch:
```bash
git checkout -b feature/your-feature-name
```

2. Make your changes
3. Run tests and linting
4. Commit with descriptive messages
5. Push and create a pull request

## Commit Messages

Please use clear, descriptive commit messages:
- `Add feature: X`
- `Fix bug: Y`
- `Update documentation: Z`

## Questions?

Feel free to open an issue for questions or suggestions!

