"""Konuşmacı tanıma arayüzü.

Çalıştırma: Proje klasöründeki arayuzu_baslat.bat
(ya da Proje klasöründen:  .venv\\Scripts\\python kod\\app.py)
Tarayıcıda http://127.0.0.1:7860 açılır.

Yöntem notebook ile aynıdır: önceden eğitilmiş konuşmacı modeli her 1,5 sn'lik pencereden
bir embedding çıkarır; pencere, kosinüs benzerliği en yüksek olan ses profiline atanır.
"""
import os
import warnings
from pathlib import Path

import av
import gradio as gr
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import torch
from scipy.signal import resample_poly

warnings.filterwarnings("ignore")

HERE = Path(__file__).resolve().parent
RESULTS = HERE.parent / "sonuclar"

SR, W, HOP = 16000, 24000, 8000            # 1,5 sn pencere, 0,5 sn adım
NAMES = {"ibrahim": "İbrahim", "enes": "Enes", "baris": "Barış", "kanican": "Kani Can", "sessizlik": "Konuşma yok"}
PALETTE = ["#3778ed", "#119b80", "#e97a27", "#9850db", "#0891b2", "#db2777", "#ca8a04", "#4f46e5"]
GRAY, RED = "#9ca3af", "#dc2626"
UNKNOWN, SILENT = "Tanınmayan kişi", "Konuşma yok"

# ---------------------------------------------------------------- model
from speechbrain.inference.speaker import EncoderClassifier
try:
    from speechbrain.utils.fetching import LocalStrategy
    _kw = {"local_strategy": LocalStrategy.COPY}
except ImportError:
    _kw = {}
encoder = EncoderClassifier.from_hparams(source="speechbrain/spkrec-ecapa-voxceleb",
                                         savedir=str(HERE / "pretrained_models" / "speaker"),
                                         run_opts={"device": "cpu"}, **_kw)
encoder.eval()


@torch.no_grad()
def embed(ws, bs=64):
    out = [encoder.encode_batch(torch.from_numpy(np.stack(ws[i:i + bs]))).squeeze(1).numpy()
           for i in range(0, len(ws), bs)]
    return np.concatenate(out)


def l2(x):
    return x / np.linalg.norm(x, axis=-1, keepdims=True)


class Profiles:
    """Notebook'ta telefon kayıtlarından oluşturulan ses profilleri (sınıf başına bir profil)."""

    def __init__(self):
        base = np.load(RESULTS / "embeddingler.npz")
        self.classes = [str(c) for c in base["classes"]]
        self.profiles = base["profiles"]
        self.threshold = float(base["threshold"])

    def similarity(self, emb):
        """(n, sınıf) kosinüs benzerliği"""
        return l2(emb) @ self.profiles.T

    def display(self, c):
        return NAMES.get(c, c)

    def color(self, c):
        if c in (SILENT, "sessizlik", "—", "…") or c.endswith("kişi konuştu"):
            return GRAY
        if c == UNKNOWN:
            return RED
        people = [k for k in self.classes if k != "sessizlik"]
        key = c if c in people else next((k for k in people if self.display(k) == c), None)
        return PALETTE[people.index(key) % len(PALETTE)] if key else GRAY



P = Profiles()

# ---------------------------------------------------------------- ses işleme
def load_file(path):
    """Kaydedilen / yüklenen dosyayı (wav, m4a, mp3...) PyAV ile 16 kHz mono'ya çevirir; ffmpeg gerekmez."""
    container = av.open(str(path))
    resampler = av.AudioResampler(format="flt", layout="mono", rate=SR)
    chunks = [o.to_ndarray().reshape(-1) for fr in container.decode(audio=0) for o in resampler.resample(fr)]
    chunks += [o.to_ndarray().reshape(-1) for o in resampler.resample(None)]
    container.close()
    x = np.concatenate(chunks).astype(np.float32)
    return x - x.mean()


