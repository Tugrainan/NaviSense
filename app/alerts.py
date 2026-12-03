"""Hangi nesnenin ne zaman sesli anons edileceğine karar verir.

Kurallar: yalnızca yakın/çok yakın nesneler anons edilir, bir anons bittikten
sonra en az 1,5 sn sessiz kalınır, aynı nesne 6 sn içinde tekrar edilmez.
Nesne bu sürede "yakın"dan "çok yakın"a geçerse yeniden uyarılır.
Takipçi aynı nesneye yeni kimlik verirse (ör. kısa süre görünmez olduğunda)
kutu konumundan aynı nesne olduğu anlaşılır ve tekrar anons edilmez.
"""

from .config import ALERT_LEVELS

MIN_GAP = 1.5
REPEAT_AFTER = 6.0
SAME_OBJECT_IOU = 0.5
SPOKEN_DIRECTION = {"Sol": "solda", "Ön": "önde", "Sağ": "sağda"}


def iou(a, b):
    w = min(a[2], b[2]) - max(a[0], b[0])
    h = min(a[3], b[3]) - max(a[1], b[1])
    if w <= 0 or h <= 0:
        return 0.0
    inter = w * h
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / union


class AlertPolicy:
    def __init__(self):
        self.announced = {}  # takip kimliği -> [zaman, yakınlık, son kutu]

    def pick(self, detections, now):
        self.announced = {k: v for k, v in self.announced.items() if now - v[0] < REPEAT_AFTER}
        for d in detections:  # anons edilmiş nesnelerin güncel konumunu tut
            if d.track_id in self.announced:
                self.announced[d.track_id][2] = d.box
        candidates = [
            d for d in detections
            if d.track_id is not None and d.proximity in ALERT_LEVELS and self._worth(d)
        ]
        # Önce çok yakın olan, sonra tam önümüzdeki, sonra kutusu büyük, sonra güveni yüksek olan.
        return max(
            candidates,
            key=lambda d: (d.proximity == "Çok yakın", d.direction == "Ön", d.area, d.score),
            default=None,
        )

    def _worth(self, detection):
        previous = self.announced.get(detection.track_id)
        if previous is None:
            previous = next(
                (v for v in self.announced.values() if iou(v[2], detection.box) > SAME_OBJECT_IOU),
                None,
            )
        if previous is None:
            return True
        return previous[1] == "Yakın" and detection.proximity == "Çok yakın"

    def mark(self, detection, now):
        self.announced[detection.track_id] = [now, detection.proximity, detection.box]


def alert_text(detection):
    direction = SPOKEN_DIRECTION[detection.direction]
    return f"{direction} {detection.proximity.lower()} {detection.label.lower()}"


def all_alert_texts(labels):
    """Uygulamanın söyleyebileceği tüm cümleler (sesleri önceden hazırlamak için)."""
    return [
        f"{direction} {level.lower()} {label.lower()}"
        for direction in SPOKEN_DIRECTION.values()
        for level in ALERT_LEVELS
        for label in labels
    ]
