"""Generate the OV-01 R06 A3 design coordination set from model geometry."""
import csv
import json
import math
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from PIL import Image

root = Path(__file__).resolve().parents[1]
src = root / 'Visuals' if (root / 'Visuals').is_dir() else root.parent / 'Visuals-01'
technical = root / 'Technical'
rooms = json.loads((technical / 'layout06.json').read_text())
day, night = (json.loads((technical / 'bounds06.json').read_text())[f] for f in ('1','5'))
ceiling = json.loads((technical / 'ceiling-and-services.json').read_text())
checks = json.loads((technical / 'clearance06.json').read_text())['states']
assert rooms['room']['xy'] == [[0,0],[3430,0],[3430,5530],[0,5530]]
W,L,H = 3430,5530,2640
INK='#272421'; MUTE='#665d55'; PALE='#e8e1d8'; OUT='#b7a89c'; RED='#772c39'
WOOD='#9d7e66'; FABRIC='#b28e92'; PL='#007c7a'; LIGHT='#ac6718'; BLUE='#335c80'
WHITE='#ffffff'; STONE='#dfd5c7'
for name,file in [('Regular','Arial.ttf'),('Bold','Arial Bold.ttf')]:
    pdfmetrics.registerFont(TTFont(name, '/System/Library/Fonts/Supplemental/'+file))
pages = [
    ('00','Орех и вишня',''),
    ('01','Общие данные и ведомость листов',''),
    ('02','Исходный контур и проёмы','1:25'),
    ('03','Расстановка мебели • день','1:25'),
    ('04','Расстановка мебели • ночь','1:25'),
    ('05','Отделка пола и стен','1:25'),
    ('06','Скрытый плинтус ПЛ-2','1:25 / 1:2'),
    ('07','Потолок, карниз и люстра','1:25 / 1:5'),
    ('08','Подсветка и электроточки','1:25'),
    ('09','Развёртка А • стол и диван','1:25'),
    ('10','Развёртка В • ТВ и стеллаж','1:25'),
    ('11','Развёртки Б и Г • вход и окно','1:25'),
    ('12','Мебель • задания на проработку','1:20'),
    ('13','Ведомость мебели и отделки',''),
]
target = root / 'output/pdf/OV-01-R06-A3.pdf'
target.parent.mkdir(parents=True, exist_ok=True)
C = Canvas(str(target), pagesize=(420*mm,297*mm), pageCompression=1)
C.setTitle('Орех и вишня | ОВ-01 / Р06 | Чертежи А3')
C.setAuthor('Base Bureau')
def color(value):
    return HexColor(value)
def line(x,y,u,v,ink=INK,width=.20,dash=None):
    C.saveState()
    C.setStrokeColor(color(ink)); C.setLineWidth(width*mm)
    if dash: C.setDash([k*mm for k in dash])
    C.line(x*mm,y*mm,u*mm,v*mm)
    C.restoreState()
def rect(x,y,w,h,fill=None,ink=INK,width=.18):
    C.setLineWidth(width*mm)
    if ink: C.setStrokeColor(color(ink))
    if fill: C.setFillColor(color(fill))
    C.rect(x*mm,y*mm,w*mm,h*mm,stroke=bool(ink),fill=bool(fill))
def circle(x,y,r,fill=None,ink=INK,width=.18):
    C.setLineWidth(width*mm)
    C.setStrokeColor(color(ink))
    if fill: C.setFillColor(color(fill))
    C.circle(x*mm,y*mm,r*mm,stroke=1,fill=bool(fill))
def text(x,y,value,size=10,ink=INK,bold=False,align='left'):
    C.setFillColor(color(ink))
    C.setFont('Bold' if bold else 'Regular',size)
    {'left':C.drawString,'center':C.drawCentredString,'right':C.drawRightString}[align](x*mm,y*mm,str(value))
def notes(x,y,rows,size=11,step=6,ink=MUTE):
    for i,row in enumerate(rows):
        text(x,y-i*step,row,size,ink)
def title(x,y,value):
    text(x,y,value,14,INK,True)
def picture(filename,x,y,w,h):
    image = src / filename
    with Image.open(image) as f:
        sw,sh=f.size
    ratio=min(w/sw,h/sh)
    C.drawImage(str(image),(x+(w-ratio*sw)/2)*mm,(y+(h-ratio*sh)/2)*mm,sw*ratio*mm,sh*ratio*mm)
