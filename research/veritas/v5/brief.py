"""Render an internal briefing from exact pins. No modifications to the exhibit."""
from hashlib import sha256
from pathlib import Path
import sys

from PIL import Image
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader, simpleSplit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

repo, fonts, dest = map(Path, sys.argv[1:])
source = repo/'studio/static/collection/544320.webp'
summary = Path(__file__).resolve().parent/'results/summary.json'
if sha256(source.read_bytes()).hexdigest() != '577837f7cc1fabca01be8860e3f30cc8ac10e61e895e441351a8da6b74c5f05a':
    raise ValueError('unexpected Met derivative')
if sha256(summary.read_bytes()).hexdigest() != '367d2e95d124a01cf07965ae88a3b5c71c8a08d041f81af91b0f4ec4b4237b67':
    raise ValueError('review the narrative for new results')
photo = ImageReader(Image.open(source).convert('RGB'))
for face, name in [('R','Sans'), ('B','Sans-Bold'), ('D','Serif')]:
    pdfmetrics.registerFont(TTFont(face, str(fonts/f'DejaVu{name}.ttf')))
c = Canvas(str(dest), pagesize=(620, 880), invariant=1)
c.setAuthor('Script Evidence Lab')
c.setTitle('Reading the evidence | VERITAS V5 | Internal review')
dark, muted, green, red, pale, line = '#142F32', '#455C60', '#08665A', '#A03922', '#FBF9F4', '#DADFD9'


def box(x, y, w, h, color):
    c.setFillColor(HexColor(color))
    c.rect(x,880-y-h,w,h,fill=1,stroke=0)


def text(x, y, s, size=11, font='R', color=dark, w=540, count=1, leading=15):
    lines = simpleSplit(s,font,size,w)
    if len(lines)>count or any(pdfmetrics.stringWidth(t,font,size)>w for t in lines):
        raise ValueError((y, s, lines))
    c.setFont(font,size)
    c.setFillColor(HexColor(color))
    for j, part in enumerate(lines):
        c.drawString(x,880-y-leading*j,part)


def tr(en,ru,uz):
    return (en,ru,uz)[i]


