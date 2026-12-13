"""Optional offline, trilingual PDF for internal review. Only aggregate counts."""
import hashlib
import json
from pathlib import Path
import sys
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor

raw = Path(__file__).with_name('aggregate.json').read_bytes()
if hashlib.sha256(raw).hexdigest() != 'd6e443a7891439bfb19c82b91b3f34606c0678f5df46077491c9abca916850dc':
    raise ValueError('new data require a new narrative review')
data = json.loads(raw)
for name, font in [('R', 'Sans'), ('B', 'Sans-Bold'), ('S', 'Serif')]:
    pdfmetrics.registerFont(TTFont(name, str(Path(sys.argv[2])/f'DejaVu{font}.ttf')))
c = Canvas(sys.argv[1], pagesize=(600, 842), invariant=1)
c.setTitle('VERITAS V4 | Script Evidence Lab | RU / EN / UZ')
c.setAuthor('Script Evidence Lab')
ink, sub, aqua, rust, paper = '#142F35', '#496168', '#006B61', '#A23720', '#FBF9F4'


def txt(x, y, s, size=11, face='R', color=ink, width=516, right=False):
    if pdfmetrics.stringWidth(s, face, size) > width:
        raise ValueError(s)
    c.setFont(face, size)
    c.setFillColor(HexColor(color))
    (c.drawRightString if right else c.drawString)(x, 842-y, s)


def rect(x, y, w, h, color):
    c.setFillColor(HexColor(color))
    c.rect(x, 842-y-h, w, h, stroke=0, fill=1)


def tr(ru, en, uz):
    return (ru, en, uz)[i]


