# STORYTELLER by Unpredictable Sound

A DJ set-building tool for sonic storytelling. Goes beyond Camelot key matching to analyze rhythm, texture, bass, energy, and atmosphere — helping you craft musical journeys.

## Features

- **Multi-dimensional track analysis**: BPM, key, energy, brightness, warmth, bass weight, percussion density, atmosphere, tension, and more
- **Smart set building**: Define set type (peak time, opening, closing, deep journey), vibe (melodic, dark, euphoric), and energy curve
- **Visual energy flow editor**: Drag bars to shape your set's energy arc
- **Audio playback with waveform**: Preview tracks directly in the browser
- **Save & load sets**: Keep your curated sets organized
- **Export**: M3U playlists (Rekordbox/Traktor coming soon)

## Quick Start

### Prerequisites

- Python 3.9+
- FFmpeg (for audio processing)

### macOS Setup

```bash
# Install FFmpeg
brew install ffmpeg

# Navigate to project
cd storyteller

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Run
python app.py
```

### Windows Setup

```bash
# Install FFmpeg (download from ffmpeg.org and add to PATH)

# Navigate to project
cd storyteller

# Create virtual environment
python -m venv venv
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run
python app.py
```

### Access

Open **http://localhost:5000** in your browser.

## Usage

1. **Add folders**: Click "Folders" dropdown → "Add Folder" → Enter path to your music
2. **Analyze**: Click "ANALYZE" to scan and analyze all tracks
3. **Browse**: Search, filter by genre, preview tracks
4. **Build set**: Choose set type, vibe, length → Adjust energy curve → Click "BUILD SET"
5. **Manual add**: Click "+" on any track to add to your set
6. **Save/Export**: Save your set for later or export as M3U

## Project Structure

```
storyteller/
├── app.py              # Flask server & API routes
├── config.py           # Settings, presets, colors
├── requirements.txt
├── analyzer/
│   ├── audio.py        # Audio feature extraction (librosa)
│   └── similarity.py   # Track matching & set building
├── database/
│   └── __init__.py     # SQLAlchemy models
├── templates/
│   └── index.html      # Frontend SPA
├── static/             # (optional CSS/JS)
└── data/
    └── storyteller.db  # SQLite database (auto-created)
```

## AI Narrative (Optional)

The "AI Narrative" checkbox enables AI-generated storytelling descriptions for your sets. This feature is **optional** — the tool works fully offline using local algorithms (librosa + scikit-learn) for track analysis and similarity matching.

## License

Proprietary — UNPREDICTABLE SOUND