def page(i):
    key, label, scale=pages[i]
    C.bookmarkPage(key)
    C.addOutlineEntry(key+'  '+label,key)
    text(18,280,'BASE BUREAU',11,RED,True)
    text(402,280,'ОВ-01   /   РЕДАКЦИЯ 06',10,MUTE,True,'right')
    text(18,262,label,27,INK,True)
    line(18,252,402,252,OUT)
    line(18,18,402,18,OUT)
    text(18,10,'ЭСКИЗ ПО МОДЕЛИ  ·  14.12.2026  ·  А3',8,MUTE)
    text(294,10,'Масштаб '+scale if scale else '',8,MUTE)
    text(402,9,key,14,RED,True,'right')
    if i != 1: C.linkRect('', '01', (18*mm,8*mm,113*mm,17*mm), relative=0, thickness=0)
def end():
    C.showPage()
def table(x,y,widths,headers,rows,step=8):
    rect(x,y-step,sum(widths),step,PALE,None)
    for i,row in enumerate([headers,*rows]):
        left=x
        for width,value in zip(widths,row):
            size=9.5
            font='Bold' if i==0 else 'Regular'
            while pdfmetrics.stringWidth(str(value),font,size)>(width-4)*mm and size>6.5: size-=.25
            assert pdfmetrics.stringWidth(str(value),font,size)<=(width-4)*mm,(value,width)
            text(left+2,y-(i+.70)*step,value,size,INK,i==0)
            left+=width
        line(x,y-(i+1)*step,left,y-(i+1)*step,OUT,.12)
def dim(a,b,k,label,vertical=False,ink=MUTE):
    for z in [a,b]:
        if vertical: line(k-1.3,z-1.3,k+1.3,z+1.3,ink)
        else: line(z-1.3,k-1.3,z+1.3,k+1.3,ink)
    if vertical:
        line(k,a,k,b,ink,.12)
        C.saveState()
        C.translate((k-1.7)*mm,(a+b)/2*mm)
        C.rotate(90)
        text(0,0,label,9,ink,False,'center')
        C.restoreState()
    else:
        line(a,k,b,k,ink,.12)
        text((a+b)/2,k+1.7,label,9,ink,False,'center')
def box_of(data,prefix):
    matched=[v for k,v in data.items() if k.startswith(prefix)]
    if not matched: raise ValueError(prefix)
    return [fn(a[i] for a in matched) for fn,ids in [(min,range(3)),(max,range(3,6))] for i in ids]
def match(data,prefix):
    return [(k,v) for k,v in data.items() if k.startswith(prefix)]

class View:
    def __init__(self,x,y,scale):
        self.x=x;self.y=y;self.s=scale
    def p(self,u,v):
        return self.x+u/self.s,self.y+v/self.s
    def line(self,u,v,a,b,ink=INK,width=.2,dash=None):
        line(*self.p(u,v),*self.p(a,b),ink,width,dash)
    def rect(self,u,v,a,b,fill=None,ink=INK,width=.18):
        if a>u and b>v:rect(*self.p(u,v),(a-u)/self.s,(b-v)/self.s,fill,ink,width)
    def circle(self,u,v,r,fill=None,ink=INK):
        circle(*self.p(u,v),r/self.s,fill,ink)
    def label(self,u,v,value,size=9,ink=INK):
        text(*self.p(u,v),value,size,ink,True,'center')
    def stamp(self,b,axis=0,second=1,fill=None,ink=INK):
        self.rect(b[axis],b[second],b[axis+3],b[second+3],fill,ink)
    def dx(self,a,b,z,label,ink=MUTE):
        ref=(0 if z<0 else L if z>L else None)
        if ref is not None:
            for t in (a,b): self.line(t,ref,t,z+(55 if z>0 else -55),ink,.11)
        dim(self.p(a,z)[0],self.p(b,z)[0],self.p(a,z)[1],label,ink=ink)
    def dy(self,a,b,x,label,ink=MUTE):
        ref=(0 if x<0 else W if x>W else None)
        if ref is not None:
            for t in (a,b): self.line(ref,t,x+(55 if x>0 else -55),t,ink,.11)
        dim(self.p(x,a)[1],self.p(x,b)[1],self.p(x,a)[0],label,True,ink)

def shell(v,door=True):
    for a,b,c,d in [(-100,0,0,L),(W,0,W+100,L),(0,-100,2380,0),(3280,-100,W,0),(0,L,580,L+100),(2850,L,W,L+100)]:
        v.rect(a,b,c,d,INK,INK,.25)
    for y in (L,L+33,L+66,L+100):v.line(580,y,2850,y)
    v.line(1322,L,1322,L+100)
    if door:
        v.line(3274,0,3274,-888,MUTE,.24)
        for degrees in range(0,90,3):
            pts=[(3274-888*math.cos(math.radians(j)), -888*math.sin(math.radians(j))) for j in (degrees,degrees+3)]
            v.line(*pts[0],*pts[1],OUT,.15)
    for where,x,y in [('А',-270,3000),('В',3700,3000)]:
        v.label(x,y,where,9,MUTE)

