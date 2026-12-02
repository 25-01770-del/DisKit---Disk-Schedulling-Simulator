import ctypes
import math
import random
import time
import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk


# ==================================================================
# CONSTANTS
# ==================================================================

# ---------------------------------------------------------------- palette
# Dark "terminal / hacker console" theme with neon green as the main accent.
BACKGROUND = "#060a0f"
CHROME = "#0a1017"          # title bars and status bar
SURFACE = "#0d141c"
SURFACE_LIGHT = "#121c27"
SURFACE_HOVER = "#192735"
CHART_BG = "#0a1118"
BORDER = "#1d2d3c"
BORDER_STRONG = "#2f4a5f"
TEXT = "#e6f1ee"
LABEL = "#b4c6c4"
MUTED = "#7f94a0"
FAINT = "#3c4f5c"
GREEN = "#39ff88"
GREEN_HOVER = "#78ffae"
GREEN_PRESS = "#22c76a"
GREEN_DIM = "#1b7f4a"
GREEN_DEEP = "#0f2e20"
CYAN = "#2de2ff"
AMBER = "#ffb02e"
DANGER = "#ff4d6d"

# Font families are resolved at start-up (see DiskSchedulingApp._init_fonts).
MONO = "Courier New"
UI = "Arial"

MONO_CANDIDATES = ("JetBrains Mono", "Cascadia Mono", "Cascadia Code", "Consolas",
                   "SF Mono", "Menlo", "DejaVu Sans Mono", "Liberation Mono", "Courier New")
UI_CANDIDATES = ("Segoe UI", "SF Pro Text", "Helvetica Neue", "Ubuntu", "DejaVu Sans", "Arial")


def mono(size, weight="normal"):
    return (MONO, size, weight)


def ui(size, weight="normal"):
    return (UI, size, weight)


DEFAULTS = {
    "head": "333",
    "max": "999",
    "requests": "7, 69, 222, 777, 999, 100, 15, 444, 35, 857, 667",
}

ALGORITHM_NOTES = {
    "FCFS": "Serves requests in the order they arrive.",
    "SSTF": "Always jumps to the nearest pending request.",
    "SCAN": "Sweeps to the disk edge, then reverses direction.",
}


def blend(c1, c2, t):
    """Linear blend between two #rrggbb colours (t=0 -> c1, t=1 -> c2)."""
    a = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(a, b))


# Button colour schemes ------------------------------------------------------
BTN_GHOST = dict(
    bg=SURFACE_LIGHT, hover_bg=SURFACE_HOVER, press_bg=BORDER,
    fg=LABEL, hover_fg=TEXT,
    border=BORDER, hover_border=GREEN_DIM,
    dis_bg=SURFACE, dis_fg=FAINT, dis_border=BORDER,
)
BTN_PRIMARY = dict(
    bg=GREEN, hover_bg=GREEN_HOVER, press_bg=GREEN_PRESS,
    fg="#04140b", hover_fg="#04140b",
    border=GREEN, hover_border="#d6ffe6", glow="#d6ffe6",
    dis_bg=SURFACE, dis_fg=FAINT, dis_border=BORDER,
)
BTN_CYAN = dict(
    bg=SURFACE, hover_bg="#0e2f38", press_bg="#0a222a",
    fg=CYAN, hover_fg="#b8f4ff",
    border="#1a5f6b", hover_border=CYAN,
    dis_bg=SURFACE, dis_fg=FAINT, dis_border=BORDER,
)
BTN_SELECTED = dict(
    bg=GREEN_DEEP, hover_bg="#143d2a", press_bg="#0b2619",
    fg=GREEN, hover_fg=GREEN_HOVER,
    border=GREEN_DIM, hover_border=GREEN,
    dis_bg="#0b1a14", dis_fg=GREEN_DIM, dis_border=BORDER,
)


# ==================================================================
# ALGORITHMS
# ==================================================================


def fcfs(head, requests):
    """FCFS - serves requests in the order they arrive."""
    return list(requests)


def sstf(head, requests):
    """SSTF - always jumps to the nearest pending request."""
    remaining = list(requests)
    sequence = []
    current = head
    while remaining:
        closest = min(range(len(remaining)), key=lambda i: abs(remaining[i] - current))
        current = remaining.pop(closest)
        sequence.append(current)
    return sequence


def scan(head, requests, max_cylinder, direction):
    """SCAN - sweeps to the disk edge, then reverses direction."""
    if direction == "Toward higher cylinders":
        forward = sorted(cylinder for cylinder in requests if cylinder >= head)
        reverse = sorted((cylinder for cylinder in requests if cylinder < head), reverse=True)
        sequence = forward
        if (sequence[-1] if sequence else head) != max_cylinder:
            sequence.append(max_cylinder)
        sequence.extend(reverse)
    else:
        forward = sorted((cylinder for cylinder in requests if cylinder <= head), reverse=True)
        reverse = sorted(cylinder for cylinder in requests if cylinder > head)
        sequence = forward
        if (sequence[-1] if sequence else head) != 0:
            sequence.append(0)
        sequence.extend(reverse)
    return sequence


def calculate_schedule(algorithm, head, requests, max_cylinder, direction):
    """Return the head's movement sequence and total seek distance."""
    if algorithm == "FCFS":
        sequence = fcfs(head, requests)
    elif algorithm == "SSTF":
        sequence = sstf(head, requests)
    elif algorithm == "SCAN":
        sequence = scan(head, requests, max_cylinder, direction)
    else:
        raise ValueError("Choose FCFS, SSTF, or SCAN.")

    movement = [head] + sequence
    distance = sum(abs(movement[i] - movement[i - 1]) for i in range(1, len(movement)))
    return sequence, distance


# ==================================================================
# VALIDATION
# ==================================================================


class InputError(ValueError):
    """Validation error that remembers which field caused it."""

    def __init__(self, message, widget=None):
        super().__init__(message)
        self.widget = widget


# ==================================================================
# WIDGETS
# ==================================================================


