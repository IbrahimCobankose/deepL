"""Builds Proje/kod/konusmaci_tanima.ipynb from the cells below."""
import sys
import nbformat as nbf

OUT = sys.argv[1]
cells = []
md = lambda s: cells.append(nbf.v4.new_markdown_cell(s.strip("\n")))
code = lambda s: cells.append(nbf.v4.new_code_cell(s.strip("\n")))

md(r"""
# Konuşmacı Tanıma ile “Kim Konuşuyor?” Tespiti

CENG418 Derin Öğrenme dönem projesi. Ekip: İbrahim Çobanköse, Enes Türkmenoğlu, Barış Ercan, Kani Can Köseoğlu.

**Akış:**
1. Ses kayıtlarını okuma, 16 kHz mono’ya çevirme ve normalizasyon
2. 1,5 sn’lik pencerelere bölme, oturum bazlı train / val / test ayrımı
3. Eğitim kümesine veri artırma
4. Önceden eğitilmiş konuşmacı modeliyle embedding çıkarma
5. Her kişi için ses profili oluşturma ve profil eşleştirme
6. Test kümesinde ve farklı bir cihazda (laptop mikrofonu) değerlendirme
7. Yapay sohbet üzerinde “kim, ne zaman konuştu” zaman çizelgesi

**Colab’da çalıştırmak için:** `ses_kayitlari` klasörünü yükleyin ve aşağıdaki `DATA_DIR` yolunu düzeltin.
""")

code(r"""
import sys
if "google.colab" in sys.modules:
    !pip -q install speechbrain av
""")

code(r"""
import json, random, re, warnings
from pathlib import Path

import av
import matplotlib.pyplot as plt
import numpy as np
import torch
from scipy.ndimage import median_filter
from scipy.signal import butter, sosfilt
from sklearn.decomposition import PCA
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.preprocessing import StandardScaler

warnings.filterwarnings("ignore")
SEED = 42
random.seed(SEED); np.random.seed(SEED); torch.manual_seed(SEED)

DATA_DIR = Path("../ses_kayitlari")            # Colab: Path("/content/ses_kayitlari")
LAPTOP_DIR = Path("../ses_kayitlari_laptop")    # farklı cihaz testi (yalnızca İbrahim)
OUT_DIR = Path("../sonuclar"); OUT_DIR.mkdir(exist_ok=True)

SR = 16000            # örnekleme hızı
WIN = 1.5             # pencere uzunluğu (sn)
HOP = 0.75            # pencere kayması (sn) -> %50 örtüşme
CLASSES = ["ibrahim", "enes", "baris", "kanican", "sessizlik"]
NAMES = {"ibrahim": "İbrahim", "enes": "Enes", "baris": "Barış", "kanican": "Kani Can", "sessizlik": "Konuşma yok"}
COLORS = {"ibrahim": "#2563eb", "enes": "#16a34a", "baris": "#ea580c", "kanican": "#7c3aed",
          "sessizlik": "#d1d5db", "belirsiz": "#111827"}
plt.rcParams.update({"figure.dpi": 120, "axes.spines.top": False, "axes.spines.right": False})
""")

md(r"""
## 1. Kayıtları okuma

Dosya adları `kisi_oturum` biçiminde: `_1` → 1. oturum (eğitim), `_2` → 2. oturum (test), `_sessizlik` → oda sesi.
Telefonlar farklı formatlarda (m4a / mp4, 44,1–48 kHz, mono / stereo) kayıt yaptığı için hepsi 16 kHz mono’ya çevrilir.
""")

code(r"""
def load_audio(path, sr=SR):
    # Herhangi bir ses dosyasını 16 kHz mono float32 dizisine çevirir
    container = av.open(str(path))
    resampler = av.AudioResampler(format="flt", layout="mono", rate=sr)
    chunks = []
    for frame in container.decode(audio=0):
        for out in resampler.resample(frame):
            chunks.append(out.to_ndarray().reshape(-1))
    for out in resampler.resample(None):
        chunks.append(out.to_ndarray().reshape(-1))
    container.close()
    return np.concatenate(chunks).astype(np.float32)

def normalize(x):
    # DC bileşenini kaldır, RMS seviyesini sabitle
    x = x - x.mean()
    return x / (np.sqrt(np.mean(x ** 2)) + 1e-8) * 0.05

recordings = {}
for f in sorted(DATA_DIR.iterdir()):
    m = re.match(r"([a-z]+)\s*_(1|2|sessizlik)", f.name.lower())
    if not m:
        print("Atlandı:", f.name); continue
    person, part = m.groups()
    x = load_audio(f)
    x = x[int(0.5 * SR): -int(0.5 * SR)]        # kayıt tuşu seslerini at
    recordings[(person, part)] = x if part == "sessizlik" else normalize(x)

for (person, part), x in recordings.items():
    print(f"{person:9s} {part:10s} {len(x) / SR / 60:5.2f} dk")
""")