def plan_dims(v, detailed=False):
    v.dy(0,L,-550,'5530')
    if detailed:
        v.dx(0,W,L-275,'3430')
        for a,b in [(0,580),(580,2850),(2850,W)]:
            v.dx(a,b,L+135,str(b-a))
        for a,b in [(0,2380),(2380,3280),(3280,W)]:
            v.dx(a,b,170,str(b-a))
    else:
        v.dx(0,W,L+135,'3430')
def bounds_item(state, mark):
    items=rooms['states'][state]['items']
    parts=next(i['parts'] for i in items if i['id']==mark)
    boxes=[]
    for p in parts:
        x,y,w,d=p['rect'];z,t=p['z']
        boxes.append([x,y,z,x+w,y+d,t])
    return boxes
def plinth(v):
    sections=[]
    for name,b in match(day,'ПЛ-2'):
        if 'вставка' not in name: continue
        x,y,_,u,t,_=b
        length=max(u-x,t-y)
        sections.append(length)
        if length==t-y:
            mid=max(0,min(W,(x+u)/2))
            v.line(mid,y,mid,t,PL,1.05)
        else:
            mid=max(0,min(L,(y+t)/2))
            v.line(x,mid,u,mid,PL,1.05)
    assert sum(sections)==11075 and len(sections)==7
def furniture(v,state,labels=True):
    data = day if state=='day' else night
    for mark,fill in [('М1 шкаф',PALE),('Столешница М2',STONE),('М3','#efe9df'),('М4',FABRIC),
                       ('М6','#c3a0a5'),('М7',INK),('М10',WOOD),('П3',WOOD),('Графика',PALE)]:
        boxes=bounds_item(state,mark)
        for b in boxes:v.stamp(b,fill=fill)
        x,y,_,u,t,_=boxes[0]
        if labels and mark not in ('М7','П3','Графика'):
            name={'М1 шкаф':'М1','Столешница М2':'М2'}.get(mark,mark)
            vx=(x+u)/2; vy=(y+t)/2
            if mark=='М6': vy=4300; vx=3280
            v.label(vx,vy,name,8)
    for i,b in enumerate(checks[state]['table_bounds_mm']):
        x,y,_,u,t,_=b
        v.circle((x+u)/2,(y+t)/2,(u-x)/2,STONE if i else (WHITE if state=='night' else INK))
        if labels:
            v.label((x+u)/2,(y+t)/2,'М5б' if i else 'М5',8,INK if i or state=='night' else WHITE)
    if state=='night':
        v.stamp(box_of(night,'Bed 4'),fill=None,ink=RED)
        v.label(1320,3260,'1800 × 2000',8,RED)
    for match_name in ('К1 • направляющая', 'Р1  /  Radiator'):
        for _,b in match(data,match_name):v.stamp(b,fill=None,ink=MUTE)
    b=box_of(data,'С6 •')
    v.circle((b[0]+b[3])/2,(b[1]+b[4])/2,160,None,MUTE)

page(0)
picture('Instagram/Vertical/01-Sofa.jpg',218,28,180,215)
text(19,199,'ЧЕРТЕЖИ ГОСТИНОЙ-СПАЛЬНИ',12,RED,True)
text(19,174,'ОВ-01  /  18,97 м²',31,INK,True)
notes(19,150,['Минск','Редакция по финальной сцене Blender','Дневная и вечерняя расстановки'],13,9)
line(19,98,172,98,OUT)
notes(19,87,['Эскизный выпуск для согласования.','Размеры получены из учебной модели.'],12,7)
end()

page(1)
table(20,239,[18,118,30],['Лист','Наименование','Масштаб'],pages,12)
for i,(key,_,_) in enumerate(pages):
    C.linkRect('', key, (20*mm,(239-(i+2)*12)*mm,186*mm,(239-(i+1)*12)*mm),relative=0,thickness=0)
title(209,235,'Исходные данные')
notes(209,222,[
    'Контур 3430 × 5530 мм. Высота 2640 мм. Площадь 18,97 м².',
    'Источник оснований — учебная модель ОВ-01, вариант 01.',
    'Расстановка, отделка и свет — BB-Walnut-R06.blend, кадры 1 и 5.',
    'X — от левой стены А, Y — от входной стены Б, Z — от пола.',
    'Чистовой пол принят за ±0,000. Все линейные размеры в мм.',
    'Полноразмерная печать А3 при 100 %.'],11,8)