class GlowButton(tk.Label):
    """Interactive button: colour fade on hover, press feedback, optional idle glow."""

    FADE_STEPS = 6
    FADE_MS = 14

    def __init__(self, parent, text, command=None, font=None, padx=14, pady=8,
                 colors=None, state="normal", breathe=False, border_width=1, **kwargs):
        super().__init__(
            parent, text=text, font=font, padx=padx, pady=pady, bd=0, relief="flat",
            highlightthickness=border_width, **kwargs
        )
        self._gb_colors = dict(BTN_GHOST)
        self._gb_colors.update(colors or {})
        self._gb_command = command
        self._gb_state = "normal"
        self._gb_hover = False
        self._gb_pressed = False
        self._gb_fade = None
        self._gb_cur = {}
        self._gb_breathe = breathe

        self._gb_paint(self._gb_target())
        self.bind("<Enter>", self._gb_enter)
        self.bind("<Leave>", self._gb_leave)
        self.bind("<ButtonPress-1>", self._gb_press)
        self.bind("<ButtonRelease-1>", self._gb_release)
        self.configure(state=state)
        if breathe:
            self._gb_breathe_tick()

    # tkinter compatibility: keep configure()/cget() working for "state" and "command"
    def configure(self, cnf=None, **kw):
        if "state" in kw:
            self._gb_set_state(kw.pop("state"))
        if "command" in kw:
            self._gb_command = kw.pop("command")
        if cnf or kw:
            return super().configure(cnf, **kw)
        return None

    config = configure

    def cget(self, key):
        if key == "state":
            return self._gb_state
        return super().cget(key)

    def invoke(self):
        if self._gb_state == "normal" and self._gb_command:
            self._gb_command()

    def restyle(self, colors):
        self._gb_colors.update(colors)
        self._gb_fade_to(self._gb_target(), 4)

    # ---- internals
    def _gb_target(self):
        c = self._gb_colors
        if self._gb_state == "disabled":
            return dict(bg=c["dis_bg"], fg=c["dis_fg"], border=c["dis_border"])
        if self._gb_pressed:
            return dict(bg=c["press_bg"], fg=c["hover_fg"], border=c["hover_border"])
        if self._gb_hover:
            return dict(bg=c["hover_bg"], fg=c["hover_fg"], border=c["hover_border"])
        return dict(bg=c["bg"], fg=c["fg"], border=c["border"])

    def _gb_paint(self, colors):
        self._gb_cur = dict(colors)
        tk.Label.configure(
            self,
            bg=colors["bg"], fg=colors["fg"], activebackground=colors["bg"],
            highlightbackground=colors["border"], highlightcolor=colors["border"],
        )

    def _gb_fade_to(self, target, steps=None):
        if self._gb_fade:
            self.after_cancel(self._gb_fade)
            self._gb_fade = None
        steps = self.FADE_STEPS if steps is None else steps
        start = dict(self._gb_cur) if self._gb_cur else dict(target)
        if steps <= 0:
            self._gb_paint(target)
            return

        def step(i):
            t = i / steps
            self._gb_paint({key: blend(start[key], target[key], t) for key in target})
            self._gb_fade = self.after(self.FADE_MS, step, i + 1) if i < steps else None

        step(1)

    def _gb_set_state(self, state):
        self._gb_state = "disabled" if str(state) == "disabled" else "normal"
        if self._gb_state == "disabled":
            self._gb_hover = self._gb_pressed = False
        tk.Label.configure(self, cursor="arrow" if self._gb_state == "disabled" else "hand2")
        self._gb_fade_to(self._gb_target(), 3)

    def _gb_enter(self, _event):
        self._gb_hover = True
        if self._gb_state == "normal":
            self._gb_fade_to(self._gb_target())

    def _gb_leave(self, _event):
        self._gb_hover = False
        self._gb_pressed = False
        if self._gb_state == "normal":
            self._gb_fade_to(self._gb_target())

    def _gb_press(self, _event):
        if self._gb_state == "normal":
            self._gb_pressed = True
            self._gb_fade_to(self._gb_target(), 2)

    def _gb_release(self, event):
        was_pressed = self._gb_pressed
        self._gb_pressed = False
        if self._gb_state != "normal":
            return
        self._gb_fade_to(self._gb_target(), 3)
        inside = 0 <= event.x < self.winfo_width() and 0 <= event.y < self.winfo_height()
        if was_pressed and inside and self._gb_command:
            self._gb_command()

    def _gb_breathe_tick(self):
        if not self.winfo_exists():
            return
        idle = self._gb_state == "normal" and not (self._gb_hover or self._gb_pressed or self._gb_fade)
        if idle:
            phase = (math.sin(time.time() * 2.4) + 1) / 2
            glow = blend(self._gb_colors["border"], self._gb_colors.get("glow", GREEN_HOVER), phase)
            self._gb_cur["border"] = glow
            tk.Label.configure(self, highlightbackground=glow, highlightcolor=glow)
        self.after(50, self._gb_breathe_tick)


class Segmented(tk.Frame):
    """Row of toggle buttons (a radio group) that replaces dropdowns."""

    def __init__(self, parent, options, value, command=None, font=None, padx=10, pady=8,
                 bg=SURFACE, base_bg=SURFACE_LIGHT):
        super().__init__(parent, bg=bg)
        self._choices = list(options)
        self._value = value
        self._command = command
        self._enabled = True
        self._off_colors = dict(BTN_GHOST, bg=base_bg)
        self._buttons = {}
        for index, (key, label) in enumerate(self._choices):
            self.grid_columnconfigure(index, weight=1, uniform="seg")
            button = GlowButton(
                self, label, command=lambda k=key: self._choose(k),
                font=font, padx=padx, pady=pady, colors=self._off_colors,
            )
            button.grid(row=0, column=index, sticky="ew", padx=(0 if index == 0 else 3, 0))
            self._buttons[key] = button
        self._restyle()

    def get(self):
        return self._value

    def set(self, value):
        self._value = value
        self._restyle()

    def set_enabled(self, enabled):
        self._enabled = enabled
        for button in self._buttons.values():
            button.configure(state="normal" if enabled else "disabled")

    def _choose(self, key):
        self.set(key)
        if self._command:
            self._command(key)

    def _restyle(self):
        for key, button in self._buttons.items():
            button.restyle(BTN_SELECTED if key == self._value else self._off_colors)


class Toast(tk.Frame):
    """Non-blocking message that slides in over the window instead of a modal dialog."""

    HIDDEN_Y = -140
    SHOWN_Y = 20

    def __init__(self, root):
        super().__init__(
            root,
            bg=SURFACE_LIGHT,
            highlightthickness=1,
            highlightbackground=BORDER_STRONG,
        )
        self._y = self.HIDDEN_Y
        self._hide_job = None
        self._anim_job = None

        self.accent = tk.Frame(self, width=4, bg=DANGER)
        self.accent.pack(side="left", fill="y")

        close = tk.Label(
            self, text="✕", font=mono(10, "bold"), fg=MUTED, bg=SURFACE_LIGHT,
            cursor="hand2", padx=12,
        )
        close.pack(side="right", fill="y")
        close.bind("<Button-1>", lambda _event: self.hide())
        close.bind("<Enter>", lambda _event: close.configure(fg=TEXT))
        close.bind("<Leave>", lambda _event: close.configure(fg=MUTED))

        text_frame = tk.Frame(self, bg=SURFACE_LIGHT)
        text_frame.pack(side="left", fill="both", expand=True, padx=(14, 4), pady=11)
        self.title = tk.Label(
            text_frame, font=mono(10, "bold"), fg=TEXT, bg=SURFACE_LIGHT, anchor="w"
        )
        self.title.pack(fill="x")
        self.message = tk.Label(
            text_frame, font=ui(9), fg=LABEL, bg=SURFACE_LIGHT,
            anchor="w", justify="left", wraplength=380,
        )
        self.message.pack(fill="x", pady=(3, 0))

    def show(self, title, message, color=DANGER, duration=5000):
        self.accent.configure(bg=color)
        self.title.configure(text=f"[!] {title.upper()}", fg=color)
        self.message.configure(text=message)
        if self._hide_job:
            self.after_cancel(self._hide_job)
        if not self.winfo_ismapped():
            self._y = self.HIDDEN_Y
        self.place(relx=0.5, y=round(self._y), anchor="n")
        self.lift()
        self._slide_to(self.SHOWN_Y)
        self._hide_job = self.after(duration, self.hide)

    def hide(self):
        if self._hide_job:
            self.after_cancel(self._hide_job)
            self._hide_job = None
        if self.winfo_ismapped():
            self._slide_to(self.HIDDEN_Y, done=self.place_forget)

    def _slide_to(self, target, done=None):
        if self._anim_job:
            self.after_cancel(self._anim_job)
            self._anim_job = None

        def step():
            remaining = target - self._y
            if abs(remaining) < 2:
                self._y = target
                self.place_configure(y=round(self._y))
                self._anim_job = None
                if done:
                    done()
                return
            self._y += remaining * 0.35
            self.place_configure(y=round(self._y))
            self._anim_job = self.after(16, step)

        step()


