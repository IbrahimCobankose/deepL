# Proje Takip Notu (Claude için)

Bu dosya, oturumlar arasında projenin nerede kaldığını hatırlamak için. Her adımdan sonra güncelle.

**Rapor yazılacaksa önce `RAPOR_NOTLARI.md` dosyasını oku** (16.12): tüm sayılar, sapmalar, yazım kuralları ve şekiller orada. Rapor başka bir sohbette yazılacak.

## Bağlam
- **Ders:** CENG418 Derin Öğrenme. Teslim 13.12.2026 idi, **uzatıldı** (yeni tarih: kullanıcıya sorulacak). Teslim: kod + teknik rapor + sunum (proposal hazır).
- **Ekip:** İbrahim Çobanköse (220401043), Enes Türkmenoğlu (220401078), Barış Ercan (220401051), Kani Can Köseoğlu (220401064).
- **Konu:** Konuşmacı tanıma. 4 ekip üyesi + "konuşma yok" = 5 sınıf. Sohbet kaydında zamana göre "kim konuşuyor" çizelgesi.
- **Model:** Önceden eğitilmiş SpeechBrain ECAPA-TDNN (`speechbrain/spkrec-ecapa-voxceleb`, dondurulmuş) → 192-d embedding → **profil eşleştirme** (kişi başı ortalama L2 embedding, kosinüs benzerliği, eşik 0,25 → tanınmayan). 15.12'de kullanıcı onayıyla MLP'den buna geçildi (aşağıya bak).
  - Proposal'da model adı **geçmiyor** (kullanıcı isteği). Rapor ve sunumda da "önceden eğitilmiş konuşmacı modeli" de.
  - Model karşılaştırması **yok** (kullanıcı isteği). Notebook'ta yalnızca profil eşleştirme var. Raporda MLP'den neden vazgeçildiği kısa bir gerekçeyle anlatılabilir ama karşılaştırma tablosu olarak sunulmamalı.
- **Kullanıcı tercihleri:** Türkçe, kısa belgeler. Word belgelerinde Times New Roman, A4, 2 cm kenar boşluğu, ortalanmış başlıklar. Kapak `Undergraduate Final Thesis I/220401043_ibrahim_cobankose_interim_report.docx` kapağının Türkçesi.
- **Kullanıcının elle düzenlediği dosyalara** doğrudan XML üzerinden müdahale et, yeniden üretme (değişiklikleri korunmalı).

