const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, ImageRun, Table, TableRow, TableCell,
  AlignmentType, HeadingLevel, WidthType, BorderStyle, ShadingType, LevelFormat,
  Footer, PageNumber,
} = require("docx");

const FONT = "Times New Roman";
const OUT = process.argv[2];
const IMG = path.join(__dirname, "flow.png");

const p = (text, opts = {}) => new Paragraph({
  alignment: opts.align || AlignmentType.JUSTIFIED,
  spacing: { after: 120, line: 300 },
  children: (Array.isArray(text) ? text : [text]).map(t =>
    typeof t === "string" ? new TextRun(t) : new TextRun(t)),
});
const b = (text) => ({ text, bold: true });
const h1 = (text) => new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun(text)] });
const h2 = (text) => new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun(text)] });
const bullet = (parts) => new Paragraph({
  numbering: { reference: "bullets", level: 0 },
  alignment: AlignmentType.JUSTIFIED,
  spacing: { after: 80, line: 300 },
  children: (Array.isArray(parts) ? parts : [parts]).map(t => new TextRun(t)),
});
const caption = (text) => new Paragraph({
  alignment: AlignmentType.CENTER, spacing: { before: 60, after: 200 }, keepNext: true,
  children: [new TextRun({ text, italics: true, size: 22 })],
});

const border = { style: BorderStyle.SINGLE, size: 4, color: "808080" };
const borders = { top: border, bottom: border, left: border, right: border };
function table(widths, rows) {
  const total = widths.reduce((a, c) => a + c, 0);
  return new Table({
    width: { size: total, type: WidthType.DXA },
    columnWidths: widths,
    rows: rows.map((r, i) => new TableRow({
      tableHeader: i === 0, cantSplit: true,
      children: r.map((cell, j) => new TableCell({
        borders,
        width: { size: widths[j], type: WidthType.DXA },
        shading: i === 0 ? { fill: "E7E6E6", type: ShadingType.CLEAR, color: "auto" } : undefined,
        margins: { top: 60, bottom: 60, left: 100, right: 100 },
        children: [new Paragraph({
          spacing: { after: 0 }, keepNext: i < rows.length - 1,
          children: [new TextRun({ text: cell, bold: i === 0 || (j === 0 && r.length > 2), size: 22 })],
        })],
      })),
    })),
  });
}

const W = 9638; // usable width (A4, 2 cm margins)

