"""Cihaz farkına dayanıklılık deneyleri (yalnızca telefon verisiyle).
Değerlendirme:
  phone  : 2. oturum telefon test pencereleri (4 kişi + sessizlik)
  synth  : aynı test pencereleri, eğitimde KULLANILMAYAN türde yapay mikrofon bozulması (rastgele FIR + bant sınırlama + gürültü)
  laptop : İbrahim'in 13 gerçek laptop kaydı (pencere ve kayıt bazlı)
Embedding'ler cache'lenir."""
import glob, os, re, sys, time, warnings
import numpy as np, torch, av
from scipy.signal import butter, sosfilt, firwin2, lfilter
warnings.filterwarnings("ignore")
PROJ = r"C:\Users\ibrahim\Desktop\Dönem 7\Derin Öğrenme\Proje"
CACHE = os.path.join(os.path.dirname(__file__), "emb_cache")
os.makedirs(CACHE, exist_ok=True)
SR, W, H = 16000, 24000, 12000
CLASSES = ["ibrahim", "enes", "baris", "kanican", "sessizlik"]

def load(p):
    c = av.open(p); r = av.AudioResampler(format="flt", layout="mono", rate=SR)
    x = np.concatenate([o.to_ndarray().reshape(-1) for f in c.decode(audio=0) for o in r.resample(f)])
    return (x - x.mean()).astype(np.float32)
def norm(x): return (x / (np.sqrt(np.mean(x**2)) + 1e-8) * 0.05).astype(np.float32)
def fdb(x, fr=400):
    n = len(x)//fr; return 20*np.log10(np.sqrt(np.mean(x[:n*fr].reshape(n, fr)**2, 1)) + 1e-9)
def starts_of(x, a=0., b=1., speech=True, hop=H):
    lo, hi = int(a*len(x)), int(b*len(x)); ref = np.percentile(fdb(x), 95)
    return [s for s in range(lo, hi-W+1, hop) if not speech or np.mean(fdb(x[s:s+W]) > ref-30) >= 0.4]

# ---- LTAS (uzun süreli ortalama spektrum) eşitleme
NFFT = 512
def ltas_eq(x, ref_db=None, sp=True):
    """Kaydın ortalama log-spektrumunu (yalnız konuşma bölgeleri) düzleştiren FIR uygula."""
    from scipy.signal import stft, istft
    f, t, Z = stft(x, SR, nperseg=NFFT)
    mag = np.abs(Z); fr_db = 20*np.log10(mag.mean(0)+1e-9)
    act = fr_db > np.percentile(fr_db, 95) - 30 if sp else np.ones_like(fr_db, bool)
    lt = 20*np.log10(mag[:, act].mean(1) + 1e-9)
    # yumuşat (1/3 oktav benzeri) ve 100–7000 Hz arasında eşitle
    k = np.ones(9)/9; lt_s = np.convolve(np.pad(lt, 4, mode="edge"), k, "valid")
    target = ref_db if ref_db is not None else np.full_like(lt_s, lt_s[(f > 300) & (f < 3000)].mean())
    g = np.clip(target - lt_s, -15, 15); g[f < 80] = 0; g[f > 7600] = 0
    Z = Z * (10**(g/20))[:, None]
    _, y = istft(Z, SR, nperseg=NFFT)
    return norm(y[:len(x)].astype(np.float32))

