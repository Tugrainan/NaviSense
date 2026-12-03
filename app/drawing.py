"""Tespit kutularını ve etiketleri kareye çizer.
OpenCV Türkçe karakter yazamadığı için çizim PIL ile yapılır."""

from functools import lru_cache

import cv2
from PIL import Image, ImageDraw, ImageFont

COLORS = {"Uzak": "#526077", "Orta": "#1677c8", "Yakın": "#ae511a", "Çok yakın": "#b62031"}


@lru_cache(maxsize=4)
def font(size):
    try:
        return ImageFont.truetype("segoeui.ttf", size)
    except OSError:
        return ImageFont.load_default(size=size)


def draw_detections(frame, detections):
    image = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
    draw = ImageDraw.Draw(image)
    text_font = font(max(15, image.width // 75))
    line = max(2, image.width // 650)
    for d in detections:
        color = COLORS[d.proximity]
        draw.rectangle(d.box, outline=color, width=line)
        tag = f" #{d.track_id}" if d.track_id is not None else ""
        text = f"{d.label}{tag}  %{d.score * 100:.0f}  | {d.direction} | {d.proximity}"
        left, top, right, bottom = draw.textbbox((0, 0), text, font=text_font)
        w, h = right + 8, bottom - top + 8
        x = max(0, min(d.box[0], image.width - w))
        y = max(0, d.box[1] - h)
        draw.rectangle((x, y, x + w, y + h), fill=color)
        draw.text((x + 4, y + 4 - top), text, fill="white", font=text_font)
    return image
