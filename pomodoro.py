import io
import json
import math
import os
import random
import struct
import sys
import threading
import time
import subprocess
import wave

try:
    import winsound
except ImportError:  # Linux / macOS
    winsound = None
from datetime import datetime

import customtkinter as ctk

if os.name == "nt":
    DIR = os.path.join(os.environ.get("APPDATA", "."), "Pomodoro")
else:
    DIR = os.path.join(os.environ.get("XDG_DATA_HOME", os.path.expanduser("~/.local/share")), "Pomodoro")
FILE = os.path.join(DIR, "data.json")

DEFAULTS = {"focus": 25, "short": 5, "long": 15, "cycles": 4, "goal": 8, "volume": 40, "auto": True, "sound": True, "top": False}
PRESETS = {
    "Classique 25 / 5": (25, 5, 15),
    "Démarrage doux 10 / 3": (10, 3, 10),
    "Court 15 / 5": (15, 5, 15),
    "Deep work 50 / 10": (50, 10, 30),
}
PHASES = {
    "focus": ("CONCENTRATION", "#ff6b6b"),
    "short": ("PETITE PAUSE", "#4ecdc4"),
    "long": ("GRANDE PAUSE", "#7c9cff"),
}
TIPS = {
    "focus": [
        "Un seul objectif. Une pensée parasite ? Onglet Pensées.",
        "Téléphone hors de vue, une seule fenêtre ouverte.",
        "Pas besoin que ce soit parfait, juste que ça avance.",
        "Commencer est la partie la plus dure. Tu y es déjà.",
        "Si tu bloques, écris la question au lieu de fuir.",
    ],
    "short": [
        "Bois un verre d'eau.",
        "Lève-toi et étire-toi.",
        "Regarde au loin pendant 20 secondes.",
        "Respire : 4 secondes in, 6 secondes out.",
        "Pas de réseaux sociaux : tu risques de ne pas revenir.",
    ],
    "long": [
        "Marche un peu, change de pièce.",
        "Mange quelque chose, prends l'air.",
        "Vraie pause : écran éteint si possible.",
        "Tu as bien bossé. Recharge-toi.",
    ],
}
BG = "#1a1b26"
TRACK = "#2a2c3d"
SOUND_FOCUS_END = [(784, 180), (988, 180), (1319, 450)]
SOUND_BREAK_END = [(659, 250), (523, 250), (392, 450)]


def load():
    data = {"cfg": dict(DEFAULTS), "stats": {}, "parking": [], "task": ""}
    try:
        with open(FILE, encoding="utf-8") as f:
            saved = json.load(f)
        data["cfg"].update(saved.get("cfg", {}))
        for key in ("stats", "parking", "task"):
            if key in saved:
                data[key] = saved[key]
    except Exception:
        pass
    return data