# ---- veri
rec = {}
for f in sorted(glob.glob(os.path.join(PROJ, "ses_kayitlari", "*"))):
    m = re.match(r"([a-z]+)\s*_(1|2|sessizlik)", os.path.basename(f).lower()); p, part = m.groups()
    x = load(f)[SR//2:-SR//2]; rec[(p, part)] = x if part == "sessizlik" else norm(x)
lap_files = sorted(glob.glob(os.path.join(PROJ, "ses_kayitlari_laptop", "*.wav")))
lap = [norm(load(f)) for f in lap_files]

def split_windows(recs):
    S = {k: ([], []) for k in ["train", "test"]}
    for (p, part), x in recs.items():
        if part == "1": S["train"][0].extend(x[s:s+W] for s in starts_of(x, 0, .85)); S["train"][1].extend([p]*len(starts_of(x, 0, .85)))
        elif part == "2": st = starts_of(x); S["test"][0].extend(x[s:s+W] for s in st); S["test"][1].extend([p]*len(st))
        else:
            a = starts_of(x, 0, .595, False); b = starts_of(x, .7, 1, False)
            S["train"][0].extend(x[s:s+W] for s in a); S["train"][1].extend(["sessizlik"]*len(a))
            S["test"][0].extend(x[s:s+W] for s in b); S["test"][1].extend(["sessizlik"]*len(b))
    return S

# ---- artırmalar
def aug_basic(w, rng):   # notebook'taki
    w = w.copy(); k = rng.integers(3)
    if k == 0: w = sosfilt(butter(4, rng.uniform(2500, 6000), "low", fs=SR, output="sos"), w)
    elif k == 1: w = sosfilt(butter(2, rng.uniform(150, 400), "high", fs=SR, output="sos"), w)
    pw = np.mean(w**2)+1e-10; w = w + rng.normal(0, np.sqrt(pw/10**(rng.uniform(10, 30)/10)), len(w))
    return norm(w)
def peq(w, f0, gain_db, q):
    A = 10**(gain_db/40); wc = 2*np.pi*f0/SR; al = np.sin(wc)/(2*q)
    b = [1+al*A, -2*np.cos(wc), 1-al*A]; a = [1+al/A, -2*np.cos(wc), 1-al/A]
    return lfilter(np.array(b)/a[0], np.array(a)/a[0], w)
def aug_channel(w, rng):  # güçlü kanal artırma: parametrik EQ zinciri + bant sınırlama + gürültü
    w = w.copy()
    for _ in range(rng.integers(2, 5)):
        w = peq(w, rng.uniform(100, 6000), rng.uniform(-12, 12), rng.uniform(0.5, 2.5))
    if rng.random() < 0.7: w = sosfilt(butter(4, rng.uniform(3000, 7500), "low", fs=SR, output="sos"), w)
    if rng.random() < 0.7: w = sosfilt(butter(2, rng.uniform(80, 500), "high", fs=SR, output="sos"), w)
    pw = np.mean(w**2)+1e-10; w = w + rng.normal(0, np.sqrt(pw/10**(rng.uniform(15, 35)/10)), len(w))
    return norm(w)
def synth_device(w, rng):  # TEST bozulması: farklı aile (rastgele pürüzsüz FIR) + bant + gürültü
    freqs = np.linspace(0, 1, 12); gains_db = np.cumsum(rng.normal(0, 4, 12)); gains_db -= gains_db.mean()
    fir = firwin2(129, freqs, 10**(np.clip(gains_db, -18, 18)/20))
    w = np.convolve(w, fir, "same")
    w = sosfilt(butter(6, rng.uniform(3400, 7000), "low", fs=SR, output="sos"), w)
    w = sosfilt(butter(3, rng.uniform(100, 350), "high", fs=SR, output="sos"), w)
    pw = np.mean(w**2)+1e-10; w = w + rng.normal(0, np.sqrt(pw/10**(rng.uniform(15, 30)/10)), len(w))
    return norm(w)

_enc = None
def embed(ws, key):
    path = os.path.join(CACHE, key + ".npy")
    if os.path.exists(path): return np.load(path)
    global _enc
    if _enc is None:
        from speechbrain.inference.speaker import EncoderClassifier
        from speechbrain.utils.fetching import LocalStrategy
        _enc = EncoderClassifier.from_hparams(source="speechbrain/spkrec-ecapa-voxceleb", savedir=os.path.join(PROJ, "kod", "pretrained_models", "speaker"), local_strategy=LocalStrategy.COPY)
    t = time.time()
    with torch.no_grad():
        e = np.concatenate([_enc.encode_batch(torch.from_numpy(np.stack(ws[i:i+64]).astype(np.float32))).squeeze(1).numpy() for i in range(0, len(ws), 64)])
    np.save(path, e); print(f"   [{key}: {len(ws)} pencere, {time.time()-t:.0f} sn]", flush=True); return e

def lap_windows(xs, hop=8000):
    return [[x[s:s+W] for s in starts_of(x, hop=hop)] for x in xs]

def build(variant_eq):
    recs = {k: (ltas_eq(v) if variant_eq and k[1] != "sessizlik" else v) for k, v in rec.items()}
    S = split_windows(recs)
    laps = [ltas_eq(x) for x in lap] if variant_eq else lap
    return S, lap_windows(laps)

l2 = lambda e: e/np.linalg.norm(e, axis=-1, keepdims=True)
def evaluate(name, Etr, ytr, Ete, yte, Esyn, Elap, transform=lambda e: e):
    T = lambda e: l2(transform(e))
    prof = l2(np.stack([T(Etr)[ytr == i].mean(0) for i in range(5)]))
    pred = lambda e: (T(e) @ prof.T).argmax(1)
    ph = np.mean(pred(Ete) == yte)
    sp = yte < 4
    sy = np.mean(pred(Esyn[sp]) == yte[sp])
    per = [np.mean(pred(Esyn[yte == i]) == i) for i in range(4)]
    lw = np.mean(np.concatenate([pred(e) == 0 for e in Elap]))
    lc = sum(pred(e.mean(0, keepdims=True))[0] == 0 for e in Elap)
    print(f"{name:42s} telefon {ph:.3f} | yapay cihaz {sy:.3f} (İ{per[0]:.2f} E{per[1]:.2f} B{per[2]:.2f} K{per[3]:.2f}) | laptop pencere {lw:.3f} kayıt {lc}/13", flush=True)
    return ph, sy, lw, lc

rng = np.random.default_rng(7)
for eq in [False, True]:
    tag = "eq" if eq else "raw"
    print(f"\n=== {'Spektral eşitleme (LTAS)' if eq else 'Eşitleme yok'} ===", flush=True)
    S, LW = build(eq)
    ytr = np.array([CLASSES.index(c) for c in S["train"][1]]); yte = np.array([CLASSES.index(c) for c in S["test"][1]])
    E0 = embed(S["train"][0], f"{tag}_train")
    r1 = np.random.default_rng(42); Eb = embed([aug_basic(w, r1) for w in S["train"][0]], f"{tag}_train_basic")
    Ech = [embed([aug_channel(w, np.random.default_rng(100 + k*10000 + i)) for i, w in enumerate(S["train"][0])], f"{tag}_train_ch{k}") for k in range(4)]
    Ete = embed(S["test"][0], f"{tag}_test")
    Esyn = embed([synth_device(w, np.random.default_rng(999 + i)) for i, w in enumerate(S["test"][0])], f"{tag}_test_synth")
    Elap = [embed(ws, f"{tag}_lap{j:02d}") for j, ws in enumerate(LW)]

    Ebase = np.concatenate([E0, Eb]); ybase = np.concatenate([ytr, ytr])
    Erob = np.concatenate([E0] + Ech); yrob = np.concatenate([ytr]*5)
    evaluate("A  mevcut (orijinal+basit artırma)", Ebase, ybase, Ete, yte, Esyn, Elap)
    mu = Ebase.mean(0)
    evaluate("B  + merkezleme", Ebase, ybase, Ete, yte, Esyn, Elap, lambda e: e - mu)
    evaluate("C  güçlü kanal artırma (4x)", Erob, yrob, Ete, yte, Esyn, Elap)
    mu_r = Erob.mean(0)
    evaluate("C+B güçlü artırma + merkezleme", Erob, yrob, Ete, yte, Esyn, Elap, lambda e: e - mu_r)
    # NAP: aynı pencerenin kanal versiyonları arasındaki farkların ana yönleri
    D = np.concatenate([Ec - E0 for Ec in Ech])
    U, s, Vt = np.linalg.svd(D - D.mean(0), full_matrices=False)
    for k in [5, 10, 20, 40]:
        Pk = Vt[:k]
        proj = lambda e, Pk=Pk, mu=mu_r: (e - mu) - (e - mu) @ Pk.T @ Pk
        evaluate(f"D  güçlü artırma + merkezleme + NAP k={k}", Erob, yrob, Ete, yte, Esyn, Elap, proj)
