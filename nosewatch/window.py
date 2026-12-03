"""Window with live view, settings and statistics."""

import logging
import time
import tkinter as tk
from dataclasses import replace
from datetime import date
from pathlib import Path
from tkinter import filedialog, ttk

from . import sound
from .calibration import CalibrationError, calibrate
from .monitor import State
from .seat import mask
from .storage import LIMITS, save_settings

PREPARE_S = 3.0
CAPTURE_S = 4.0
PREVIEW = (480, 360)
STATE_TEXT = {
    State.ACTIVE: "Active",
    State.ALARM: "Alarm: close your mouth and breathe through your nose!",
    State.PAUSED: "Paused",
    State.BLIND: "Can't see you (no face, turned away or camera busy)",
}
PHASES = (("prepare", PREPARE_S, "Get ready: keep your mouth CLOSED"), ("capture", CAPTURE_S, "Recording: mouth closed"),
          ("prepare", PREPARE_S, "Get ready: OPEN your mouth LOOSELY"),
          ("capture", CAPTURE_S, "Recording: mouth loosely open"))
SEAT_PHASES = (("prepare", 1.0, "Sit the way you usually do"), ("capture", 3.0, "Capturing your seat"))
SEAT_HINT = "Please click “Recapture seat” so that only your face is tracked."


def format_duration(seconds: float) -> str:
    seconds = int(seconds)
    if seconds >= 3600:
        return f"{seconds // 3600} h {seconds % 3600 // 60:02d} min"
    return f"{seconds // 60} min {seconds % 60:02d} s"