md(r"""
## 2. Pencereleme ve train / val / test ayrımı

- Konuşma kayıtlarında, enerjisi düşük (sessiz) pencereler atılır; bunlar konuşmacı bilgisi taşımaz.
- **Oturum bazlı ayrım:** 1. oturum eğitim, 2. oturum test. Böylece aynı kayıttan gelen pencereler iki kümeye birden düşmez.
- Doğrulama kümesi, 1. oturumun son %15’lik kısmıdır.
- Sessizlik kayıtlarında zaman bazlı ayrım yapılır: ilk %70 eğitim (son %15’i doğrulama), son %30 test.
""")

code(r"""
W, H = int(WIN * SR), int(HOP * SR)

def frame_db(x, frame=int(0.025 * SR)):
    n = len(x) // frame
    e = np.sqrt(np.mean(x[: n * frame].reshape(n, frame) ** 2, axis=1))
    return 20 * np.log10(e + 1e-9)

def windows(x, start=0.0, end=1.0, speech=True):
    seg = x[int(start * len(x)): int(end * len(x))]
    if speech:
        ref = np.percentile(frame_db(x), 95)        # dosyanın konuşma seviyesi
    out = []
    for s in range(0, len(seg) - W + 1, H):
        w = seg[s: s + W]
        if speech and np.mean(frame_db(w) > ref - 30) < 0.4:
            continue                                  # çoğunlukla sessiz pencere
        out.append(w)
    return out

split = {"train": ([], []), "val": ([], []), "test": ([], [])}
def add(name, ws, label):
    split[name][0].extend(ws); split[name][1].extend([label] * len(ws))

for (person, part), x in recordings.items():
    if part == "1":
        add("train", windows(x, 0, 0.85), person); add("val", windows(x, 0.85, 1), person)
    elif part == "2":
        add("test", windows(x), person)
    else:
        add("train", windows(x, 0, 0.595, False), "sessizlik")
        add("val", windows(x, 0.595, 0.7, False), "sessizlik")
        add("test", windows(x, 0.7, 1, False), "sessizlik")

counts = {k: {c: v[1].count(c) for c in CLASSES} for k, v in split.items()}
print("Pencere sayıları:")
for c in CLASSES:
    print(f"  {NAMES[c]:12s} train={counts['train'][c]:4d}  val={counts['val'][c]:3d}  test={counts['test'][c]:4d}")
""")

md(r"""
## 3. Veri artırma (yalnızca eğitim kümesi)

Herkes kendi telefonuyla kayıt yaptığı için model, sesi değil **telefonun karakterini** öğrenebilir.
Bunu azaltmak için her eğitim penceresinin bir kopyası şu dönüşümlerle çoğaltılır:
rastgele gürültü (SNR 10–30 dB), rastgele kazanç ve rastgele frekans filtresi (farklı mikrofonları taklit eder).
""")

code(r"""
rng = np.random.default_rng(SEED)

def augment(w):
    w = w.copy()
    kind = rng.integers(3)
    if kind == 0:   # alçak geçiren filtre: boğuk mikrofon
        w = sosfilt(butter(4, rng.uniform(2500, 6000), "low", fs=SR, output="sos"), w)
    elif kind == 1: # yüksek geçiren filtre: ince / küçük mikrofon
        w = sosfilt(butter(2, rng.uniform(150, 400), "high", fs=SR, output="sos"), w)
    snr = rng.uniform(10, 30)
    p = np.mean(w ** 2) + 1e-10
    w = w + rng.normal(0, np.sqrt(p / 10 ** (snr / 10)), len(w))
    return (w * rng.uniform(0.5, 1.5)).astype(np.float32)

Xtr_w, ytr = split["train"]
Xtr_w = Xtr_w + [augment(w) for w in Xtr_w]
ytr = ytr + ytr
print("Artırma sonrası eğitim penceresi:", len(Xtr_w))
""")

