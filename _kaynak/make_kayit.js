const fs = require("fs");
const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell,
  AlignmentType, HeadingLevel, WidthType, BorderStyle, ShadingType, LevelFormat,
  Footer, PageNumber, PageBreak,
} = require("docx");

const FONT = "Times New Roman";
const OUT = process.argv[2];

const runs = (parts) => (Array.isArray(parts) ? parts : [parts]).map(t => new TextRun(t));
const p = (parts, after = 120, keepNext = false) => new Paragraph({ keepNext, alignment: AlignmentType.JUSTIFIED, spacing: { after, line: 300 }, children: runs(parts) });
const b = (text) => ({ text, bold: true });
const h1 = (text) => new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun(text)] });
const h2 = (text) => new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun(text)] });
const bullet = (parts) => new Paragraph({ numbering: { reference: "bullets", level: 0 }, spacing: { after: 60, line: 300 }, children: runs(parts) });
const num = (ref, parts) => new Paragraph({ numbering: { reference: ref, level: 0 }, spacing: { after: 60, line: 300 }, children: runs(parts) });
const reading = (text) => new Paragraph({ alignment: AlignmentType.JUSTIFIED, spacing: { after: 160, line: 360 },
  indent: { left: 360, right: 360 }, children: [new TextRun({ text, size: 26 })] });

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
          children: [new TextRun({ text: cell, bold: i === 0 || j === 0, size: 22 })] })],
      })),
    })),
  });
}
const gap = () => new Paragraph({ spacing: { after: 60 }, children: [] });

const METIN1 = "Her sabah saat yedide evden çıkıp sahil boyunca kısa bir yürüyüş yapıyorum. Bu saatte şehir henüz tam uyanmamış oluyor; fırınlardan taze ekmek kokusu geliyor, martılar iskelenin üstünde dönüp duruyor. Yolda genellikle aynı yüzlerle karşılaşıyorum: köpeğini gezdiren yaşlı bir adam, kulaklığıyla koşan genç bir kız ve gazetesini katlayıp bankta oturan bir öğretmen. Bazen birbirimize selam veriyoruz, bazen sadece gülümsüyoruz. Yürüyüşün ilk on dakikası her zaman zor geçiyor, çünkü vücudum hâlâ uyku modunda. Ama yaklaşık iki kilometre sonra adımlarım hızlanıyor ve kafam berraklaşıyor. O gün yapmam gerekenleri aklımdan geçiriyorum: derse yetişmek, ödevleri bitirmek, belki akşam arkadaşlarla buluşmak. Eve döndüğümde bir bardak çay demliyorum ve pencereden denizi izliyorum. Hava yağmurluysa bile bu alışkanlığı bırakmamaya çalışıyorum. Şemsiyemi alıp çıkıyorum, çünkü biliyorum ki o yarım saat, günün geri kalanını çok daha verimli geçirmemi sağlıyor. Siz de güne nasıl başladığınızı hiç düşündünüz mü?";

const METIN2 = "Dedemin evinde, salonun köşesinde ahşap kasalı eski bir radyo dururdu. Çocukken düğmesini çevirdiğimde önce hışırtılı bir ses gelir, sonra yavaş yavaş bir şarkı ya da haber spikerinin tok sesi duyulurdu. Dedem o radyoyu kırk yıldan fazla kullanmıştı ve hiçbir zaman yenisini almak istememişti. “Ses dediğin biraz cızırtılı olmalı,” derdi gülerek. Akşamları hep birlikte maç dinlerdik. Gol olduğunda dedem yerinden fırlar, babaannem ise mutfaktan “Yavaş, komşular uyuyor!” diye seslenirdi. Yıllar sonra radyo bozuldu ve onu şehirdeki son tamirciye götürdük. Usta, parçaların artık üretilmediğini ama yine de deneyeceğini söyledi. Üç hafta bekledik. Radyo eve döndüğünde ve ilk kez açtığımızda yine aynı hışırtıyı duyduk. Herkes sessizce birbirine baktı. O an anladım ki bazı eşyalar sadece eşya değildir; içlerinde bir evin bütün sesleri saklıdır. Şimdi o radyo benim odamda duruyor ve ara sıra açıp dinliyorum.";

