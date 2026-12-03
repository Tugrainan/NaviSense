"""Türkçe metni Piper ile çevrimdışı sese çevirir ve Windows'ta çalar.

Ses çalarken gelen yeni uyarı beklemeye alınmaz, atlanır; böylece eski
uyarılar birikip gecikmeli okunmaz. Olası tüm uyarı cümleleri açılışta
bir kez sese çevrilip %TEMP% altındaki klasörde saklanır.
"""

import ctypes
import hashlib
import tempfile
import threading
import time
import wave
import winsound
from pathlib import Path

from .config import VOICE_MODEL

CACHE_DIR = Path(tempfile.gettempdir()) / "nesne_tespiti_ses"


def short_path(path):
    """Windows 8.3 kısa yolu (ör. C:\\Users\\YALN~1\\...)."""
    buffer = ctypes.create_unicode_buffer(1024)
    if ctypes.windll.kernel32.GetShortPathNameW(str(path), buffer, len(buffer)):
        return buffer.value
    return str(path)


class Speaker:
    def __init__(self, phrases=()):
        self.voice = None
        self.error = None
        self.finished_at = float("-inf")  # son anonsun bittiği an (time.monotonic)
        self.stop = threading.Event()
        self.lock = threading.Lock()
        # Ses modelini ve cümleleri arka planda hazırla; uyarılar gecikmesin.
        self.worker = threading.Thread(target=self._prepare, args=(phrases,), daemon=True)
        self.worker.start()

    def say(self, text):
        """Ses boşsa metni okumaya başlar ve True döner; meşgulse False."""
        with self.lock:
            if self.worker.is_alive():
                return False
            self.stop.clear()
            self.worker = threading.Thread(target=self._speak, args=(text,), daemon=True)
            self.worker.start()
            return True

    def cancel(self):
        self.stop.set()

    def _prepare(self, phrases):
        try:
            for text in phrases:
                self._wav(text)
            self._load_voice()
        except Exception as exc:
            self.error = str(exc)

    def _load_voice(self):
        if self.voice is None:
            from piper import PiperVoice
            from piper.phonemize_espeak import ESPEAK_DATA_DIR

            # eSpeak Türkçe karakterli yolları açamıyor ve programı kapatıyor.
            espeak = short_path(ESPEAK_DATA_DIR)
            if not espeak.isascii():
                raise RuntimeError(
                    "Ses için projeyi Türkçe karakter içermeyen bir klasöre taşıyın."
                )
            self.voice = PiperVoice.load(VOICE_MODEL, espeak_data_dir=espeak)
        return self.voice

    def _wav(self, text):
        """Metnin ses dosyasını ve süresini döner; yoksa üretir."""
        path = CACHE_DIR / (hashlib.md5(text.encode()).hexdigest()[:16] + ".wav")
        if not path.is_file():
            voice = self._load_voice()
            CACHE_DIR.mkdir(exist_ok=True)
            temporary = path.with_suffix(".tmp")
            with wave.open(str(temporary), "wb") as file:
                voice.synthesize_wav(text, file)
            temporary.replace(path)
        with wave.open(str(path)) as file:
            return path, file.getnframes() / file.getframerate()

    def _speak(self, text):
        try:
            path, seconds = self._wav(text)
            self.error = None
            if self.stop.is_set():
                return
            winsound.PlaySound(str(path), winsound.SND_FILENAME | winsound.SND_ASYNC)
            if self.stop.wait(seconds):
                winsound.PlaySound(None, 0)
        except Exception as exc:
            self.error = str(exc)
        finally:
            self.finished_at = time.monotonic()