# ==================================================================
# APPLICATION
# ==================================================================


class DiskSchedulingApp:
    PLAY_DELAY_MS = 650

    # ==================================================================
    # SETUP  (init, fonts, ttk styles)
    # ==================================================================

    def __init__(self, root):
        self.root = root
        self.root.title("Diskit - Disk Scheduling Simulator")
        self.root.geometry("1240x860")
        self.root.minsize(1040, 780)
        self.root.configure(bg=BACKGROUND)

        self.head = None
        self.max_cylinder = None
        self.sequence = []
        self.current_step = 0
        self._chart_points = []
        self._play_job = None
        self._reveal_job = None
        self._revealed = None   # None = whole path visible; int = last visible point index
        self._pulse_xy = None
        self._spin_angle = 0
        self._spin_speed = 3.0
        self._type_jobs = {}
        self._tweens = {}
        self._cursor_labels = []
        self._cursor_on = True
        self._hex_bytes = [random.randint(0, 255) for _ in range(12)]

        self._init_fonts()
        self._configure_styles()
        self._build_interface()
        self.toast = Toast(self.root)

        self.root.bind("<Return>", lambda _event: self._key_action(self.run_simulation, allow_entry=True))
        self.root.bind("<Left>", lambda _event: self._key_action(self.previous_step))
        self.root.bind("<Right>", lambda _event: self._key_action(self.next_step))
        self.root.bind("<space>", lambda _event: self._key_action(self.toggle_play))

        self._typewriter(self.brand_label, "Diskit", delay=95)
        self._log("ready. configure the disk, then press ENTER to run the simulation.")
        self._spin_tick()
        self._pulse_tick()
        self._blink_tick()
        self._clock_tick()
        self._hex_tick()

    def _init_fonts(self):
        global MONO, UI
        available = set(tkfont.families(self.root))
        MONO = next((name for name in MONO_CANDIDATES if name in available), "Courier New")
        UI = next((name for name in UI_CANDIDATES if name in available), "Arial")

    def _configure_styles(self):
        style = ttk.Style()
        style.theme_use("clam")

        style.layout("Results.Treeview", [("Treeview.treearea", {"sticky": "nswe"})])
        style.configure(
            "Results.Treeview",
            background=SURFACE_LIGHT,
            fieldbackground=SURFACE_LIGHT,
            foreground=TEXT,
            borderwidth=0,
            rowheight=28,
            font=mono(10),
        )
        style.configure(
            "Results.Treeview.Heading",
            background=CHROME,
            foreground=GREEN_DIM,
            borderwidth=0,
            font=mono(8, "bold"),
            padding=(8, 8),
        )
        style.map(
            "Results.Treeview",
            background=[("selected", "#14442d")],
            foreground=[("selected", GREEN)],
        )
        style.configure(
            "Dark.Vertical.TScrollbar",
            background=BORDER_STRONG,
            troughcolor=SURFACE_LIGHT,
            bordercolor=SURFACE_LIGHT,
            lightcolor=BORDER_STRONG,
            darkcolor=BORDER_STRONG,
            arrowcolor=MUTED,
            gripcount=0,
            relief="flat",
        )
        style.map("Dark.Vertical.TScrollbar", background=[("active", GREEN_DIM)])

    # ==================================================================
    # GUI LAYOUT
    # ==================================================================

    def _build_interface(self):
        self.root.grid_columnconfigure(0, weight=1)
        self.root.grid_rowconfigure(1, weight=1)

        self._build_header()

        content = tk.Frame(self.root, bg=BACKGROUND)
        content.grid(row=1, column=0, sticky="nsew", padx=28, pady=(0, 18))
        content.grid_columnconfigure(0, minsize=340, weight=2)
        content.grid_columnconfigure(1, weight=5)
        content.grid_rowconfigure(0, weight=1)

        self._build_controls(content)
        self._build_results(content)
        self._build_status_bar()

    def _build_header(self):
        header = tk.Frame(self.root, bg=BACKGROUND)
        header.grid(row=0, column=0, sticky="ew", padx=28, pady=(20, 16))
        header.grid_columnconfigure(1, weight=1)

        self.logo = tk.Canvas(header, width=64, height=64, bg=BACKGROUND,
                              highlightthickness=0, cursor="hand2")
        self.logo.grid(row=0, column=0, padx=(0, 16))
        self._build_logo()
        self.logo.bind("<Button-1>", lambda _event: setattr(self, "_spin_speed", 30.0))

        title_box = tk.Frame(header, bg=BACKGROUND)
        title_box.grid(row=0, column=1, sticky="w")
        line = tk.Frame(title_box, bg=BACKGROUND)
        line.pack(anchor="w")
        self.brand_label = tk.Label(line, text="", font=mono(30, "bold"), fg=GREEN, bg=BACKGROUND)
        self.brand_label.pack(side="left", anchor="s")
        tk.Label(line, text="  -  ", font=mono(16), fg=FAINT, bg=BACKGROUND).pack(side="left", anchor="s", pady=(0, 4))
        tk.Label(line, text="Disk Scheduling Simulator", font=ui(17, "bold"), fg=TEXT,
                 bg=BACKGROUND).pack(side="left", anchor="s", pady=(0, 4))
        cursor = tk.Label(line, text="▌", font=mono(18), fg=GREEN, bg=BACKGROUND)
        cursor.pack(side="left", anchor="s", pady=(0, 4), padx=(4, 0))
        self._cursor_labels.append((cursor, BACKGROUND))
        tk.Label(
            title_box,
            text="Compare FCFS, SSTF and SCAN and watch the read/write head travel across the cylinders.",
            font=ui(10), fg=MUTED, bg=BACKGROUND,
        ).pack(anchor="w", pady=(6, 0))

        right = tk.Frame(header, bg=BACKGROUND)
        right.grid(row=0, column=2, sticky="e")
        tk.Label(right, text="● SYSTEM ONLINE", font=mono(9, "bold"), fg=GREEN,
                 bg=BACKGROUND).pack(anchor="e")
        self.clock_label = tk.Label(right, text="", font=mono(16, "bold"), fg=TEXT, bg=BACKGROUND)
        self.clock_label.pack(anchor="e", pady=(2, 0))
        self.hex_label = tk.Label(right, text="", font=mono(8), fg=GREEN_DIM, bg=BACKGROUND)
        self.hex_label.pack(anchor="e", pady=(2, 0))

    def _build_logo(self):
        c = self.logo
        cx = cy = 32
        c.create_oval(4, 4, 60, 60, outline=GREEN_DIM, width=2, fill="#0a1812")
        for radius in (22, 14):
            c.create_oval(cx - radius, cy - radius, cx + radius, cy + radius, outline=BORDER_STRONG)
        self._logo_arcs = [
            c.create_arc(8, 8, 56, 56, start=0, extent=55, style="arc", outline=GREEN, width=3),
            c.create_arc(8, 8, 56, 56, start=180, extent=55, style="arc", outline=CYAN, width=3),
        ]
        c.create_oval(cx - 6, cy - 6, cx + 6, cy + 6, fill=BACKGROUND, outline=GREEN, width=2)
        c.create_oval(cx - 2, cy - 2, cx + 2, cy + 2, fill=GREEN, outline="")
        c.create_line(59, 7, 41, 25, fill=AMBER, width=3, capstyle="round")
        c.create_oval(55, 3, 62, 10, fill=AMBER, outline="")

    def _window(self, parent, filename, **grid):
        """A terminal-style panel with a title bar. Returns the body frame."""
        outer = tk.Frame(parent, bg=SURFACE, highlightbackground=BORDER, highlightthickness=1)
        outer.grid(**grid)
        bar = tk.Frame(outer, bg=CHROME)
        bar.pack(fill="x")
        for index, color in enumerate((DANGER, AMBER, GREEN)):
            tk.Label(bar, text="●", font=ui(8), fg=blend(color, CHROME, 0.45), bg=CHROME).pack(
                side="left", padx=(12 if index == 0 else 2, 0), pady=8
            )
        tk.Label(bar, text=filename, font=mono(9), fg=MUTED, bg=CHROME).pack(side="left", padx=12)
        tk.Frame(outer, height=1, bg=BORDER).pack(fill="x")
        body = tk.Frame(outer, bg=SURFACE)
        body.pack(fill="both", expand=True)
        return body

    def _section_title(self, parent, title, subtitle):
        tk.Label(parent, text=title, font=ui(15, "bold"), fg=TEXT, bg=SURFACE).pack(anchor="w")
        tk.Label(parent, text=subtitle, font=ui(9), fg=MUTED, bg=SURFACE).pack(anchor="w", pady=(3, 0))

    def _field_label(self, parent, text):
        row = tk.Frame(parent, bg=SURFACE)
        row.pack(fill="x", pady=(15, 6))
        prefix = tk.Label(row, text="▸", font=mono(9, "bold"), fg=GREEN, bg=SURFACE)
        prefix.pack(side="left")
        label = tk.Label(row, text=text, font=mono(9, "bold"), fg=LABEL, bg=SURFACE)
        label.pack(side="left", padx=(5, 0))
        label._row_frame = row
        label._prefix = prefix
        return label

    def _dim_label(self, label, enabled):
        label.configure(fg=LABEL if enabled else FAINT)
        label._prefix.configure(fg=GREEN if enabled else FAINT)

    def _entry(self, parent, value):
        wrap = tk.Frame(parent, bg=SURFACE_LIGHT, highlightthickness=1,
                        highlightbackground=BORDER, highlightcolor=BORDER)
        wrap.pack(fill="x")
        prompt = tk.Label(wrap, text="›", font=mono(12, "bold"), fg=GREEN, bg=SURFACE_LIGHT, cursor="xterm")
        prompt.pack(side="left", padx=(10, 0))
        entry = tk.Entry(
            wrap, font=mono(11), fg=TEXT, bg=SURFACE_LIGHT, insertbackground=GREEN,
            insertwidth=2, relief="flat", bd=0, highlightthickness=0,
            selectbackground=GREEN_DIM, selectforeground="#ffffff",
        )
        entry.pack(side="left", fill="x", expand=True, ipady=9, padx=(6, 10))
        entry.insert(0, value)
        entry._wrap = wrap
        entry._flags = {"focus": False, "hover": False, "invalid": False}

        def set_flag(name, flag):
            entry._flags[name] = flag
            self._refresh_entry(entry)

        for widget in (wrap, prompt, entry):
            widget.bind("<Enter>", lambda _e: set_flag("hover", True), add="+")
            widget.bind("<Leave>", lambda _e: set_flag("hover", False), add="+")
        prompt.bind("<Button-1>", lambda _e: entry.focus_set())
        entry.bind("<FocusIn>", lambda _e: set_flag("focus", True))
        entry.bind("<FocusOut>", lambda _e: set_flag("focus", False))
        entry.bind("<Key>", lambda _e, widget=entry: self._clear_invalid(widget))
        return entry

    def _refresh_entry(self, entry):
        flags = entry._flags
        if flags["invalid"]:
            color = DANGER
        elif flags["focus"]:
            color = GREEN
        elif flags["hover"]:
            color = BORDER_STRONG
        else:
            color = BORDER
        entry._wrap.configure(highlightbackground=color, highlightcolor=color)

    def _set_invalid(self, widget):
        widget._flags["invalid"] = True
        self._refresh_entry(widget)

    def _clear_invalid(self, widget):
        widget._flags["invalid"] = False
        self._refresh_entry(widget)

    def _build_controls(self, parent):
        body = self._window(parent, "setup.cfg", row=0, column=0, sticky="nsew", padx=(0, 16))
        inner = tk.Frame(body, bg=SURFACE)
        inner.pack(fill="both", expand=True, padx=20, pady=18)
        # Pack the action buttons first so they always keep their space at the bottom.
        actions = tk.Frame(inner, bg=SURFACE)
        actions.pack(fill="x", side="bottom", pady=(0, 48))

        self._section_title(inner, "Simulation setup", "Configure the disk and its request queue.")

        self._field_label(inner, "ALGORITHM")
        self.algorithm = Segmented(
            inner, [(name, name) for name in ALGORITHM_NOTES], "FCFS",
            command=self._on_algorithm_change, font=mono(10, "bold"),
        )
        self.algorithm.pack(fill="x")
        self.algorithm_note = tk.Label(
            inner, text="", font=ui(9), fg=MUTED, bg=SURFACE,
            justify="left", anchor="w", wraplength=290,
        )
        self.algorithm_note.pack(anchor="w", fill="x", pady=(7, 0))

        self._field_label(inner, "INITIAL HEAD POSITION")
        self.head_entry = self._entry(inner, DEFAULTS["head"])

        self._field_label(inner, "MAXIMUM CYLINDER")
        self.max_entry = self._entry(inner, DEFAULTS["max"])

        queue_label = self._field_label(inner, "REQUEST QUEUE")
        random_button = GlowButton(
            queue_label._row_frame, "⟳ RANDOM", command=self.randomize_queue,
            font=mono(8, "bold"), padx=8, pady=2, colors=dict(BTN_CYAN),
        )
        random_button.pack(side="right")
        self.requests_entry = self._entry(inner, DEFAULTS["requests"])
        tk.Label(inner, text="Separate cylinder numbers with commas.", font=ui(9),
                 fg=MUTED, bg=SURFACE).pack(anchor="w", pady=(6, 0))

        # Container so the whole direction option can be shown/hidden as one unit.
        self.direction_box = tk.Frame(inner, bg=SURFACE)
        self.direction_label = self._field_label(self.direction_box, "SCAN DIRECTION")
        self.direction = Segmented(
            self.direction_box,
            [("Toward higher cylinders", "▲ HIGHER"), ("Toward lower cylinders", "▼ LOWER")],
            "Toward higher cylinders", font=mono(10, "bold"),
        )
        self.direction.pack(fill="x")

        self.run_button = GlowButton(
            actions, "▶  RUN SIMULATION", command=self.run_simulation,
            font=mono(11, "bold"), pady=12, colors=dict(BTN_PRIMARY), breathe=True, border_width=2,
        )
        self.run_button.pack(fill="x")
        reset_button = GlowButton(
            actions, "↺  RESET DEFAULTS", command=self.reset,
            font=mono(9, "bold"), pady=9,
        )
        reset_button.pack(fill="x", pady=(8, 0))
        self._on_algorithm_change()

    def _build_results(self, parent):
        body = self._window(parent, "output.log", row=0, column=1, sticky="nsew")
        inner = tk.Frame(body, bg=SURFACE)
        inner.pack(fill="both", expand=True, padx=20, pady=18)
        inner.grid_columnconfigure(0, weight=1)
        inner.grid_rowconfigure(3, weight=1)

        top = tk.Frame(inner, bg=SURFACE)
        top.grid(row=0, column=0, sticky="ew")
        top.grid_columnconfigure(0, weight=1)
        tk.Label(top, text="Simulation results", font=ui(15, "bold"), fg=TEXT,
                 bg=SURFACE).grid(row=0, column=0, sticky="w")
        self.status_label = tk.Label(
            top, text="● READY", font=mono(9, "bold"), fg=CYAN, bg=SURFACE_LIGHT,
            padx=12, pady=5, highlightthickness=1, highlightbackground=BORDER,
        )
        self.status_label.grid(row=0, column=1, sticky="e")
        tk.Label(inner, text="Run a simulation to see the service order and head path.",
                 font=ui(9), fg=MUTED, bg=SURFACE).grid(row=1, column=0, sticky="w", pady=(4, 15))

        metrics = tk.Frame(inner, bg=SURFACE)
        metrics.grid(row=2, column=0, sticky="ew", pady=(0, 14))
        for column in range(3):
            metrics.grid_columnconfigure(column, weight=1, uniform="metric")
        self.distance_value = self._metric(metrics, "TOTAL HEAD MOVEMENT", "cylinders", 0, GREEN)
        self.count_value = self._metric(metrics, "REQUESTS SERVED", "requests", 1, CYAN)
        self.average_value = self._metric(metrics, "AVERAGE PER REQUEST", "cylinders", 2, AMBER)

        movement = tk.Frame(inner, bg=SURFACE)
        movement.grid(row=3, column=0, sticky="nsew")
        movement.grid_columnconfigure(0, weight=2, uniform="movement")
        movement.grid_columnconfigure(1, weight=3, uniform="movement")
        movement.grid_rowconfigure(0, weight=1)

        self._build_step_table(movement)
        self._build_chart(movement)

    def _panel_heading(self, parent, text, **grid):
        frame = tk.Frame(parent, bg=SURFACE_LIGHT)
        frame.grid(**grid)
        tk.Label(frame, text="▸", font=mono(8, "bold"), fg=GREEN, bg=SURFACE_LIGHT).pack(side="left")
        tk.Label(frame, text=text, font=mono(8, "bold"), fg=LABEL, bg=SURFACE_LIGHT).pack(side="left", padx=(5, 0))

    def _build_step_table(self, parent):
        detail_panel = tk.Frame(parent, bg=SURFACE_LIGHT, highlightthickness=1, highlightbackground=BORDER)
        detail_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        detail_panel.grid_columnconfigure(0, weight=1)
        detail_panel.grid_rowconfigure(1, weight=1)
        self._panel_heading(detail_panel, "STEP-BY-STEP MOVEMENT", row=0, column=0, sticky="w", padx=13, pady=(12, 8))

        table_frame = tk.Frame(detail_panel, bg=SURFACE_LIGHT)
        table_frame.grid(row=1, column=0, sticky="nsew", padx=(9, 4))
        table_frame.grid_columnconfigure(0, weight=1)
        table_frame.grid_rowconfigure(0, weight=1)
        self.step_table = ttk.Treeview(
            table_frame,
            columns=("step", "movement", "distance"),
            show="headings",
            height=8,
            style="Results.Treeview",
        )
        self.step_table.heading("step", text="STEP")
        self.step_table.heading("movement", text="HEAD MOVEMENT")
        self.step_table.heading("distance", text="DISTANCE")
        self.step_table.column("step", width=50, minwidth=42, stretch=False, anchor="center")
        self.step_table.column("movement", width=120, minwidth=100, anchor="center")
        self.step_table.column("distance", width=90, minwidth=84, stretch=False, anchor="center")
        self.step_table.tag_configure("odd", background="#0f1923")
        self.step_table.tag_configure("even", background=SURFACE_LIGHT)
        scrollbar = ttk.Scrollbar(
            table_frame, orient="vertical", command=self.step_table.yview,
            style="Dark.Vertical.TScrollbar",
        )
        self.step_table.configure(yscrollcommand=scrollbar.set)
        self.step_table.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns", padx=(4, 0))
        self.step_table.bind("<<TreeviewSelect>>", self._on_step_selected)

        self.total_distance_label = tk.Label(
            detail_panel, text="Total distance: —", font=mono(9, "bold"),
            fg=GREEN, bg=SURFACE_LIGHT,
        )
        self.total_distance_label.grid(row=2, column=0, sticky="e", padx=13, pady=(8, 11))

    def _build_chart(self, parent):
        chart_panel = tk.Frame(parent, bg=SURFACE_LIGHT, highlightthickness=1, highlightbackground=BORDER)
        chart_panel.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        chart_panel.grid_columnconfigure(0, weight=1)
        chart_panel.grid_rowconfigure(3, weight=1)
        self._panel_heading(chart_panel, "HEAD MOVEMENT", row=0, column=0, sticky="w", padx=15, pady=(12, 0))

        # The status text lives on its own row with a fixed 1-char requested width, so its
        # changing length can never resize the panel and shift the layout while playing.
        self.step_status = tk.Label(
            chart_panel, text="Run a simulation to step through the path",
            font=mono(8), fg=MUTED, bg=SURFACE_LIGHT, anchor="w", width=1,
        )
        self.step_status.grid(row=1, column=0, sticky="ew", padx=15, pady=(9, 0))

        controls = tk.Frame(chart_panel, bg=SURFACE_LIGHT)
        controls.grid(row=2, column=0, sticky="ew", padx=15, pady=(6, 6))
        self.next_button = self._step_button(controls, "NEXT ▶", self.next_step)
        self.next_button.pack(side="right")
        self.play_button = self._step_button(controls, "▶ PLAY", self.toggle_play, cyan=True)
        self.play_button.configure(width=9)
        self.play_button.pack(side="right", padx=5)
        self.previous_button = self._step_button(controls, "◀ PREV", self.previous_step)
        self.previous_button.pack(side="right")
        self.speed = Segmented(
            controls, [("1", "1×"), ("2", "2×"), ("4", "4×")], "1",
            font=mono(8, "bold"), padx=7, pady=4, bg=SURFACE_LIGHT, base_bg=SURFACE,
        )
        self.speed.pack(side="right", padx=(0, 12))

        self.chart = tk.Canvas(chart_panel, bg=CHART_BG, highlightthickness=0, height=220)
        self.chart.grid(row=3, column=0, sticky="nsew", padx=10, pady=(0, 10))
        self.chart.bind("<Configure>", lambda _event: self._draw_chart())
        self.chart.bind("<Motion>", self._on_chart_motion)
        self.chart.bind("<Leave>", lambda _event: self._clear_tooltip())
        self.chart.bind("<Button-1>", self._on_chart_click)
        self._draw_chart()

    def _step_button(self, parent, text, command, cyan=False):
        colors = dict(BTN_CYAN) if cyan else dict(BTN_GHOST, bg=SURFACE)
        return GlowButton(
            parent, text, command=command, font=mono(8, "bold"),
            padx=10, pady=5, colors=colors, state="disabled",
        )

    def _metric(self, parent, label, unit, column, color):
        card = tk.Frame(parent, bg=SURFACE_LIGHT, highlightthickness=1, highlightbackground=BORDER)
        card.grid(row=0, column=column, sticky="ew", padx=(0 if column == 0 else 6, 0 if column == 2 else 6))
        tk.Frame(card, height=2, bg=color).pack(fill="x")
        tk.Label(card, text=label, font=mono(8, "bold"), fg=MUTED,
                 bg=SURFACE_LIGHT).pack(anchor="w", padx=15, pady=(11, 4))
        value_label = tk.Label(card, text="—", font=mono(24, "bold"), fg=color, bg=SURFACE_LIGHT)
        value_label.pack(anchor="w", padx=15)
        tk.Label(card, text=unit, font=ui(9), fg=MUTED, bg=SURFACE_LIGHT).pack(anchor="w", padx=15, pady=(0, 11))

        def enter(_event):
            card.configure(highlightbackground=color)

        def leave(_event):
            card.configure(highlightbackground=BORDER)

        card.bind("<Enter>", enter)
        card.bind("<Leave>", leave)
        return value_label

    def _build_status_bar(self):
        bar = tk.Frame(self.root, bg=CHROME)
        bar.grid(row=2, column=0, sticky="ew")
        tk.Frame(bar, height=1, bg=BORDER).pack(fill="x")
        inner = tk.Frame(bar, bg=CHROME)
        inner.pack(fill="x", padx=28, pady=8)
        tk.Label(inner, text="diskit@sim:~$", font=mono(9, "bold"), fg=GREEN, bg=CHROME).pack(side="left")
        self.prompt_label = tk.Label(inner, text="", font=mono(9), fg=LABEL, bg=CHROME)
        self.prompt_label.pack(side="left", padx=(8, 0))
        cursor = tk.Label(inner, text="█", font=mono(9), fg=GREEN, bg=CHROME)
        cursor.pack(side="left", padx=(2, 0))
        self._cursor_labels.append((cursor, CHROME))
        tk.Label(inner, text="ENTER run   ·   ← → step   ·   SPACE play/pause", font=mono(8),
                 fg=MUTED, bg=CHROME).pack(side="right")

    # ==================================================================
    # AMBIENT ANIMATION
    # ==================================================================

    def _typewriter(self, label, text, delay=20):
        previous = self._type_jobs.pop(label, None)
        if previous:
            self.root.after_cancel(previous)

        def step(index):
            label.configure(text=text[:index])
            if index < len(text):
                self._type_jobs[label] = self.root.after(delay, step, index + 1)
            else:
                self._type_jobs.pop(label, None)

        step(0)

    def _log(self, text, color=LABEL):
        self.prompt_label.configure(fg=color)
        self._typewriter(self.prompt_label, text, delay=12)

    def _spin_tick(self):
        self._spin_angle = (self._spin_angle + self._spin_speed) % 360
        for index, arc in enumerate(self._logo_arcs):
            self.logo.itemconfigure(arc, start=self._spin_angle + index * 180)
        self._spin_speed = max(3.0, self._spin_speed * 0.96)
        self.root.after(40, self._spin_tick)

    def _blink_tick(self):
        self._cursor_on = not self._cursor_on
        for label, background in self._cursor_labels:
            label.configure(fg=GREEN if self._cursor_on else background)
        self.root.after(530, self._blink_tick)

    def _clock_tick(self):
        self.clock_label.configure(text=time.strftime("%H:%M:%S"))
        self.root.after(1000, self._clock_tick)

    def _hex_tick(self):
        self._hex_bytes = self._hex_bytes[1:] + [random.randint(0, 255)]
        self.hex_label.configure(text="0x" + " ".join(f"{value:02X}" for value in self._hex_bytes))
        self.root.after(160, self._hex_tick)

    def _pulse_tick(self):
        canvas = self.chart
        canvas.delete("pulse")
        if self._pulse_xy:
            x, y = self._pulse_xy
            phase = (math.sin(time.time() * 5) + 1) / 2
            radius = 8 + 6 * phase
            canvas.create_oval(
                x - radius, y - radius, x + radius, y + radius,
                outline=blend(AMBER, CHART_BG, phase * 0.85), width=1, tags="pulse",
            )
            canvas.tag_raise("tip")
        self.root.after(50, self._pulse_tick)

    def _tween_number(self, label, end, formatter, steps=16):
        previous = self._tweens.pop(label, None)
        if previous:
            self.root.after_cancel(previous)

        def step(index):
            t = index / steps
            eased = 1 - (1 - t) ** 3
            label.configure(text=formatter(end * eased))
            if index < steps:
                self._tweens[label] = self.root.after(24, step, index + 1)
            else:
                self._tweens.pop(label, None)

        step(0)

    def _cancel_tween(self, label):
        previous = self._tweens.pop(label, None)
        if previous:
            self.root.after_cancel(previous)

    # ==================================================================
    # CONTROLS  (inputs, run, reset, row-by-row reveal)
    # ==================================================================

    def _set_status(self, text, color=CYAN):
        self.status_label.configure(text=f"● {text}", fg=color,
                                    highlightbackground=blend(color, SURFACE_LIGHT, 0.6))

    def _on_algorithm_change(self, _value=None):
        algorithm = self.algorithm.get()
        is_scan = algorithm == "SCAN"
        self.direction.set_enabled(is_scan)
        self._dim_label(self.direction_label, is_scan)
        if is_scan:
            self.direction_box.pack(fill="x")
        else:
            self.direction_box.pack_forget()
        self.algorithm_note.configure(text="› " + ALGORITHM_NOTES.get(algorithm, ""))

    def randomize_queue(self):
        try:
            maximum = max(int(self.max_entry.get().strip()), 1)
        except ValueError:
            maximum = 999
        count = random.randint(8, 12)
        values = [random.randint(0, maximum) for _ in range(count)]
        self.requests_entry.delete(0, "end")
        self.requests_entry.insert(0, ", ".join(str(value) for value in values))
        self._clear_invalid(self.requests_entry)
        self._log(f"generated {count} random requests in range 0..{maximum}", CYAN)

    def _read_inputs(self):
        try:
            head = int(self.head_entry.get().strip())
        except ValueError as exc:
            raise InputError("Head position must be a whole number.", self.head_entry) from exc
        try:
            max_cylinder = int(self.max_entry.get().strip())
        except ValueError as exc:
            raise InputError("Maximum cylinder must be a whole number.", self.max_entry) from exc

        if max_cylinder < 1:
            raise InputError("Maximum cylinder must be at least 1.", self.max_entry)
        if not 0 <= head <= max_cylinder:
            raise InputError(f"Head position must be between 0 and {max_cylinder}.", self.head_entry)

        raw_requests = self.requests_entry.get().strip()
        try:
            requests = [int(value.strip()) for value in raw_requests.split(",") if value.strip()]
        except ValueError as exc:
            raise InputError(
                "Enter the request queue as comma-separated whole numbers.", self.requests_entry
            ) from exc
        if not requests:
            raise InputError("Enter at least one cylinder request.", self.requests_entry)
        if any(cylinder < 0 or cylinder > max_cylinder for cylinder in requests):
            raise InputError(f"Every request must be between 0 and {max_cylinder}.", self.requests_entry)
        return head, max_cylinder, requests

    def _show_error(self, error):
        widget = getattr(error, "widget", None)
        if widget is not None:
            self._set_invalid(widget)
            widget.focus_set()
        self._set_status("CHECK INPUTS", DANGER)
        self._log(f"error: {error}", DANGER)
        self.toast.show("Check your inputs", str(error), color=DANGER)

    def run_simulation(self):
        self._stop_play()
        self._cancel_reveal()
        try:
            head, max_cylinder, requests = self._read_inputs()
            algorithm = self.algorithm.get()
            sequence, distance = calculate_schedule(
                algorithm,
                head,
                requests,
                max_cylinder,
                self.direction.get(),
            )
        except ValueError as exc:
            self._show_error(exc)
            return

        self.toast.hide()
        for entry in (self.head_entry, self.max_entry, self.requests_entry):
            self._clear_invalid(entry)

        self.head = head
        self.max_cylinder = max_cylinder
        self.sequence = sequence
        self.current_step = 0
        self._tween_number(self.distance_value, distance, lambda v: f"{round(v):,}")
        self._tween_number(self.count_value, len(requests), lambda v: str(round(v)))
        self._tween_number(self.average_value, distance / len(requests), lambda v: f"{v:,.1f}")
        self._start_reveal(algorithm, head, max_cylinder, distance)
        self._spin_speed = 28.0
        self._update_step_controls()
        self._draw_chart()

    def _cancel_reveal(self):
        if self._reveal_job:
            self.root.after_cancel(self._reveal_job)
            self._reveal_job = None
        self._revealed = None

    def _start_reveal(self, algorithm, head, max_cylinder, distance):
        """Fill the step table one row at a time instead of all at once."""
        self._cancel_reveal()
        self.step_table.delete(*self.step_table.get_children())
        self.total_distance_label.configure(text="Total distance: …")
        self._set_status(f"{algorithm} RUNNING", AMBER)

        rows = []
        previous = head
        for step, cylinder in enumerate(self.sequence, start=1):
            rows.append((step, previous, cylinder))
            previous = cylinder
        # Keep long queues from taking forever: ~2.5 s total at most.
        delay = max(40, min(260, 2500 // max(len(rows), 1)))

        def finish():
            self._reveal_job = None
            self._revealed = None
            self.total_distance_label.configure(text=f"Total distance: {distance:,} cylinders")
            self._set_status(f"{algorithm} COMPLETE", GREEN)
            self._update_step_controls()
            self._draw_chart()
            self._log(
                f"{algorithm.lower()} --head {head} --max {max_cylinder}   →   {distance:,} cylinders moved",
                GREEN,
            )

        def reveal(index):
            if index >= len(rows):
                finish()
                return
            step, start, cylinder = rows[index]
            self.step_table.insert(
                "", "end", iid=str(step),
                values=(step, f"{start} → {cylinder}", f"{abs(cylinder - start):,}"),
                tags=("odd" if step % 2 else "even",),
            )
            self.step_table.see(str(step))
            # Draw the next segment of the line graph in sync with the new row.
            self._revealed = step
            self.current_step = step
            self._spin_speed = max(self._spin_speed, 12.0)
            self._update_step_controls()
            self._draw_chart()
            self._reveal_job = self.root.after(delay, reveal, index + 1)

        self._log(f"{algorithm.lower()} running...", AMBER)
        # Start with just the head's starting point on the graph, then add one step at a time.
        self._revealed = 0
        self._reveal_job = self.root.after(delay, reveal, 0)

    def reset(self):
        self._stop_play()
        self._cancel_reveal()
        self.toast.hide()
        for entry, key in (
            (self.head_entry, "head"),
            (self.max_entry, "max"),
            (self.requests_entry, "requests"),
        ):
            entry.delete(0, "end")
            entry.insert(0, DEFAULTS[key])
            self._clear_invalid(entry)
        self.algorithm.set("FCFS")
        self.direction.set("Toward higher cylinders")
        self.speed.set("1")
        self._on_algorithm_change()
        for label in (self.distance_value, self.count_value, self.average_value):
            self._cancel_tween(label)
            label.configure(text="—")
        self.step_table.delete(*self.step_table.get_children())
        self.total_distance_label.configure(text="Total distance: —")
        self._set_status("READY", CYAN)
        self._log("settings restored to defaults.")
        self.head = None
        self.max_cylinder = None
        self.sequence = []
        self.current_step = 0
        self._update_step_controls()
        self._draw_chart()

    # ==================================================================
    # PLAYBACK  (prev / next / play / pause)
    # ==================================================================

    def _key_action(self, action, allow_entry=False):
        try:
            focused = self.root.focus_get()
        except KeyError:
            focused = None
        if isinstance(focused, tk.Entry) and not allow_entry:
            return
        action()

    def previous_step(self):
        if self._reveal_job:
            return
        if self.current_step > 0:
            self.current_step -= 1
            self._update_step_view()

    def next_step(self):
        if self._reveal_job:
            return
        if self.current_step < len(self.sequence):
            self.current_step += 1
            self._update_step_view()

    def _play_delay(self):
        return max(120, self.PLAY_DELAY_MS // int(self.speed.get()))

    def toggle_play(self):
        if self._reveal_job:
            return
        if self._play_job:
            self._stop_play()
            return
        if not self.sequence:
            return
        if self.current_step >= len(self.sequence):
            self.current_step = 0
            self._update_step_view()
        self.play_button.configure(text="❚❚ PAUSE")
        self._play_job = self.root.after(self._play_delay(), self._play_tick)

    def _play_tick(self):
        self._play_job = None
        if self.current_step < len(self.sequence):
            self.current_step += 1
            self._spin_speed = max(self._spin_speed, 14.0)
            self._update_step_view()
        if self.current_step < len(self.sequence):
            self._play_job = self.root.after(self._play_delay(), self._play_tick)
        else:
            self._stop_play()

    def _stop_play(self):
        if self._play_job:
            self.root.after_cancel(self._play_job)
            self._play_job = None
        self.play_button.configure(text="▶ PLAY")

    def _update_step_controls(self):
        if not self.sequence:
            self.step_status.configure(text="Run a simulation to step through the path")
        elif self.current_step == 0:
            self.step_status.configure(text=f"START · cylinder {self.head}")
        else:
            cylinder = self.sequence[self.current_step - 1]
            self.step_status.configure(
                text=f"STEP {self.current_step}/{len(self.sequence)} · cylinder {cylinder}"
            )
        has_data = bool(self.sequence)
        busy = self._reveal_job is not None
        self.previous_button.configure(
            state="normal" if self.current_step > 0 and not busy else "disabled")
        self.next_button.configure(
            state="normal" if self.current_step < len(self.sequence) and not busy else "disabled"
        )
        self.play_button.configure(state="normal" if has_data and not busy else "disabled")

    def _update_step_view(self):
        self._update_step_controls()
        self._draw_chart()
        if self.current_step > 0:
            row = str(self.current_step)
            if self.step_table.exists(row):
                self.step_table.selection_set(row)
                self.step_table.focus(row)
                self.step_table.see(row)
        else:
            self.step_table.selection_remove(self.step_table.selection())

    def _on_step_selected(self, _event=None):
        selection = self.step_table.selection()
        if not selection or self._reveal_job:
            return
        step = int(selection[0])
        if step == self.current_step:
            return
        self._stop_play()
        self.current_step = step
        self._update_step_controls()
        self._draw_chart()

    # ==================================================================
    # CHART  (head-movement line graph)
    # ==================================================================

    def _nearest_point(self, event, radius=14):
        best, best_distance = None, radius
        for x, y, index, cylinder in self._chart_points:
            distance = ((x - event.x) ** 2 + (y - event.y) ** 2) ** 0.5
            if distance <= best_distance:
                best, best_distance = (x, y, index, cylinder), distance
        return best

    def _on_chart_motion(self, event):
        self._clear_tooltip()
        point = self._nearest_point(event)
        if point is None:
            self.chart.configure(cursor="")
            return
        self.chart.configure(cursor="hand2")
        x, y, index, cylinder = point
        if index == 0:
            text = f"START · cylinder {cylinder}"
        else:
            previous = ([self.head] + self.sequence)[index - 1]
            text = f"STEP {index} · cylinder {cylinder}\nmoved {abs(cylinder - previous):,} cylinders"
        self._draw_tooltip(x, y, text)

    def _on_chart_click(self, event):
        if self._reveal_job:
            return
        point = self._nearest_point(event)
        if point is None:
            return
        self._stop_play()
        self.current_step = point[2]
        self._update_step_view()

    def _clear_tooltip(self):
        self.chart.delete("tip")

    def _draw_tooltip(self, x, y, text):
        canvas = self.chart
        padding = 8
        text_id = canvas.create_text(
            0, 0, text=text, anchor="nw", fill=GREEN, font=mono(8), tags="tip"
        )
        x1, y1, x2, y2 = canvas.bbox(text_id)
        box_w, box_h = x2 - x1 + 2 * padding, y2 - y1 + 2 * padding
        left = x + 14
        top = y - box_h - 12
        if left + box_w > canvas.winfo_width() - 4:
            left = x - 14 - box_w
        if top < 4:
            top = y + 14
        canvas.move(text_id, left + padding - x1, top + padding - y1)
        box_id = canvas.create_rectangle(
            left, top, left + box_w, top + box_h, fill=CHROME, outline=GREEN_DIM, tags="tip"
        )
        canvas.tag_lower(box_id, text_id)

    def _draw_chart(self):
        if not hasattr(self, "chart"):
            return
        canvas = self.chart
        canvas.delete("all")
        self._chart_points = []
        self._pulse_xy = None
        width = max(canvas.winfo_width(), 280)
        height = max(canvas.winfo_height(), 160)
        left, right, top, bottom = 56, width - 24, 26, height - 30
        has_data = bool(self.sequence) and bool(self.max_cylinder)

        for fraction in (0, 0.25, 0.5, 0.75, 1):
            y = bottom - fraction * (bottom - top)
            canvas.create_line(left, y, right, y, fill=BORDER, dash=(2, 5))
            if has_data:
                label = f"{round(fraction * self.max_cylinder):,}"
                canvas.create_text(left - 9, y, text=label, fill=MUTED, anchor="e", font=mono(8))

        if not has_data:
            canvas.create_text(
                width / 2, height / 2, text="> awaiting simulation data_",
                fill=GREEN_DIM, font=mono(10),
            )
            canvas.create_text(left - 9, bottom, text="0", fill=MUTED, anchor="e", font=mono(8))
            canvas.create_text(left - 9, top, text="MAX", fill=MUTED, anchor="e", font=mono(8))
            return

        maximum = self.max_cylinder
        points = [self.head] + self.sequence
        x_step = (right - left) / max(len(points) - 1, 1)

        def position(index):
            x = left + index * x_step
            y = bottom - (points[index] / maximum) * (bottom - top)
            return x, y

        coordinates = [position(i) for i in range(len(points))]
        last = len(points) - 1 if self._revealed is None else min(self._revealed, len(points) - 1)
        visible = coordinates[: last + 1]
        if len(visible) >= 2:
            canvas.create_line(
                *[value for pair in visible for value in pair],
                fill=BORDER_STRONG,
                width=1,
            )
        if self.current_step > 0:
            travelled = [value for pair in coordinates[: self.current_step + 1] for value in pair]
            canvas.create_line(*travelled, fill=GREEN_DEEP, width=7)
            canvas.create_line(
                *travelled, fill=GREEN, width=2, arrow="last", arrowshape=(9, 11, 4),
            )

        label_all = len(points) <= 16 and x_step >= 32
        for index, (x, y) in enumerate(visible):
            cylinder = points[index]
            self._chart_points.append((x, y, index, cylinder))
            is_current = index == self.current_step
            if is_current:
                self._pulse_xy = (x, y)
                radius, color = 5, AMBER
            elif index == 0:
                radius, color = 4, CYAN
            elif index < self.current_step:
                radius, color = 3.5, GREEN
            else:
                radius, color = 2.5, MUTED
            canvas.create_oval(
                x - radius, y - radius, x + radius, y + radius,
                fill=color, outline=CHART_BG, width=1,
            )
            if label_all or is_current or index == 0 or (index == len(points) - 1):
                below = y - 16 < top - 8
                canvas.create_text(
                    x,
                    y + 16 if below else y - 16,
                    text=str(cylinder),
                    fill=AMBER if is_current else MUTED,
                    font=mono(8, "bold" if is_current else "normal"),
                )

        canvas.create_text(left, height - 10, text="START", fill=MUTED, anchor="w", font=mono(8))
        canvas.create_text(
            right, height - 10, text=f"STEP {len(self.sequence)}", fill=MUTED, anchor="e", font=mono(8)
        )


# ==================================================================
# MAIN
# ==================================================================


def main():
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)  # crisp text on Windows high-DPI screens
    except (AttributeError, OSError):
        pass
    root = tk.Tk()
    DiskSchedulingApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()