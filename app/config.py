"""Ortak ayarlar: dosya yolları, hedef sınıflar ve yakınlık eşikleri."""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
YOLO_WEIGHTS = ROOT / "models" / "yolov8n.pt"
VOICE_MODEL = ROOT / "models" / "tr_TR-dfki-medium.onnx"
DAY_VIDEO = ROOT / "videos" / "gunduz.mp4"
NIGHT_VIDEO = ROOT / "videos" / "gece.mp4"

# COCO sınıf adı -> ekranda ve seste kullanılan Türkçe ad
LABELS = {
    "person": "Kişi",
    "car": "Araba",
    "traffic light": "Trafik ışığı",
    "chair": "Sandalye",
    "cell phone": "Cep telefonu",
    "bus": "Otobüs",
    "truck": "Kamyon",
    "bicycle": "Bisiklet",
    "stop sign": "Dur işareti",
    "fire hydrant": "Yangın musluğu",
    "bench": "Bank",
}

# Kutunun kareyi kaplama oranına göre göreli yakınlık (metre değil).
PROXIMITY_LEVELS = [(0.08, "Çok yakın"), (0.03, "Yakın"), (0.01, "Orta"), (0.0, "Uzak")]
ALERT_LEVELS = ("Yakın", "Çok yakın")
