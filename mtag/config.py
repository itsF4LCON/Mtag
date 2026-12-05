"""Configuration management for Mtag."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

DEFAULT_CONFIG_PATH = Path(__file__).resolve().parent.parent / "config.json"


@dataclass
class Settings:
    """User-configurable settings for Mtag."""

    nametag: str = "Steve"
    camera_index: int = 0
    camera_name: str = ""
    frame_width: int = 1280
    frame_height: int = 720
    mirror: bool = True
    show_tracking_box: bool = False
    nametag_offset_y: int = 25
    smoothing: float = 0.35

    @classmethod
    def load(cls, path: Path | str = DEFAULT_CONFIG_PATH) -> Settings:
        """Load settings from JSON, creating defaults if the file is missing."""
        config_path = Path(path)
        if not config_path.exists():
            settings = cls()
            settings.save(config_path)
            return settings

        try:
            raw = json.loads(config_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return cls()

        defaults = asdict(cls())
        merged = {key: raw.get(key, default) for key, default in defaults.items()}

        # Clamp/validate numeric ranges so corrupted configs stay safe.
        merged["nametag"] = str(merged["nametag"]).strip() or defaults["nametag"]
        merged["camera_index"] = max(0, int(merged["camera_index"]))
        merged["camera_name"] = str(merged["camera_name"]).strip()
        merged["frame_width"] = max(320, int(merged["frame_width"]))
        merged["frame_height"] = max(240, int(merged["frame_height"]))
        merged["mirror"] = bool(merged["mirror"])
        merged["show_tracking_box"] = bool(merged["show_tracking_box"])
        merged["nametag_offset_y"] = int(merged["nametag_offset_y"])
        merged["smoothing"] = min(1.0, max(0.05, float(merged["smoothing"])))
        return cls(**merged)

    def save(self, path: Path | str = DEFAULT_CONFIG_PATH) -> None:
        """Persist settings to JSON."""
        config_path = Path(path)
        config_path.parent.mkdir(parents=True, exist_ok=True)
        config_path.write_text(
            json.dumps(asdict(self), indent=2) + "\n",
            encoding="utf-8",
        )