const children = [
  new Paragraph({
    alignment: AlignmentType.CENTER, spacing: { before: 0, after: 120 },
    children: [new TextRun({ text: "Derin Öğrenme Proje Önerisi:", bold: true, size: 36 })],
  }),
  new Paragraph({
    alignment: AlignmentType.CENTER, spacing: { after: 240 },
    children: [new TextRun({ text: "Konuşmacı Tanıma ile “Kim Konuşuyor?” Tespiti", bold: true, size: 36 })],
  }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 60 },
    children: [new TextRun("CENG418 — Introduction to Deep Learning")] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 60 },
    children: [new TextRun("İzmir Katip Çelebi Üniversitesi")] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 240 },
    children: [new TextRun("09.12.2026")] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 60 },
    children: [new TextRun({ text: "Ekip Üyeleri:", bold: true })] }),
  ...["İbrahim Çobanköse — 220401043", "[Ad Soyad — Öğrenci No]", "[Ad Soyad — Öğrenci No]", "[Ad Soyad — Öğrenci No]"]
    .map(t => new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 40 }, children: [new TextRun(t)] })),

  h1("Projenin Amacı"),
  p("Bu projede, ekip üyelerinin (4 kişi) kendi ses kayıtlarıyla eğitilen ve bir sohbet kaydında herhangi bir anda hangi ekip üyesinin konuştuğunu tespit eden bir derin öğrenme sistemi geliştirilecektir. Kayıt kısa pencerelere bölünecek, her pencere “A, B, C, D veya konuşma yok” sınıflarından birine atanacak ve sonuç renkli bir zaman çizelgesi olarak gösterilecektir."),
  p("Model olarak önceden eğitilmiş ECAPA-TDNN konuşmacı modeli [1, 2] kullanılacak; bu modelden çıkarılan embedding’ler üzerinde küçük bir sınıflandırıcı eğitilecektir."),

  h1("Projenin Kapsamı"),
  bullet("Yalnızca 4 ekip üyesi ve “konuşma yok” sınıfı tanınacaktır."),
  bullet("Veri seti ekip tarafından, üyelerin onayıyla toplanacaktır."),
  bullet("Aynı anda iki kişinin konuştuğu bölümler kapsam dışıdır."),

  h1("Veri Seti"),
  caption("Tablo 1. Toplanacak veriler"),
  table([2400, 4838, 2400], [
    ["Kayıt türü", "İçerik", "Miktar"],
    ["Bireysel kayıtlar", "Okuma ve serbest konuşma; her kişi en az 2 farklı cihazla", "Kişi başı 10–15 dk"],
    ["Ortam / sessizlik", "Konuşma içermeyen arka plan sesi", "Yaklaşık 5 dk"],
    ["Sohbet kaydı", "Ayrı günde, 4 kişinin sırayla konuştuğu sohbet", "3–5 dk"],
  ]),
  p(""),
  p("Veri, aynı kayıttan gelen pencereler hem eğitim hem test kümesine düşmesin diye kayıt oturumu bazında bölünecektir."),

  h1("Sistem Akışı"),
  new Paragraph({
    alignment: AlignmentType.CENTER, spacing: { before: 120, after: 0 },
    children: [new ImageRun({ type: "png", data: fs.readFileSync(IMG), transformation: { width: 628, height: 456 } })],
  }),
  caption("Şekil 1. Sistem akış şeması"),
  p([b("Ön İşleme: "), "Kayıtlar 16 kHz mono formata çevrilir, 1,5 saniyelik pencerelere bölünür. Eğitim kümesine gürültü ve kazanç değişimiyle veri artırma uygulanır."]),
  p([b("Model: "), "Her pencere dondurulmuş ECAPA-TDNN’den geçirilerek 192 boyutlu embedding’e dönüştürülür, üzerinde tek gizli katmanlı bir MLP eğitilir."]),
  p([b("Değerlendirme: "), "Accuracy, macro-F1 ve confusion matrix raporlanır. Ayrıca bir cihazla eğitip başka bir cihazla test ederek modelin cihaz değişimine dayanıklılığı ölçülür."]),
  p([b("Çıkarım: "), "Model sohbet kaydına kayan pencere ile uygulanır, sonuçlar yumuşatılarak konuşmacı zaman çizelgesi ve kişi başı konuşma süresi elde edilir."]),

  h1("Zaman Planı"),
  caption("Tablo 2. Zaman planı"),
  table([2200, 7438], [
    ["Tarih", "İş"],
    ["09.12.2026", "Proje önerisi ve kayıtlar"],
    ["10.12.2026", "Sohbet kaydının etiketlenmesi, ön işleme"],
    ["11.12.2026", "Model eğitimi ve değerlendirme"],
    ["12.12.2026", "Sohbet üzerinde çıkarım, teknik rapor"],
    ["13.12.2026", "Sunum ve teslim"],
  ]),

  h1("Kullanılacak Teknolojiler"),
  p("Python, PyTorch, SpeechBrain, librosa, scikit-learn, matplotlib ve Google Colab."),

  h1("Kaynaklar"),
  ...[
    "[1] B. Desplanques, J. Thienpondt ve K. Demuynck, “ECAPA-TDNN: Emphasized Channel Attention, Propagation and Aggregation in TDNN Based Speaker Verification,” Interspeech, 2020.",
    "[2] M. Ravanelli vd., “SpeechBrain: A General-Purpose Speech Toolkit,” arXiv:2106.04624, 2021.",
  ].map(t => new Paragraph({ spacing: { after: 80 }, indent: { left: 400, hanging: 400 }, children: [new TextRun({ text: t, size: 22 })] })),
];

const doc = new Document({
  creator: "İbrahim Çobanköse",
  title: "Derin Öğrenme Proje Önerisi",
  styles: {
    default: { document: { run: { font: FONT, size: 24 } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 32, bold: true, color: "262626" },
        paragraph: { spacing: { before: 360, after: 160 }, alignment: AlignmentType.CENTER, keepNext: true, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 28, bold: true },
        paragraph: { spacing: { before: 240, after: 120 }, keepNext: true, outlineLevel: 1 } },
    ],
  },
  numbering: {
    config: [{ reference: "bullets", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT,
      style: { paragraph: { indent: { left: 720, hanging: 360 } } } }] }],
  },
  sections: [{
    properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 1134, right: 1134, bottom: 1134, left: 1134 } } },
    footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER,
      children: [new TextRun({ children: [PageNumber.CURRENT], size: 20 })] })] }) },
    children,
  }],
});

Packer.toBuffer(doc).then(buf => fs.writeFileSync(OUT, buf));
