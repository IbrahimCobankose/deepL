# Teknik Rapor İçin Notlar

Bu dosya, teknik raporu başka bir sohbette yazabilmek için hazırlandı. Rapordaki her sayı buradan ya da `sonuclar/sonuclar.json` dosyasından alınmalı. **Uydurma sayı kullanılmamalı.**

## 1. Genel bilgi
- **Ders:** CENG418 — Introduction to Deep Learning (İzmir Katip Çelebi Üniversitesi). Ödev tanımı `project.pdf`: açık konulu ekip projesi. Teslim edilecekler: proposal (bitti), kod, teknik rapor, sunum. Teslim tarihi 13.12.2026 idi, uzatıldı; yeni tarih ve sayfa sınırı bilinmiyor, kullanıcıya sorulmalı.
- **Ekip:** İbrahim Çobanköse (220401043), Enes Türkmenoğlu (220401078), Barış Ercan (220401051), Kani Can Köseoğlu (220401064).
- **Başlık:** Konuşmacı Tanıma ile “Kim Konuşuyor?” Tespiti.
- **Amaç:** 4 ekip üyesini sesinden tanımak; bir konuşma kaydında zamana göre “kim, ne zaman konuştu” çizelgesi çıkarmak. Sınıflar: ibrahim, enes, baris, kanican, sessizlik (“konuşma yok”).

