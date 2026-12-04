"""Build the dated Turkish feedback handout from the published benchmark (requires ReportLab)."""

import json
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph


ROOT = Path(__file__).resolve().parents[1]
REPO = "https://github.com/ismailkaradayii/amazon-review-screening/blob/main/"
OUTPUT = ROOT / "output/pdf/geri-bildirim-ozeti.pdf"
WIDTH, HEIGHT = A4
LEFT, RIGHT = 43, WIDTH - 43
INK, MUTED, TEAL, LINE, TINT = "#152F35", "#445D64", "#086B64", "#CDDAD8", "#ECF5F2"


def register_fonts():
    options = [
        (Path("C:/Windows/Fonts/segoeui.ttf"), Path("C:/Windows/Fonts/seguisb.ttf")),
        (Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
         Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")),
    ]
    for regular, bold in options:
        if regular.is_file() and bold.is_file():
            pdfmetrics.registerFont(TTFont("Body", regular))
            pdfmetrics.registerFont(TTFont("Strong", bold))
            return
    raise RuntimeError("Install Segoe UI or DejaVu Sans to render the Turkish handout.")


def tr_int(n):
    return f"{n:,}".replace(",", ".")


def main():
    register_fonts()
    report = json.loads((ROOT / "results/benchmark.json").read_text(encoding="utf-8"))
    audit, results = report["audit"], report["overall"]
    fp, fn = results["model"]["matrix"][0][1], results["model"]["matrix"][1][0]
    score = lambda method: f"{results[method]['f1']:.3f}".replace(".", ",")
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    c = canvas.Canvas(str(OUTPUT), pagesize=A4, invariant=1)
    c.setTitle("Hocanın geri bildirimi ve final planı")
    c.setAuthor("İsmail Karadayı - proje çalışma notları, Codex desteğiyle")

    def text(x, top, value, size=10.5, font="Body", color=INK):
        c.setFillColor(HexColor(color))
        c.setFont(font, size)
        c.drawString(x, HEIGHT - top, value)

    def rule(top):
        c.setStrokeColor(HexColor(LINE))
        c.setLineWidth(0.6)
        c.line(LEFT, HEIGHT - top, RIGHT, HEIGHT - top)

    def para(x, top, value, width=RIGHT-LEFT, size=10.4, leading=14.5, color=INK):
        style = ParagraphStyle("text", fontName="Body", fontSize=size, leading=leading,
                               textColor=HexColor(color), alignment=TA_LEFT)
        p = Paragraph(value, style)
        _, h = p.wrap(width, HEIGHT)
        p.drawOn(c, x, HEIGHT - top - h)
        return top + h

    text(LEFT, 41, "E-TİCARET  /  BİREYSEL PROJE", 9.8, "Strong", TEAL)
    text(RIGHT-91, 41, "4 ARALIK 2026", 9.8, "Strong", MUTED)
    text(LEFT, 91, "Hocanın geri bildirimi", 34, "Strong")
    text(LEFT, 116, "İsmail Karadayı  /  Amazon ürün yorumlarının incelenmesi", 12.2, "Body", MUTED)
    rule(136)

    text(LEFT, 163, "Önce etiketin anlamı", 15.5, "Strong")
    end = para(LEFT, 173, "OR, veri setine alınmış özgün Amazon yorumudur. CG, araştırmacıların "
               "GPT-2 ile ürettiği yorumdur. Model bu iki kaynağı ayırır. Bir müşterinin ürünü "
               "satın aldığını veya yorum karşılığında ödeme aldığını bu puandan çıkaramayız.")
    y = end + 14
    c.setFillColor(HexColor(TINT))
    c.roundRect(LEFT, HEIGHT-y-72, RIGHT-LEFT, 72, 7, stroke=0, fill=1)
    for x, value, title in [
        (LEFT+14, tr_int(report["test_rows"]), "test yorumu"),
        (LEFT+182, score("model"), "modelin CG için F1'i"),
        (LEFT+351, str(fp), "yanlış işaretlenen OR"),
    ]:
        text(x, y+34, value, 23, "Strong", TEAL)
        text(x, y+54, title, 9.7, "Body", MUTED)

    y += 103
    text(LEFT, y, "Ne vardı, ne değişti?", 16.5, "Strong")
    y += 14
    rows = [
        ("Veri ve ölçüt", "OSF kaynağı, CC BY 4.0 lisansı, kurallar ve hata matrisleri vardı. "
         "Araştırma sorusu ve ana kıyas ölçütü netleşti. Üç yöntemde de CG için F1 kullanılıyor."),
        ("Eğitim ve test", f"Tabakalı ayrım ve sabit tohum zaten vardı. Bölmeden önce {audit['duplicate_rows']} birebir "
         f"ve {audit['near_duplicate_rows']} ek yakın kopya ayıklandı. Seçilen %80 kelime çifti benzerlik "
         "eşiğinde eğitim ve test arasında eşleşme kalmadı."),
        ("Model kararı", f"Demoda her terimin katsayısı, TF-IDF ağırlığı ve çarpımı görülebiliyor. "
         f"CG için F1 modelde {score('model')}, altı kuralda {score('weighted_rules')}, dört kuralda {score('rules')}. "
         f"Model {fn} üretilmiş yorumu kaçırdı."),
        ("Literatür ve rapor", "Yorumcu ağlarının neden ayrı bir kanıt olduğu ve yapay zekâ özetleriyle "
         "alışveriş önerilerine ilişkin çalışmalar eklendi. Teknoloji bölümünde kullanılan veri "
         "alanları ve önerilen moderasyon kuyruğu ayrıldı. Kaynakça biçimi düzeltildi."),
    ]
    for title, body in rows:
        rule(y)
        text(LEFT, y+19, title, 10.5, "Strong")
        y = para(LEFT+121, y+7, body, RIGHT-LEFT-121, 9.7, 13.9) + 8
    rule(y)
    y += 29
    text(LEFT, y, "10 Aralık'a kalan bireysel teslim", 16.5, "Strong")
    y += 10
    for title, body in [
        ("5-6 Aralık", "Kullanacağın makaleleri tam metinden okuyup kendi notlarını çıkar."),
        ("7-8 Aralık", "A-F final raporunu tamamla. Güncel hata matrisini ve kaynakçayı ekle."),
        ("9-10 Aralık", "Slaytları ve 10 dakikalık provayı bitir. Katkı ve yapay zekâ beyanını kontrol et. "
         "Nihai rapor, kod ve sınıf içi sunum için son gün 10 Aralık 2026."),
    ]:
        text(LEFT, y+11, title, 10, "Strong", TEAL)
        y = para(LEFT+89, y, body, RIGHT-LEFT-89, 9.9, 14) + 5
    y += 19
    text(LEFT, y, "Demoda göstereceğin örnek", 12.5, "Strong", TEAL)
    y = para(LEFT, y+7, "Inspect ekranında “Model false positive” filtresinden #00186'yı seç. "
             "Özgün bir yorumun neden %63,3 ile CG eşiğini aştığını “All term contributions” "
             "tablosunda göster.", size=10.1)
    if y > 769:
        raise ValueError(f"Brief overflows the reserved footer area at {y:.0f}")
    rule(779)
    for x, label, url in [(LEFT, "Ayrıntılı kontrol listesi", REPO+"docs/feedback-tr.md"),
                          (LEFT+179, "Ölçüm sonuçları", REPO+"results/benchmark.json"),
                          (LEFT+342, "Veri kaynağı (OSF)", "https://osf.io/tyue9/")]:
        text(x, 798, label, 9.7, "Strong", TEAL)
        c.linkURL(url, (x, HEIGHT-802, x+pdfmetrics.stringWidth(label, "Strong", 9.7), HEIGHT-786),
                  relative=0, thickness=0)
    text(LEFT, 819, "Geri bildirim sonrası çalışma notu", 8.4, "Body", MUTED)
    text(RIGHT-19, 819, "1 / 1", 8.4, "Body", MUTED)
    c.showPage()
    c.save()
    print(OUTPUT)


if __name__ == "__main__":
    main()