title(209,163,'Что проверить перед рабочим выпуском')
notes(209,151,[
    'Обмер стен, диагоналей, проёмов, оснований и чистовых уровней.',
    'Паспорта люстры, профиля ПЛ-2, встроенной мебели и дивана.',
    'Раскрытие дивана, створок шкафа и доступ к розеткам и драйверам.',
    'Конструкцию ниши, крепления и реальные коммутации с электриком.',
    'Отопление и сети учтены как исходные данные. Замена не задана.',
    'Листы выпущены для согласования, монтажные узлы эскизные.'],11,8)
line(209,87,309,87,INK,.45)
for x in (209,259,309):line(x,84,x,90,INK)
text(259,78,'Контроль печати 100 мм',9,MUTE,False,'center')
text(209,54,'Развёртки даны со стороны комнаты. Габариты мебели схематичные.',10,MUTE)
end()

page(2)
v=View(57,23,25)
shell(v,False);plan_dims(v,True)
v.line(0,0,W,L,OUT,.20,[2,2])
v.line(W,0,0,L,OUT,.20,[2,2])
v.label(1715,2750,'18,97 м²',13,MUTE)
title(222,226,'Исходный контур модели')
table(222,213,[79,76],['Элемент','Значение'],[
    ('Длина × ширина','5530 × 3430 мм'),('Потолок','+2,640'),('Окно, проём','2270 × 1600 мм'),
    ('Низ оконного проёма','+0,760'),('Дверь, проём','900 × 2100 мм'),
    ('Диагонали, расчёт','6507 / 6507 мм'),('Радиатор под окном','Существующий, с привязкой на листе 11'),
],10)
notes(222,117,['Контроль дверного проёма — до вычета коробки и полотна.',
               'Проверить отметки, неровность стен и зоны открывания.',
               'Б — стена входа. Г — стена окна.'],10,7)
end()

for state,i in [('day',3),('night',4)]:
    page(i)
    v=View(56,24,25);shell(v,False);plan_dims(v)
    furniture(v,state)
    if state=='day':
        v.dx(2030,3130,3900,'1100',RED)
        img='Instagram/Horizontal/01-Room.jpg'
        annotation=['Оба столика перед диваном.','До тумбы от тёмного столика 1100 мм.','От светлого столика по оси X до плоскости тумбы 1195 мм.']
    else:
        v.dx(2200,3130,3850,'930',RED)
        img='Instagram/Horizontal/11-Evening.jpg'
        annotation=['Оба столика убраны под рабочий стол.','Между внешним краем дивана и ТВ-тумбой 930 мм.','Спальное место 1800 × 2000 мм.']
    picture(img,221,111,178,132)
    title(223,98,'Контроль прохода у ТВ')
    notes(223,86,annotation,11,7)
    notes(223,50,['Размеры по охватывающим габаритам в статической модели.',
                  'На плане открывание дверей и фасадов не показано.',
                  'Траектория раскладывания требует проверки.'],10,6)
    end()

page(5)
v=View(55,24,25);shell(v,False)
v.rect(0,0,W,L,'#f1e4d3',None)
# Hatch within the room to show the direction of the parquet.
C.saveState()
x,y=v.p(0,0)
clip=C.beginPath();clip.rect(x*mm,y*mm,W/25*mm,L/25*mm)
C.clipPath(clip,stroke=0,fill=0)
for k in range(-6000,5600,620):v.line(k,0,k+L,L,'#c7a886',.24)
C.restoreState()
v.label(1670,2610,'П1',16)
for _,b in match(day,'П3 •'):v.stamp(b,fill=WOOD)
plinth(v)
title(224,231,'Отделка по финальной визуализации')
table(223,217,[16,55,96],['Марка','Позиция','Что задано в модели'],[
    ('П1','Пол','Дуб, ёлка. Планка 120 × 600 мм'),
    ('П3','Панели над диваном','Тёмный орех. Шпон вертикально'),
    ('О1','Окрашенные стены','Тёплый светлый тон, матовая поверхность'),
    ('ПТ','Потолок','Матовая светлая плоскость. Ниша и ленты, л. 07'),
    ('ПЛ-2','Скрытый плинтус','В цвет стены. Участки и примыкание, л. 06'),
],10)
picture('Instagram/Horizontal/02-Living.jpg',225,44,170,102)
notes(225,35,['Площадь по внутреннему контуру 18,97 м². Запас и раскрой определяются при подборе.',
               'Штриховка условная. Старт раскладки согласовать после обмера.'],9,5)