md(r"""
## 4. Embedding çıkarımı

Her pencere, çok sayıda konuşmacının sesiyle önceden eğitilmiş bir konuşmacı modelinden (SpeechBrain) geçirilir.
Modelin ağırlıkları **dondurulmuştur**; yalnızca her pencere için sabit boyutlu bir “ses parmak izi” (embedding) üretir.
""")

code(r"""
from speechbrain.inference.speaker import EncoderClassifier
try:
    from speechbrain.utils.fetching import LocalStrategy
    kw = {"local_strategy": LocalStrategy.COPY}       # Windows’ta sembolik bağlantı sorunu olmasın
except ImportError:
    kw = {}
encoder = EncoderClassifier.from_hparams(source="speechbrain/spkrec-ecapa-voxceleb",
                                         savedir="pretrained_models/speaker", run_opts={"device": "cpu"}, **kw)
encoder.eval()

@torch.no_grad()
def embed(ws, bs=64):
    out = []
    for i in range(0, len(ws), bs):
        batch = torch.from_numpy(np.stack(ws[i: i + bs]))
        out.append(encoder.encode_batch(batch).squeeze(1).numpy())
    return np.concatenate(out)

E = {"train": embed(Xtr_w), "val": embed(split["val"][0]), "test": embed(split["test"][0])}
Y = {"train": np.array([CLASSES.index(c) for c in ytr]),
     "val": np.array([CLASSES.index(c) for c in split["val"][1]]),
     "test": np.array([CLASSES.index(c) for c in split["test"][1]])}
print({k: v.shape for k, v in E.items()})
""")

md(r"""
Test embedding’lerinin 2 boyuta indirgenmiş hali (PCA). Her kişinin noktaları ayrı bir küme oluşturuyorsa, model kişileri ayırt edebiliyor demektir.
""")

code(r"""
scaler = StandardScaler().fit(E["train"])
Z = {k: scaler.transform(v).astype(np.float32) for k, v in E.items()}

p2 = PCA(2, random_state=SEED).fit(Z["train"]).transform(Z["test"])
fig, ax = plt.subplots(figsize=(6, 5))
for i, c in enumerate(CLASSES):
    m = Y["test"] == i
    ax.scatter(p2[m, 0], p2[m, 1], s=10, alpha=0.6, color=COLORS[c] if c != "sessizlik" else "#6b7280", label=NAMES[c])
ax.set_xlabel("PC1"); ax.set_ylabel("PC2"); ax.set_title("Test embedding’leri (PCA)")
ax.legend(markerscale=2, frameon=False)
plt.tight_layout(); plt.savefig(OUT_DIR / "embedding_pca.png"); plt.show()
""")

md(r"""
## 5. Ses profilleri ve profil eşleştirme

Her sınıf için bir **ses profili** oluşturulur: o kişinin eğitim pencerelerinden çıkarılan embedding’lerin (birim uzunluğa normalize edilmiş) ortalaması.
Yeni bir pencere, embedding’i hangi profile **en çok benziyorsa** (kosinüs benzerliği) o kişiye atanır.

Herkesin tek bir telefonla kayıt yaptığı bu veri setinde bu yöntem, eğitilen bir sınıflandırıcıya göre farklı cihazlara daha dayanıklıdır:
bir sınıflandırıcı kişileri ayırmak için telefonların ses karakteri farkını da kullanabilir, profil eşleştirme ise yalnızca embedding uzayındaki yakınlığa bakar.
En yakın profile benzerlik bir eşiğin altında kalırsa ses **tanınmayan** olarak işaretlenir.
""")

code(r"""
def l2(x):
    return x / np.linalg.norm(x, axis=1, keepdims=True)

profiles = l2(np.stack([l2(E["train"])[Y["train"] == i].mean(0) for i in range(len(CLASSES))]))

def similarity(emb):
    return l2(emb) @ profiles.T          # her profile kosinüs benzerliği

def predict(emb):
    return similarity(emb).argmax(1)

print(f"Doğrulama doğruluğu: {np.mean(predict(E['val']) == Y['val']):.4f}")
""")

