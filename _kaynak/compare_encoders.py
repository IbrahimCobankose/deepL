"""Encoder (ECAPA vs WavLM-SV) x karar (MLP vs cosine) karşılaştırması.
Test: (1) 2. oturum telefon kayıtları, (2) İbrahim'in laptop mikrofonu kayıtları (13 adet)."""
import glob, os, re, sys, time, warnings
import numpy as np, torch, torch.nn as nn, av
from scipy.signal import butter, sosfilt
from sklearn.preprocessing import StandardScaler
warnings.filterwarnings("ignore")
PROJ = r"C:\Users\ibrahim\Desktop\Dönem 7\Derin Öğrenme\Proje"
SR, W, H = 16000, 24000, 12000
CLASSES = ["ibrahim", "enes", "baris", "kanican", "sessizlik"]

def load(p):
    c = av.open(p); r = av.AudioResampler(format="flt", layout="mono", rate=SR)
    x = np.concatenate([o.to_ndarray().reshape(-1) for f in c.decode(audio=0) for o in r.resample(f)])
    return (x - x.mean()).astype(np.float32)
def norm(x): return x / (np.sqrt(np.mean(x**2)) + 1e-8) * 0.05
def fdb(x, fr=400):
    n = len(x)//fr; return 20*np.log10(np.sqrt(np.mean(x[:n*fr].reshape(n, fr)**2, 1)) + 1e-9)
def wins(x, a=0., b=1., speech=True, hop=H):
    seg = x[int(a*len(x)):int(b*len(x))]; ref = np.percentile(fdb(x), 95) if speech else 0
    return [seg[s:s+W] for s in range(0, len(seg)-W+1, hop) if not speech or np.mean(fdb(seg[s:s+W]) > ref-30) >= 0.4]

