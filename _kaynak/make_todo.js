const fs = require("fs");
const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell,
  AlignmentType, HeadingLevel, WidthType, BorderStyle, ShadingType, LevelFormat,
  Footer, PageNumber,
} = require("docx");

const FONT = "Times New Roman";
const OUT = process.argv[2];

const runs = (parts) => (Array.isArray(parts) ? parts : [parts]).map(t => new TextRun(t));
const p = (parts, after = 120, keepNext = false) => new Paragraph({ keepNext, alignment: AlignmentType.JUSTIFIED, spacing: { after, line: 300 }, children: runs(parts) });
const b = (text) => ({ text, bold: true });
const h1 = (text) => new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun(text)] });
const h2 = (text) => new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun(text)] });
const bullet = (parts) => new Paragraph({ numbering: { reference: "bullets", level: 0 }, spacing: { after: 60, line: 300 }, children: runs(parts) });
const check = (parts) => new Paragraph({ numbering: { reference: "checks", level: 0 }, spacing: { after: 60, line: 300 }, children: runs(parts) });
const caption = (text) => new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 60, after: 120 }, keepNext: true,
  children: [new TextRun({ text, italics: true, size: 22 })] });

const border = { style: BorderStyle.SINGLE, size: 4, color: "808080" };
const borders = { top: border, bottom: border, left: border, right: border };
function table(widths, rows) {
  const total = widths.reduce((a, c) => a + c, 0);
  return new Table({
    width: { size: total, type: WidthType.DXA }, columnWidths: widths,
    rows: rows.map((r, i) => new TableRow({
      tableHeader: i === 0, cantSplit: true,
      children: r.map((cell, j) => new TableCell({
        borders, width: { size: widths[j], type: WidthType.DXA },
        shading: i === 0 ? { fill: "E7E6E6", type: ShadingType.CLEAR, color: "auto" } : undefined,
        margins: { top: 60, bottom: 60, left: 100, right: 100 },
        children: [new Paragraph({ spacing: { after: 0 }, keepNext: i < rows.length - 1,
          alignment: cell === "☐" || cell === "☑" ? AlignmentType.CENTER : AlignmentType.LEFT,
          children: [new TextRun({ text: cell, bold: i === 0, size: 22 })] })],
      })),
    })),
  });
}
const gap = () => new Paragraph({ spacing: { after: 60 }, children: [] });

