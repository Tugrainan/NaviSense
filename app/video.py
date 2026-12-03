"""Videoyu arka planda oynatır: her karede tespit, çizim ve sesli uyarı.

Model bir kareyi videonun kare süresinden yavaş işliyorsa aradaki kareler
atlanır; böylece video gerçek hızında akar ve uyarılar o anki görüntüye ait olur.
Arayüz en son kareyi `frame` alanından, bitiş mesajını `finished` kuyruğundan okur.
"""

import math
import queue
import threading
import time

import cv2
from PIL import Image

from .alerts import MIN_GAP, AlertPolicy, alert_text
from .config import NIGHT_VIDEO
from .drawing import draw_detections

MAX_READ_ERRORS = 60  # bozuk bölümü atlamak için art arda denenecek kare sayısı


class VideoWorker:
    def __init__(self, speaker):
        self.speaker = speaker
        self.detector = None
        self.thread = None
        self.stopped = threading.Event()
        self.paused = threading.Event()
        self.finished = queue.Queue()
        self.frame = None  # (görüntü, tespitler, kare no, toplam kare, ms)
        self.last_alert = None
        self.confidence = 0.25
        self.sound_on = True
        self.view_size = (1280, 720)  # arayüz, görüntü alanının boyutunu buraya yazar

    def running(self):
        return self.thread is not None and self.thread.is_alive()

    def start(self, path):
        if self.running():
            return
        self.stopped.clear()
        self.paused.clear()
        self.frame = self.last_alert = None
        self.thread = threading.Thread(target=self._run, args=(path,), daemon=True)
        self.thread.start()

    def stop(self):
        self.stopped.set()
        self.speaker.cancel()

    def toggle_pause(self):
        if self.paused.is_set():
            self.paused.clear()
        else:
            self.paused.set()
            self.speaker.cancel()
        return self.paused.is_set()

    def _run(self, path):
        try:
            if self.detector is None:
                from .detector import Detector  # ultralytics yavaş yüklenir; pencereyi bekletmesin

                self.detector = Detector()
            self.detector.reset()
            self._play(path)
            self.finished.put(None)
        except Exception as exc:
            self.finished.put(str(exc))

    def _play(self, path):
        video = cv2.VideoCapture(str(path))
        if not video.isOpened():
            raise RuntimeError(f"Video açılamadı: {path.name}")
        try:
            fps = video.get(cv2.CAP_PROP_FPS)
            if not (math.isfinite(fps) and 1 <= fps <= 120):
                fps = 30  # dosyadaki kare hızı bilgisi bozuksa
            total = max(0, int(video.get(cv2.CAP_PROP_FRAME_COUNT)))
            if path == NIGHT_VIDEO:
                video.set(cv2.CAP_PROP_POS_MSEC, 5000)  # kayıt programının açılış ekranını atla
            index = int(video.get(cv2.CAP_PROP_POS_FRAMES))
            shown = 0
            policy = AlertPolicy()
            clock, clock_index = time.monotonic(), index

            while not self.stopped.is_set():
                if self.paused.is_set():
                    self.stopped.wait(0.05)
                    clock, clock_index = time.monotonic(), index
                    continue

                due = clock_index + int((time.monotonic() - clock) * fps)
                while index < due - 1 and video.grab():
                    index += 1
                frame = self._read(video)
                if frame is None:
                    break
                index += 1
                shown += 1

                started = time.perf_counter()
                detections = self.detector.detect(frame, self.confidence)
                ms = (time.perf_counter() - started) * 1000
                self._alert(policy, detections)
                image = draw_detections(frame, detections)
                image.thumbnail(self.view_size, Image.Resampling.BILINEAR)
                self.frame = (image, detections, index, total, ms)

                ahead = (index - clock_index) / fps - (time.monotonic() - clock)
                if ahead > 0:
                    self.stopped.wait(ahead)
        finally:
            video.release()
        if shown == 0 and not self.stopped.is_set():
            raise RuntimeError(f"Videodan görüntü okunamadı: {path.name}")

    def _read(self, video):
        """Bir kare okur; bozuk kareleri atlar, video bitince None döner."""
        for _ in range(MAX_READ_ERRORS):
            ok, frame = video.read()
            if ok:
                return frame
            if video.get(cv2.CAP_PROP_POS_FRAMES) >= video.get(cv2.CAP_PROP_FRAME_COUNT):
                return None
        return None

    def _alert(self, policy, detections):
        # Kullanıcı tam bu karede durdurduysa veya duraklattıysa anons yapma.
        if not self.sound_on or self.stopped.is_set() or self.paused.is_set():
            return
        now = time.monotonic()
        if now - self.speaker.finished_at < MIN_GAP:  # önceki anons bittikten sonra kısa sessizlik
            return
        target = policy.pick(detections, now)
        if target and self.speaker.say(alert_text(target)):
            policy.mark(target, now)
            self.last_alert = alert_text(target)