end()

page(6)
v=View(55,24,25);shell(v,False);plinth(v)
for mark in ('М1 шкаф','П3','М10'):
    for b in bounds_item('day',mark):v.stamp(b,fill=PALE,ink=OUT)
title(224,234,'Сечение по открытому участку • 1:2')
d=View(257,157,2)
d.rect(-68,-16,48,0,PALE)
d.rect(-65,70,0,138,PALE)
d.rect(-65,0,-13,70,PALE)
d.rect(-13,0,-12,70,INK)
d.rect(-12,0,0,60,'#d7c6bb')
d.rect(-12,69,0,70,INK)
d.line(0,70,0,138,INK,.35)
d.line(0,-16,0,138,PL,.15,[1,1])
d.dy(0,60,54,'60',PL);d.dy(60,70,54,'10',PL)
d.dy(0,70,84,'70',PL)
notes(318,210,['Заподлицо с отделкой стены.','Вставка 60 мм, над ней шов 10 мм.',
               'Из 10 мм 1 мм занимает кромка в модели.',
               'Номинальная карманная глубина 13 мм.'],9.5,6)
table(222,143,[42,49,39,42],['Стена','Координата','Длина, мм','Положение'],[
    ('А','Y 650–2700','2050','Рабочая зона'),('А','Y 5197–5530','333','До окна'),
    ('В','Y 0–4680','4680','Включая за тумбой'),('В','Y 5138–5530','392','После стеллажа'),
    ('Г','X 0–3430','3430','Оконная стена'),('Б','X 2340–2380','40','Слева от двери'),
    ('Б','X 3280–3430','150','Справа от двери'),('Итого','7 участков','11 075','Без запаса'),
],8)
notes(223,55,['На плане ПЛ-2 показан бирюзовым. В местах шкафа, панелей и стеллажа есть разрывы.',
    'У двери сверить торцы и профиль с коробкой. Глубина уходит в отделку на эскизе.',
    'Сечение описывает модель, фрезеровка стены и крепёж определяются после подбора.'],9,6)
end()

page(7)
v=View(54,24,25);shell(v,False)
for _,b in match(ceiling,'Потолок • плоскость'):v.stamp(b,fill='#f0ece7')
for _,b in match(ceiling,'Потолок • полоса'):v.stamp(b,fill='#f0ece7')
for pattern in ('К1 • направляющая',):
    for _,b in match(day,pattern):v.stamp(b,ink=BLUE)
for _,b in match(ceiling,'Потолок • лента'):v.stamp(b,fill=LIGHT,ink=LIGHT)
for _,b in match(day,'С7 • плафон'):
    v.circle((b[0]+b[3])/2,(b[1]+b[4])/2,94,'#f9e3be',LIGHT)
v.circle(1780,3800,63,None,RED)
v.line(1680,3800,1880,3800,RED);v.line(1780,3700,1780,3900,RED)
v.label(1780,4420,'С7',10,RED)
v.dx(0,1780,3800,'1780',RED);v.dy(0,3800,1780,'3800',RED)
v.label(1715,5310,'К1',9,BLUE)
title(220,236,'С7 • подвес в зоне дивана и ТВ')
notes(220,225,['Ось  X = 1780,  Y = 3800. Верх +2,640. Низ +2,220.',
    'Пять опаловых плафонов Ø188 мм. Охват около Ø858 мм.',
    'Чашка Ø126 мм. Днём выключен, вечером включён.'],11,7)
title(220,197,'К1 • сечение по оконной нише 1:5')
a=View(226,123,5)
a.rect(0,0,200,15,PALE);a.rect(420,0,580,15,PALE)
a.rect(187,15,200,60,PALE);a.rect(420,15,433,60,PALE)
a.rect(0,68,580,80,PALE)
for _,b in match(day,'К1 • направляющая'):
    a.rect(b[1]-4940,b[2]-2640,b[4]-4940,b[5]-2640,BLUE)
a.rect(205,42,217,44,LIGHT,LIGHT)
a.dx(200,420,-45,'220')
a.dy(0,68,585,'68')
notes(220,99,['Оси направляющих от стены Г: портьера 320 мм, тюль 235 мм.',
    'Полка и коробка ниши подбираются по обмеру основания.',
    'Боковые ленты над направляющими. Отдельная лента светит на шторы.',
    'Прикрытый контур прерывается за шкафом. По листу 08 — группы.'],10,7)
end()

page(8)
v=View(55,24,25);shell(v,False)
for name,b in match(ceiling,'Потолок • лента'):
    v.stamp(b,fill=LIGHT,ink=LIGHT)
