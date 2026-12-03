"""YOLOv8n + ByteTrack ile karedeki nesneleri bulur, her nesneye yön ve yakınlık ekler."""

from dataclasses import dataclass

import numpy as np
from ultralytics import YOLO

from .config import LABELS, PROXIMITY_LEVELS, YOLO_WEIGHTS


@dataclass
class Detection:
    label: str
    score: float
    box: tuple  # x1, y1, x2, y2 (piksel)
    track_id: int | None
    direction: str  # Sol / Ön / Sağ
    area: float  # kutu alanı / kare alanı
    proximity: str


def direction_of(box, width):
    center = (box[0] + box[2]) / 2
    if center < width / 3:
        return "Sol"
    return "Ön" if center < 2 * width / 3 else "Sağ"


def proximity_of(area):
    return next(name for limit, name in PROXIMITY_LEVELS if area >= limit)


class Detector:
    def __init__(self):
        self.model = YOLO(str(YOLO_WEIGHTS))
        self.classes = [i for i, name in self.model.names.items() if name in LABELS]
        # İlk çağrı modeli hazırlar; videonun başında takılma olmasın diye boş kareyle ısıt.
        self.detect(np.zeros((640, 640, 3), np.uint8), 0.25)

    def reset(self):
        """Yeni videoda takip kimlikleri sıfırdan başlasın."""
        for tracker in getattr(self.model.predictor, "trackers", []):
            tracker.reset()

    def detect(self, frame, confidence):
        # ByteTrack düşük skorlu kutuları da takip eşleştirmesinde kullanır.
        # Bu yüzden modele 0.10 veriyoruz, kullanıcının eşiğini sonradan uyguluyoruz.
        # agnostic_nms: aynı araca hem "araba" hem "kamyon" kutusu çıkmasın.
        result = self.model.track(
            frame, persist=True, tracker="bytetrack.yaml", conf=0.10, imgsz=640,
            agnostic_nms=True, classes=self.classes, device="cpu", verbose=False,
        )[0]
        height, width = frame.shape[:2]
        found = []
        for box in result.boxes:
            score = box.conf.item()
            if score < confidence:
                continue
            xyxy = tuple(box.xyxy[0].tolist())
            area = (xyxy[2] - xyxy[0]) * (xyxy[3] - xyxy[1]) / (width * height)
            found.append(Detection(
                label=LABELS[self.model.names[int(box.cls.item())]],
                score=score,
                box=xyxy,
                track_id=None if box.id is None else int(box.id.item()),
                direction=direction_of(xyxy, width),
                area=area,
                proximity=proximity_of(area),
            ))
        return sorted(found, key=lambda d: d.score, reverse=True)