md(r"""
Eşiği belirlemek için test pencerelerinin **kendi profiline** ve **ekipteki diğer kişilerin profillerine** benzerlik dağılımına bakılır.
""")

code(r"""
S_test = similarity(E["test"])
speech = Y["test"] < 4
own = S_test[speech, Y["test"][speech]]
others = S_test[speech][:, :4].copy(); others[np.arange(speech.sum()), Y["test"][speech]] = np.nan
others = others[~np.isnan(others)]
THR = 0.25

fig, ax = plt.subplots(figsize=(7, 3.6))
bins = np.linspace(-0.3, 1, 53)
ax.hist(others, bins, alpha=0.7, color="#9ca3af", label="Ekipteki başka kişinin profili")
ax.hist(own, bins, alpha=0.7, color="#2563eb", label="Kendi profili")
ax.axvline(THR, color="#dc2626", ls="--", lw=1.5, label=f"Eşik = {THR}")
ax.set_xlabel("Kosinüs benzerliği"); ax.set_ylabel("Pencere sayısı"); ax.set_title("Test pencerelerinin profillere benzerliği")
ax.legend(frameon=False)
plt.tight_layout(); plt.savefig(OUT_DIR / "benzerlik_dagilimi.png"); plt.show()
print(f"Kendi profili: medyan {np.median(own):.2f}, %5’lik dilim {np.percentile(own, 5):.2f}")
print(f"Başka kişinin profili: medyan {np.median(others):.2f}, %99’luk dilim {np.percentile(others, 99):.2f}")
""")

md(r"""
## 6. Test kümesinde değerlendirme

Test kümesi 2. oturum kayıtlarıdır: farklı bir zamanda kaydedilmiş, eğitimde hiç görülmemiş bir metin ve serbest konuşma.
""")

code(r"""
pred = predict(E["test"])
acc, f1 = accuracy_score(Y["test"], pred), f1_score(Y["test"], pred, average="macro")
print(f"Accuracy: {acc:.4f}   Macro-F1: {f1:.4f}\n")
print(classification_report(Y["test"], pred, target_names=[NAMES[c] for c in CLASSES], digits=3))

cm = confusion_matrix(Y["test"], pred, labels=range(len(CLASSES)))
cmn = cm / cm.sum(1, keepdims=True)
fig, ax = plt.subplots(figsize=(5.6, 4.8))
ax.imshow(cmn, cmap="Blues", vmin=0, vmax=1)
labels = [NAMES[c] for c in CLASSES]
ax.set_xticks(range(len(CLASSES)), labels, rotation=30, ha="right"); ax.set_yticks(range(len(CLASSES)), labels)
for i in range(len(CLASSES)):
    for j in range(len(CLASSES)):
        ax.text(j, i, f"{cm[i, j]}\n{cmn[i, j]:.0%}", ha="center", va="center", fontsize=8,
                color="white" if cmn[i, j] > 0.6 else "#111827")
ax.set_xlabel("Tahmin"); ax.set_ylabel("Gerçek"); ax.set_title("Confusion matrix (test)")
plt.tight_layout(); plt.savefig(OUT_DIR / "confusion_matrix.png"); plt.show()
""")

md(r"""
### Farklı cihaz testi: laptop mikrofonu

Eğitim ve test kayıtları aynı telefonlardan geldiği için yukarıdaki sonuç iyimserdir: her kişi tek bir telefonla eşleşir.
Gerçek bir farklı cihaz ölçümü için İbrahim’in **laptop mikrofonuyla** (arayüz üzerinden) yaptığı 13 kısa kayıt kullanılır.
Bu kayıtlar hiçbir aşamada profillere katılmamıştır. Yalnızca bir kişiye ait olduğu için sınırlı bir testtir.
""")

