"""CLI entry point for Mtag."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from mtag.app import run_app
from mtag.config import DEFAULT_CONFIG_PATH, Settings
from mtag.settings_ui import open_settings_dialog


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="mtag",
        description="Floating Minecraft nametag overlay for webcam footage.",
    )
    parser.add_argument(
        "--name",
        type=str,
        default=None,
        help="Override the configured nametag and save it to settings.",
    )
    parser.add_argument(
        "--camera",
        type=int,
        default=None,
        help="Webcam device index (default: from config.json).",
    )
    parser.add_argument(
        "--device",
        type=str,
        default=None,
        help="DirectShow camera name on Windows (e.g. 'Abridge Webcam').",
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=DEFAULT_CONFIG_PATH,
        help="Path to settings JSON file.",
    )
    parser.add_argument(
        "--settings",
        action="store_true",
        help="Open the settings window before starting the webcam.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    settings = Settings.load(args.config)

    changed = False
    if args.name is not None and args.name.strip():
        settings.nametag = args.name.strip()
        changed = True
    if args.camera is not None and args.camera >= 0:
        settings.camera_index = args.camera
        changed = True
    if args.device is not None:
        settings.camera_name = args.device.strip()
        changed = True
    if changed:
        settings.save(args.config)

    if args.settings:
        settings = open_settings_dialog(settings, config_path=args.config)

    return run_app(settings, config_path=args.config)


if __name__ == "__main__":
    sys.exit(main())