const children = [
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 80 },
    children: [new TextRun({ text: "Proje Yapılacaklar Listesi", bold: true, size: 36 })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 240 },
    children: [new TextRun({ text: "Konuşmacı Tanıma ile “Kim Konuşuyor?” Tespiti · Teslim tarihi uzatıldı", size: 24 })] }),

  h1("Genel Durum"),
  table([5238, 2800, 1600], [
    ["İş", "Sorumlu", "Durum"],
    ["Proje önerisi ve akış şeması", "İbrahim + Claude", "☑"],
    ["Kayıt talimatı ve okuma metinleri", "Claude", "☑"],
    ["Ses kayıtları", "Tüm ekip (yarın)", "☐"],
    ["Sohbet kaydının etiketlenmesi", "Enes", "☐"],
    ["Kod (Colab notebook)", "Claude, çalıştıran İbrahim", "☐"],
    ["Teknik rapor", "Kani Can + Claude", "☐"],
    ["Sunum", "Barış + Claude", "☐"],
  ]),
  p({ text: "İş bölümü bir öneridir, ekip içinde değiştirebilirsiniz.", italics: true, size: 22 }, 0),

  h1("1. Bugün: Kayıtlar Gelmeden Önce"),
  check("İbrahim: Kayit_Talimati.docx dosyasını ekibe gönderir"),
  check("İbrahim: Paylaşılan bir Drive klasörü (kayitlar) açıp linki ekibe atar"),
  check("İbrahim: Kendi kayıtlarını bugün yapar (ibrahim_1, ibrahim_2, ibrahim_sessizlik). Claude bunlarla kodu gerçek ses üzerinde test eder"),
  check("Claude: Notebook’u yazar ve test eder"),
  check("Claude: Rapor ve sunum iskeletini hazırlar"),
  check("Ekip: Sohbet kaydı için bir araya gelinecek zamanı ayarlar"),

  h1("2. Yarın: Kayıtlar"),
  p("Kayıt kuralları, okunacak metinler ve dosya isimleri Kayit_Talimati.docx dosyasında. Herkes kendi telefonuyla kaydedecek.", 120, true),
  check("Enes: enes_1, enes_2, enes_sessizlik"),
  check("Barış: baris_1, baris_2, baris_sessizlik"),
  check("Kani Can: kanican_1, kanican_2, kanican_sessizlik"),
  check("Hep birlikte: sohbet (tek telefon, sırayla konuşma)"),
  check("Fırsat olursa: herkes bir arkadaşının telefonuna 1 dk konuşur"),
  check("Enes: sohbet_etiket.csv (kim hangi saniyeler arasında konuştu)"),
  p("Etiket dosyası formatı (saniye cinsinden, her satır bir konuşma parçası):", 120, true),
  table([2400, 2400, 4838], [
    ["baslangic", "bitis", "kisi"],
    ["0", "25", "ibrahim"],
    ["25", "52", "enes"],
  ]),
  gap(),

  h1("3. Kayıtlar Gelince: Kod ve Sonuçlar"),
    check("İbrahim Drive’daki kayıtları Proje/kayitlar klasörüne indirir ve Claude’a haber verir"),
  check("Notebook gerçek veriyle çalıştırılır; doğruluk, confusion matrix ve sohbet zaman çizelgesi çıkarılır"),
  check("Grafikler sonuclar/ klasörüne kaydedilir"),

  h1("4. Rapor ve Sunum"),
    check("Kani Can: Veri seti ve deney bölümlerini kontrol eder, eksikleri yazar"),
  check("Barış: Sunumu (8–10 slayt) grafiklerle tamamlar"),
  check("Tüm ekip: Raporu ve sunumu son kez okur"),
  check("Demo provası: sohbet kaydının zaman çizelgesi (isteğe bağlı canlı mikrofon)"),
  check("Teslim: kod + rapor + sunum"),

  h1("Claude’a Nasıl Devam Ettirilir?"),
  p("Yeni bir oturumda Claude’a “Proje klasöründeki CLAUDE_TODO.md dosyasına bak ve kaldığımız yerden devam et” demeniz yeterli. Bu Word dosyasındaki kutuları siz işaretleyin, Claude kendi listesini ayrıca günceller."),
];

const doc = new Document({
  creator: "İbrahim Çobanköse",
  title: "Proje Yapılacaklar Listesi",
  styles: {
    default: { document: { run: { font: FONT, size: 24 } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 30, bold: true, color: "262626" },
        paragraph: { spacing: { before: 320, after: 140 }, keepNext: true, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 26, bold: true },
        paragraph: { spacing: { before: 200, after: 100 }, keepNext: true, outlineLevel: 1 } },
    ],
  },
  numbering: {
    config: [
      { reference: "bullets", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT,
        style: { paragraph: { indent: { left: 720, hanging: 360 } } } }] },
      { reference: "checks", levels: [{ level: 0, format: LevelFormat.BULLET, text: "☐", alignment: AlignmentType.LEFT,
        style: { paragraph: { indent: { left: 720, hanging: 360 } }, run: { font: "Segoe UI Symbol" } } }] },
    ],
  },
  sections: [{
    properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 1134, right: 1134, bottom: 1134, left: 1134 } } },
    footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER,
      children: [new TextRun({ children: [PageNumber.CURRENT], size: 20 })] })] }) },
    children,
  }],
});
Packer.toBuffer(doc).then(buf => fs.writeFileSync(OUT, buf));