code(r"""
lap_files = sorted(LAPTOP_DIR.glob("*.wav")) if LAPTOP_DIR.exists() else []
lap_win, lap_clip, lap_sim = [], [], []
for f in lap_files:
    x = normalize(load_audio(f))
    ref = np.percentile(frame_db(x), 95)
    ws = [x[s: s + W] for s in range(0, len(x) - W + 1, int(0.5 * SR))
          if np.mean(frame_db(x[s: s + W]) > ref - 30) >= 0.4]
    e = embed(ws)
    lap_win.append(predict(e) == 0)
    lap_clip.append(predict(e.mean(0, keepdims=True))[0] == 0)
    lap_sim.append(similarity(e.mean(0, keepdims=True))[0, 0])
if lap_files:
    lap_win_acc = float(np.mean(np.concatenate(lap_win)))
    print(f"Laptop kayıtları: {len(lap_files)} kayıt, {sum(map(len, lap_win))} pencere")
    print(f"Kayıt bazlı doğruluk: {sum(lap_clip)}/{len(lap_clip)}   Pencere bazlı doğruluk: {lap_win_acc:.3f}")
    print(f"İbrahim profiline ortalama benzerlik: {np.mean(lap_sim):.2f} "
          f"(telefon testinde medyan {np.median(S_test[Y['test'] == 0, 0]):.2f})")
""")

md(r"""
## 7. Yapay sohbet üzerinde “Kim Konuşuyor?”

Ekip birlikte kayıt yapamadığı için, test kayıtlarından (2. oturum) rastgele 4–10 saniyelik parçalar alınarak yaklaşık 3 dakikalık **yapay bir sohbet** oluşturulur.
Konuşmacılar her turda karışık sırayla konuşur, aralara kısa sessizlikler girer. Parçaların gerçek sahibi bilindiği için her saniyenin doğru etiketi bellidir.

Çıkarım adımları:
1. Kayan pencere: 1,5 sn pencere, 0,5 sn adım
2. Her pencere en çok benzediği profile atanır; en yüksek benzerlik eşiğin altındaysa “belirsiz”
3. Ani etiket değişimlerini bastırmak için medyan filtre (5 pencere)
""")

code(r"""
def build_conversation(rounds=6):
    parts, labels = [], []
    sil_tests = [recordings[(p, "sessizlik")][int(0.7 * len(recordings[(p, "sessizlik")])):] for p in CLASSES[:4]]
    for _ in range(rounds):
        for p in rng.permutation(CLASSES[:4]):
            x = recordings[(p, "2")]
            d = int(rng.uniform(4, 10) * SR)
            s = rng.integers(0, len(x) - d)
            parts.append(x[s: s + d]); labels += [p] * d
            if rng.random() < 0.35:   # ara sıra kısa sessizlik
                st = sil_tests[rng.integers(4)]
                g = int(rng.uniform(1.5, 3) * SR); o = rng.integers(0, len(st) - g)
                parts.append(st[o: o + g]); labels += ["sessizlik"] * g
    return np.concatenate(parts).astype(np.float32), np.array(labels)

conv, conv_lab = build_conversation()
print(f"Yapay sohbet süresi: {len(conv) / SR:.1f} sn")

STEP = int(0.5 * SR)
starts = np.arange(0, len(conv) - W + 1, STEP)
sim = similarity(embed([conv[s: s + W] for s in starts]))
raw = sim.argmax(1)
smooth = median_filter(raw, size=5, mode="nearest")
final = np.where(sim.max(1) < THR, -1, smooth)          # -1 = belirsiz (hiçbir profile yeterince benzemiyor)
centers = (starts + W // 2) / SR
truth = np.array([CLASSES.index(conv_lab[s + W // 2]) for s in starts])

dec = final != -1
conv_acc = np.mean(final == truth)
print(f"Zaman bazlı doğruluk: {conv_acc:.3f} (belirsiz sayılanlar yanlış kabul)")
print(f"Kararlı tahminlerde doğruluk: {np.mean(final[dec] == truth[dec]):.3f}  |  belirsiz oranı: {1 - dec.mean():.3f}")
print(f"Yumuşatma olmadan doğruluk: {np.mean(raw == truth):.3f}")
""")