const children = [
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 80 },
    children: [new TextRun({ text: "Ses Kaydı Talimatı", bold: true, size: 36 })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 240 },
    children: [new TextRun({ text: "Derin Öğrenme Projesi · Konuşmacı Tanıma", size: 24 })] }),

  p("Herkes kendi telefonuyla toplam 3 kayıt yapacak, hepsi yaklaşık 10 dakika sürer. Sohbet kaydını ise hep birlikte yapacağız. Aşağıdaki adımları sırayla takip etmeniz yeterli."),

  h1("Kayıt Kuralları"),
  bullet("Telefonun kendi ses kaydedici uygulamasını kullanın (iPhone: Ses Notları, Android: Ses Kaydedici)."),
  bullet([b("Kulaklık veya harici mikrofon kullanmayın"), ", telefonun kendi mikrofonu olsun."]),
  bullet("Sessiz bir odada kaydedin. TV, müzik ve fan kapalı olsun."),
  bullet("Telefonu masaya koyun, ağzınızdan yaklaşık 30 cm uzakta olsun. Elde tutmayın, hışırtı yapar."),
  bullet("Normal sesinizle, doğal konuşun. Okurken takılırsanız durmayın, devam edin."),

  h1("Yapılacak Kayıtlar"),
  table([2300, 5038, 2300], [
    ["Kayıt", "Ne yapılacak", "Süre"],
    ["1. Oturum", "Metin 1’i okuyun, ardından konu listesinden birini seçip serbestçe konuşun", "~3–4 dk"],
    ["2. Oturum", "En az birkaç saat sonra, mümkünse farklı bir odada: Metin 2’yi okuyun, ardından başka bir konu seçip konuşun", "~3–4 dk"],
    ["Sessizlik", "Kayda basın ve hiç konuşmadan odanın sesini kaydedin", "~1 dk"],
  ]),
  gap(),
  p("Serbest konuşmada aklınıza gelen her şeyi anlatabilirsiniz, içerik önemli değil. Konu bulamazsanız şunlardan birini seçin:", 120, true),
  bullet("Bugün neler yaptın?"),
  bullet("En sevdiğin yemeği ve nasıl yapıldığını anlat."),
  bullet("Son izlediğin dizi veya film neydi, beğendin mi?"),
  bullet("Unutamadığın bir tatil veya gezi anısı."),
  bullet("Bölümünü neden seçtin, mezun olunca ne yapmak istiyorsun?"),

  h1("Dosya İsimleri ve Gönderme"),
  p("Dosyaları şu şekilde isimlendirin (Türkçe karakter kullanmayın):", 120, true),
  table([2300, 7338], [
    ["Kayıt", "Dosya adı (örnek: Enes)"],
    ["1. Oturum", "enes_1"],
    ["2. Oturum", "enes_2"],
    ["Sessizlik", "enes_sessizlik"],
  ]),
  gap(),
  p(["İsimler: ", b("ibrahim, enes, baris, kanican"), ". Dosyaları paylaşılan Drive klasörüne yükleyin. WhatsApp’tan gönderecekseniz “sesli mesaj” olarak değil, ", b("Belge"), " olarak gönderin; yoksa ses sıkıştırılıp kalitesi düşer."]),

  h1("Sohbet Kaydı (Hep Birlikte)"),
  num("sohbet", "Dört kişi bir masaya oturun, tek bir telefon ortada olsun."),
  num("sohbet", "Sırayla konuşun: İbrahim → Enes → Barış → Kani Can, sonra tekrar başa dönün. Herkes her seferinde 20–40 saniye konuşsun. Toplam 3–5 dakika yeterli."),
  num("sohbet", "Birbirinizin sözünü kesmeyin, aynı anda konuşmayın."),
  num("sohbet", "Konu serbest; hafta sonu planı, dersler, herhangi bir şey olabilir."),
  num("sohbet", "Dosya adı: sohbet"),
  p([b("Fırsat olursa: "), "Bir araya geldiğinizde her biriniz ayrıca bir arkadaşınızın telefonuna 1 dakika konuşun (dosya adı: enes_baristelefonu gibi). Bu, modelin farklı telefonlarda da çalıştığını göstermemizi sağlar."]),

  new Paragraph({ children: [new PageBreak()] }),
  h1("Metin 1 (1. Oturum)"),
  reading(METIN1),
  h1("Metin 2 (2. Oturum)"),
  reading(METIN2),
];

const doc = new Document({
  creator: "İbrahim Çobanköse",
  title: "Ses Kaydı Talimatı",
  styles: {
    default: { document: { run: { font: FONT, size: 24 } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 30, bold: true, color: "262626" },
        paragraph: { spacing: { before: 300, after: 120 }, keepNext: true, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 26, bold: true },
        paragraph: { spacing: { before: 200, after: 100 }, keepNext: true, outlineLevel: 1 } },
    ],
  },
  numbering: {
    config: [
      { reference: "bullets", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT,
        style: { paragraph: { indent: { left: 720, hanging: 360 } } } }] },
      { reference: "sohbet", levels: [{ level: 0, format: LevelFormat.DECIMAL, text: "%1.", alignment: AlignmentType.LEFT,
        style: { paragraph: { indent: { left: 720, hanging: 360 } } } }] },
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