for u,t,key in [(1780,3800,'С7'),(1334,4980,'С6'),(329,2488,'С8')]:
    v.circle(u,t,78,WHITE,RED);v.label(u+250,t,key,9,RED)
for x,y,k in [(0,2080,'Э3'),(3430,3800,'Э4'),(3430,350,'Э1')]:
    v.circle(x,y,49,WHITE,BLUE)
    v.label(x+(270 if x==0 else -270),y+90,k,9,BLUE)
for x,lo,hi,k in [(116,2800,5000,'Л1/Л2'),(116,1510,2650,'Л3/Л4'),(3284,4701,5117,'Л5')]:
    v.line(x,lo,x,hi,LIGHT,.7)
    v.label(x+(300 if x<1000 else -300),(lo+hi)/2,k,8,LIGHT)
v.line(85,5151,3345,5151,LIGHT,.7)
v.label(1730,5310,'К1',8,LIGHT)
title(224,236,'Управление и питание • задание')
table(222,222,[24,64,90],['Марка','Положение / устройство','Функция и статус'],[
    ('Э1','В, Y 350, Z 900','2 клавиши. Назначение согласовать'),
    ('Э3','А, Y 2080, Z 615','2 розетки + RJ45 под столом'),
    ('Э4','В, Y 3800, Z 1106','2 розетки + RJ45 за ТВ'),
    ('С7','X 1780, Y 3800','Отдельное управление подвесом'),
    ('ПК','По контуру потолка','Потолочная лента; управление уточнить'),
    ('К1','По оконной нише','Свет на шторы; управление уточнить'),
    ('Л1–Л4','А, нижние и верхние полки','Диван и стол. Доступ к драйверам уточнить'),
    ('Л5','В, стеллаж М10','5 профилей. Питание и доступ уточнить'),
    ('С6 / С8','Возле окна / на столе','Торшер и настольная лампа'),
],9)
notes(223,125,['Y от стены Б. Z до центра рамки или точки крепления.',
    'Под полками А длины 2200 и 1140 мм, по два профиля.',
    'У М10 пять рассеивателей по 414 мм. Отметки на листе 10.',
    'Места Э1, Э3 и Э4 перенесены из модели.',
    'Кабельных трасс и схемы подключения в этой редакции нет.'],10.5,7)
end()

def elevation(v,width):
    v.rect(0,0,width,H,WHITE,OUT)
    v.line(0,0,width,0,INK,.45)
    v.line(0,H,width,H,INK,.43)
    v.dy(0,H,-190,'2640')
def tag_e(v,u,z,label,ink=MUTE):
    v.label(u,z,label,9,ink)

page(9)
v=View(33,106,25);elevation(v,L)
v.dx(0,L,-295,'5530')
for _,b in match(day,'П3 •'):v.stamp(b,1,2,WOOD)
for k,fill in [('М1 • створка',PALE),('М2  /',STONE),('М2 • стальные',None),('М8',STONE),('М9',STONE),('Module sofa',FABRIC),('М2 • iMac  /  Cube.001',PALE),('Настольный свет',PALE)]:
    source={**day,**ceiling}
    for _,b in match(source,k):v.stamp(b,1,2,fill,INK)
for key in ('Л1 • профиль','Л2 • профиль','Л3 • профиль','Л4 • профиль'):
    for _,b in match(day,key):v.line(b[1],b[2],b[4],b[2],LIGHT,.6)
for a,b in [(650,2700),(5197,5530)]:
    v.rect(a,0,b,60,PALE,None);v.line(a,64,b,64,PL,.55)
for u,z,k in [(1850,905,'М2'),(4050,415,'М4'),(3890,1240,'П3'),(2070,2190,'М9'),(3890,2190,'М8')]:tag_e(v,u,z,k)
v.dx(1480,2680,2330,'1200')
v.dx(2700,5197,2370,'2497',WHITE)
picture('Instagram/Horizontal/02-Living.jpg',267,119,131,99)
notes(33,73,['М2. Верх столешницы +0,750. Две чёрные стальные опоры.',
    'М8 / М9. Низ нижней полки +1,489, верхней +1,999.',
    'П3. Четыре панели по 622 мм с промежутками по 3 мм. Глубина 42 мм.',
    'Э3 под столом. Центр Y = 2080, Z = 615.'],10.5,7)
notes(272,84,['Шпон панелей направлен вертикально.',
    'На полках волокна вдоль длины.',
    'Патина и тон по образцам рядом с выкраской.'],9.5,6)
end()