code(r"""
def segments(seq):
    out, start = [], 0
    for i in range(1, len(seq) + 1):
        if i == len(seq) or seq[i] != seq[start]:
            out.append((start, i, seq[start])); start = i
    return out

fig, ax = plt.subplots(figsize=(12, 2.6))
for row, seq in [(1, truth), (0, final)]:
    for a, b, c in segments(seq):
        name = "belirsiz" if c == -1 else CLASSES[c]
        ax.barh(row, (b - a) * 0.5, left=centers[a] - 0.25, height=0.6, color=COLORS[name], edgecolor="none")
ax.set_yticks([1, 0], ["Gerçek", "Tahmin"]); ax.set_xlabel("Zaman (sn)")
ax.set_xlim(0, len(conv) / SR); ax.set_title("Yapay sohbette kim, ne zaman konuştu?")
handles = [plt.Rectangle((0, 0), 1, 1, color=COLORS[c]) for c in CLASSES + ["belirsiz"]]
ax.legend(handles, [NAMES.get(c, "Belirsiz") for c in CLASSES + ["belirsiz"]], ncol=6, loc="upper center",
          bbox_to_anchor=(0.5, -0.35), frameon=False)
plt.tight_layout(); plt.savefig(OUT_DIR / "sohbet_zaman_cizelgesi.png", bbox_inches="tight"); plt.show()

people = CLASSES[:4]
t_true = [np.sum(truth == CLASSES.index(p)) * 0.5 for p in people]
t_pred = [np.sum(final == CLASSES.index(p)) * 0.5 for p in people]
x = np.arange(len(people))
fig, ax = plt.subplots(figsize=(6.5, 3.6))
ax.bar(x - 0.2, t_true, 0.4, label="Gerçek", color="#9ca3af")
ax.bar(x + 0.2, t_pred, 0.4, label="Tahmin", color=[COLORS[p] for p in people])
ax.set_xticks(x, [NAMES[p] for p in people]); ax.set_ylabel("Konuşma süresi (sn)")
ax.set_title("Kişi başı konuşma süresi"); ax.legend(frameon=False)
plt.tight_layout(); plt.savefig(OUT_DIR / "konusma_sureleri.png"); plt.show()
""")

md(r"""
## 8. Sonuçları kaydetme
""")

code(r"""
summary = {
    "pencere_sayilari": counts,
    "egitim_artirma_sonrasi": len(Xtr_w),
    "embedding_boyutu": int(E["train"].shape[1]),
    "esik": THR,
    "val_accuracy": round(float(np.mean(predict(E["val"]) == Y["val"])), 4),
    "test_accuracy": round(float(acc), 4),
    "test_macro_f1": round(float(f1), 4),
    "sinif_bazli": classification_report(Y["test"], pred, target_names=CLASSES, output_dict=True),
    "confusion_matrix": cm.tolist(),
    "benzerlik": {"kendi_medyan": round(float(np.median(own)), 3), "kendi_p5": round(float(np.percentile(own, 5)), 3),
                  "baskasi_medyan": round(float(np.median(others)), 3), "baskasi_p99": round(float(np.percentile(others, 99)), 3)},
    "laptop": ({"kayit": len(lap_files), "pencere": int(sum(map(len, lap_win))), "kayit_dogru": int(sum(lap_clip)),
                "pencere_dogruluk": round(lap_win_acc, 4), "ortalama_benzerlik": round(float(np.mean(lap_sim)), 3)}
               if lap_files else None),
    "sohbet": {
        "sure_sn": round(len(conv) / SR, 1),
        "zaman_bazli_dogruluk": round(float(conv_acc), 4),
        "kararli_dogruluk": round(float(np.mean(final[dec] == truth[dec])), 4),
        "belirsiz_orani": round(float(1 - dec.mean()), 4),
        "yumusatmasiz_dogruluk": round(float(np.mean(raw == truth)), 4),
        "konusma_sureleri_gercek": dict(zip(people, t_true)),
        "konusma_sureleri_tahmin": dict(zip(people, t_pred)),
    },
}
(OUT_DIR / "sonuclar.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
# Arayüzün (app.py) kullandığı ses profilleri ve ham embedding'ler
np.savez(OUT_DIR / "embeddingler.npz", train=E["train"], y_train=Y["train"], val=E["val"], y_val=Y["val"],
         test=E["test"], y_test=Y["test"], profiles=profiles, threshold=THR, classes=np.array(CLASSES))
print("Kaydedildi:", sorted(p.name for p in OUT_DIR.iterdir()))
""")

nb = nbf.v4.new_notebook(cells=cells)
nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
nbf.write(nb, OUT)