def to_mono16k(audio):
    sr, x = audio
    x = np.asarray(x)
    if x.dtype.kind == "i":
        x = x.astype(np.float32) / np.iinfo(x.dtype).max
    x = x.astype(np.float32)
    if x.ndim == 2:
        x = x.mean(axis=1) if x.shape[1] <= 2 else x.mean(axis=0)
    if sr != SR:
        g = np.gcd(int(sr), SR)
        x = resample_poly(x, SR // g, int(sr) // g).astype(np.float32)
    return x - x.mean()


def frame_db(x, frame=400):
    n = len(x) // frame
    if n == 0:
        return np.array([-120.0])
    e = np.sqrt(np.mean(x[: n * frame].reshape(n, frame) ** 2, axis=1))
    return 20 * np.log10(e + 1e-9)


def speech_mask(x, starts, floor_db=-60):
    """Her pencere için konuşma var mı? (notebook'taki enerji ölçütü + mutlak alt sınır)"""
    ref = max(np.percentile(frame_db(x), 95), floor_db)
    mask = []
    for s in starts:
        d = frame_db(x[s:s + W])
        mask.append(np.mean(d > ref - 30) >= 0.4 and np.percentile(d, 95) > floor_db)
    return np.array(mask, dtype=bool)


def normalize(x):
    return x / (np.sqrt(np.mean(x ** 2)) + 1e-8) * 0.05


def decide(sim, thr):
    """Profil benzerlikleri -> etiket"""
    k = int(sim.argmax())
    if P.classes[k] == "sessizlik":
        return SILENT
    if sim[k] < thr:
        return UNKNOWN
    return P.display(P.classes[k])


def sim_dict(sim):
    return {P.display(c): float(np.clip(sim[i], 0, 1)) for i, c in enumerate(P.classes)}


def analyze_clip(x, thr):
    """Kayıt boyunca kayan pencere; her pencere için etiket + kaydın genel benzerliği."""
    if len(x) < W:
        x = np.pad(x, (0, W - len(x)))
    starts = np.arange(0, len(x) - W + 1, HOP)
    mask = speech_mask(x, starts)
    labels = [SILENT] * len(starts)
    overall = None
    if mask.any():
        xn = normalize(x)
        emb = embed([xn[s:s + W] for s in starts[mask]])
        for j, i in enumerate(np.where(mask)[0]):
            labels[i] = decide(P.similarity(emb[j:j + 1])[0], thr)
        overall = P.similarity(emb.mean(0, keepdims=True))[0]     # tüm konuşmanın ortalama embedding'i
    return starts, labels, overall


# ---------------------------------------------------------------- görseller
def icon(name):
    paths = {
        "voice": "M2 10v4m4-8v12M10 3v18m4-14v10m4-13v16m4-10v4",
        "mic": "M9 5a3 3 0 1 1 6 0v7a3 3 0 1 1-6 0ZM5 10v2a7 7 0 0 0 14 0v-2M12 19v3",
        "result": "M4 19v-7m5 7V5m5 14V9m5 10V3",
        "time": "M2 12h4l3-8 5 16 3-8h5",
        "lock": "M7 10V7a5 5 0 1 1 10 0v3M6 10h12a2 2 0 0 1 2 2v7a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2v-7a2 2 0 0 1 2-2ZM12 15v2",
        "person": "M16 8a4 4 0 1 1-8 0 4 4 0 1 1 8 0ZM4 21v-2a8 6 0 0 1 16 0v2",
    }
    return (f'<svg aria-hidden="true" viewBox="0 0 24 24" width="22" height="22" fill="none" '
            f'stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">'
            f'<path d="{paths[name]}"/></svg>')


def banner():
    # Dekoratif dalga, mikrofondan veri almaz.
    curves = "".join(
        f'<path d="M0 118 C125 {185-i*2} 145 {5+i*4} 254 {95+i} '
        f'S400 {-92+i*7} 505 {85+i*2} S650 {154-i*4} 755 {22+i*3}"/>'
        for i in range(46)
    )
    sparks = "".join(
        f'<circle class="spark" r="{1.5 + i % 3 * .55}" style="animation-delay:-{i * 1.7}s"/>'
        for i in range(6)
    )
    return f"""
    <div class="hero">
      <svg class="waves" aria-hidden="true" viewBox="0 0 710 220" preserveAspectRatio="none" fill="none">
        <defs>
          <linearGradient id="silk">
            <stop stop-color="#88ecff" stop-opacity="0"/>
            <stop offset=".32" stop-color="#89eaff"/>
            <stop offset=".58" stop-color="#f3f6ff"/>
            <stop offset=".8" stop-color="#ffc6ff"/>
            <stop offset="1" stop-color="#b9caff"/>
          </linearGradient>
        </defs>
        <g stroke="url(#silk)" stroke-width=".9">{curves}</g>
        <g class="undertone"><g stroke="#b3eaff" stroke-width=".65" opacity=".48" transform="translate(40 213) scale(1 -1)">{curves}</g></g>
        <g fill="white">{sparks}</g>
      </svg>
      <div class="course">{icon("voice")} CENG418 <b>·</b> Derin Öğrenme</div>
      <h1>Kim Konuşuyor?</h1>
      <p>Mikrofona 5–10 saniye konuşun veya bir ses dosyası yükleyin.</p>
      <div class="profiles" aria-label="Ses profilleri">Ses profilleri {profile_names()}</div>
    </div>
    <div class="privacy">{icon("lock")} Kayıtlarınız saklanmaz</div>"""


def profile_names():
    return "".join(
        f'<span><i style="background:{P.color(c)}"></i>{P.display(c)}</span>'
        for c in P.classes if c != "sessizlik"
    )


def heading(symbol, title, note=""):
    return f'<h2 class="section-title">{icon(symbol)}{title}<small>{note}</small></h2>'


def live_heading():
    # Kayıt göstergesi dekoratiftir, ses seviyesi ölçmez.
    bars = "".join(f'<i style="--beat:{v}ms"></i>' for v in (620, 380, 490, 320, 540, 370, 610))
    return heading("result", "Canlı analiz", f'<span class="pulse-bars" aria-hidden="true">{bars}</span>')


def card(label, sub=""):
    idle = label == "—"
    listening = label == "…"
    color = "#6658da" if idle or listening else P.color(label)
    title = "Ses bekleniyor" if idle else "Dinleniyor" if listening else label
    symbol = icon("voice" if listening else "person")
    if listening:
        sub = "Konuşmaya devam edin."
    state = "waiting" if idle else "listening" if listening else "quiet" if label == SILENT else "result"
    return (f'<div class="identity {state}" style="--speaker:{color}">'
            f'<div class="avatar">{symbol}</div><div><strong>{title}</strong>'
            f'<p>{sub}</p></div></div>')



def timeline_fig(starts, labels):
    """Her konuşmacı için ayrı satır, her pencere için aynı zaman aralığı."""
    seen = list(dict.fromkeys(labels))
    fig, ax = plt.subplots(figsize=(9, 1.1 + .46 * len(seen)), dpi=120)
    t = (starts + W // 2) / SR
    step = HOP / SR
    end = t[-1] + step / 2 if len(t) else 1.5
    for row, lab in enumerate(seen):
        ax.barh(row, end, height=.6, color="#f2f3fa", zorder=0)
        spans = [(center - step / 2, step) for center, name in zip(t, labels) if name == lab]
        ax.broken_barh(spans, (row - .3, .6), facecolors=P.color(lab), edgecolors="none")
    ax.set_yticks(range(len(seen)), seen, fontweight="semibold")
    ax.set_ylim(len(seen) - .5, -.5)
    ax.set_xlim(0, end)
    ax.grid(axis="x", color="#b8bdd6", alpha=.35, linestyle=":")
    ax.set_xlabel("Zaman (sn)", color="#626886")
    ax.tick_params(colors="#626886", length=0, pad=6)
    ax.spines[:].set_visible(False)
    fig.subplots_adjust(left=.18, right=.97, top=.96, bottom=.62 / fig.get_figheight())
    plt.close(fig)
    return fig


def history_strip(hist):
    # Sabit zaman ölçeği: en yeni yarım saniye her zaman sağda.
    cells = '<i></i>' * (60 - len(hist))
    cells += "".join(
        f'<i title="{name}" style="--tone:{P.color(name)}"></i>' for name in hist
    )
    legend = "".join(
        f'<span style="--tone:{P.color(name)}">{name} <b>{hist.count(name) * HOP / SR:g} sn</b></span>'
        for name in dict.fromkeys(hist)
    )
    return (f'<div class="trace">{cells}</div>'
            '<div class="ticks"><span>−30 sn</span><span>−20 sn</span><span>−10 sn</span><span>Son</span></div>'
            f'<div class="trace-key">{legend}</div>')


SIM_LABEL = "Ses profiline benzerlik"


def score_panel():
    scores = gr.Label(label=SIM_LABEL, num_top_classes=5, elem_classes="scores")
    gr.HTML(f'<div class="empty-scores" aria-hidden="true">{profile_names()}</div>', elem_classes="score-guide")
    return scores


# ---------------------------------------------------------------- 1) kaydet ve tanı
def identify(audio, thr):
    empty = gr.Label(value=None, label=SIM_LABEL)
    if audio is None:
        return card("—", "Önce mikrofonla konuşun ya da bir ses dosyası yükleyin."), empty, None
    x = load_file(audio)
    starts, labels, overall = analyze_clip(x, thr)
    if overall is None:
        return card(SILENT, "Kayıtta konuşma algılanmadı."), empty, timeline_fig(starts, labels)
    talk = [l for l in labels if l != SILENT]
    counts = {l: talk.count(l) for l in dict.fromkeys(talk)}
    speakers = [l for l, n in counts.items() if n >= 2 and l != UNKNOWN]   # en az 1 sn konuşanlar
    if len(speakers) >= 2:
        # Birden fazla konuşmacı: ortalama embedding anlamsız olur, konuşma süresi payı gösterilir
        total = sum(counts[l] for l in speakers)
        share = {l: counts[l] / total for l in sorted(speakers, key=lambda l: -counts[l])}
        times = " · ".join(f"{l}: {counts[l] * HOP / SR:.1f} sn" for l in share)
        return (card(f"{len(speakers)} kişi konuştu", f"En çok konuşan: <b>{next(iter(share))}</b><br>{times}"),
                gr.Label(value=share, label="Konuşma süresi payı"), timeline_fig(starts, labels))
    lab = decide(overall, thr)
    k = int(overall.argmax())
    sub = f"En yakın ses profili: {P.display(P.classes[k])} · benzerlik {overall[k]:.2f} (eşik {thr:.2f})"
    return card(lab, sub), gr.Label(value=sim_dict(overall), label=SIM_LABEL), timeline_fig(starts, labels)


# ---------------------------------------------------------------- 2) canlı
SMOOTH = 3   # son 3 tahminin (≈2,5 sn ses) ortalaması


def live(chunk, state, thr):
    st = state or {"buf": np.zeros(0, np.float32), "new": 0, "sims": [], "hist": []}
    if chunk is None:
        return gr.skip(), gr.skip(), gr.skip(), st
    x = to_mono16k(chunk)
    st["buf"] = np.concatenate([st["buf"], x])[-int(SR * 3):]
    st["new"] += len(x)
    if len(st["buf"]) < W:
        return card("…", "Dinleniyor"), gr.skip(), gr.skip(), st
    if st["new"] < HOP:                       # tarayıcı ~0,1 sn'lik parçalar yollar; 0,5 sn'de bir tahmin yeter
        return gr.skip(), gr.skip(), gr.skip(), st
    st["new"] = 0
    if not speech_mask(st["buf"], [len(st["buf"]) - W])[0]:
        st["sims"] = []
        lab, d, sub = SILENT, None, "Sessizlik"
    else:
        st["sims"] = (st["sims"] + [P.similarity(embed([normalize(st["buf"][-W:])]))[0]])[-SMOOTH:]
        sim = np.mean(st["sims"], axis=0)
        lab, d = decide(sim, thr), sim_dict(sim)
        sub = ("Benzerlik tanıma eşiğinin altında." if lab == UNKNOWN else
               "Sessizlik" if lab == SILENT else "Ses profiliyle eşleşti.")
    st["hist"] = (st["hist"] + [lab])[-60:]
    return card(lab, sub), gr.Label(value=d, label=SIM_LABEL), history_strip(st["hist"]), st


def live_reset():
    return None, card("—", "Kaydı başlatın"), gr.Label(value=None, label=SIM_LABEL), ""


# ---------------------------------------------------------------- arayüz
CSS = (HERE / "arayuz.css").read_text(encoding="utf-8")
THR_INFO = "En yakın ses profiline benzerlik bunun altındaysa “Tanınmayan kişi” denir."

# Tarayıcılar mikrofon sesine varsayılan olarak gürültü bastırma, yankı engelleme ve otomatik kazanç uygular.
# Eğitim verisi (telefon ses kaydedici) bu işlemlerden geçmediği için bunlar kapatılır.
# Karşılaştırma için tarayıcı işlemesi açık hali: http://127.0.0.1:7860/?isleme=acik
HEAD = """
<script>
(() => {
  if (new URLSearchParams(location.search).get("isleme") === "acik") return;
  const md = navigator.mediaDevices;
  if (!md || !md.getUserMedia) return;
  const orig = md.getUserMedia.bind(md);
  md.getUserMedia = (c) => {
    if (c && c.audio) {
      const a = typeof c.audio === "object" ? c.audio : {};
      c = { ...c, audio: { ...a, echoCancellation: false, noiseSuppression: false, autoGainControl: false } };
    }
    return orig(c);
  };
  window.__ses_islemesi_kapali = true;
})();
</script>
"""

with gr.Blocks(title="Kim Konuşuyor?") as demo:
    gr.HTML(banner(), elem_id="intro")
    with gr.Tabs(elem_id="modes"):
        with gr.Tab("Kaydet ve Tanı"):
            with gr.Row(elem_classes="workspace"):
                with gr.Column(scale=1):
                    gr.HTML(heading("mic", "Ses girişi"))
                    mic = gr.Audio(sources=["microphone", "upload"], type="filepath", label="Konuşun ya da ses dosyası yükleyin",
                                   elem_id="clip-input", elem_classes="recorder")
                    thr1 = gr.Slider(0.0, 0.8, P.threshold, step=0.01, label="Tanınmayan kişi eşiği", info=THR_INFO,
                                     elem_classes="threshold")
                    btn = gr.Button("Kim konuşuyor?", variant="primary", size="lg", elem_id="identify")
                with gr.Column(scale=1):
                    gr.HTML(heading("result", "Analiz sonucu"))
                    out_card = gr.HTML(card("—", "Kayıt bitince veya yüklediğiniz sesi analiz edince sonuç burada görünür."))
                    out_label = score_panel()
            with gr.Column():
                gr.HTML(heading("time", "Zaman çizelgesi", "0,5 sn aralıklarla"))
                out_plot = gr.Plot(label="Zaman çizelgesi (her 0,5 sn)", show_label=False, elem_id="timeline")
            btn.click(identify, [mic, thr1], [out_card, out_label, out_plot])
            mic.stop_recording(identify, [mic, thr1], [out_card, out_label, out_plot])

        with gr.Tab("Canlı"):
            with gr.Row(elem_classes="workspace"):
                with gr.Column(scale=1):
                    gr.HTML(heading("mic", "Canlı mikrofon"))
                    live_mic = gr.Audio(sources=["microphone"], type="numpy", streaming=True, label="Canlı mikrofon",
                                        elem_id="live-input", elem_classes="recorder")
                    thr2 = gr.Slider(0.0, 0.8, P.threshold, step=0.01, label="Tanınmayan kişi eşiği", info=THR_INFO,
                                     elem_classes="threshold")
                    gr.Markdown("Mikrofonu başlatın ve konuşun. Tahmin son birkaç saniyelik sese göre her 0,5 saniyede güncellenir.",
                                elem_classes="hint")
                with gr.Column(scale=1):
                    gr.HTML(live_heading())
                    live_card = gr.HTML(card("—", "Canlı tahmin için mikrofonu başlatın."), elem_id="live-card")
                    live_label = gr.Label(label=SIM_LABEL, num_top_classes=5, elem_id="closest", elem_classes="scores")
            with gr.Column():
                gr.HTML(heading("time", "Konuşma geçmişi", "Son 30 saniyeye kadar"))
                live_hist = gr.HTML("", elem_id="history")
            live_state = gr.State(None)
            live_mic.stream(live, [live_mic, live_state, thr2], [live_card, live_label, live_hist, live_state],
                            stream_every=0.5, time_limit=600, show_progress="hidden")
            live_mic.start_recording(live_reset, None, [live_state, live_card, live_label, live_hist],
                                     show_progress="hidden")

    gr.Markdown("En iyi sonuç için sessiz bir ortamda normal sesinizle konuşun. Kayıtlı profillerden biriyle eşleşmeyen sesler "
                "**“Tanınmayan kişi”** olarak gösterilir.", elem_classes="hint")



if __name__ == "__main__":
    # SHARE=1 ile başlatılırsa Gradio herkese açık geçici bir link (https://....gradio.live) oluşturur.
    # Link bu program açık kaldığı sürece (en fazla 1 hafta) çalışır; adres kod/paylasim_linki.txt dosyasına yazılır.
    share = os.environ.get("SHARE") == "1"
    _, _, share_url = demo.queue().launch(server_name="127.0.0.1", server_port=7860,
                                          inbrowser=os.environ.get("NO_BROWSER") is None and not share,
                                          share=share, prevent_thread_lock=True,
                                          theme=gr.themes.Soft(primary_hue="blue"), css=CSS, head=HEAD)
    link_file = HERE / "paylasim_linki.txt"
    if share_url:
        link_file.write_text(share_url + "\n", encoding="utf-8")
        print("\n" + "=" * 70 + f"\n  PAYLASIM LINKI:  {share_url}\n  (bu pencere acik kaldigi surece calisir)\n" + "=" * 70 + "\n", flush=True)
    elif share:
        print("\n  Paylasim linki olusturulamadi. Internet baglantisini ve antivirus uyarilarini kontrol edin.\n", flush=True)
    else:
        link_file.unlink(missing_ok=True)
    demo.block_thread()
