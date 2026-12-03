# NaviSense: Görme Engelliler İçin Akıllı Nesne Tespiti ve Sesli Destek

Videodaki nesneleri YOLOv8n ile tespit edip ByteTrack ile takip eden, yakın nesneler için
Türkçe sesli uyarı veren (ör. "önde yakın kişi") bir masaüstü demo uygulaması.
Ses Piper ile çevrimdışı üretilir; kurulumdan sonra internet gerekmez.

Yakınlık, nesne kutusunun görüntüyü kaplama oranından tahmin edilir; metre cinsinden
mesafe ölçülmez. Yön, kutu merkezinin görüntünün sol / orta / sağ üçte birinde olmasına göre belirlenir.

## Proje ve katkı
Yapay zekâ dersi kapsamında geliştirilen ekip projesinin sunumu 3 Aralık 2026 tarihinde tamamlandı.
Tuğra İnan proje koordinasyonunu üstlendi ve ilk prototipi yapay zekâ araçlarından destek alarak geliştirdi.
Ardından ekip arkadaşıyla dönüşümlü üç hata ayıklama turunda uygulamayı kararlı hale getirmeye yönelik çalıştı.

## Bu GitHub deposunda bulunanlar
Teslim arşivindeki uygulama kodu ve `requirements.txt` aynen korunmuştur. Eklenen
`scripts/prepare_assets.py` yalnızca gerekli model dosyalarını yerel klasöre hazırlar.
Model ağırlıkları, örnek videolar ve COCO veri kümesi GitHub deposuna dahil değildir.
Kaynak dosyalarının sözdizimi ve teslim arşiviyle eşitliği kontrol edildi; tüm bağımlılıklarla
baştan kurup uygulamayı çalıştırma testi yapılmadı. Bu nedenle kurulumun her Windows
bilgisayarında sorunsuz işleyeceği henüz doğrulanmış değildir.

