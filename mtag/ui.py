"""Clean, minimal desktop app window for Mtag matching Abridge's visual style."""

from __future__ import annotations

import tkinter as tk
from typing import Callable

import cv2
import numpy as np
from PIL import Image, ImageTk

from mtag.config import Settings

FOREST_DARK = "#111513"
PAPER = "#fbfaf7"
PAPER_SOFT = "#f4f2ec"
PAPER_BORDER = "#e2dfd7"
INK = "#141413"
INK_BODY = "#3f3e3b"
INK_MUTED = "#7a7872"
ACCENT_BLUE = "#3b82f6"
ACCENT_RUST = "#c2410c"

MONO_FONT = ("Consolas", 10)
MONO_BOLD = ("Consolas", 10, "bold")
MONO_BRAND = ("Consolas", 11, "bold")
MONO_SMALL = ("Consolas", 9)


class MtagDesktopWindow:
    """Minimal, aspect-ratio-locked desktop window for Mtag with a dedicated Settings menu."""

    CHROME_W = 48
    CHROME_H = 104

    def __init__(
        self,
        settings: Settings,
        get_frame: Callable[[], tuple[np.ndarray | None, bool]],
        on_settings_changed: Callable[[Settings], None],
    ) -> None:
        self._settings = settings
        self._get_frame = get_frame
        self._on_settings_changed = on_settings_changed

        self._aspect = 16.0 / 9.0
        self._photo: ImageTk.PhotoImage | None = None
        self._resizing_lock = False
        self._last_win_size = (0, 0)
        self._settings_win: tk.Toplevel | None = None

        self.root = tk.Tk()
        self.root.title("Mtag")
        self.root.configure(bg=FOREST_DARK)

        scr_w = self.root.winfo_screenwidth()
        scr_h = self.root.winfo_screenheight()
        self.root.minsize(640 + self.CHROME_W, int(round(640 / self._aspect)) + self.CHROME_H)

        vp_w = min(1120, max(720, int(scr_w * 0.72)))
        vp_h = int(round(vp_w / self._aspect))
        if vp_h + self.CHROME_H > int(scr_h * 0.84):
            vp_h = max(400, int(scr_h * 0.84) - self.CHROME_H)
            vp_w = int(round(vp_h * self._aspect))

        win_w = vp_w + self.CHROME_W
        win_h = vp_h + self.CHROME_H
        pos_x = max(20, (scr_w - win_w) // 2)
        pos_y = max(20, (scr_h - win_h) // 2)
        self.root.geometry(f"{win_w}x{win_h}+{pos_x}+{pos_y}")
        self._last_win_size = (win_w, win_h)

        self._build_layout()
        self._bind_events()

    def _build_layout(self) -> None:
        outer = tk.Frame(self.root, bg=FOREST_DARK, padx=12, pady=12)
        outer.pack(fill="both", expand=True)

        sheet = tk.Frame(
            outer,
            bg=PAPER,
            highlightbackground=PAPER_BORDER,
            highlightthickness=1,
        )
        sheet.pack(fill="both", expand=True)

        # Clean top bar
        header = tk.Frame(sheet, bg=PAPER_SOFT, padx=14, pady=10)
        header.pack(fill="x")

        tk.Label(
            header,
            text=" MTAG ",
            bg=INK,
            fg=PAPER,
            font=MONO_BRAND,
            padx=8,
            pady=4,
        ).pack(side="left")

        self._dot_canvas = tk.Canvas(
            header,
            width=12,
            height=12,
            bg=PAPER_SOFT,
            highlightthickness=0,
        )
        self._dot_canvas.pack(side="left", padx=(14, 6))
        self._dot_id = self._dot_canvas.create_oval(2, 2, 10, 10, fill=ACCENT_RUST, outline="")

        self._status_lbl = tk.Label(
            header,
            text="WAITING",
            bg=PAPER_SOFT,
            fg=INK_MUTED,
            font=MONO_BOLD,
        )
        self._status_lbl.pack(side="left")

        self._settings_btn = self._make_mono_btn(header, "SETTINGS", self._open_settings)
        self._settings_btn.pack(side="right")

        tk.Frame(sheet, bg=PAPER_BORDER, height=1).pack(fill="x")

        # Full-bleed locked-aspect viewport
        vp_wrap = tk.Frame(sheet, bg=PAPER, padx=12, pady=12)
        vp_wrap.pack(fill="both", expand=True)

        self._canvas = tk.Canvas(
            vp_wrap,
            bg=FOREST_DARK,
            highlightbackground=PAPER_BORDER,
            highlightthickness=1,
        )
        self._canvas.pack(fill="both", expand=True)
        self._img_item = self._canvas.create_image(0, 0, anchor="center")

        self._wait_title = self._canvas.create_text(
            0,
            0,
            text="WAITING FOR CAMERA",
            fill=PAPER,
            font=("Consolas", 15, "bold"),
            anchor="center",
        )

    @staticmethod
    def _make_mono_btn(
        parent: tk.Widget,
        text: str,
        command: Callable[[], None],
        active: bool = False,
        padx: int = 12,
        pady: int = 5,
    ) -> tk.Button:
        btn = tk.Button(
            parent,
            text=text,
            command=command,
            font=MONO_BOLD,
            relief="flat",
            bd=0,
            padx=padx,
            pady=pady,
            cursor="hand2",
            highlightthickness=1,
            highlightbackground=INK,
            highlightcolor=INK,
        )
        MtagDesktopWindow._style_btn(btn, active=active)
        return btn

    @staticmethod
    def _style_btn(btn: tk.Button, active: bool) -> None:
        if active:
            btn.configure(bg=INK, fg=PAPER, activebackground=INK_BODY, activeforeground=PAPER)
        else:
            btn.configure(bg=PAPER, fg=INK, activebackground=PAPER_SOFT, activeforeground=INK)

    def _bind_events(self) -> None:
        self.root.bind("<Configure>", self._on_configure)
        self.root.bind("<KeyPress-s>", lambda _e: self._open_settings())
        self.root.bind("<KeyPress-S>", lambda _e: self._open_settings())
        self.root.bind("<KeyPress-q>", lambda _e: self.root.destroy())
        self.root.bind("<KeyPress-Q>", lambda _e: self.root.destroy())
        self.root.bind("<Escape>", lambda _e: self.root.destroy())

    def _on_configure(self, event: tk.Event) -> None:
        if event.widget is not self.root or self._resizing_lock:
            return
        w, h = event.width, event.height
        prev_w, prev_h = self._last_win_size
        if w == prev_w and h == prev_h:
            return

        if abs(w - prev_w) >= abs(h - prev_h):
            vp_w = max(320, w - self.CHROME_W)
            target_h = int(round(vp_w / self._aspect)) + self.CHROME_H
            target_w = w
        else:
            vp_h = max(180, h - self.CHROME_H)
            target_w = int(round(vp_h * self._aspect)) + self.CHROME_W
            target_h = h

        if abs(target_w - w) > 2 or abs(target_h - h) > 2:
            self._resizing_lock = True
            self._last_win_size = (target_w, target_h)
            self.root.geometry(f"{target_w}x{target_h}")
            self.root.after(20, self._release_resize_lock)
        else:
            self._last_win_size = (w, h)

    def _release_resize_lock(self) -> None:
        self._resizing_lock = False

    def _open_settings(self) -> None:
        if self._settings_win is not None and self._settings_win.winfo_exists():
            self._settings_win.lift()
            self._settings_win.focus_force()
            return

        win = tk.Toplevel(self.root)
        win.title("Mtag — Settings")
        win.configure(bg=FOREST_DARK)
        win.resizable(False, False)
        win.transient(self.root)
        self._settings_win = win

        outer = tk.Frame(win, bg=FOREST_DARK, padx=12, pady=12)
        outer.pack(fill="both", expand=True)

        sheet = tk.Frame(
            outer,
            bg=PAPER,
            highlightbackground=PAPER_BORDER,
            highlightthickness=1,
        )
        sheet.pack(fill="both", expand=True)

        header = tk.Frame(sheet, bg=PAPER_SOFT, padx=16, pady=10)
        header.pack(fill="x")
        tk.Label(header, text="SETTINGS", bg=PAPER_SOFT, fg=INK, font=MONO_BRAND).pack(side="left")
        tk.Frame(sheet, bg=PAPER_BORDER, height=1).pack(fill="x")

        body = tk.Frame(sheet, bg=PAPER, padx=18, pady=16)
        body.pack(fill="both", expand=True)

        def section_label(text: str) -> None:
            tk.Label(body, text=text, bg=PAPER, fg=INK_MUTED, font=MONO_SMALL, anchor="w").pack(
                fill="x", pady=(10, 4)
            )

        # Nametag
        section_label("NAMETAG")
        name_var = tk.StringVar(value=self._settings.nametag)
        name_entry = tk.Entry(
            body,
            textvariable=name_var,
            font=MONO_BOLD,
            bg=PAPER_SOFT,
            fg=INK,
            insertbackground=INK,
            relief="flat",
            highlightthickness=1,
            highlightbackground=INK,
            width=28,
        )
        name_entry.pack(fill="x", ipady=6)

        # Height above head
        section_label("HEIGHT ABOVE HEAD")
        height_var = tk.IntVar(value=self._settings.nametag_offset_y)
        height_scale = tk.Scale(
            body,
            from_=-30,
            to=150,
            orient="horizontal",
            variable=height_var,
            bg=PAPER,
            fg=INK,
            troughcolor=PAPER_SOFT,
            highlightthickness=0,
            font=MONO_SMALL,
            length=260,
        )
        height_scale.pack(fill="x")

        # Smoothing
        section_label("TRACKING SMOOTHING")
        smooth_var = tk.DoubleVar(value=self._settings.smoothing)
        smooth_scale = tk.Scale(
            body,
            from_=0.10,
            to=1.00,
            resolution=0.05,
            orient="horizontal",
            variable=smooth_var,
            bg=PAPER,
            fg=INK,
            troughcolor=PAPER_SOFT,
            highlightthickness=0,
            font=MONO_SMALL,
            length=260,
        )
        smooth_scale.pack(fill="x")

        # Camera device name
        section_label("CAMERA NAME (OPTIONAL, E.G. ABRIDGE WEBCAM)")
        cam_var = tk.StringVar(value=self._settings.camera_name)
        tk.Entry(
            body,
            textvariable=cam_var,
            font=MONO_FONT,
            bg=PAPER_SOFT,
            fg=INK,
            insertbackground=INK,
            relief="flat",
            highlightthickness=1,
            highlightbackground=PAPER_BORDER,
            width=28,
        ).pack(fill="x", ipady=5)

        # Options
        section_label("OPTIONS")
        opt_row = tk.Frame(body, bg=PAPER)
        opt_row.pack(fill="x", pady=(0, 12))

        mirror_state = [self._settings.mirror]
        mirror_btn = self._make_mono_btn(
            opt_row,
            "MIRROR: ON" if mirror_state[0] else "MIRROR: OFF",
            lambda: None,
            active=mirror_state[0],
        )

        def toggle_mirror() -> None:
            mirror_state[0] = not mirror_state[0]
            mirror_btn.configure(text="MIRROR: ON" if mirror_state[0] else "MIRROR: OFF")
            self._style_btn(mirror_btn, active=mirror_state[0])
            apply_now()

        mirror_btn.configure(command=toggle_mirror)
        mirror_btn.pack(side="left")

        def apply_now(*_args) -> None:
            name = name_var.get().strip() or self._settings.nametag
            self._settings = Settings(
                nametag=name,
                camera_index=self._settings.camera_index,
                camera_name=cam_var.get().strip(),
                frame_width=self._settings.frame_width,
                frame_height=self._settings.frame_height,
                mirror=mirror_state[0],
                show_tracking_box=False,
                nametag_offset_y=int(height_var.get()),
                smoothing=float(smooth_var.get()),
            )
            self._on_settings_changed(self._settings)

        height_var.trace_add("write", apply_now)
        smooth_var.trace_add("write", apply_now)

        btn_row = tk.Frame(body, bg=PAPER)
        btn_row.pack(fill="x", pady=(6, 0))

        def on_done() -> None:
            apply_now()
            win.destroy()

        self._make_mono_btn(btn_row, "DONE", on_done, active=True, padx=18, pady=6).pack(side="right")
        win.bind("<Return>", lambda _e: on_done())
        win.bind("<Escape>", lambda _e: win.destroy())
        name_entry.focus_set()

    def _tick(self) -> None:
        frame, connected = self._get_frame()
        cw = max(2, self._canvas.winfo_width())
        ch = max(2, self._canvas.winfo_height())

        if connected and frame is not None:
            fh, fw = frame.shape[:2]
            self._dot_canvas.itemconfigure(self._dot_id, fill=ACCENT_BLUE)
            self._status_lbl.configure(text="LIVE", fg=INK)

            scale = min(cw / float(fw), ch / float(fh))
            disp_w = max(1, int(round(fw * scale)))
            disp_h = max(1, int(round(fh * scale)))

            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            if disp_w != fw or disp_h != fh:
                rgb = cv2.resize(rgb, (disp_w, disp_h), interpolation=cv2.INTER_AREA)

            self._photo = ImageTk.PhotoImage(Image.fromarray(rgb))
            self._canvas.itemconfigure(self._img_item, image=self._photo, state="normal")
            self._canvas.coords(self._img_item, cw // 2, ch // 2)
            self._canvas.itemconfigure(self._wait_title, state="hidden")
        else:
            self._dot_canvas.itemconfigure(self._dot_id, fill=ACCENT_RUST)
            self._status_lbl.configure(text="WAITING", fg=INK_MUTED)
            self._canvas.itemconfigure(self._img_item, state="hidden")
            self._canvas.itemconfigure(self._wait_title, state="normal")
            self._canvas.coords(self._wait_title, cw // 2, ch // 2)

        self.root.after(30, self._tick)

    def run(self) -> None:
        self.root.after(30, self._tick)
        self.root.mainloop()
