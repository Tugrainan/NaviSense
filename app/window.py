"""Tkinter arayüzü: video seçimi, oynatma düğmeleri, görüntü ve tespit tablosu."""

import ctypes
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from PIL import ImageTk

from .alerts import all_alert_texts
from .config import DAY_VIDEO, LABELS, NIGHT_VIDEO
from .speech import Speaker
from .video import VideoWorker

BOLD = ("Segoe UI", 10, "bold")


class App:
    def __init__(self, root):
        self.root = root
        self.speaker = Speaker(all_alert_texts(LABELS.values()) + ["Sesli uyarı hazır."])
        self.worker = VideoWorker(self.speaker)
        self.videos = {"Gündüz videosu": DAY_VIDEO, "Gece videosu": NIGHT_VIDEO}
        self.image = None
        self.photo = None
        self.alert_text = None

        root.title("NaviSense: Görme Engelliler İçin Akıllı Nesne Tespiti ve Sesli Destek")
        root.geometry("1200x760")
        root.minsize(900, 580)
        root.protocol("WM_DELETE_WINDOW", self.close)
        root.bind("<space>", self.on_space)
        root.bind("<Escape>", lambda _: self.stop())
        ttk.Style().theme_use("clam")
        self.build()
        self.poll()

    def build(self):
        side = ttk.Frame(self.root, padding=12)
        side.pack(side="left", fill="y")
        view = ttk.Frame(self.root, padding=(0, 12, 12, 12))
        view.pack(side="left", fill="both", expand=True)

        ttk.Label(side, text="Video", font=BOLD).pack(anchor="w")
        self.video_name = tk.StringVar(value="Gündüz videosu")
        self.video_box = ttk.Combobox(side, textvariable=self.video_name, state="readonly",
                                      values=list(self.videos), width=30)
        self.video_box.pack(fill="x", pady=4)
        self.file_button = ttk.Button(side, text="Başka video seç…", command=self.choose_video)
        self.file_button.pack(fill="x")

        self.conf_text = tk.StringVar(value="Güven eşiği: 0,25")
        ttk.Label(side, textvariable=self.conf_text, font=BOLD).pack(anchor="w", pady=(14, 0))
        self.conf = tk.DoubleVar(value=0.25)
        # 0,25 altı seçilmez: ByteTrack bu skorlarla yeni takip başlatmıyor.
        ttk.Scale(side, from_=0.25, to=0.90, variable=self.conf,
                  command=self.set_confidence).pack(fill="x")

        self.start_button = ttk.Button(side, text="Başlat", command=self.start)
        self.start_button.pack(fill="x", pady=(14, 4))
        row = ttk.Frame(side)
        row.pack(fill="x")
        self.pause_button = ttk.Button(row, text="Duraklat", command=self.toggle_pause, state="disabled")
        self.pause_button.pack(side="left", expand=True, fill="x", padx=(0, 4))
        self.stop_button = ttk.Button(row, text="Durdur", command=self.stop, state="disabled")
        self.stop_button.pack(side="left", expand=True, fill="x")

        self.sound_on = tk.BooleanVar(value=True)
        ttk.Checkbutton(side, text="Sesli uyarılar", variable=self.sound_on,
                        command=self.set_sound).pack(anchor="w", pady=(12, 2))
        ttk.Button(side, text="Sesi dene", command=self.test_sound).pack(fill="x")

        ttk.Label(side, text="Bu karedeki nesneler", font=BOLD).pack(anchor="w", pady=(14, 4))
        self.table = ttk.Treeview(side, columns=("name", "score", "dir", "prox"),
                                  show="headings", height=10)
        for key, title, width in [("name", "Nesne / ID", 110), ("score", "Güven", 55),
                                  ("dir", "Yön", 50), ("prox", "Yakınlık", 80)]:
            self.table.heading(key, text=title)
            self.table.column(key, width=width, anchor="w" if key == "name" else "center")
        self.table.pack(fill="both", expand=True)
        ttk.Label(side, text="Boşluk: duraklat / devam   ·   Esc: durdur",
                  foreground="#526077").pack(anchor="w", pady=(6, 0))

        self.canvas = tk.Canvas(view, bg="#101b2c", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Configure>", self.on_resize)
        self.progress = ttk.Progressbar(view, maximum=1)
        self.progress.pack(fill="x", pady=(8, 4))
        self.status = tk.StringVar(value="Bir video seçip Başlat'a basın.")
        ttk.Label(view, textvariable=self.status).pack(anchor="w")
        self.alert = tk.StringVar(value="Son sesli uyarı: —")
        ttk.Label(view, textvariable=self.alert, foreground="#526077").pack(anchor="w")

    # --- kullanıcı işlemleri ---

    def choose_video(self):
        name = filedialog.askopenfilename(
            parent=self.root, title="Video seçin",
            filetypes=[("Video", "*.mp4 *.avi *.mov *.mkv *.webm"), ("Tüm dosyalar", "*.*")],
        )
        if name:
            path = Path(name)
            self.videos[path.name] = path
            self.video_box.configure(values=list(self.videos))
            self.video_name.set(path.name)

    def set_confidence(self, _=None):
        value = round(self.conf.get(), 2)
        self.worker.confidence = value
        self.conf_text.set(f"Güven eşiği: {value:.2f}".replace(".", ","))

    def set_sound(self):
        self.worker.sound_on = self.sound_on.get()
        if not self.worker.sound_on:
            self.speaker.cancel()

    def test_sound(self):
        if self.speaker.say("Sesli uyarı hazır."):
            self.worker.last_alert = "Sesli uyarı hazır."
        else:
            self.alert.set("Ses modeli hazırlanıyor veya ses çalıyor.")

    def start(self):
        if self.worker.running():
            return
        self.worker.start(self.videos[self.video_name.get()])
        self.set_running(True)
        self.status.set("Model yükleniyor…")

    def toggle_pause(self):
        if self.worker.running():
            paused = self.worker.toggle_pause()
            self.pause_button.configure(text="Devam et" if paused else "Duraklat")
            self.status.set("Duraklatıldı." if paused else "Oynatılıyor.")

    def on_space(self, event):
        # Odaktaki düğme boşluk tuşunu zaten kendisi işler; ikinci kez tetikleme.
        if event.widget.winfo_class() not in ("TButton", "TCheckbutton"):
            self.toggle_pause()

    def stop(self):
        if self.worker.running():
            self.worker.stop()
            self.status.set("Durduruluyor…")

    def close(self):
        self.worker.stop()
        self.root.destroy()

    # --- ekran güncelleme ---

    def set_running(self, running):
        self.start_button.configure(state="disabled" if running else "normal")
        self.pause_button.configure(state="normal" if running else "disabled", text="Duraklat")
        self.stop_button.configure(state="normal" if running else "disabled")
        self.video_box.configure(state="disabled" if running else "readonly")
        self.file_button.configure(state="disabled" if running else "normal")

    def poll(self):
        """Arka plandaki video işinden gelen sonuçları 40 ms'de bir ekrana yansıtır."""
        frame, self.worker.frame = self.worker.frame, None
        if frame:
            self.show(*frame)
        while not self.worker.finished.empty():
            self.on_finished(self.worker.finished.get())
        if self.speaker.error:
            text = f"Ses hatası: {self.speaker.error}"
        else:
            text = f"Son sesli uyarı: {self.worker.last_alert or '—'}"
        if text != self.alert_text:  # yalnızca değişince yaz, bilgi mesajlarını ezme
            self.alert_text = text
            self.alert.set(text)
        self.root.after(20, self.poll)

    def show(self, image, detections, index, total, ms):
        self.image = image
        self.redraw()
        self.table.delete(*self.table.get_children())
        for d in detections[:12]:
            name = d.label if d.track_id is None else f"{d.label} #{d.track_id}"
            self.table.insert("", "end", values=(name, f"%{d.score * 100:.0f}", d.direction, d.proximity))
        self.progress["value"] = min(index / total, 1) if total else 0
        playing = self.worker.running() and not self.worker.stopped.is_set()
        if playing and not self.worker.paused.is_set():
            self.status.set(f"Kare {index} / {total}   ·   {len(detections)} nesne   ·   model {ms:.0f} ms")

    def on_finished(self, error):
        self.set_running(False)
        if error:
            self.status.set("Video işlenemedi.")
            messagebox.showerror("Hata", error, parent=self.root)
        elif self.worker.stopped.is_set():
            self.status.set("Durduruldu.")
        else:
            self.status.set("Video bitti. Başlat ile yeniden oynatabilirsiniz.")

    def on_resize(self, event):
        # Küçültme arka planda yapılsın diye video işine görüntü alanının boyutunu bildir.
        self.worker.view_size = (max(event.width, 2), max(event.height, 2))
        self.redraw()

    def redraw(self):
        w, h = self.canvas.winfo_width(), self.canvas.winfo_height()
        if self.image is None or w < 2 or h < 2:
            return
        image = self.image
        if image.width > w or image.height > h:
            image = image.copy()
            image.thumbnail((w, h))
        self.photo = ImageTk.PhotoImage(image)
        self.canvas.delete("all")
        self.canvas.create_image(w / 2, h / 2, image=self.photo)


def run():
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)  # yüksek çözünürlüklü ekranda bulanıklığı önler
    except (AttributeError, OSError):
        pass
    root = tk.Tk()
    App(root)
    root.mainloop()
