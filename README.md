# Mtag

Floating Minecraft-style nametag overlay for webcam footage, built for streamers and YouTubers using Python and OpenCV.

## Build 1 Features

- Live webcam capture with real-time OpenCV YuNet (`FaceDetectorYN`) face tracking + EMA smoothing
- Floating Minecraft-style nametag anchored above your head
- Configurable settings persisted in `config.json` and editable live via the built-in Settings window (`S`)

## Quick Start

```powershell
# 1. Create and activate a virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run Mtag
python main.py
```

Optional CLI flags:

```powershell
python main.py --name "itsF4LCON"
python main.py --camera 1
python main.py --settings
```

## Controls

| Key | Action |
| --- | --- |
| `S` | Open Settings (change nametag, offset, smoothing, camera) |
| `D` | Toggle face-tracking bounding box |
| `M` | Toggle horizontal mirror |
| `Q` / `Esc` | Quit |

## Roadmap

- Custom Minecraft pixel font rendering (`.ttf` via Pillow)
- Virtual webcam output (`pyvirtualcam`) for direct OBS / Discord integration
- Upgraded face/head landmark tracking for sharper side-profile stability
- One-click desktop installer (PyInstaller)
