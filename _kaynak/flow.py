W, H = 1640, 1190
C = {
    "gray":   ("#9ca3af", "#f3f4f6"),
    "blue":   ("#2563eb", "#dbeafe"),
    "purple": ("#7c3aed", "#ede9fe"),
    "red":    ("#dc2626", "#fee2e2"),
    "green":  ("#16a34a", "#dcfce7"),
    "orange": ("#ea580c", "#ffedd5"),
}
out = []
titles = []
a = out.append

def group(x, y, w, h, title):
    a(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="18" fill="#fafafa" stroke="#9ca3af" stroke-width="2.5" stroke-dasharray="10 7"/>')
    titles.append(f'<rect x="{x+18}" y="{y+12}" width="{len(title)*11.6+16}" height="36" fill="#fafafa"/><text x="{x+26}" y="{y+38}" class="g">{title}</text>')

def box(x, y, w, h, color, title, subs):
    s, f = C[color]
    a(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="{f}" stroke="{s}" stroke-width="3.5"/>')
    n = len(subs)
    cx = x + w / 2
    ty = y + h / 2 - (n * 24) / 2 + 6
    a(f'<text x="{cx}" y="{ty}" class="t" text-anchor="middle">{title}</text>')
    for i, sub in enumerate(subs):
        a(f'<text x="{cx}" y="{ty + 34 + i*24}" class="s" text-anchor="middle">{sub}</text>')

def path(pts, color="#1f2937", dash=False, arrow=True, both=False):
    d = "M" + " L".join(f"{x},{y}" for x, y in pts)
    mk = {"#1f2937": "k", "#dc2626": "r", "#6b7280": "g"}[color]
    extra = ' stroke-dasharray="9 7"' if dash else ""
    end = f' marker-end="url(#a{mk})"' if arrow else ""
    start = f' marker-start="url(#s{mk})"' if both else ""
    a(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="3"{extra}{end}{start}/>')

def label(x, y, txt, color="#1f2937", anchor="middle", bg=True, rot=None):
    tr = f' transform="rotate({rot} {x} {y})"' if rot else ""
    if bg:
        wdt = len(txt) * 9.6 + 12
        ox = {"middle": x - wdt/2, "start": x - 6, "end": x - wdt + 6}[anchor]
        a(f'<rect x="{ox}" y="{y-21}" width="{wdt}" height="29" fill="#ffffff"{tr}/>')
    a(f'<text x="{x}" y="{y}" class="l" fill="{color}" text-anchor="{anchor}"{tr}>{txt}</text>')

# ---------- 1. Veri toplama ----------
group(30, 20, 1530, 250, "1. Veri Toplama")
box(70, 90, 280, 130, "gray", "Ekip Üyeleri", ["4 konuşmacı: A, B, C, D", "kendi sesleri, onaylı"])
box(470, 90, 330, 130, "blue", "Bireysel Kayıtlar", ["kişi başı 10–15 dk", "okuma + serbest konuşma", "her kişi ≥ 2 farklı cihaz"])
box(860, 90, 310, 130, "blue", "Ortam / Sessizlik", ["~5 dk arka plan gürültüsü", "5. sınıf: “konuşma yok”"])
box(1230, 90, 290, 130, "purple", "Sohbet Kaydı", ["ayrı gün, tek cihaz", "4 kişi sırayla · 3–5 dk"])
path([(350, 155), (470, 155)])
label(410, 140, "kayıt", bg=False)

# bus row1 -> Format (right side of row 2)
path([(635, 220), (635, 295), (1365, 295), (1365, 390)])
path([(1015, 220), (1015, 295)], arrow=False)

# ---------- 2. Ön işleme (sağdan sola) ----------
group(30, 320, 1530, 220, "2. Ön İşleme")
box(1210, 390, 310, 120, "orange", "Format Dönüşümü", ["16 kHz mono WAV", "ses seviyesi normalizasyonu"])
box(830, 390, 310, 120, "orange", "Pencereleme", ["1,5 sn pencere", "%50 örtüşme"])
box(450, 390, 310, 120, "red", "Oturum Bazlı Bölme", ["train / val / test", "farklı kayıt günlerinden"])
box(70, 390, 310, 120, "orange", "Veri Artırma", ["gürültü · kazanç · kaydırma", "yalnızca train kümesi"])
path([(1210, 450), (1140, 450)])
path([(830, 450), (760, 450)])
path([(450, 450), (380, 450)])

# ---------- 3. Model ve değerlendirme ----------
group(30, 620, 1530, 250, "3. Model ve Değerlendirme")
box(100, 700, 290, 130, "purple", "Konuşmacı Modeli", ["önceden eğitilmiş", "dondurulmuş ağırlıklar"])
box(530, 700, 290, 130, "purple", "MLP Sınıflandırıcı", ["1 gizli katman", "softmax: 5 sınıf"])
box(930, 700, 300, 130, "green", "Değerlendirme", ["accuracy · macro-F1", "confusion matrix"])
box(1290, 700, 240, 130, "red", "Çapraz Cihaz", ["cihaz X ile eğit", "cihaz Y ile test et"])

path([(225, 510), (225, 700)])
path([(390, 765), (530, 765)])
label(460, 753, "embedding", bg=False)
path([(820, 765), (930, 765)])
label(875, 753, "tahmin", bg=False)
path([(1230, 765), (1290, 765)])

# red feedback loop: Değerlendirme -> Veri Artırma
path([(1080, 700), (1080, 590), (340, 590), (340, 510)], color="#dc2626")
label(710, 578, "hata analizi → ön işleme / hiperparametre güncelleme", color="#dc2626", bg=False)

# ---------- 4. Çıkarım (sağdan sola) ----------
group(30, 920, 1530, 250, "4. Çıkarım: Sohbette Kim Konuşuyor?")
box(1300, 995, 230, 130, "blue", "Kayan Pencere", ["1,5 sn pencere", "0,5 sn adım"])
box(930, 995, 300, 130, "purple", "Konuşmacı Tahmini", ["eğitilmiş model", "düşük güven → “belirsiz”"])
box(530, 995, 330, 130, "orange", "Zamansal Yumuşatma", ["medyan filtre", "kısa parçaları birleştir"])
box(70, 995, 380, 130, "green", "Çıktılar", ["renkli konuşmacı zaman çizelgesi", "kişi başı konuşma süresi", "canlı mikrofon demosu"])
path([(1300, 1060), (1230, 1060)])
path([(930, 1060), (860, 1060)])
path([(530, 1060), (450, 1060)])

path([(1520, 155), (1600, 155), (1600, 1060), (1530, 1060)], color="#6b7280", dash=True)
label(1600, 600, "test sohbeti", color="#6b7280", rot=90)
path([(1080, 830), (1080, 995)], color="#6b7280", dash=True)
label(1090, 905, "eğitilmiş model", color="#6b7280", anchor="start")

def markers():
    m = []
    for k, col in (("k", "#1f2937"), ("r", "#dc2626"), ("g", "#6b7280")):
        m.append(f'<marker id="a{k}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="5" markerHeight="5" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="{col}"/></marker>')
        m.append(f'<marker id="s{k}" viewBox="0 0 10 10" refX="1" refY="5" markerWidth="5" markerHeight="5" orient="auto"><path d="M10,0 L0,5 L10,10 z" fill="{col}"/></marker>')
    return "".join(m)

svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
<defs>{markers()}</defs>
<style>
text {{ font-family: "Segoe UI", "Noto Sans", sans-serif; }}
.t {{ font-size: 25px; font-weight: 700; fill: #1f2937; }}
.s {{ font-size: 19px; fill: #6b7280; }}
.g {{ font-size: 22px; font-weight: 700; fill: #6b7280; }}
.l {{ font-size: 19px; }}
</style>
<rect width="{W}" height="{H}" fill="#ffffff"/>
{"".join(out)}{"".join(titles)}
</svg>'''
open("flow.svg", "w", encoding="utf8").write(svg)
open("flow.html", "w", encoding="utf8").write(
    f'<!doctype html><html><head><meta charset="utf-8"><style>html,body{{margin:0;padding:0;background:#fff;overflow:hidden}}</style></head><body>{svg}</body></html>')