def save(data):
    try:
        os.makedirs(DIR, exist_ok=True)
        with open(FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
    except Exception:
        pass


def tone_wav(notes, volume):
    rate = 44100
    amp = 32000 * (volume / 100) ** 2
    frames = bytearray()
    for freq, ms in notes:
        n = int(rate * ms / 1000)
        for i in range(n):
            env = min(1, i / 400, (n - i) / 2500)
            frames += struct.pack("<h", int(amp * env * math.sin(2 * math.pi * freq * i / rate)))
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(bytes(frames))
    return buf.getvalue()


def play(notes, volume):
    if volume <= 0:
        return

    def run():
        try:
            wav = tone_wav(notes, volume)
            if winsound:
                winsound.PlaySound(wav, winsound.SND_MEMORY)
            else:
                subprocess.run(["aplay", "-q", "-"], input=wav, check=False)
        except Exception:
            pass

    threading.Thread(target=run, daemon=True).start()


def resource(name):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, name)


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        ctk.set_appearance_mode("dark")
        self.data = load()
        self.cfg = self.data["cfg"]
        self.phase = "focus"
        self.done = 0
        self.running = False
        self.end = 0
        self.total = 1
        self.remaining = 1
        self.sliders = {}

        self.title("Pomodoro")
        self.geometry("440x760")
        self.minsize(400, 700)
        self.configure(fg_color=BG)
        try:
            if os.name == "nt":
                self.iconbitmap(resource("icon.ico"))
            else:
                from PIL import Image, ImageTk
                self._icon = ImageTk.PhotoImage(Image.open(resource("icon.ico")).resize((64, 64)))
                self.iconphoto(True, self._icon)
        except Exception:
            pass
        self.attributes("-topmost", self.cfg["top"])

        tabs = ctk.CTkTabview(self, fg_color=BG, segmented_button_selected_color="#3b3f5c")
        tabs.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        self.build_timer(tabs.add("Minuteur"))
        self.build_parking(tabs.add("Pensées"))
        self.build_settings(tabs.add("Réglages"))

        self.bind("<space>", self.on_space)
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.load_phase()
        self.tick()

    def build_timer(self, tab):
        self.phase_label = ctk.CTkLabel(tab, text="", font=("Segoe UI", 15, "bold"))
        self.phase_label.pack(pady=(6, 4))

        self.task = ctk.CTkEntry(tab, placeholder_text="Sur quoi je travaille maintenant ?", height=38, justify="center")
        self.task.pack(fill="x", padx=16)
        if self.data["task"]:
            self.task.insert(0, self.data["task"])

        self.canvas = ctk.CTkCanvas(tab, width=300, height=300, bg=BG, highlightthickness=0)
        self.canvas.pack(pady=8)

        self.main_btn = ctk.CTkButton(tab, text="▶  Démarrer", height=50, font=("Segoe UI", 18, "bold"), command=self.toggle)
        self.main_btn.pack(fill="x", padx=16, pady=(0, 8))

        row = ctk.CTkFrame(tab, fg_color="transparent")
        row.pack(fill="x", padx=16)
        for i, (text, cmd) in enumerate((("+5 min", self.extend), ("⏭ Passer", self.skip), ("↺ Reset", self.load_phase))):
            row.columnconfigure(i, weight=1)
            ctk.CTkButton(row, text=text, height=34, fg_color="#2a2c3d", hover_color="#3b3f5c", command=cmd).grid(row=0, column=i, padx=3, sticky="ew")

        self.dots = ctk.CTkLabel(tab, text="", font=("Segoe UI", 22))
        self.dots.pack(pady=(14, 0))

        self.stats = ctk.CTkLabel(tab, text="", font=("Segoe UI", 13))
        self.stats.pack(pady=(2, 4))
        self.goal_bar = ctk.CTkProgressBar(tab, height=10)
        self.goal_bar.pack(fill="x", padx=40)

        self.tip = ctk.CTkLabel(tab, text="", wraplength=360, text_color="#9aa0c0", font=("Segoe UI", 13, "italic"))
        self.tip.pack(pady=14)

    def build_parking(self, tab):
        ctk.CTkLabel(tab, text="Une idée, une tâche, une envie de vérifier un truc ?\nNote-la ici, oublie-la, et reviens-y pendant la pause.", wraplength=360, text_color="#9aa0c0").pack(pady=(8, 10))
        row = ctk.CTkFrame(tab, fg_color="transparent")
        row.pack(fill="x", padx=8)
        self.park_entry = ctk.CTkEntry(row, placeholder_text="Nouvelle pensée…", height=36)
        self.park_entry.pack(side="left", fill="x", expand=True)
        self.park_entry.bind("<Return>", lambda e: self.add_thought())
        ctk.CTkButton(row, text="Ajouter", width=80, height=36, command=self.add_thought).pack(side="left", padx=(6, 0))
        self.park_list = ctk.CTkScrollableFrame(tab, fg_color="transparent")
        self.park_list.pack(fill="both", expand=True, pady=8)
        self.render_parking()

    def build_settings(self, tab):
        page = ctk.CTkScrollableFrame(tab, fg_color="transparent")
        page.pack(fill="both", expand=True)

        ctk.CTkLabel(page, text="Préréglage", anchor="w").pack(anchor="w", pady=(4, 2))
        ctk.CTkOptionMenu(page, values=list(PRESETS), command=self.apply_preset).pack(fill="x")

        self.slider(page, "focus", "Concentration (min)", 5, 90)
        self.slider(page, "short", "Petite pause (min)", 1, 30)
        self.slider(page, "long", "Grande pause (min)", 5, 60)
        self.slider(page, "cycles", "Pomodoros avant la grande pause", 2, 8)
        self.slider(page, "goal", "Objectif quotidien (pomodoros)", 1, 16)
        self.slider(page, "volume", "Volume du son (%)", 0, 100)

        for key, text in (("auto", "Enchaîner automatiquement les phases"), ("sound", "Sons de fin de phase"), ("top", "Toujours au premier plan")):
            var = ctk.BooleanVar(value=self.cfg[key])
            ctk.CTkSwitch(page, text=text, variable=var, command=lambda k=key, v=var: self.toggle_option(k, v.get())).pack(anchor="w", pady=8)

        ctk.CTkButton(page, text="🔔 Tester le son", fg_color="#2a2c3d", hover_color="#3b3f5c", command=lambda: play(SOUND_FOCUS_END, self.cfg["volume"])).pack(fill="x", pady=(4, 0))
        ctk.CTkButton(page, text="Remettre le compteur du jour à zéro", fg_color="#2a2c3d", hover_color="#3b3f5c", command=self.reset_today).pack(fill="x", pady=(12, 0))
        ctk.CTkLabel(page, text="Raccourci : Espace = démarrer / pause", text_color="#9aa0c0").pack(pady=10)

    def slider(self, parent, key, text, lo, hi):
        label = ctk.CTkLabel(parent, text="", anchor="w")
        label.pack(anchor="w", pady=(12, 0))
        s = ctk.CTkSlider(parent, from_=lo, to=hi, number_of_steps=hi - lo, command=lambda v: self.set_cfg(key, int(v)))
        s.set(self.cfg[key])
        s.pack(fill="x")
        for event in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            s._canvas.unbind(event)
        self.sliders[key] = (s, label, text)
        label.configure(text=f"{text} : {self.cfg[key]}")

    def set_cfg(self, key, value):
        changed = self.cfg[key] != value
        self.cfg[key] = value
        slider, label, text = self.sliders[key]
        slider.set(value)
        label.configure(text=f"{text} : {value}")
        save(self.data)
        if changed and not self.running and key == self.phase:
            self.load_phase()
        else:
            self.refresh_ui()

    def apply_preset(self, name):
        focus, short, long = PRESETS[name]
        for key, value in (("focus", focus), ("short", short), ("long", long)):
            self.set_cfg(key, value)

    def toggle_option(self, key, value):
        self.cfg[key] = value
        save(self.data)
        if key == "top":
            self.attributes("-topmost", value)

    def reset_today(self):
        self.data["stats"].pop(datetime.now().date().isoformat(), None)
        save(self.data)
        self.refresh_stats()

    def add_thought(self):
        text = self.park_entry.get().strip()
        if text:
            self.data["parking"].append(text)
            self.park_entry.delete(0, "end")
            save(self.data)
            self.render_parking()

    def remove_thought(self, index):
        self.data["parking"].pop(index)
        save(self.data)
        self.render_parking()

    def render_parking(self):
        for child in self.park_list.winfo_children():
            child.destroy()
        for i, text in enumerate(self.data["parking"]):
            row = ctk.CTkFrame(self.park_list, fg_color="#23253a")
            row.pack(fill="x", pady=3)
            ctk.CTkLabel(row, text=text, wraplength=290, justify="left", anchor="w").pack(side="left", fill="x", expand=True, padx=10, pady=6)
            ctk.CTkButton(row, text="✓", width=32, height=28, fg_color="#2f6f5e", hover_color="#3f8f7a", command=lambda n=i: self.remove_thought(n)).pack(side="right", padx=6)

    def on_space(self, event):
        focused = self.focus_get()
        if focused is not None and focused.winfo_class() in ("Entry", "Text"):
            return
        self.toggle()

    def duration(self):
        return self.cfg[self.phase] * 60

    def load_phase(self):
        self.running = False
        self.total = self.remaining = self.duration()
        self.tip.configure(text=random.choice(TIPS[self.phase]))
        self.refresh_ui()

    def toggle(self):
        if self.running:
            self.running = False
        else:
            self.end = time.time() + self.remaining
            self.running = True
        self.refresh_ui()

    def extend(self):
        self.total += 300
        self.remaining += 300
        self.end += 300

    def skip(self):
        self.finish(skipped=True)

    def finish(self, skipped=False):
        self.running = False
        if self.phase == "focus":
            if not skipped:
                self.record()
                self.done += 1
            nxt = "long" if (self.done % self.cfg["cycles"] == 0 and not skipped) else "short"
        else:
            nxt = "focus"
        if not skipped:
            self.alert()
        self.phase = nxt
        self.load_phase()
        if self.cfg["auto"] and not skipped:
            self.toggle()

    def record(self):
        today = self.data["stats"].setdefault(datetime.now().date().isoformat(), {"sessions": 0, "minutes": 0})
        today["sessions"] += 1
        today["minutes"] += round(self.total / 60)
        save(self.data)

    def alert(self):
        if self.cfg["sound"]:
            play(SOUND_FOCUS_END if self.phase == "focus" else SOUND_BREAK_END, self.cfg["volume"])
        self.deiconify()
        self.lift()
        self.attributes("-topmost", True)
        self.after(1500, lambda: self.attributes("-topmost", self.cfg["top"]))

    def refresh_stats(self):
        self.stats_day = datetime.now().date().isoformat()
        today = self.data["stats"].get(self.stats_day, {"sessions": 0, "minutes": 0})
        hours, minutes = divmod(today["minutes"], 60)
        goal = self.cfg["goal"]
        self.stats.configure(text=f"Aujourd'hui : {today['sessions']} / {goal} pomodoros · {hours} h {minutes:02d}")
        self.goal_bar.set(min(today["sessions"] / goal, 1))
        self.goal_bar.configure(progress_color="#ffd166" if today["sessions"] >= goal else "#4ecdc4")

    def refresh_ui(self):
        name, color = PHASES[self.phase]
        self.phase_label.configure(text=name, text_color=color)
        self.main_btn.configure(
            text="⏸  Pause" if self.running else ("▶  Reprendre" if self.remaining < self.total else "▶  Démarrer"),
            fg_color=color,
            hover_color=color,
            text_color="#1a1b26",
        )
        cycles = self.cfg["cycles"]
        filled = cycles if self.phase == "long" else self.done % cycles
        self.dots.configure(text=" ".join("●" if i < filled else "○" for i in range(cycles)), text_color=color)
        self.refresh_stats()

    def draw(self):
        color = PHASES[self.phase][1]
        frac = self.remaining / self.total if self.total else 0
        c = self.canvas
        c.delete("all")
        c.create_oval(24, 24, 276, 276, outline=TRACK, width=16)
        if frac > 0.001:
            c.create_arc(24, 24, 276, 276, start=90, extent=-min(frac * 360, 359.9), style="arc", outline=color, width=16)
        secs = int(self.remaining + 0.999)
        c.create_text(150, 135, text=f"{secs // 60:02d}:{secs % 60:02d}", fill="#ffffff", font=("Segoe UI", 54, "bold"))
        if self.running:
            sub = "Fini à " + datetime.fromtimestamp(self.end).strftime("%H:%M")
        else:
            sub = "En pause" if self.remaining < self.total else "Prêt ?"
        c.create_text(150, 195, text=sub, fill="#9aa0c0", font=("Segoe UI", 14))

    def tick(self):
        if self.running:
            self.remaining = max(0, self.end - time.time())
            if self.remaining <= 0:
                self.finish()
        if self.stats_day != datetime.now().date().isoformat():
            self.refresh_stats()
        self.draw()
        secs = int(self.remaining + 0.999)
        self.title(f"{secs // 60:02d}:{secs % 60:02d} · {PHASES[self.phase][0].capitalize()}" if self.running else "Pomodoro")
        self.after(200, self.tick)

    def close(self):
        self.data["task"] = self.task.get()
        save(self.data)
        self.destroy()


if __name__ == "__main__":
    App().mainloop()