for i, lang in enumerate(('RU', 'EN', 'UZ')):
    c.bookmarkPage(lang)
    c.addOutlineEntry(lang, lang)
    rect(0, 0, 600, 842, paper)
    rect(0, 0, 600, 7, aqua)
    txt(42, 39, 'SCRIPT EVIDENCE LAB     /     VERITAS    V4', 10, 'B', aqua)
    txt(558, 39, f'13 DEC 2026     ·     {lang}', 10, 'B', sub, right=True)
    txt(42, 89, tr('Границы распознавания', 'Where recognition fails', 'Tanib olish chegaralari'), 32, 'S')
    txt(42, 117, tr('Семь музейных предметов и 195 латинских надписей.',
                    'Seven museum objects and 195 Latin inscriptions.',
                    'Yetti muzey buyumi va 195 ta lotincha bitik.'), 13)
    rect(42, 139, 516, 39, ink)
    txt(54, 164, 'HOLD', 13, 'B', '#FFCA99')
    txt(116, 163, tr('Все три проверки не пройдены. Только для внутреннего разбора.',
                     'All three screens failed. For internal research review only.',
                     'Uchala sinov ham mezondan o‘tmadi. Faqat ichki tahlil uchun.'), 10.6, 'R', '#FFFFFF', 436)
    txt(42, 214, tr('01    Сравнение фотографий', '01    Comparing photographs',
                    '01    Suratlarni solishtirish'), 18, 'S')
    txt(42, 237, tr('Доля ответов при согласии двух методов. Минимум для новых кадров — 50%.',
                    'Share answered when both methods agree. Minimum for new frames is 50%.',
                    'Ikkala usul mos kelganda javob ulushi. Yangi kadrlar uchun mezon 50%.'), 11, 'R', sub)
    for j, (kind, label) in enumerate(zip(('same', 'clean', 'degraded'), [
        tr('Тот же кадр*', 'Same frame*', 'Ayni kadr*'), tr('Другой кадр', 'Different frame', 'Boshqa kadr'),
        tr('Другой кадр*', 'Different frame*', 'Boshqa kadr*')])):
        y = 266+31*j
        m = data['visual'][kind]['dual']
        txt(42, y, label, 11, 'B', width=148)
        rect(196, y-11, 258, 12, '#E1E6E2')
        rect(196, y-11, 258*m['answered']/m['n'], 12, sub if j == 0 else aqua)
        if j:
            rect(324.5, y-16, 1.5, 22, rust)
        txt(558, y, f"{m['answered']} / {m['n']}", 12, 'B', right=True)
    txt(42, 356, tr('* После ухудшения качества. В каждой серии 28 сравнений по семи предметам.',
                    '* Quality reduced. Each series has 28 comparisons clustered by seven objects.',
                    '* Sifat pasaytirilgan. Har bir qatorda yetti buyum bo‘yicha 28 ta solishtirish bor.'), 10, 'R', sub)
    txt(42, 376, tr('Ложных ответов на 257 контролях не было. Риск ошибки остаётся.',
                    'No false admissions in 257 controls. This cannot establish zero risk.',
                    '257 ta nazorat sinovida xato javob kuzatilmadi. Xato ehtimoli saqlanadi.'), 10, 'R', sub)
    rect(42, 398, 516, 1, '#BFCDC7')
    txt(42, 433, tr('02    Назначение надписи', '02    Inscription function', '02    Bitikning vazifasi'), 18, 'S')
    txt(42, 456, tr('Из пяти ближайших текстов минимум четыре должны указывать на один класс.',
                    'At least four of five nearest texts must agree on the catalog class.',
                    'Eng yaqin besh matndan kamida to‘rttasi bir xil turga mansub bo‘lishi kerak.'), 11, 'R', sub)
    for j, (key, label) in enumerate(zip(('dedication','funerary'), [
        tr('Посвящения', 'Dedications', 'Bag‘ishlovlar'), tr('Погребальные', 'Funerary texts', 'Qabr bitiklari')])):
        x = 42+264*j
        m = data['text'][key]['selective']
        rect(x, 473, 252, 104, ('#F6EAE2', '#DFEDE8')[j])
        txt(x+14, 497, label, 11, 'B')
        txt(x+14, 535, f"{m['correct']} / {m['answered']}", 27, 'S', (rust, aqua)[j])
        txt(x+14, 558, tr('верных среди ответов', 'correct among answers', 'javoblardan to‘g‘rilari'), 10)
    txt(42, 601, tr('Метод ответил на 34 из 95 посвящений и на 84 из 100 погребальных надписей.',
                    'The system answered 34 of 95 dedications and 84 of 100 funerary inscriptions.',
                    'Usul 95 ta bag‘ishlovdan 34 tasiga, 100 ta qabr bitigidan 84 tasiga javob berdi.'), 10.5)
    txt(42, 620, tr('После перемешивания букв он всё ещё дал ответ в 37 случаях из 195.',
                    'After shuffling the letters it still returned an answer in 37 of 195 trials.',
                    'Harflar aralashtirilgach ham 195 ta sinovdan 37 tasida javob qaytardi.'), 10.5)
    rect(42, 643, 516, 1, '#BFCDC7')
    txt(42, 677, tr('03    Восстановление буквы', '03    Restoring a letter', '03    Harfni tiklash'), 18, 'S')
    txt(42, 704, tr('Из 102 принятых ответов 60 ошибочны. Скрывали одну известную букву.',
                    'Of 102 accepted answers, 60 were wrong. One known letter was hidden.',
                    'Qabul qilingan 102 ta javobdan 60 tasi xato. Bitta ma’lum harf yashirildi.'), 11)
    txt(42, 725, tr('Результат нельзя переносить на реальные утраты или расшифровку знаков.',
                    'This gives no validation for real losses or decipherment.',
                    'Natija haqiqiy yo‘qotishlarni tiklash yoki belgilarni o‘qishni tasdiqlamaydi.'), 11)
    rect(42, 759, 516, 1, '#BFCDC7')
    txt(42, 782, 'British Museum DH   ·   EDH Heidelberg   ·   I.Sicily   ·   CODH / NIJL', 9, 'B', sub)
    txt(42, 805, 'Research Preview    /    Protocol f7aabdd    /    Inputs 718277c    /    BOSH #14', 9, 'R', sub)
    txt(558, 805, f'0{i+1}   /   03', 9, 'B', right=True)
    c.showPage()
c.save()