for i, lang in enumerate(('EN','RU','UZ')):
    c.bookmarkPage(lang)
    c.addOutlineEntry(lang,lang)
    box(0,0,620,880,pale)
    box(0,0,620,325,dark)
    text(38,39,'SCRIPT EVIDENCE LAB     /     RESEARCH PREVIEW',10,'B','#9AD9C4')
    text(527,39,lang+'   0'+str(i+1),10,'B',pale)
    text(38,91,tr('Reading the evidence','Как читать свидетельства','Dalillarni qanday o‘qiymiz'),24,'D',pale,365)
    text(38,125,tr('The stela of Mentuwoser','Стела Ментуусера','Mentuuser stelasi'),14,'B','#F3C796')
    text(38,153,tr(
        'Rotate a carved detail and compare the alternatives. A bird-like outline can score almost as highly as a looped sign. A close match alone cannot establish a reading.',
        'При повороте детали контур, похожий на птицу, получает почти ту же оценку, что и знак с петлёй. Одного сходства мало, чтобы установить чтение знака.',
        'Tasvir bo‘lagini aylantirib solishtiring. Qushga o‘xshash shakl va halqali belgi deyarli teng ball olishi mumkin. O‘xshashlikning o‘zi belgini o‘qish uchun yetarli emas.'),
        11.7,'R',pale,348,5,17)
    text(38,255,tr('The Met  ·  12.184  ·  ca. 1944 BCE','Метрополитен-музей  ·  12.184  ·  ок. 1944 г. до н. э.',
                   'The Met  ·  12.184  ·  mil. avv. taxminan 1944-yil'),10,'B','#F3C796',362)
    text(38,281,tr('Fixed study  /  provisional region labels','Готовый пример  /  разметка предварительная',
                   'Tayyor misol  /  dastlabki belgilash'),10,'R','#BBD8D1',360)
    c.drawImage(photo,420,880-300,width=143.44,height=274)
    text(38,357,tr('SEPARATE V5 EXPERIMENTS     /     INTERNAL REVIEW',
                   'ОТДЕЛЬНЫЕ ЭКСПЕРИМЕНТЫ V5     /     ВНУТРЕННИЙ ОБЗОР',
                   'V5 ALOHIDA TAJRIBALARI     /     ICHKI TAHLIL'),10,'B',green)
    text(38,391,tr('Which inscriptions get an answer?', 'Какие надписи получают ответ?',
                   'Qaysi bitiklarga javob berildi?'),19,'D')
    text(38,417,tr('The method returned 15 answers on 44 unseen Latin texts. It got 14 right and declined 29.',
        'Из 44 новых латинских надписей система дала 14 верных ответов, один ошибочный и 29 отказов.',
        '44 ta yangi lotincha bitik bo‘yicha 14 ta to‘g‘ri, bitta xato javob va 29 ta rad etish qayd etildi.'),
        10.8,'R',muted,540,2)
    for j,(label,right,wrong) in enumerate([(tr('Dedications','Посвящения','Bag‘ishlovlar'),10,1),
                                              (tr('Funerary texts','Погребальные','Qabr bitiklari'),4,0)]):
        y=467+34*j
        text(38,y,label,11,'B',dark,143)
        for v in range(22):
            box(188+v*14,y-12,11.7,14,green if v<right else red if v<right+wrong else line)
        text(516,y,f'{right+wrong} / 22',11,'B')
    for j,(col,s) in enumerate([(green,tr('Correct','Верно','To‘g‘ri')), (red,tr('Wrong','Ошибка','Xato')),
                                (line,tr('No answer','Без ответа','Javob yo‘q'))]):
        box(188+j*111,520,10,10,col)
        text(204+j*111,529,s,9.5,'R',muted)
    text(38,561,tr('At least 11 answers were required in each group. Only four funerary texts received one.',
        'В каждой группе требовалось хотя бы 11 ответов. Для погребальных надписей получено четыре.',
        'Har bir guruhda kamida 11 ta javob kerak edi. Qabr bitiklarida atigi to‘rtta javob olindi.'),
        10.7,'R',red,540,2)
    box(38,591,544,1,line)
    text(38,623,tr('What changes with a new photograph?', 'Что меняется при новой съёмке?',
                   'Yangi suratda nima o‘zgaradi?'),18,'D')
    for j,(n,s) in enumerate([('28 / 28',tr('Warp + lighting','Геометрия и свет','Shakl va yorug‘lik')),
                                ('4 / 28',tr('Different exposure','Другой кадр','Boshqa kadr')),
                                ('0 / 4',tr('Separate series','Другая серия','Boshqa turkum'))]):
        x=38+183*j
        text(x,664,n,22,'D',green)
        text(x,685,s,10,'B',dark,171)
    text(38,713,tr('Accepted matches across seven objects. Only one had two capture series. All four comparisons tied at zero. Three of 28 tile shuffles still passed the filter.',
        'Показано число принятых совпадений. Из семи предметов только один снят в двух сериях. Во всех четырёх сравнениях оценки равны нулю. Фильтр пропустил 3 из 28 перестановок фрагментов.',
        'Qabul qilingan mosliklar ko‘rsatilgan. Yetti buyumdan faqat bittasi ikki turkumda suratga olingan. To‘rt sinovda ham barcha ballar nol. Aralashtirilgan 28 tasvirdan uchtasi filtrdan o‘tdi.'),
        10.5,'R',muted,542,3,14)
    box(38,767,544,31,'#F2E5DA')
    text(49,787,'HOLD    /    '+tr('Internal demonstration only. No public release or decipherment claim.',
          'Только внутренний показ. Публикация и заявления о расшифровке исключены.',
          'Faqat ichki namoyish. Ommaviy nashr va yozuvni o‘qish da’vosi tasdiqlanmagan.'),9.7,'B',red,526)
    text(38,821,'Image  ·  The Metropolitan Museum of Art, New York. Gift of Edward S. Harkness, 1912. CC0.',8.6,'R',muted)
    text(38,837,'Data  ·  EDH Heidelberg, CC BY-SA 4.0   /   Daniel Pett, British Museum, CC BY-NC-SA 4.0.',8.6,'R',muted)
    text(38,857,'14 DEC 2026      /      ASTRA 93f510c      /      VERITAS 301e4ae · e1e043a · d8e6789',8.6,'B',green)
    c.showPage()
c.save()
