"""Lightweight Tkinter settings dialog for configuring Mtag."""

from __future__ import annotations

import tkinter as tk
from pathlib import Path
from tkinter import messagebox

from mtag.config import DEFAULT_CONFIG_PATH, Settings


def open_settings_dialog(
    settings: Settings,
    config_path: Path = DEFAULT_CONFIG_PATH,
) -> Settings:
    """Open a modal settings window and return the updated Settings (or unchanged on cancel)."""
    result = settings

    root = tk.Tk()
    root.title("Mtag Settings")
    root.resizable(False, False)
    root.configure(bg="#1e1e1e")
    root.attributes("-topmost", True)

    label_opts = {"bg": "#1e1e1e", "fg": "#f0f0f0", "font": ("Segoe UI", 10)}
    entry_opts = {
        "bg": "#2d2d2d",
        "fg": "#ffffff",
        "insertbackground": "#ffffff",
        "relief": "flat",
        "font": ("Segoe UI", 10),
    }

    frame = tk.Frame(root, bg="#1e1e1e", padx=18, pady=16)
    frame.pack(fill="both", expand=True)

    tk.Label(
        frame,
        text="Mtag Settings",
        bg="#1e1e1e",
        fg="#55ff55",
        font=("Segoe UI", 13, "bold"),
    ).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 12))

    # Nametag
    tk.Label(frame, text="Nametag:", **label_opts).grid(row=1, column=0, sticky="w", pady=4)
    nametag_var = tk.StringVar(value=settings.nametag)
    nametag_entry = tk.Entry(frame, textvariable=nametag_var, width=24, **entry_opts)
    nametag_entry.grid(row=1, column=1, sticky="ew", padx=(10, 0), pady=4)

    # Vertical offset
    tk.Label(frame, text="Height offset (px):", **label_opts).grid(
        row=2, column=0, sticky="w", pady=4
    )
    offset_var = tk.StringVar(value=str(settings.nametag_offset_y))
    tk.Entry(frame, textvariable=offset_var, width=24, **entry_opts).grid(
        row=2, column=1, sticky="ew", padx=(10, 0), pady=4
    )

    # Smoothing
    tk.Label(frame, text="Smoothing (0.05 - 1.0):", **label_opts).grid(
        row=3, column=0, sticky="w", pady=4
    )
    smoothing_var = tk.StringVar(value=str(settings.smoothing))
    tk.Entry(frame, textvariable=smoothing_var, width=24, **entry_opts).grid(
        row=3, column=1, sticky="ew", padx=(10, 0), pady=4
    )

    # Camera index
    tk.Label(frame, text="Camera index:", **label_opts).grid(row=4, column=0, sticky="w", pady=4)
    camera_var = tk.StringVar(value=str(settings.camera_index))
    tk.Entry(frame, textvariable=camera_var, width=24, **entry_opts).grid(
        row=4, column=1, sticky="ew", padx=(10, 0), pady=4
    )

    # Checkboxes
    mirror_var = tk.BooleanVar(value=settings.mirror)
    tk.Checkbutton(
        frame,
        text="Mirror webcam horizontally",
        variable=mirror_var,
        bg="#1e1e1e",
        fg="#f0f0f0",
        selectcolor="#2d2d2d",
        activebackground="#1e1e1e",
        activeforeground="#ffffff",
        font=("Segoe UI", 10),
    ).grid(row=5, column=0, columnspan=2, sticky="w", pady=(8, 2))

    debug_var = tk.BooleanVar(value=settings.show_tracking_box)
    tk.Checkbutton(
        frame,
        text="Show face-tracking bounding box",
        variable=debug_var,
        bg="#1e1e1e",
        fg="#f0f0f0",
        selectcolor="#2d2d2d",
        activebackground="#1e1e1e",
        activeforeground="#ffffff",
        font=("Segoe UI", 10),
    ).grid(row=6, column=0, columnspan=2, sticky="w", pady=(2, 12))

    def on_save() -> None:
        nonlocal result
        name = nametag_var.get().strip()
        if not name:
            messagebox.showerror("Invalid Nametag", "Nametag cannot be empty.", parent=root)
            return
        try:
            offset = int(offset_var.get().strip())
            smoothing = float(smoothing_var.get().strip())
            camera_idx = int(camera_var.get().strip())
        except ValueError:
            messagebox.showerror(
                "Invalid Number",
                "Height offset and camera index must be integers; smoothing must be a number.",
                parent=root,
            )
            return

        if not (0.05 <= smoothing <= 1.0):
            messagebox.showerror(
                "Invalid Smoothing",
                "Smoothing must be between 0.05 and 1.0.",
                parent=root,
            )
            return
        if camera_idx < 0:
            messagebox.showerror(
                "Invalid Camera Index",
                "Camera index must be 0 or greater.",
                parent=root,
            )
            return

        updated = Settings(
            nametag=name,
            camera_index=camera_idx,
            frame_width=settings.frame_width,
            frame_height=settings.frame_height,
            mirror=mirror_var.get(),
            show_tracking_box=debug_var.get(),
            nametag_offset_y=offset,
            smoothing=smoothing,
        )
        updated.save(config_path)
        result = updated
        root.destroy()

    def on_cancel() -> None:
        root.destroy()

    btn_row = tk.Frame(frame, bg="#1e1e1e")
    btn_row.grid(row=7, column=0, columnspan=2, sticky="e")

    tk.Button(
        btn_row,
        text="Cancel",
        command=on_cancel,
        bg="#3a3a3a",
        fg="#ffffff",
        activebackground="#4a4a4a",
        activeforeground="#ffffff",
        relief="flat",
        padx=14,
        pady=6,
        font=("Segoe UI", 10),
    ).pack(side="right", padx=(8, 0))

    tk.Button(
        btn_row,
        text="Save",
        command=on_save,
        bg="#3c8527",
        fg="#ffffff",
        activebackground="#4ea334",
        activeforeground="#ffffff",
        relief="flat",
        padx=16,
        pady=6,
        font=("Segoe UI", 10, "bold"),
    ).pack(side="right")

    root.bind("<Return>", lambda _event: on_save())
    root.bind("<Escape>", lambda _event: on_cancel())

    nametag_entry.focus_set()
    nametag_entry.select_range(0, tk.END)

    root.mainloop()
    return result
