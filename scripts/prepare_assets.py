"""Prepare local model files for the NaviSense desktop demo.

Use the original delivery ZIP locally, or download models from upstream hosts.
This tool does not install Python packages or upload any media to GitHub.
"""

import argparse
import json
import shutil
import sys
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MODELS = {
    "yolov8n.pt": "https://github.com/ultralytics/assets/releases/download/v8.3.0/yolov8n.pt",
    "tr_TR-dfki-medium.onnx": (
        "https://huggingface.co/rhasspy/piper-voices/resolve/main/"
        "tr/tr_TR/dfki/medium/tr_TR-dfki-medium.onnx"
    ),
    "tr_TR-dfki-medium.onnx.json": (
        "https://huggingface.co/rhasspy/piper-voices/resolve/main/"
        "tr/tr_TR/dfki/medium/tr_TR-dfki-medium.onnx.json"
    ),
}
VIDEOS = ("gunduz.mp4", "gece.mp4")


def copy_from_archive(archive_path: Path, include_videos: bool) -> None:
    files = [(f"models/{name}", ROOT / "models" / name) for name in MODELS]
    if include_videos:
        files.extend((f"videos/{name}", ROOT / "videos" / name) for name in VIDEOS)

    with zipfile.ZipFile(archive_path) as archive:
        for relative, target in files:
            candidates = (relative, f"NaviSense_Teslim/{relative}")
            entry = next((name for name in candidates if name in archive.namelist()), None)
            if entry is None:
                raise FileNotFoundError(f"Arşivde bulunamadı: {relative}")
            target.parent.mkdir(parents=True, exist_ok=True)
            temporary = target.with_name(target.name + ".partial")
            try:
                with archive.open(entry) as source, temporary.open("wb") as output:
                    shutil.copyfileobj(source, output)
                if temporary.stat().st_size == 0:
                    raise ValueError(f"Boş dosya: {entry}")
                temporary.replace(target)
            finally:
                temporary.unlink(missing_ok=True)
            print(f"Hazır: {target.relative_to(ROOT)}")


def download_models() -> None:
    for name, url in MODELS.items():
        target = ROOT / "models" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.is_file() and target.stat().st_size:
            print(f"Zaten var: {target.relative_to(ROOT)}")
            continue
        temporary = target.with_name(target.name + ".partial")
        print(f"İndiriliyor: {name}")
        try:
            request = urllib.request.Request(url, headers={"User-Agent": "NaviSense-setup/1.0"})
            with urllib.request.urlopen(request, timeout=60) as source, temporary.open("wb") as output:
                shutil.copyfileobj(source, output)
            if temporary.stat().st_size == 0:
                raise ValueError(f"Boş indirme: {name}")
            temporary.replace(target)
        finally:
            temporary.unlink(missing_ok=True)


def check() -> bool:
    missing = [name for name in MODELS if not (ROOT / "models" / name).is_file()]
    if missing:
        print("Eksik model dosyaları: " + ", ".join(missing))
        return False
    for name in MODELS:
        if not (ROOT / "models" / name).stat().st_size:
            print(f"Boş model dosyası: {name}")
            return False
    config = ROOT / "models" / "tr_TR-dfki-medium.onnx.json"
    try:
        with config.open(encoding="utf-8") as stream:
            json.load(stream)
    except (OSError, ValueError) as exc:
        print(f"Ses modeli yapılandırması okunamadı: {exc}")
        return False
    print("Üç model dosyası hazır. Python bağımlılıkları ve video çalıştırma burada test edilmedi.")
    for name in VIDEOS:
        path = ROOT / "videos" / name
        print(f"{name}: {'var' if path.is_file() else 'yok; uygulamada başka video seçilebilir'}")
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sources = parser.add_mutually_exclusive_group()
    sources.add_argument("--from-zip", type=Path, metavar="TESLIM.zip")
    sources.add_argument("--download-models", action="store_true")
    parser.add_argument(
        "--include-videos", action="store_true",
        help="Teslim ZIP'indeki örnek videoları yalnızca yerel klasöre çıkar",
    )
    args = parser.parse_args()
    if args.include_videos and args.from_zip is None:
        parser.error("--include-videos yalnızca --from-zip ile kullanılabilir")
    try:
        if args.from_zip:
            copy_from_archive(args.from_zip, args.include_videos)
        elif args.download_models:
            download_models()
    except (OSError, ValueError, zipfile.BadZipFile) as exc:
        print(f"Kurulum hatası: {exc}", file=sys.stderr)
        return 1
    return 0 if check() else 1


if __name__ == "__main__":
    raise SystemExit(main())