page(10)
v=View(33,106,25);elevation(v,L)
# Looking at wall V from the room places the window on the left.
def mirrored(b):return [b[0],L-b[4],b[2],b[3],L-b[1],b[5]]
for k,fill in [('Графика  /  Frame',PALE),('М10 • стеллаж',WOOD),('М7  /',INK)]:
    for _,b in match(day,k):v.stamp(mirrored(b),1,2,fill)
for b in bounds_item('day','М6'):v.stamp(mirrored(b),1,2,'#b5868d')
for _,b in match(day,'М10 • алюминиевый'):
    b=mirrored(b);v.line(b[1],b[2],b[4],b[2],LIGHT,.55)
for a,b in [(0,4680),(5138,L)]:
    v.line(L-b,64,L-a,64,PL,.65)
v.dx(0,L,-295,'5530')
v.dx(L-4669,L-2931,2040,'1738')
v.dx(L-5138,L-4680,2340,'458',WHITE)
v.label(1710,1635,'М7',9)
v.label(1770,245,'М6',9)
v.label(3910,1240,'Графика',12)
picture('Instagram/Horizontal/08-Art.jpg',267,119,131,99)
notes(33,72,['М6. Тумба 1738 × 300 × 445 мм, утопленный цоколь 38 мм.',
    'М7. Экран 1370 × 790 мм. Низ +0,711. Центр +1,106.',
    'М10. Стеллаж 458 × 300 × 2640 мм. Основание 100 мм.',
    'Л5. Низ рассеивателей: +0,586 / +1,094 / +1,602 / +2,110 / +2,618.'],10.5,7)
notes(272,84,['Отметки идут от чистого пола.',
    'Э4 расположен за экраном.',
    'Слева на развёртке окно, справа вход.'],9.5,6)
end()

page(11)
v=View(30,111,25);elevation(v,W)
title(29,234,'Б. Вход и шкаф')
# From inside looking south, model X increases toward the left.
def reverse_x(b):return [W-b[3],b[1],b[2],W-b[0],b[4],b[5]]
v.rect(W-2340,0,W,H,'#ece5dc')
for mark,fill in [('М1 • створка',PALE),('М1 • торцевой профиль',INK),('Д1 • скрытый монтаж',WHITE),('Д1 • алюминиевый кант',INK),('Д1 • ручка',INK)]:
    for _,b in match(day,mark):v.stamp(reverse_x(b),0,2,fill)
v.line(0,64,150,64,PL,.55);v.line(1050,64,1090,64,PL,.55)
v.dx(150,1050,-285,'900');v.dx(1090,W,-285,'2340')
v.label(600,1500,'Д1',10)
v.label(2180,1400,'М1',10)
v=View(230,111,25);elevation(v,W)
title(229,234,'Г. Окно и радиатор')
v.rect(580,760,2850,2360,'#e2e8e8',BLUE)
v.line(1322,760,1322,2360,BLUE)
v.stamp(box_of(day,'ОК • подоконник'))
v.stamp(box_of(day,'Р1  /  Radiator'),0,2,PALE,INK)
v.rect(36,0,535,2640,'#e6d9cd',OUT)
v.rect(2890,0,3394,2640,'#e6d9cd',OUT)
v.line(0,64,W,64,PL,.55)
v.dx(0,580,-285,'580');v.dx(580,2850,-285,'2270');v.dx(2850,W,-285,'580')
v.label(1770,1700,'ОК',10,BLUE)
v.label(1715,360,'Р1',9)
notes(29,83,['Четыре распашных фасада, два чёрных захвата.',
              'Цоколь и фриз в цвет шкафа. Скрытая дверь в цвет стены.',
              'Направление открывания и коробку подтвердить на объекте.'],10.5,7)
notes(229,83,['Низ проёма +0,760. Верх +2,360.',
               'Радиатор по модели +0,110…+0,670. Существующий.',
               'Два ряда ткани показаны в крайних положениях условно.'],10.5,7)
end()

page(12)
title(30,232,'М2. Рабочий стол и две полки')
v=View(32,112,20)
v.line(0,0,1200,0,INK,.32)
v.rect(0,718,1200,750,STONE)
for lo,hi in [(48,105),(1095,1152)]:
    v.rect(lo,0,hi,718,None,OUT)
for z in (1489,1999):v.rect(0,z,1200,z+38,WOOD)
v.dx(0,1200,-140,'1200')
v.dy(0,750,1410,'750');v.dy(750,1489,1410,'739')
notes(31,83,['Глубина столешницы 700, толщина 32 мм.',
    'Полки 1200 × 240 × 38 мм, две штуки.',
    'Опоры показаны схематично. Привязка Э3 — л. 08.',
    'Зона хранения обоих столиков под столом — л. 04.'],10.5,7)