class Window:
    def __init__(self, root: tk.Tk, engine, stats, settings, settings_path: Path, player,
                 clock=time.monotonic):
        self.root, self.engine, self.stats, self.settings = root, engine, stats, settings
        self._path, self._player, self._clock = settings_path, player, clock
        self._phase = None
        self._phases = PHASES
        self._phase_end = 0.0
        self._captures, self._seats = [], []
        self._photo = None

        root.title("Nosewatch")
        root.protocol("WM_DELETE_WINDOW", root.withdraw)
        tabs = ttk.Notebook(root)
        tabs.pack(fill="both", expand=True)
        self._build_live(self._tab(tabs, "Live"))
        self._build_settings(self._tab(tabs, "Settings"))
        self._build_stats(self._tab(tabs, "Statistics"))
        tabs.bind("<<NotebookTabChanged>>", lambda e: self.refresh_stats())
        self.refresh_stats()

    def _tab(self, tabs, title):
        frame = ttk.Frame(tabs, padding=12)
        tabs.add(frame, text=title)
        return frame

    def show(self) -> None:
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()
        self.refresh_stats()

    # Live
    def _build_live(self, frame):
        holder = tk.Frame(frame, width=PREVIEW[0], height=PREVIEW[1], bg="black")
        holder.pack()
        holder.pack_propagate(False)
        self._preview = tk.Label(holder, bg="black", fg="white")
        self._preview.pack(expand=True)
        self.state_text = tk.StringVar(self.root)
        self.mouth_text = tk.StringVar(self.root)
        self.message = tk.StringVar(self.root)
        if self.settings.open_ref is None:
            self.message.set("Welcome! Please calibrate first so the app gets to know your mouth.")
        elif self.settings.seat is None:
            self.message.set(SEAT_HINT)
        ttk.Label(frame, textvariable=self.state_text, font=("Segoe UI", 12, "bold")).pack(pady=(8, 0))
        ttk.Label(frame, textvariable=self.mouth_text).pack()
        buttons = ttk.Frame(frame)
        buttons.pack(pady=6)
        self._calibrate_button = ttk.Button(buttons, text="Calibrate", command=self.start_calibration)
        self._calibrate_button.pack(side="left")
        self._seat_button = ttk.Button(buttons, text="Recapture seat", command=self.start_seat_capture)
        self._seat_button.pack(side="left", padx=6)
        ttk.Label(frame, textvariable=self.message, wraplength=PREVIEW[0], justify="center").pack()

    def start_calibration(self) -> None:
        self._start_flow(PHASES)

    def start_seat_capture(self) -> None:
        self._start_flow(SEAT_PHASES)

    def _start_flow(self, phases):
        if self._phase is not None:
            return
        self.engine.resume()
        self._phases, self._captures, self._seats = phases, [], []
        self._set_buttons("disabled")
        self._enter_phase(0)

    def _set_buttons(self, state):
        for button in (self._calibrate_button, self._seat_button):
            button.state([state])

    def _enter_phase(self, index):
        self._phase = index
        kind, duration, _ = self._phases[index]
        self._phase_end = self._clock() + duration
        if kind == "capture":
            self.engine.begin_capture()

    def _advance_calibration(self):
        if self._phase is None:
            return
        kind, _, text = self._phases[self._phase]
        left = self._phase_end - self._clock()
        if left > 0:
            self.message.set(f"{text} … {int(left) + 1}")
            return
        if kind == "capture":
            self._captures.append(self.engine.end_capture())
            self._seats.append(self.engine.captured_seat())
        if self._phase + 1 < len(self._phases):
            self._enter_phase(self._phase + 1)
        else:
            self._phase = None
            self._set_buttons("!disabled")
            if self._phases is SEAT_PHASES:
                self._finish_seat()
            else:
                self._finish_calibration()

    def _finish_seat(self):
        seat = self._seats[0]
        if seat is None:
            self.message.set("Your face was not visible. The old seat is kept; please try again.")
            self.show()
            return
        self.settings.set_seat(seat)
        self._persist("Seat saved.")

    def _finish_calibration(self):
        try:
            result = calibrate(*self._captures)
        except CalibrationError as error:
            self.message.set(str(error))
            return
        self.settings.closed_ref, self.settings.open_ref = result.closed_ref, result.open_ref
        if self._seats[0] is not None:
            self.settings.set_seat(self._seats[0])
        self._persist("Calibration saved.")

    def _persist(self, success):
        self.engine.apply_settings(replace(self.settings))
        try:
            save_settings(self._path, self.settings)
            self.message.set(success)
            self.saved_text.set(success)
        except OSError:
            logging.exception("Settings not saved")
            self.message.set("The settings could not be saved.")
            self.saved_text.set(self.message.get())

    def refresh(self) -> None:
        """Called regularly by the main program."""
        self._advance_calibration()
        status = self.engine.status()
        self.engine.set_watching(self.root.state() in ("normal", "zoomed"))
        if status.resting:
            unseen = ", saw nothing last time" if status.state is State.BLIND else ""
            self.state_text.set(f"Power-saving break (camera off){unseen}")
        else:
            self.state_text.set(STATE_TEXT[status.state])
        if status.openness is None:
            self.mouth_text.set("")
        else:
            mouth = "open" if status.mouth_open else "closed"
            self.mouth_text.set(f"Mouth {mouth}  (value {status.openness:.2f})")
        if self.root.state() != "withdrawn":
            self._show_frame(status)

    def preview_frame(self, status):
        """Black outside my seat; everything is visible only while capturing."""
        seat = self.settings.seat
        if seat is None or self._phase is not None:
            return status.frame
        return mask(status.frame, seat)

    def _show_frame(self, status):
        if status.frame is None:
            self._photo = None
            self._preview.configure(image="", text="Power-saving break" if status.resting else "No camera image")
            return
        from PIL import Image, ImageTk

        image = Image.fromarray(self.preview_frame(status)[:, ::-1, ::-1].copy())  # mirrored, BGR → RGB
        image.thumbnail(PREVIEW)
        self._photo = ImageTk.PhotoImage(image, master=self.root)
        self._preview.configure(image=self._photo, text="")

    # Settings
    def _build_settings(self, frame):
        s = self.settings
        self.delay = tk.StringVar(self.root, f"{s.delay_s:g}")
        self.repeat = tk.StringVar(self.root, f"{s.repeat_s:g}")
        self.volume = tk.IntVar(self.root, round(s.volume * 100))
        self._sound_path = s.sound_path
        self.sound_text = tk.StringVar(self.root)
        self.saved_text = tk.StringVar(self.root)
        self._update_sound_text()

        for row, (label, variable, name) in enumerate((("Alarm after (seconds)", self.delay, "delay_s"),
                                                       ("Repeat every (seconds)", self.repeat, "repeat_s"))):
            ttk.Label(frame, text=label).grid(row=row, column=0, sticky="w", pady=4)
            low, high = LIMITS[name]
            ttk.Spinbox(frame, from_=low, to=high, textvariable=variable, width=8).grid(row=row, column=1, sticky="w")
        ttk.Label(frame, text="Volume").grid(row=2, column=0, sticky="w", pady=4)
        tk.Scale(frame, from_=0, to=100, orient="horizontal", variable=self.volume, length=220).grid(
            row=2, column=1, sticky="w")
        ttk.Label(frame, textvariable=self.sound_text, wraplength=440).grid(
            row=3, column=0, columnspan=2, sticky="w", pady=4)
        buttons = ttk.Frame(frame)
        buttons.grid(row=4, column=0, columnspan=2, sticky="w", pady=4)
        ttk.Button(buttons, text="Choose sound file", command=self._choose_sound).pack(side="left")
        ttk.Button(buttons, text="Reset", command=self._reset_sound).pack(side="left", padx=6)
        ttk.Button(buttons, text="Test sound", command=self._test_sound).pack(side="left")
        self.laptop = tk.BooleanVar(self.root, s.laptop_mode)
        self.rest = tk.StringVar(self.root, f"{s.rest_s:g}")
        ttk.Checkbutton(frame, text="Laptop mode (saves power, red frame instead of sound)", variable=self.laptop).grid(
            row=5, column=0, columnspan=2, sticky="w", pady=(12, 4))
        ttk.Label(frame, text="Camera break (seconds)").grid(row=6, column=0, sticky="w", pady=4)
        low, high = LIMITS["rest_s"]
        ttk.Spinbox(frame, from_=low, to=high, textvariable=self.rest, width=8).grid(row=6, column=1, sticky="w")
        ttk.Button(frame, text="Save", command=self.save_form).grid(row=7, column=0, sticky="w", pady=(12, 4))
        ttk.Label(frame, textvariable=self.saved_text).grid(row=8, column=0, columnspan=2, sticky="w")

    def _update_sound_text(self):
        name = Path(self._sound_path).name if self._sound_path else "built-in tone"
        self.sound_text.set(f"Sound: {name} (own files: 16-bit WAV)")

    def _choose_sound(self):
        path = filedialog.askopenfilename(parent=self.root, filetypes=[("WAV files", "*.wav")])
        if path:
            self._sound_path = path
            self._update_sound_text()

    def _reset_sound(self):
        self._sound_path = None
        self._update_sound_text()

    def _test_sound(self):
        self._player.play(sound.load_alarm(self._sound_path, self.volume.get() / 100))

    def _number(self, variable, name):
        low, high = LIMITS[name]
        try:
            value = float(variable.get().replace(",", "."))
            if value != value:
                raise ValueError
        except ValueError:
            value = getattr(self.settings, name)
        value = min(max(value, low), high)
        variable.set(f"{value:g}")
        return value

    def save_form(self) -> None:
        self.settings.delay_s = self._number(self.delay, "delay_s")
        self.settings.repeat_s = self._number(self.repeat, "repeat_s")
        self.settings.volume = self.volume.get() / 100
        self.settings.sound_path = self._sound_path
        self.settings.laptop_mode = bool(self.laptop.get())
        self.settings.rest_s = self._number(self.rest, "rest_s")
        self._persist("Settings saved.")

    # Statistics
    def _build_stats(self, frame):
        self.today_text = tk.StringVar(self.root)
        ttk.Label(frame, textvariable=self.today_text, justify="left").pack(anchor="w")
        ttk.Label(frame, text="Share of “mouth open”, last 30 days (today on the right)").pack(anchor="w", pady=(10, 2))
        self._chart = tk.Canvas(frame, width=PREVIEW[0], height=130, bg="white", highlightthickness=0)
        self._chart.pack()
        columns = ("date", "time", "alarms", "open", "share")
        self._table = ttk.Treeview(frame, columns=columns, show="headings", height=7)
        for column, title in zip(columns, ("Date", "Monitored", "Alarms", "Mouth open", "Share")):
            self._table.heading(column, text=title)
            self._table.column(column, width=PREVIEW[0] // len(columns), anchor="center")
        self._table.pack(pady=(8, 0))

    def refresh_stats(self) -> None:
        days = self.stats.last_days(date.today(), 30)
        today = days[-1]
        self.today_text.set(
            f"Today: {format_duration(today.monitored_s)} monitored, {today.alarms} alarms\n"
            f"Mouth open: {format_duration(today.open_s)} ({today.share * 100:.0f} %)")
        self._chart.delete("all")
        top = max(max(d.share for d in days), 0.05)
        slot = PREVIEW[0] / len(days)
        for i, day in enumerate(days):
            if day.share > 0:
                self._chart.create_rectangle(i * slot + 2, 125 - 105 * day.share / top, (i + 1) * slot - 2, 125,
                                             fill="#3b82c4", width=0)
        self._chart.create_line(0, 125, PREVIEW[0], 125, fill="#888888")
        self._chart.create_text(4, 10, anchor="w", text=f"top = {top * 100:.0f} %", fill="#555555")
        self._table.delete(*self._table.get_children())
        for day in reversed(days):
            if day.monitored_s > 0:
                self._table.insert("", "end", values=(
                    day.date.strftime("%d %b"), format_duration(day.monitored_s), day.alarms,
                    format_duration(day.open_s), f"{day.share * 100:.0f} %"))