## Model ve video dosyalarını hazırlama
Kurulumdan sonra aşağıdaki dosyalar `models/` klasöründe bulunmalıdır:
- `yolov8n.pt`: [Ultralytics YOLOv8 model sayfası](https://docs.ultralytics.com/models/yolov8/).
- `tr_TR-dfki-medium.onnx` ve `tr_TR-dfki-medium.onnx.json`:
  [Piper Türkçe model dosyaları](https://huggingface.co/rhasspy/piper-voices/tree/main/tr/tr_TR/dfki/medium).

Kurulum aracıyla resmî kaynaklardan yalnızca modelleri indirebilirsiniz:
`python scripts/prepare_assets.py --download-models`.
Orijinal teslim ZIP dosyasına sahipseniz oradaki model dosyalarını yerel projeye kopyalamak için
`python scripts/prepare_assets.py --from-zip "C:\Yol\NaviSense_Teslim.zip"` komutunu,
videoları da yerel klasöre çıkarmak için buna `--include-videos` seçeneğini ekleyin.
Ardından `python scripts/prepare_assets.py` ile üç gerekli dosyanın varlığını kontrol edin.

Modeller hazırlandıktan sonra uygulamada **Başka video seç** ile bilgisayarınızdaki bir videoyu açın.
Varsayılan gündüz/gece seçenekleri ancak `videos/gunduz.mp4` ve `videos/gece.mp4`
dosyaları yerel olarak varsa çalışır. Ses ve tespit modelleri olmadan demo çalışmaz.
COCO veri kümesi demoyu çalıştırmak için gerekli değildir.

## Kurulum

`NaviSense` klasöründe `.venv` yoktur. Sanal ortam bir kez kurulmalıdır (internet gerekir, yaklaşık 1,3 GB indirme).

1. Python 3.13 (64 bit, Tcl/Tk seçeneği açık) kurun.
2. `NaviSense` klasörünü VS Code ile açın (`File > Open Folder`).
3. VS Code terminalinde (`Terminal > New Terminal`) şu komutları çalıştırın:

   ```
   python -m venv .venv
   .venv\Scripts\python.exe -m pip install -r requirements.txt
   .venv\Scripts\python.exe scripts\prepare_assets.py --download-models
   ```

4. Sağ alttan Python yorumlayıcısı olarak `.venv` ortamını seçin. Orijinal teslim ZIP
   dosyanız varsa yukarıdaki indirme komutu yerine `--from-zip` seçeneğini kullanabilirsiniz.

Uygulama yalnızca Windows'ta çalışır.

## Çalıştırma (VS Code)

`main.py` dosyasını açıp sağ üstteki **Run (▶)** düğmesine basın.

Uygulamada gündüz/gece örnek videosunu ya da **Başka video seç…** ile herhangi bir videoyu seçip
**Başlat**'a basın. Boşluk tuşu duraklatır, Esc durdurur. İlk başlatmada model birkaç saniyede yüklenir.

## Klasör yapısı

| Konum | İçerik |
|---|---|
| `main.py` | Uygulamayı başlatır. |
| `app/window.py` | Arayüz (video seçimi, düğmeler, görüntü, tespit tablosu). |
| `app/video.py` | Videoyu arka planda oynatır; tespit, çizim ve uyarıyı birleştirir. |
| `app/detector.py` | YOLOv8n + ByteTrack tespiti; yön ve yakınlık hesabı. |
| `app/alerts.py` | Hangi nesnenin ne zaman anons edileceği. |
| `app/speech.py` | Piper ile Türkçe ses üretimi ve çalma. |
| `app/drawing.py` | Kutuları ve etiketleri kareye çizer. |
| `app/config.py` | Dosya yolları, hedef sınıflar, yakınlık eşikleri. |
| `models/` | Kullanıcının indireceği YOLOv8n ve Türkçe ses modeli. |
| `videos/` | Yerel örnek videolar için klasör; videolar depoya dahil değildir. |
| `data/` | Değerlendirme verileri için yerel klasör; veri kümesi depoya dahil değildir. |

## Uyarı kuralları

| Kutunun görüntüye oranı | Yakınlık | Sesli uyarı |
|---|---|---|
| < %1 | Uzak | Hayır |
| %1 – %3 | Orta | Hayır |
| %3 – %8 | Yakın | Evet |
| ≥ %8 | Çok yakın | Evet |

Yalnızca takip kimliği almış nesneler anons edilir. Bir anons bittikten sonra en az 1,5 sn
beklenir; aynı nesne 6 sn içinde tekrar anons edilmez (yakından çok yakına geçerse edilir).
Ses çalarken gelen uyarılar biriktirilmez. Güven eşiği 0,25 – 0,90 arasında ayarlanabilir.

Desteklenen 11 sınıf: kişi, araba, trafik ışığı, sandalye, cep telefonu, otobüs, kamyon,
bisiklet, dur işareti, yangın musluğu, bank.

## Sınırlılıklar

Bu bir araştırma prototipidir; görme engelli kullanıcılarla saha testi yapılmamıştır ve
baston, rehber köpek ya da refakatçinin yerine geçmez. Model COCO üzerinde nesnelerin yaklaşık
%42'sini kaçırmaktadır (recall %57,54). Çukur, merdiven gibi engeller tespit edilmez.

## Raporlanan ölçümler

Aşağıdaki değerler proje teslim README’sinden aktarılmıştır. Bu depoda değerlendirme betiği ve ham ölçüm çıktıları bulunmadığı için bu hazırlık sırasında bağımsız olarak yeniden doğrulanmamıştır.

Rapordaki başarı değerleri COCO val2017 doğrulama kümesinin 5.000 görüntüsünde, yukarıdaki
11 sınıf için, 640 piksel girdi ve 0,25 güven eşiğiyle ölçülmüştür. Uygulama bu değerleri
yeniden hesaplamaz; rapor sabittir. YOLOv8s yalnızca karşılaştırma deneyinde kullanılmıştır,
demoda bulunmaz.

| Model | Precision | Recall | F1 | mAP50–95 |
|---|---:|---:|---:|---:|
| YOLOv8n | %78,15 | %57,54 | %66,28 | %38,28 |
| YOLOv8s | %78,09 | %65,38 | %71,17 | %45,27 |

## Kaynaklar ve lisanslar

- YOLOv8 (Ultralytics, AGPL-3.0) — https://docs.ultralytics.com/models/yolov8/
- ByteTrack — https://arxiv.org/abs/2110.06864
- COCO (anotasyonlar CC BY 4.0, görüntüler Flickr kaynaklı ve kendi lisanslarıyla) — https://cocodataset.org/
- Piper (GPL-3.0) — https://github.com/OHF-Voice/piper1-gpl
- Türkçe ses modeli dfki-medium, DFKI veri kümesinden eğitilmiştir (CC BY-NC-SA 4.0, ticari olmayan kullanım) —
  https://huggingface.co/rhasspy/piper-voices/tree/main/tr/tr_TR/dfki/medium