title(162,232,'М1. Фасады шкафа')
v=View(163,85,20)
v.rect(0,0,2340,2640,'#eee8df')
for _,b in match(day,'М1 • створка'):v.stamp(b,0,2,PALE)
for _,b in match(day,'М1 • торцевой профиль'):v.stamp(b,0,2,INK)
v.dx(0,2340,-145,'2340')
v.dy(0,2640,2530,'2640')
notes(163,66,['Корпус до потолка. Глубина до фасада 650 мм,',
    'до крайних выступов по модели 669 мм.',
    'Четыре створки и два торцевых захвата.',
    'Раскрой, фурнитуру и наполнение согласовать с изготовителем.'],10,6)
title(309,232,'М6 / М10. Примыкание')
v=View(293,92,20)
v.rect(0,0,458,2640,WOOD)
v.rect(469,0,2207,445,'#b5868d')
for z in (586,1094,1602,2110,2618):
    v.line(21,z,437,z,LIGHT,.7)
v.dx(0,458,-145,'458')
v.dx(469,2207,-145,'1738')
notes(294,71,['Зазор между корпусами по модели 11 мм.',
              'Глубина обоих корпусов 300 мм.',
              'Пять ниш с отдельными профилями.',
              'Подбор креплений и доступ к питанию — отдельно.'],10,6)
end()

items = [
    ('М1','Шкаф','2340 × 650 × 2640','1 шт.','Четыре фасада, два торцевых захвата','11, 12'),
    ('Д1','Дверь скрытого монтажа','Проём 900 × 2100','1 шт.','В цвет стены, чёрный кант','02, 11'),
    ('М2','Рабочий стол','1200 × 700 × 750','1 шт.','Светлая минеральная столешница, стальные опоры','09, 12'),
    ('М3','Кресло','628 × 612 × 775','1 шт.','Светлое букле, чёрное основание','03, 04'),
    ('М4','Диван','2400 × 1059 × 840','1 шт.','Вишнёвая обивка, спальное место 1800 × 2000','03, 04'),
    ('М5','Тёмный столик','Ø500 × 376','1 шт.','Габарит изделия от основания, без ковра','03, 04'),
    ('М5б','Светлый столик','Ø390 × 263','1 шт.','Каменная фактура, часть под столешницей М5','03, 04'),
    ('М6','ТВ-тумба','1738 × 300 × 445','1 шт.','Вишнёвая матовая эмаль','10, 12'),
    ('М7','Экран','1370 × 790','1 шт.','Ось ТВ Y = 3800, Z = 1106','08, 10'),
    ('М8 / 9','Полки из ореха','2260 / 1200 × 240 × 38','2 + 2 шт.','Продольное направление шпона','09, 12'),
    ('М10','Стеллаж','458 × 300 × 2640','1 шт.','Тёмный орех, пять подсвеченных ниш','10, 12'),
    ('С7','Люстра','Ø858 × 420, охват','1 шт.','Пять опаловых плафонов, бронза / латунь','07, 08'),
    ('С6','Торшер','Ø320 × 1550','1 шт.','Тёплый свет у окна','03, 08'),
    ('С8','Настольная лампа','296 × 296 × 437','1 шт.','Купол с направленным вниз светом','08, 09'),
    ('П1','Дубовый пол','Планка 120 × 600','18,97 м²','Ёлка. Площадь контура без запаса','05'),
    ('П3','Стеновые панели','622 × 42 × 2640','4 шт.','Тёмный орех. Вертикальный рисунок','05, 09'),
    ('ПЛ-2','Скрытый плинтус','13 × 70, включая шов','11,075 м','Сумма вставок, 7 участков, без запаса','06'),
    ('К1','Портьеры и вуаль','Ниша 220 × 68','2 ряда','Подбор ткани и полноты сборки по месту','07, 11'),
]
page(13)
table(22,239,[19,68,72,29,157,33],['Марка','Позиция','Габарит, мм','Кол-во','Описание','Лист'],items,9.5)
notes(23,47,['Артикулы, цены и образцы требуют согласования. Ведомость описывает визуализацию.',
   'Размеры мебели даны в порядке длина × глубина × высота, где применимо.'],10,6)
end()
C.save()
with (root/'Technical/Schedule.csv').open('w',encoding='utf-8-sig',newline='') as f:
    writer=csv.writer(f,delimiter=';',lineterminator='\n')
    writer.writerow(['Марка','Позиция','Габарит, мм','Количество','Описание','Лист'])
    writer.writerows(items)
print(target)