## Dosyalar
| Dosya | Durum |
|---|---|
| `project.pdf` | Ödev tanımı |
| `project_proposal.docx` | Bitti (kullanıcı yeniden adlandırdı) |
| `Sekil1_Akis_Semasi.png` | Bitti. Kaynak: scratchpad `flow.py` (SVG → Edge headless ile PNG) |
| `Yapilacaklar.docx` | Ekibin görev listesi (kaynak: scratchpad `make_todo.js`) |
| `Kayit_Talimati.docx` | Ekibe gönderilecek kayıt talimatı + 2 okuma metni (kaynak: scratchpad `make_kayit.js`) |
| `ses_kayitlari/` | 12 dosya geldi (15.12). Uzantılar karışık (.m4a, .m4a.mp4, .m4a.mpeg) ama hepsi MP4/AAC; `kanican _sessizlik` adında boşluk var, regex bunu tolere ediyor |
| `kod/konusmaci_tanima.ipynb` | Çalıştırılmış, çıktılı. Kaynak: scratchpad `build_nb.py` (nbformat ile üretiliyor) |
| `sonuclar/` | `embedding_pca.png`, `benzerlik_dagilimi.png`, `confusion_matrix.png`, `sohbet_zaman_cizelgesi.png`, `konusma_sureleri.png`, `sonuclar.json`, `embeddingler.npz` (profiller + eşik dahil). MLP dosyaları silindi |
| `ses_kayitlari_laptop/` | İbrahim'in arayüzde laptop mikrofonuyla yaptığı 13 kayıt (19:47–19:59, 15.12). Farklı cihaz testi |
| `kod/app.py` | Gradio 6.33 arayüzü: "Kaydet ve Tanı" ve "Canlı" sekmeleri. "Ses Profili Ekle" 16.12'de kullanıcı isteğiyle kaldırıldı (yedek: 16.12 oturumunun scratchpad'inde `app_enroll_backup.py`). Başlatma: `arayuzu_baslat.bat` |
| `RAPOR_NOTLARI.md` | Rapor için her şey (16.12) |
| `_kaynak/` | Eski scratchpad'den kopyalanan üreticiler: `flow.py` (flowchart), `build_nb.py` (notebook), `make_docx.js` (proposal), `make_todo.js`, `make_kayit.js`, `compare_encoders.py`, `robust_exp.py` + log. Aşağıda "scratchpad X" geçen yerlerde dosyalar artık burada |
| `otomatik_baslatmayi_ac.bat` / `otomatik_baslatmayi_kapat.bat` | 16.12: Windows Başlangıç klasörüne `Kim Konusuyor arayuzu.lnk` koyar / kaldırır. Kısayol `baslatma/arka_plan.vbs` dosyasını çalıştırır: gizli pencere, `NO_BROWSER=1`, log `kod/arayuz.log`. Mantık `baslatma/otomatik.ps1` içinde (ASCII, port 7860 dinleyen app.py'yi bulur). **Şu an kurulu ve açık.** Teslimden önce kapatılabilir |
| `paylasim_linki_ac.bat` | 16.12: `SHARE=1` ile app.py'yi başlatır → herkese açık geçici `https://xxxx.gradio.live` linki (pencere açık kaldıkça, en fazla 1 hafta; her başlatmada değişir). Link `kod/paylasim_linki.txt` dosyasına yazılır ve tarayıcıda açılır. Önce 7860'taki arka plan arayüzünü durdurur. Test: 8–10 sn'lik klipler linkten 4–6 sn'de doğru tanındı; 2–3 MB'lık dosyalarda tünel yavaş, zaman aşımı olabiliyor |
| `hf_space/` | Hugging Face Space için hazır dosyalar (app.py, profiller.npz, requirements.txt, README.md). **Yüklenemedi**: HF, Gradio Space'leri ücretsiz CPU'da PRO aboneliğe bağlamış (402). Kullanıcı HF'ye `cobankose` olarak giriş yaptı (token yerel önbellekte). Kullanıcı B'yi (gradio.live) seçti. Kalıcı ücretsiz alternatif: tarayıcıda ONNX ile çalışan statik sürüm + GitHub Pages (yapılmadı) |
| `.venv/` | Proje sanal ortamı (torch cpu, torchaudio, speechbrain 1.1.2, av, nbconvert, gradio). Teslime KOYMA |
| `kod/pretrained_models/` | İndirilen konuşmacı modeli. Teslime koyma |

Çalıştırma: `cd kod && ../.venv/Scripts/python -m jupyter nbconvert --to notebook --execute --inplace konusmaci_tanima.ipynb`

## Veri (gerçekleşen)
- Herkes **kendi telefonuyla**: `<kisi>_1` (Metin 1 + serbest), `<kisi>_2` (Metin 2 + serbest), `<kisi>_sessizlik`. Oturum başı 2–4,4 dk.
- **Birlikte sohbet kaydı YOK** (kullanıcı 15.12'de bildirdi). Yerine `_2` kayıtlarından ve sessizliklerin test kısmından ~200 sn'lik **yapay sohbet** üretiliyor (her turda karışık sıra, 4–10 sn parçalar, %35 olasılıkla 1,5–3 sn sessizlik).
- Bölme: `_1` ilk %85 train, son %15 val; `_2` test; sessizlik zaman bazlı 0–59,5 train / 59,5–70 val / 70–100 test.

## Sonuçlar (profil eşleştirme, 15.12 son çalıştırma)
- Pencere: train 992 (artırmayla 1984), val 164, test 1025. Val doğruluğu 1,0.
- Benzerlik: kendi profili medyan 0,63 (p5 0,45); ekipteki başka kişi medyan 0,21 (p99 0,52). Eşik 0,25.
- Telefon testi: **accuracy 0,9961, macro-F1 0,9949**.
- Laptop (yalnızca İbrahim, 13 kayıt / 112 pencere): kayıt bazlı **11/13**, pencere bazlı **0,750**; İbrahim profiline ort. benzerlik 0,41 (telefonda 0,66). Cihaz farkının gerçek ölçümü budur.
- Yapay sohbet (201 sn): zaman bazlı **0,915**, kararlı 0,920, belirsiz 0,005, yumuşatmasız 0,910.

## MLP → profil eşleştirme kararı (15.12)
- Kullanıcı arayüzü laptop mikrofonuyla denedi, performans kötüydü. 13 kaydın hepsi İbrahim.
- Karşılaştırma (scratchpad `compare_encoders.py`): telefon testi / laptop kayıt / laptop pencere
  - ECAPA+MLP 0,999 / 9 of 13 / 0,446
  - **ECAPA+cosine 0,996 / 11 of 13 / 0,741**
  - WavLM-base-plus-sv+MLP 0,923 / 10 of 13 / 0,464
  - WavLM-SV+cosine 0,810 / 4 of 13 / 0,295
- Sonuç: daha yeni encoder daha iyi değil. MLP telefon farkını ezberliyor (kişi = cihaz). Kullanıcı "Profil benzerliği"ni seçti; notebook + arayüz buna geçirildi. Eski builder: scratchpad `build_nb_mlp_backup.py`.
- Arayüzde laptop profili eklemek (İbrahim, 30 sn): laptop 5-13 pencere doğruluğu 0,57 → 0,79 (11 ve 12 hariç 0,95). laptop_11 ve laptop_12 hiçbir profile benzemiyor (muhtemelen normal konuşma değil).
- **Proposal ve flowchart'ta "MLP Sınıflandırıcı" yazıyor.** Rapor için flowchart güncellenmeli: MLP kutusu → "Profil Eşleştirme (kosinüs)", "Çapraz Cihaz" → "Farklı Cihaz Testi (laptop)", "Sohbet Kaydı" → "Yapay Sohbet".

## Yapılacaklar

### 1. Hazırlık (kayıtlar gelmeden yapılabilir)
- [x] Proposal + flowchart
- [x] Ekip için görev listesi (Word)
- [x] Kayıt talimatı + okuma metinleri (Word)
- [x] `notebook.ipynb` (Colab uyumlu) yaz:
  - [x] Dönüştürme: 16 kHz mono, ses seviyesi normalizasyonu
  - [x] Pencereleme: 1,5 sn, %50 örtüşme; sessiz pencereleri bireysel kayıtlardan at (enerji eşiği)
  - [x] Bölme: oturum bazlı (`_1` → train/val, `_2` → test)
  - [x] Veri artırma (yalnızca train): gürültü, kazanç, rastgele EQ/filtre
  - [x] Embedding çıkarımı + MLP eğitimi (erken durdurma)
  - [x] Değerlendirme: accuracy, macro-F1, confusion matrix, kayıp eğrileri
  - [-] Çapraz cihaz: yapılamadı (başka cihaz kaydı yok)
  - [x] Sohbet çıkarımı: kayan pencere (1,5 sn, 0,5 sn adım), güven eşiği → "belirsiz", medyan filtre, zaman çizelgesi + konuşma süresi grafiği, etikete göre doğru süre oranı
- [x] Notebook'u uçtan uca test et (İbrahim'in kayıtları + gerekirse küçük açık veri / sentetik ses)
- [ ] Teknik rapor (16.12'de başlandı). **LaTeX, IEEEtran conference, Türkçe** (MiKTeX kurulu; `cd rapor && latexmk -pdf rapor.tex`). Dosyalar: `rapor/rapor.tex`, `rapor/kaynaklar.bib` (yalnızca doğrulanmış kaynaklar; künyeler `rapor/kaynaklar_dogrulanmis.md`). Kullanıcı istedikçe adım adım: 1 Başlık/Özet/Giriş ✔ · 2 İlgili Çalışmalar ✔ · 3 Veri Seti ✔ (sapmalar burada yalnızca olgu olarak geçiyor; proposal'la kıyas Tartışma'da) · 4 Yöntem ✔ (Şekil 1 = `rapor/sekil1_akis.png`, üreten `_kaynak/flow_rapor.py`; proposal sürümü `flow.py` aynen duruyor) · 5 Deneyler ve Sonuçlar ✔ (şekiller `rapor/sekil2-4*.png` = `sonuclar/` görsellerinin başlığı kırpılmış hali; laptop sonuçları 16.12'de yeniden ölçülüp doğrulandı: laptop_11 en çok "konuşma yok" (0,18), laptop_12 Enes'e (0,28) atanıyor) · 6 Tartışma/Kısıtlar + Sonuç ✔ (Tablo IV = proposal'dan sapmalar; PDF şu an 6 sayfa, düzen son adımda) · 7 Yapay Zekâ Kullanım Beyanı ✔ (yalnızca Claude; kullanıcı başka araç belirtmedi) + kaynak kontrolü ✔ (19 kaynağın hepsi metinde atıflı) · 8 son kontrol ✔ (16.12: derin öğrenme yönü güçlendirildi → IV-C "Derin Konuşmacı Gömme Ağı": 80 mel fbank, TDNN + SE artık bloklar, dikkatli istatistik havuzlama denklemi, ~20,8 M parametre (yerelde sayıldı), 7205 çıkış, AM-softmax, EER %0,80 (model kartı/hyperparams.yaml); transfer öğrenme çerçevesi; MLP hiperparametreleri (`compare_encoders.py` ile doğrulandı); ince ayar gelecek çalışmaya eklendi. Şekiller atıf sırasına dizildi; PDF 6 sayfa). Teslim için `rapor/` klasörü yeterli: tex, bib, bbl, 4 png, pdf. Kullanıcı kararı (16.12): model adı İlgili Çalışmalar'da ECAPA-TDNN olarak bağlandı (SpeechBrain model kartı kaynak [14]); yöntem metninde "önceden eğitilmiş model" demeye devam
- [ ] Sunum iskeleti (8–10 slayt)
- [x] Demo arayüzü (Gradio, `kod/app.py`)
- [x] Kullanıcı arayüzü gerçek mikrofonla denedi → MLP'den profil eşleştirmeye geçildi
- [-] Demo öncesi laptop profili: uygulanamaz (ekip laptopa konuşamaz)
- [x] 16.12: Kullanıcı mevcut arayüzün (tarayıcı işlemesi kapalı) iyi çalıştığını söyledi. Karşılaştırma yapılmayacak (kullanıcı kararı). `?isleme=acik` seçeneği kodda kalabilir
- [ ] Rapor için flowchart'ı güncelle (MLP → profil eşleştirme, yapay sohbet, laptop testi)

### 2. Kayıtlar geldikten sonra
- [x] Dosya adlarını ve süreleri kontrol et
- [x] Notebook'u gerçek veriyle çalıştır, grafikleri `sonuclar/` klasörüne kaydet
- [ ] Rapora gerçek sonuçları yaz (uydurma sayı yok)
- [ ] Sunuma grafikleri ekle

### 3. Teslim öncesi
- [ ] Rapor + sunum + kod son kontrol
- [ ] Teslim klasörünü düzenle

## Yalnızca telefon verisiyle dayanıklılık denemeleri (15.12, scratchpad `robust_exp.py`, cache `emb_cache/`)
Kullanıcı: ekip laptop mikrofonuna konuşamaz, "Ses Profili Ekle" uygulanamaz. Ölçütler: telefon testi / yapay cihaz bozulması (eğitimde olmayan rastgele FIR+bant+gürültü, 4 kişi) / laptop pencere / laptop kayıt.
- Mevcut (cosine, orijinal+basit artırma): 0,996 / 0,986 / **0,750** / 10 of 13. **En iyisi bu, değiştirilmedi.**
- Merkezleme: laptop 0,49. Güçlü kanal artırma 4x: 0,741 / 11 of 13 (fark gürültü düzeyinde). NAP k=5–40: laptop 0,47–0,62. LTAS spektral eşitleme: telefon 0,983, laptop 0,71.
- Yorum: yapay EQ bozulması modeli neredeyse etkilemiyor. Laptoptaki düşüş mikrofon renginden değil, büyük ihtimalle tarayıcının ses işlemesinden (gürültü bastırma / yankı engelleme / AGC) ya da oda ve mesafeden geliyor.
- Uygulanan: app.py `HEAD` script'i getUserMedia'yı yamalıyor, echoCancellation, noiseSuppression ve autoGainControl kapalı. Karşılaştırma için `?isleme=acik`. Enerji kapısı alt sınırı −60 dBFS. Gerçek mikrofonla **test edilmedi**; kullanıcının denemesi gerekiyor.

## Arayüz (app.py) tasarım kararları
- Profiller `sonuclar/embeddingler.npz` dosyasından geliyor (`profiles`, `threshold`). Skor = sınıf profiline kosinüs benzerliği.
- (Kaldırıldı 16.12) "Ses Profili Ekle" sekmesi vardı; artık yalnızca notebook profilleri kullanılıyor (`Profiles` sınıfı tek profil/sınıf).
- Dosya okuma PyAV ile (`type="filepath"`), çünkü Gradio m4a için ffmpeg istiyor. Canlı mod `type="numpy"` streaming; tarayıcı ~0,1 sn'lik parçalar yolluyor, 0,5 sn birikince tahmin yapılıyor (`gr.skip()`), son 3 benzerliğin ortalaması kullanılıyor.
- Karar: argmax benzerlik; sessizlik profili → "Konuşma yok"; max < eşik → "Tanınmayan kişi". Enerji kapısı: pencere çerçevelerinin ≥%40'ı (p95 − 30 dB) üstünde ve p95 > −50 dBFS.
- Birden fazla kişi (≥2 pencere, tanınmayan hariç) konuşursa kart "N kişi konuştu" diyor ve süre payını gösteriyor.
- Başlatma: `arayuzu_baslat.bat` (sunucu hazır olunca tarayıcıyı kendisi açıyor, port 7860 sabit).
- Test edildi: telefon klipleri 28/28, ekip dışı 2/2 tanınmayan, laptop 10/13 (profilsiz), profil ekleme / sıfırlama çalışıyor.

## Notlar / Riskler
- Proposal'dan sapmalar (raporda belirt): tek cihaz (proposal: ≥2 cihaz), ortak sohbet yok → yapay sohbet, çapraz cihaz deneyi yapılamadı.
- Flowchart raporda güncellenmeli: "Sohbet Kaydı" kutusu → "Yapay Sohbet (test kayıtlarından)", "Çapraz Cihaz" kutusu kaldırılmalı ya da "gelecek çalışma" olarak gösterilmeli.
- Yeni teslim tarihi hâlâ bilinmiyor.

- 18.12: Laptop testi kullanıcı isteğiyle rapordan çıkarıldı (bkz. RAPOR_NOTLARI.md sonu). Rapor 6 sayfa, hatasız derleniyor.
