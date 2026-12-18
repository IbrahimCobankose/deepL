---
title: Kim Konuşuyor?
emoji: 🎙️
colorFrom: blue
colorTo: indigo
sdk: gradio
sdk_version: 6.33.1
python_version: "3.12"
app_file: app.py
pinned: false
short_description: Konuşmacı tanıma demosu (CENG418 Derin Öğrenme)
---

# Kim Konuşuyor?

CENG418 Derin Öğrenme dönem projesi: 4 ekip üyesini sesinden tanıyan konuşmacı tanıma demosu.

- **Kaydet ve Tanı:** Mikrofonla konuşun ya da ses dosyası yükleyin. Konuşan kişi, ses profillerine benzerlik ve 0,5 sn çözünürlüklü zaman çizelgesi gösterilir.
- **Canlı:** Konuştukça tahmin her 0,5 saniyede güncellenir.

Ekip dışından biri konuşursa “Tanınmayan kişi” sonucu beklenir. Kayıtlar saklanmaz.

Yöntem: önceden eğitilmiş bir konuşmacı modeli (SpeechBrain) her 1,5 sn'lik pencereden bir embedding çıkarır; pencere, kosinüs benzerliği en yüksek ses profiline atanır. Profiller ekip üyelerinin telefon kayıtlarından oluşturuldu; ses kayıtları bu depoda bulunmaz.

Ekip: İbrahim Çobanköse, Enes Türkmenoğlu, Barış Ercan, Kani Can Köseoğlu.