rec = {}
for f in sorted(glob.glob(os.path.join(PROJ, "ses_kayitlari", "*"))):
    m = re.match(r"([a-z]+)\s*_(1|2|sessizlik)", os.path.basename(f).lower()); p, part = m.groups()
    x = load(f)[SR//2:-SR//2]; rec[(p, part)] = x if part == "sessizlik" else norm(x)
S = {k: ([], []) for k in ["train", "val", "test"]}
def add(k, ws, l): S[k][0].extend(ws); S[k][1].extend([l]*len(ws))
for (p, part), x in rec.items():
    if part == "1": add("train", wins(x, 0, .85), p); add("val", wins(x, .85, 1), p)
    elif part == "2": add("test", wins(x), p)
    else: add("train", wins(x, 0, .595, False), "sessizlik"); add("val", wins(x, .595, .7, False), "sessizlik"); add("test", wins(x, .7, 1, False), "sessizlik")
rng = np.random.default_rng(42)
def aug(w):
    w = w.copy(); k = rng.integers(3)
    if k == 0: w = sosfilt(butter(4, rng.uniform(2500, 6000), "low", fs=SR, output="sos"), w)
    elif k == 1: w = sosfilt(butter(2, rng.uniform(150, 400), "high", fs=SR, output="sos"), w)
    pw = np.mean(w**2)+1e-10; w = w + rng.normal(0, np.sqrt(pw/10**(rng.uniform(10, 30)/10)), len(w))
    return (w*rng.uniform(.5, 1.5)).astype(np.float32)
Xtr = S["train"][0] + [aug(w) for w in S["train"][0]]; ytr = np.array([CLASSES.index(c) for c in S["train"][1]*2])
yv = np.array([CLASSES.index(c) for c in S["val"][1]]); yte = np.array([CLASSES.index(c) for c in S["test"][1]])

# laptop kayıtları (hepsi İbrahim)
app_mtime = os.path.getmtime(os.path.join(PROJ, "kod", "app.py"))
lap = [f for f in glob.glob(os.path.join(os.environ["TEMP"], "gradio", "*", "audio.wav")) if os.path.getsize(f) > 100000]
lap = sorted(lap, key=os.path.getmtime)
lap = [f for f in lap if time.strftime("%H:%M", time.localtime(os.path.getmtime(f))) >= "19:47" and time.strftime("%H:%M", time.localtime(os.path.getmtime(f))) <= "19:59"]
lap_w = []
for f in lap:
    x = load(f); ws = wins(norm(x), hop=8000); lap_w.append(ws)
print(f"pencere: train {len(Xtr)} val {len(yv)} test {len(yte)} | laptop {len(lap)} kayıt, {sum(map(len, lap_w))} pencere", flush=True)

# ---------- encoders
def ecapa():
    from speechbrain.inference.speaker import EncoderClassifier
    from speechbrain.utils.fetching import LocalStrategy
    enc = EncoderClassifier.from_hparams(source="speechbrain/spkrec-ecapa-voxceleb", savedir=os.path.join(PROJ, "kod", "pretrained_models", "speaker"), local_strategy=LocalStrategy.COPY)
    @torch.no_grad()
    def f(ws): return np.concatenate([enc.encode_batch(torch.from_numpy(np.stack(ws[i:i+64]))).squeeze(1).numpy() for i in range(0, len(ws), 64)])
    return f
def wavlm():
    from transformers import AutoFeatureExtractor, WavLMForXVector
    fe = AutoFeatureExtractor.from_pretrained("microsoft/wavlm-base-plus-sv"); m = WavLMForXVector.from_pretrained("microsoft/wavlm-base-plus-sv").eval()
    torch.set_num_threads(os.cpu_count())
    @torch.no_grad()
    def f(ws):
        out = []
        for i in range(0, len(ws), 32):
            inp = fe(list(ws[i:i+32]), sampling_rate=SR, return_tensors="pt", padding=True)
            out.append(m(**inp).embeddings.numpy())
        return np.concatenate(out)
    return f

def train_mlp(Z, y, Zv, yvv):
    torch.manual_seed(42)
    mdl = nn.Sequential(nn.Linear(Z.shape[1], 128), nn.ReLU(), nn.Dropout(.3), nn.Linear(128, 5))
    w = torch.tensor(len(y)/(5*np.bincount(y, minlength=5)), dtype=torch.float32); lf = nn.CrossEntropyLoss(weight=w)
    opt = torch.optim.Adam(mdl.parameters(), 1e-3, weight_decay=1e-4)
    X, Y, Xv, Yv = map(torch.from_numpy, (Z, y, Zv, yvv)); best, bs, wait = 1e9, None, 0
    for ep in range(300):
        mdl.train(); perm = torch.randperm(len(X))
        for i in range(0, len(X), 64):
            idx = perm[i:i+64]; opt.zero_grad(); lf(mdl(X[idx]), Y[idx]).backward(); opt.step()
        mdl.eval()
        with torch.no_grad(): lv = lf(mdl(Xv), Yv).item()
        if lv < best-1e-4: best, bs, wait = lv, {k: v.clone() for k, v in mdl.state_dict().items()}, 0
        else:
            wait += 1
            if wait >= 20: break
    mdl.load_state_dict(bs); return mdl.eval()

res = {}
for name, mk in [("ECAPA", ecapa), ("WavLM-SV", wavlm)]:
    t = time.time(); f = mk()
    Etr, Ev, Ete = f(Xtr), f(S["val"][0]), f(S["test"][0]); El = [f(ws) for ws in lap_w]
    print(f"{name}: embedding süresi {time.time()-t:.0f} sn, boyut {Etr.shape[1]}", flush=True)
    sc = StandardScaler().fit(Etr); T = lambda e: sc.transform(e).astype(np.float32)
    mlp = train_mlp(T(Etr), ytr, T(Ev), yv)
    nE = lambda e: e/np.linalg.norm(e, axis=1, keepdims=True)
    cent = nE(np.stack([Etr[ytr == i].mean(0) for i in range(5)]))
    def mlp_pred(e):
        with torch.no_grad(): return mlp(torch.from_numpy(T(e))).argmax(1).numpy()
    cos_pred = lambda e: (nE(e) @ cent.T).argmax(1)
    for dec, fn in [("MLP", mlp_pred), ("cosine", cos_pred)]:
        acc = np.mean(fn(Ete) == yte)
        clip = np.mean([fn(e.mean(0, keepdims=True))[0] == 0 for e in El])
        win = np.mean(np.concatenate([fn(e) == 0 for e in El]))
        sims = [float((nE(e.mean(0, keepdims=True)) @ cent.T)[0, 0]) for e in El]
        res[(name, dec)] = (acc, clip, win)
        print(f"  {name:8s} + {dec:6s}: telefon testi {acc:.3f} | laptop kayıt bazlı {clip*13:.0f}/13 | laptop pencere bazlı {win:.3f}" + (f" | İbrahim benzerliği ort {np.mean(sims):.2f}" if dec == 'cosine' else ''), flush=True)