## 2. Yazım kuralları (kullanıcı tercihleri)
- Türkçe. Kısa ve öz; gereksiz bölüm yok.
- **Model adı geçmeyecek** (ECAPA-TDNN yazılmayacak). “Çok sayıda konuşmacının sesiyle önceden eğitilmiş hazır bir konuşmacı tanıma modeli” denecek. SpeechBrain kütüphane olarak anılabilir, kaynak: Ravanelli vd., “SpeechBrain: A General-Purpose Speech Toolkit,” arXiv:2106.04624, 2021.
- **Model karşılaştırması sunulmayacak.** Tek yöntem: önceden eğitilmiş model + profil eşleştirme. MLP'den neden vazgeçildiği en fazla 1–2 cümlelik bir gerekçe olarak geçebilir (bkz. §6), tablo halinde karşılaştırma olmayacak.
- Word biçimi proposal ile aynı: Times New Roman, A4, 2 cm kenar boşluğu, ortalanmış başlıklar (Heading 1 = 16 pt kalın, ortalı). Kapak, `Undergraduate Final Thesis I/220401043_ibrahim_cobankose_interim_report.docx` kapağının Türkçesi (proposal'daki kapak: `project_proposal.docx`). Proposal'ı üreten betik: `_kaynak/make_docx.js` (docx-js).
- Kullanıcının elle düzenlediği Word dosyaları yeniden üretilmez, XML üzerinden düzenlenir.

## 3. Proposal'dan sapmalar (raporda açıkça yazılmalı)
| Proposal'da | Gerçekleşen | Neden |
|---|---|---|
| Her kişi ≥ 2 farklı cihazla kayıt | Herkes yalnızca **kendi telefonuyla** kaydetti | Ekibin imkânı |
| Ayrı günde ortak sohbet kaydı + elle etiketleme | Ortak kayıt **yapılamadı**; test kayıtlarından **yapay sohbet** oluşturuldu | Ekip bir araya gelemedi |
| Çapraz cihaz deneyi | Yapılamadı. Yerine İbrahim'in **laptop mikrofonu** kayıtlarıyla sınırlı bir farklı cihaz testi | Başka cihaz kaydı yok |
| Embedding üzerinde MLP sınıflandırıcı | **Profil eşleştirme** (kosinüs benzerliği) | Laptop testinde MLP cihaz farkına çok duyarlıydı (§6) |
| — | Ek olarak bir **web arayüzü** (Gradio) yapıldı | Demo için |

Proposal'daki flowchart (`Sekil1_Akis_Semasi.png`, kaynak `_kaynak/flow.py`) güncellenmeli:
- “MLP Sınıflandırıcı” kutusu → “Profil Eşleştirme (kosinüs benzerliği)”.
- “Sohbet Kaydı” → “Yapay Sohbet (test kayıtlarından)”.
- “Çapraz Cihaz” → “Farklı Cihaz Testi (laptop mikrofonu)”.
- İsteğe bağlı: çıkarım aşamasına “Web arayüzü” kutusu.
- `flow.py` SVG üretir; PNG'ye çevirmek için Edge headless kullanıldı: `msedge --headless --screenshot=flow.png --window-size=1640,1190 --force-device-scale-factor=2 flow.html`.

## 4. Veri
- Kayıt talimatı ve okuma metinleri: `Kayit_Talimati.docx`. Herkes aynı iki metni okudu: Metin 1 “sabah yürüyüşü” (1. oturum), Metin 2 “dedenin eski radyosu” (2. oturum); her oturumda ardından serbest konuşma. Böylece model içerik değil ses öğrenir; test içeriği eğitimde görülmemiştir.
- `ses_kayitlari/` içinde 12 dosya: her kişi için `_1`, `_2`, `_sessizlik`. Telefonlar farklı formatlarda kaydetti (AAC, 44,1–48 kHz, mono/stereo).
- Süreler (dk, baştan ve sondan 0,5 sn kırpılmış): İbrahim 4,37 / 4,00 / 1,01 · Enes 2,53 / 2,92 / 1,04 · Barış 2,37 / 2,06 / 0,99 · Kani Can 3,82 / 3,94 / 0,99 (sırasıyla `_1` / `_2` / sessizlik).
- `ses_kayitlari_laptop/`: İbrahim'in arayüzde laptop mikrofonuyla yaptığı 13 kayıt (4,6–12,2 sn, 44,1 kHz). Eğitime hiç katılmadı. **Yalnızca bir kişi**, bu yüzden sınırlı test.

## 5. Yöntem (son hali)
1. **Ön işleme:** PyAV ile 16 kHz mono; DC kaldırma; konuşma kayıtlarında RMS normalizasyonu (0,05). Baştan ve sondan 0,5 sn (kayıt tuşu sesi) atılır.
2. **Pencereleme:** 1,5 sn pencere, 0,75 sn kayma (%50 örtüşme). Konuşma kayıtlarında enerji kapısı: 25 ms çerçevelerin en az %40'ı, dosyanın 95. yüzdelik seviyesinin 30 dB altından yüksek olmalı (sessiz pencereler atılır).
3. **Oturum bazlı bölme:** `_1` ilk %85 eğitim, son %15 doğrulama; `_2` test. Sessizlik dosyaları zaman bazlı: %0–59,5 eğitim, %59,5–70 doğrulama, %70–100 test. Aynı kayıttan gelen pencereler iki kümeye birden düşmez (veri sızıntısı yok).
4. **Veri artırma (yalnızca eğitim):** Her pencerenin bir kopyası: rastgele alçak geçiren (2,5–6 kHz) ya da yüksek geçiren (150–400 Hz) filtre, gürültü (SNR 10–30 dB), kazanç (0,5–1,5×). Farklı mikrofonları taklit etmek için.
5. **Embedding:** Önceden eğitilmiş, ağırlıkları dondurulmuş konuşmacı modeli (SpeechBrain) her pencereden 192 boyutlu embedding çıkarır.
6. **Ses profilleri:** Her sınıfın eğitim embedding'leri (orijinal + artırılmış, L2 normalize) ortalanır ve yeniden normalize edilir → sınıf başına bir profil vektörü.
7. **Karar:** Kosinüs benzerliği en yüksek profil. En yüksek benzerlik < **0,25** ise “tanınmayan / belirsiz”.
8. **Sohbet çıkarımı:** 1,5 sn pencere, 0,5 sn adım; eşik altı → belirsiz; 5 pencerelik medyan filtre.

Pencere sayıları (eğitim / doğrulama / test): İbrahim 280/51/284 · Enes 160/27/218 · Barış 159/27/161 · Kani Can 206/31/272 · Konuşma yok 187/28/90. Toplam eğitim 992, artırmayla 1984; doğrulama 164; test 1025.

## 6. MLP'den vazgeçilmesi (raporda kısa gerekçe olarak)
İlk sürümde embedding üzerinde MLP (128 gizli nöron, dropout 0,3, sınıf ağırlıklı çapraz entropi, Adam, erken durdurma) eğitildi. Telefon testinde %99,7 doğruluk verdi. Ancak laptop mikrofonu kayıtlarında 1,5 sn'lik pencerelerin yalnızca ~%45'ini doğru tanıdı. Çünkü her kişi tek bir telefonla kaydettiği için sınıflandırıcı kişiyle birlikte telefonun ses karakterini de öğreniyordu. Profil eşleştirme aynı testte ~%74–75'e çıktı ve telefon testinde %99,6'da kaldı. Bu yüzden profil eşleştirme seçildi. Raporda bu, “yöntem seçimi” olarak 1–2 cümleyle anlatılmalı, **karşılaştırma tablosu konmamalı** (kullanıcı isteği).

İç notlar (raporda kullanılmayacak, sadece bilgi için): Daha yeni bir model (WavLM-SV) denendi, daha kötüydü. Yalnızca telefon verisiyle merkezleme, güçlü kanal artırma, NAP ve spektral eşitleme denendi, hiçbiri iyileştirmedi (`_kaynak/robust_exp.log`). Yapay EQ bozulması doğruluğu neredeyse etkilemedi (%98,6). Laptoptaki düşüş büyük ihtimalle tarayıcının ses işlemesinden (gürültü bastırma, yankı engelleme, otomatik kazanç); arayüz bunları kapatıyor. Kullanıcı arayüzün mevcut haliyle iyi çalıştığını söyledi.

## 7. Sonuçlar (son çalıştırma, seed 42 — `sonuclar/sonuclar.json`)
**Doğrulama:** accuracy 1,0.

**Test (2. oturum, 1025 pencere):** accuracy **%99,61**, macro-F1 **0,9949**.

| Sınıf | Precision | Recall | F1 | Destek |
|---|---|---|---|---|
| İbrahim | 0,993 | 1,000 | 0,996 | 284 |
| Enes | 1,000 | 0,991 | 0,995 | 218 |
| Barış | 1,000 | 0,988 | 0,994 | 161 |
| Kani Can | 1,000 | 1,000 | 1,000 | 272 |
| Konuşma yok | 0,978 | 1,000 | 0,989 | 90 |

Confusion matrix'teki 4 hata: 2 Enes penceresi → İbrahim, 2 Barış penceresi → konuşma yok.

**Benzerlik dağılımı (test, konuşma pencereleri):** kendi profiline medyan 0,63 (5. yüzdelik 0,455); ekipteki başka bir kişinin profiline medyan 0,21 (99. yüzdelik 0,525). Eşik 0,25. Ekip dışı iki örnek sesin (SpeechBrain örnek dosyaları) en yakın profile benzerliği < 0,2 → “tanınmayan”.

**Farklı cihaz testi (laptop, yalnızca İbrahim):** 13 kayıt / 112 pencere. Kayıt bazlı **11/13**, pencere bazlı **%75,0**. İbrahim profiline ortalama benzerlik 0,41 (telefon testinde medyan 0,66). Cihaz değişince benzerlik belirgin şekilde düşüyor, ama doğru kişi çoğunlukla hâlâ en yakın profil. Yanlış olan iki kayıt (16.12'de yeniden ölçüldü): laptop_11 en çok “konuşma yok” profiline (0,18) benziyor, konuşmacı profillerine ≤ 0,04; laptop_12 Enes'e 0,28, İbrahim'e 0,23.

**Yapay sohbet (201,1 sn):** zaman bazlı doğruluk **%91,5** (belirsizler yanlış sayıldığında), kararlı tahminlerde %92,0, belirsiz oranı %0,5, medyan filtre olmadan %91,0. Hatalar konuşmacı geçişlerinde ve kısa sessizliklerde toplanıyor. 1,5 sn'lik pencere kısa sessizlikleri yutuyor, bu yüzden tahmini konuşma süreleri gerçekten biraz fazla: gerçek/tahmin (sn) İbrahim 38,5/39,0 · Enes 50,0/52,0 · Barış 46,0/48,0 · Kani Can 43,5/47,0.

**Kod düzeyinde arayüz testleri:** 28/28 telefon klibi (8 sn, 4 kişi × 4 + 4 sessizlik × 3) doğru; ekip dışı 2/2 “tanınmayan”.

## 8. Şekiller (`sonuclar/`)
- `embedding_pca.png`: test embedding'lerinin PCA'sı. Kani Can ve sessizlik çok ayrık; İbrahim, Enes ve Barış birbirine yakın ama ayrılıyor.
- `benzerlik_dagilimi.png`: kendi profiline ve başka kişinin profiline benzerlik histogramı + eşik çizgisi.
- `confusion_matrix.png`: test confusion matrix.
- `sohbet_zaman_cizelgesi.png`: yapay sohbette gerçek ve tahmin edilen konuşmacı şeritleri (sunum için en etkileyici görsel).
- `konusma_sureleri.png`: kişi başı gerçek ve tahmini konuşma süresi.
- Güncellenecek flowchart: `Sekil1_Akis_Semasi.png` (§3).
- Arayüz ekran görüntüleri henüz alınmadı; kullanıcı alabilir (http://127.0.0.1:7860).

## 9. Arayüz (`kod/app.py`, Gradio)
- **“Kaydet ve Tanı”:** Mikrofonla kayıt ya da dosya yükleme. Büyük harflerle konuşan kişi, profillere benzerlik çubukları, 0,5 sn çözünürlüklü zaman çizelgesi. Birden fazla kişi konuşursa “N kişi konuştu” ve kişi başı süre. Eşik bir kaydırıcıyla ayarlanabilir (varsayılan 0,25).
- **“Canlı”:** Mikrofon akışı; her 0,5 sn'de son 1,5 sn için embedding; karar son 3 tahminin (~2,5 sn) ortalama benzerliğiyle; son 30 sn renkli şerit.
- Tarayıcının gürültü bastırma, yankı engelleme ve otomatik kazanç işlemleri kapatılıyor (eğitim verisi bu işlemlerden geçmediği için).
- Ses dosyaları PyAV ile okunuyor (ffmpeg gerekmiyor).
- “Ses Profili Ekle” sekmesi **kaldırıldı** (16.12, kullanıcı isteği): ekip laptop mikrofonuna kayıt yapamıyor.
- Başlatma: `otomatik_baslatmayi_ac.bat` (Windows açılışında arka planda), elle `arayuzu_baslat.bat`.

## 10. Kısıtlar (Tartışma bölümü için)
- Her kişi tek telefonla kaydetti → telefon testi iyimser (kişi = cihaz). Gerçek farklı cihaz ölçümü yalnızca bir kişi için var (laptop, %75 pencere doğruluğu).
- Ortak sohbet kaydı yok; yapay sohbet gerçek sohbetteki üst üste konuşma, söz kesme ve oda akustiğini içermiyor.
- Kapalı küme: 4 kişi. Tanınmayan kişi tespiti yalnızca bir benzerlik eşiğine dayanıyor; ekip dışı sesle sınırlı test (2 örnek).
- Kısa sözler (< 1,5 sn) ve konuşmacı geçişleri hataya açık.
- Üst üste konuşma modellenmiyor.
- Veri küçük: kişi başı ~2–4,5 dk eğitim konuşması.

## 11. Gelecek çalışma
- Her kişiden birden fazla cihazla kayıt; gerçek ortak sohbet kaydı ve elle etiketleme; çapraz cihaz deneyi.
- Daha kısa pencere / geçiş noktası tespiti ile daha keskin konuşmacı sınırları.
- Üst üste konuşma tespiti.
- Daha fazla ekip dışı sesle eşik kalibrasyonu.

## 12. Kod ve dosyalar
- `kod/konusmaci_tanima.ipynb`: tüm akış, çıktıları içinde kayıtlı, Colab uyumlu (ilk hücre Colab'da `speechbrain av` kurar). Üreten betik `_kaynak/build_nb.py` (nbformat).
- `kod/app.py`: arayüz.
- `sonuclar/`: şekiller, `sonuclar.json`, `embeddingler.npz` (profiller ve eşik dahil).
- `_kaynak/`: flowchart, proposal ve notebook üreten betikler; deney betikleri ve logları (`compare_encoders.py`, `robust_exp.py`).
- `.venv/` (Python sanal ortamı) ve `kod/pretrained_models/` (indirilen model) teslime konmamalı.
- Teknolojiler: Python, PyTorch, SpeechBrain, PyAV, NumPy/SciPy, scikit-learn, matplotlib, Gradio, Jupyter.

## 13. Önerilen rapor yapısı
Kapak → Özet → 1. Giriş ve Amaç → 2. Veri Seti → 3. Yöntem (güncel flowchart) → 4. Deneyler ve Sonuçlar → 5. Arayüz → 6. Tartışma ve Kısıtlar → 7. Sonuç ve Gelecek Çalışma → Kaynaklar.

## 18.12 kullanıcı kararı
Laptop (dizüstü) testi rapordan tamamen çıkarıldı: kullanıcı, sonradan PC mikrofonuyla yapılan denemelerin iyi sonuç verdiğini söyledi (bu denemeler ölçülmedi, rapora sayı yazılmadı). Raporda farklı cihaz başarımı "ölçülmedi" olarak geçiyor; sapmalar tablosunda cihaz deneyi "Yapılamadı"; MLP gerekçesi laptop sonucuna değil, kişi=cihaz riskine dayanıyor. Şekil 1 de laptop kutuları olmadan yeniden üretildi.
