"""Generate the OV-01 R12 A3 design coordination set from model geometry."""
import csv
import json
import math
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from PIL import Image

root = Path(__file__).resolve().parents[1]
src = root / 'Visuals'
technical = root / 'Technical'
reference = json.loads((technical / 'Aviation-layout.json').read_text())
rooms = json.loads((technical / 'layout06.json').read_text())
day = json.loads((technical / 'bounds06.json').read_text())['1']
ceiling = json.loads((technical / 'ceiling-and-services.json').read_text())
checks = json.loads((technical / 'clearance06.json').read_text())['states']
assert rooms['room']['xy'] == [[0,0],[3430,0],[3430,5530],[0,5530]]
W,L,H = 3430,5530,2640
INK='#161616'; MUTE='#474747'; PALE='#e8e5e0'; OUT='#a3a09b'; RED='#982e2b'
WOOD='#9a806d'; FABRIC='#b28e92'; PL='#35665f'; LIGHT='#a85f30'; BLUE='#315b75'
WHITE='#ffffff'; STONE='#dfd5c7'
for name,file in [('Regular','Arial Narrow.ttf'),('Bold','Arial Narrow Bold.ttf'),('Display','Times New Roman.ttf')]:
    pdfmetrics.registerFont(TTFont(name, '/System/Library/Fonts/Supplemental/'+file))
pages = [
    ('00','Орех и вишня',''),
    ('01','Общие данные',''),
    ('02','Исходный контур и проёмы','1:25'),
    ('03','План демонтажных и монтажных работ','1:25'),
    ('04','Планировочное решение','1:25'),
    ('04.1','Планировочное решение',''),
    ('05','План чистовой отделки полов','1:25'),
    ('06','Примыкания пола. Скрытый плинтус','1:25, 1:2'),
    ('07','План чистовой отделки стен','1:25'),
    ('08','План чистовой отделки потолков','1:25, 1:5'),
    ('09','Существующий радиатор','1:25'),
    ('10','План расположения осветительного оборудования','1:25'),
    ('11','План привязки групп включения освещения к выключателям','1:25'),
    ('12','План розеток и выключателя','1:25'),
    ('13','План развёрток','1:25'),
    ('14','Развёртки. Рабочее место, диван и ТВ','1:25'),
    ('15','Диванная зона. Развёртка и разрез','1:25'),
    ('16','Развёртки. Вход, шкаф и окно','1:25'),
] + [(f'19.{k}','Визуализация','') for k in range(1,8)]
page_index = {key: i for i,(key,_,_) in enumerate(pages)}
assert [key.lstrip('0') for key in page_index]==[sheet['sheet'].lstrip('0') for sheet in reference['pages']
                                         if sheet['sheet'].lstrip('0') not in
                                         {'4.2','4.3','4.4','17','18.1','18.2','19.8','19.9','19.10','19.11'}]
target = root / 'output/pdf/OV-01-R12-A3.pdf'
target.parent.mkdir(parents=True, exist_ok=True)
C = Canvas(str(target), pagesize=(420*mm,297*mm), pageCompression=1)
C.setTitle('Орех и вишня | ОВ-01 / Р12 | Чертежи А3')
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
def ellipse(x,y,u,v,fill,ink=INK):
    C.setLineWidth(.20*mm)
    C.setStrokeColor(color(ink))
    C.setFillColor(color(fill))
    C.ellipse(x*mm,y*mm,u*mm,v*mm,stroke=1,fill=1)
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
    C.drawImage(str(image),(x+(w-ratio*sw)/2)*mm,(y+(h-ratio*sh)/2)*mm,sw*ratio*mm,sh*ratio*mm,mask="auto")
def axon(name,x,y,w,h):
    image = technical / 'Views' / (name+'.png')
    with Image.open(image) as rendered:
        bounds=rendered.getchannel('A').getbbox()
        cropped=rendered.crop(bounds)
        ratio=min(w/cropped.width,h/cropped.height)
        iw,ih=cropped.width*ratio,cropped.height*ratio
        C.drawImage(ImageReader(cropped),(x+(w-iw)/2)*mm,(y+(h-ih)/2)*mm,iw*mm,ih*mm,mask='auto')

issued=[]
def page(key):
    i=page_index[key]
    _,label,scale=pages[i]
    C.bookmarkPage(key)
    issued.append(key)
    C.addOutlineEntry(key+'  '+label,key)
    if i == 0:
        return
    geometry=reference['frame_and_stamp']['general' if key=='01' else 'standard']
    for x,y,u,v,width in geometry:
        line(x,y,u,v,INK,width)
    if key=='01':
        for xx,label_field in zip((235,245,255,265,277.5,290),('Изм.','Кол. уч.','Лист','№ док.','Подп.','Дата')):
            text(xx,41.25,label_field,6.6,MUTE,False,'center')
        text(235,36.4,'12',7,INK,False,'center')
        text(265,36.4,'ОВ-01',6.8,INK,False,'center')
        text(355,35,'Орех и вишня · ОВ-01',17,INK,False,'center')
        text(330,25,'Base Bureau',9.4,INK,False,'center')
        text(330,12,'Общие данные',14,INK,False,'center')
        for x,key_label,value in [(372.5,'Стадия','Э'),(387.5,'Лист','1'),(404.9,'Листов',str(len(pages)-1))]:
            text(x,26.5,key_label,7,MUTE,False,'center')
            text(x,21.5,value,8,INK,False,'center')
        text(417,1.9,'Формат А3',6.5,MUTE,False,'right')
        return
    for xx,label_field in zip((235,245,255,265,277.5,290),('Изм.','Кол. уч.','Лист','№ док.','Подп.','Дата')):
        text(xx,16.3,label_field,6.6,MUTE,False,'center')
    text(235,11.4,'12',7,MUTE,False,'center')
    text(265,11.4,'ОВ-01',6.8,MUTE,False,'center')
    label_size=12
    while pdfmetrics.stringWidth(label,'Regular',label_size)>106*mm:
        label_size-=.25
    text(350,11.2,label,label_size,INK,False,'center')
    text(410,15,'Лист',6.5,MUTE,False,'center')
    text(410,7.3,key.lstrip('0'),8.3,INK,True,'center')
    text(417,1.9,'Формат А3',6.5,MUTE,False,'right')
    if scale: text(218,8,'М '+scale,7.3,MUTE,False,'right')
    if key!='01': C.linkRect('', '01', (300*mm,5*mm,397*mm,20*mm), relative=0, thickness=0)
def end():
    C.showPage()
def head(x,y,value,size=12):
    text(x,y,value,size,INK,False,'center')
def table(x,y,widths,headers,rows,step=8):
    total=sum(widths)
    rect(x,y-step,total,step,'#f3f2ef',None)
    for i,row in enumerate([headers,*rows]):
        left=x
        for width,value in zip(widths,row):
            size=10
            font='Bold' if i==0 else 'Regular'
            while pdfmetrics.stringWidth(str(value),font,size)>(width-4)*mm and size>6.5: size-=.25
            assert pdfmetrics.stringWidth(str(value),font,size)<=(width-4)*mm,(value,width)
            text(left+2,y-(i+.70)*step,value,size,INK,i==0)
            left+=width
        line(x,y-(i+1)*step,left,y-(i+1)*step,INK,.15)
    line(x,y,x+total,y,INK,.18)
    edge=x
    for width in [0,*widths]:
        edge+=width
        line(edge,y,edge,y-(len(rows)+1)*step,INK,.15)
def room_schedule():
    head(356,282,'Экспликация помещений',9.5)
    table(310,276,[13,56,30],['№','Наименование','Площадь, м²'],[
        ('1','Гостиная-спальня','18,97')],7)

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

def shell(v,door=False):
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
def bounds_item(mark):
    items=rooms['states']['day']['items']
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
def furniture(v,labels=True,ghost=False):
    data = day
    for mark,fill in [('М1 шкаф',PALE),('Столешница М2',STONE),('М3','#efe9df'),('М4',FABRIC),
                       ('М6','#c3a0a5'),('М7',INK),('М10',WOOD),('П3',WOOD),('Графика',PALE)]:
        boxes=bounds_item(mark)
        for b in boxes:v.stamp(b,fill=None if ghost else fill,ink=OUT if ghost else INK)
        x,y,_,u,t,_=boxes[0]
        if labels and mark not in ('М7','П3','Графика'):
            name={'М1 шкаф':'М1','Столешница М2':'М2'}.get(mark,mark)
            vx=(x+u)/2; vy=(y+t)/2
            if mark=='М6': vy=4300; vx=3280
            v.label(vx,vy,name,8)
    for i,b in enumerate(checks['day']['table_bounds_mm']):
        x,y,_,u,t,_=b
        v.circle((x+u)/2,(y+t)/2,(u-x)/2,None if ghost else (STONE if i else INK),OUT if ghost else INK)
        if labels:
            v.label((x+u)/2,(y+t)/2,'М5б' if i else 'М5',8,INK if i else WHITE)
    for match_name in ('К1 • направляющая', 'Р1  /  Radiator'):
        for _,b in match(data,match_name):v.stamp(b,fill=None,ink=MUTE)
    b=box_of(data,'С6 •')
    v.circle((b[0]+b[3])/2,(b[1]+b[4])/2,160,None,MUTE)

page('00')
C.drawImage(str(technical/'Views/Cover.jpg'),-12*mm,0,445.5*mm,297*mm)
C.saveState()
C.setFillColor(color('#201913'))
C.setFillAlpha(.60)
C.rect(0,0,420*mm,297*mm,stroke=0,fill=1)
C.restoreState()
C.setFillColor(color(WHITE))
C.setFont('Display',97)
C.drawCentredString(210*mm,166*mm,'Орех')
C.drawCentredString(210*mm,126*mm,'и вишня')
text(210,108,'BASE BUREAU',17,WHITE,True,'center')
notes(20,37,['Дизайн-проект гостиной-спальни','Минск  /  18,97 м²',
            'ОВ-01  /  редакция 12  /  14 декабря 2026'],11,6,WHITE)
end()

page('01')
for col,block in enumerate((pages[1:13],pages[13:])):
    start=29+191*col
    head(start+91,281,'Ведомость чертежей основного комплекта')
    rows=[(k.lstrip('0'),label,scale) for k,label,scale in block]
    table(start,273,[17,124,39],['Лист','Наименование','Масштаб'],rows,8)
    for i,(key,_,_) in enumerate(block):
        C.linkRect('',key,(start*mm,(273-(i+2)*8)*mm,(start+180)*mm,(273-(i+1)*8)*mm),relative=0,thickness=0)
title(29,116,'Общие указания')
notes(29,104,[
    'Контур 3430 × 5530 мм. Высота 2640 мм. Площадь 18,97 м².',
    'Привязки сняты с учебной модели ОВ-01, вариант 01, и сцены Р06.',
    'X от стены А, Y от стены Б, Z от чистого пола. Размеры в миллиметрах.',
    'Отметка ±0,000 соответствует чистому полу. Печать А3 при 100 %.'],11,7)
title(220,116,'Перед рабочим выпуском')
notes(220,104,[
    'Проверить обмер, проёмы, диагонали, основания и отметки.',
    'Подобрать изделия и проверить открывание створок.',
    'Согласовать крепления подвеса, карниз и подключение света.',
    'Формат альбома принят по образцу «Авиационная».'],11,7)
line(30,49,130,49,INK,.35)
for x in (30,80,130):line(x,47,x,51,INK)
text(80,42,'Контроль печати 100 мм',9,MUTE,False,'center')
end()

page("02")
room_schedule()
head(128,275,"План по исходной модели (1 : 25)")
v=View(57,23,25)
shell(v,False);plan_dims(v,True)
v.line(0,0,W,L,OUT,.20,[2,2])
v.line(W,0,0,L,OUT,.20,[2,2])
v.label(1715,2750,'18,97 м²',13,MUTE)
head(310,245,'Аксонометрия исходного контура')
axon('Survey',226,115,174,124)
table(225,115,[79,76],['Элемент','Значение'],[
    ('Длина × ширина','5530 × 3430 мм'),('Потолок','+2,640'),('Окно, проём','2270 × 1600 мм'),
    ('Низ оконного проёма','+0,760'),('Дверь, проём','900 × 2100 мм'),
    ('Диагонали, расчёт','6507 / 6507 мм'),('Радиатор под окном','Существующий, с привязкой на листе 09'),
],8)
notes(225,41,['Контроль дверного проёма — до вычета коробки и полотна.',
               'Проверить отметки, неровность стен и зоны открывания.',
               'Б — стена входа. Г — стена окна.'],10,7)
end()


page('03')
room_schedule()
head(125,275,'План изменений и монтажных работ (1 : 25)')
v=View(55,24,25);shell(v,False);plan_dims(v)
furniture(v,False,True)
for _,b in match(day,'П3 •'):v.stamp(b,fill='#dce7ed',ink=BLUE)
for lo,hi in [(1480,2680),(2770,5030)]:
    v.line(240,lo,240,hi,BLUE,.65)
plinth(v)
v.line(2380,0,3280,0,BLUE,.7)
v.label(2815,210,'Д1',9,BLUE)
head(310,236,'Монтажные позиции в модели')
# Pair the mounting plan with an isometric diagram of the affected construction.
def isometric(x,y,z):
    return (303+(x-y*.53)/49,168+(x*.38+y*.25+z*.70)/49)
def face(vertices,fill,outline):
    path=C.beginPath()
    for i,point in enumerate(vertices):
        x,y=isometric(*point)
        (path.moveTo if i==0 else path.lineTo)(x*mm,y*mm)
    path.close()
    C.setLineWidth(.25*mm)
    C.setStrokeColor(color(outline));C.setFillColor(color(fill))
    C.drawPath(path,stroke=1,fill=1)
face([(0,0,0),(3430,0,0),(3430,5530,0),(0,5530,0)],'#eeeae5',OUT)
face([(0,0,0),(0,5530,0),(0,5530,H),(0,0,H)],'#f1efeb',OUT)
for _,b in match(day,'П3 •'):
    x,y,z,u,t,h=b
    face([(u,y,z),(u,t,z),(u,t,h),(u,y,h)],'#dce7ed',BLUE)
face([(2380,2,0),(3280,2,0),(3280,2,2100),(2380,2,2100)],'#dce7ed',BLUE)
text(293,153,'П3 — панели, Д1 — скрытая дверь',9,BLUE)

table(223,119,[18,62,99],['Марка','Участок','Объём работ по интерьеру'],[
    ('П3','Стена А','Четыре облицовочные панели'),
    ('Д1','Стена Б','Скрытая коробка в существующем проёме'),
    ('ПЛ-2','Периметр','Семь участков, узел на листе 6'),
    ('К1','Стена Г / потолок','Ниша карниза, лист 08'),
],9)
notes(223,62,['Контур стен и размеры проёмов в проекте сохранены.',
    'Демонтаж перегородок и изменение проёмов не заданы.',
    'Монтаж и требования к основанию уточняются после обмера.'],11,7,RED)
end()

page('04')
room_schedule()
head(126,275,'План расстановки и привязок мебели (1 : 25)')
v=View(56,24,25);shell(v,False);plan_dims(v)
furniture(v)
for a,b in [(0,1480),(1480,2680),(2700,5100),(5100,5530)]:
    v.dy(a,b,-330,str(b-a))
v.dx(0,2340,880,'2340')
v.dx(0,700,2520,'700')
v.dx(3130,W,2800,'300')
v.dx(2030,3130,3900,'1100',RED)
head(311,231,'Координаты контрольных точек')
table(224,221,[20,84,38,38],['Марка','Контрольная точка','X, мм','Y, мм'],[
    ('М1','Левый угол корпуса от входа','0','0'),
    ('М2','Начало столешницы у стены А','0','1480'),
    ('М4','Угол дивана со стороны стола','50','2700'),
    ('М5','Центр тёмного столика','1780','3900'),
    ('М5б','Центр светлого столика','1740','3512'),
    ('М6','Крайние координаты габарита тумбы','3130','2931'),
    ('М10','Начало стеллажа за тумбой','3130','4680'),
],10)
table(224,124,[20,84,76],['Марка','Позиция','Развёртка / схема'],[
    ('М1','Шкаф','16'),('М2','Рабочий стол','14'),
    ('М4','Диван','14'),('М5 / М5б','Столики','04'),
    ('М6 / М10','ТВ-тумба и стеллаж','14')],9)
notes(224,56,['Проход от тёмного столика до плоскости тумбы 1100 мм по модели.',
              'Свободный ход дверей и фасадов проверить после обмера.'],10,7,RED)
notes(225,35,['X от стены А, Y от стены Б. Привязки сняты с модели комнаты.'],10)
end()

page('04.1')
head(215,279,'Планировочное решение. Общие аксонометрии')
axon('Day-A',28,29,174,190)
axon('Day-B',223,78,178,187)
head(118,27,'Со стороны входа')
head(310,73,'Со стороны окна')
end()

page('05')
room_schedule()
head(125,275,'План укладки паркета (1 : 25)')
v=View(55,24,25);shell(v,False)
parquet=json.loads((technical/'floor-faces.json').read_text())
assert parquet['top_z_mm']==0 and len(parquet['joints'])>1000
def parquet_field(view, x0, y0, x1, y1):
    """Trace the exposed top edges inside the requested plan crop."""
    x,y=view.p(x0,y0)
    u,t=view.p(x1,y1)
    C.saveState()
    clip=C.beginPath()
    clip.rect(x*mm,y*mm,(u-x)*mm,(t-y)*mm)
    C.clipPath(clip,stroke=0,fill=0)
    C.setStrokeColor(color('#67615a'))
    C.setLineWidth(.105*mm)
    path=C.beginPath()
    for (a,b),(c,d) in parquet['joints']:
        if max(a,c)<x0 or min(a,c)>x1 or max(b,d)<y0 or min(b,d)>y1:
            continue
        x1p,y1p=view.p(a,b)
        x2p,y2p=view.p(c,d)
        path.moveTo(x1p*mm,y1p*mm)
        path.lineTo(x2p*mm,y2p*mm)
    C.drawPath(path,stroke=1,fill=0)
    C.restoreState()

parquet_field(v,0,0,W,L)
# Put orientation and product code outside the joint pattern rather than erase boards.
v.dx(0,W,L+210,'3430')
v.dy(0,L,-570,'5530')
u,t=v.p(2060,3030)
line(u,t,208,156,INK,.18)
circle(u,t,.8,INK)
text(213,155,'П1',10,INK,True)
title(225,237,'Ведомость отделки пола')
table(225,229,[18,55,96],['Марка','Материал','Проектные параметры'],[
    ('П1','Дубовый паркет','Английская ёлочка, планка 120 × 600 мм'),
    ('ПЛ-2','Скрытый плинтус','В цвет стен, план и узел на листе 6'),
],9)
head(309,187,'Фрагмент рисунка паркета (1 : 10)',12)
crop=(990,2140,2430,3100)
sample=View(238-crop[0]/10,80-crop[1]/10,10)
parquet_field(sample,*crop)
rect(238,80,144,96,None,INK,.24)
notes(225,65,[
    'Контур помещения 18,97 м². Ведомость указана без запаса.',
    'На плане показаны стыки планок и направление укладки по сцене.',
    'Старт раскладки у входа и подрезку по периметру уточнить по обмеру.',
],10,7)
end()

page('06')
room_schedule()
head(125,275,'План скрытого плинтуса (1 : 25)')
v=View(55,24,25);shell(v,False);plinth(v)
for mark in ('М1 шкаф','П3','М10'):
    for b in bounds_item(mark):v.stamp(b,fill=PALE,ink=OUT)
title(224,244,'Подогрев пола не предусмотрен в задании')
title(224,232,'ПЛ-2. Скрытый плинтус заподлицо (1 : 2)')
d=View(257,157,2)
d.rect(-68,-16,48,0,PALE)
d.rect(-65,70,0,138,PALE)
d.rect(-65,0,-13,70,PALE)
d.rect(-13,0,-11.5,70,INK)
d.rect(-11.5,0,0,60,'#d7c6bb')
d.rect(-11.5,69,0,70,INK)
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
notes(223,55,['Скрытый плинтус ПЛ-2 показан зелёным. В местах шкафа, панелей и стеллажа есть разрывы.',
    'У двери сверить торцы и профиль с коробкой. Глубина уходит в отделку на эскизе.',
    'Сечение описывает модель, фрезеровка стены и крепёж определяются после подбора.'],9,6)
end()


page('07')
room_schedule()
head(124,275,'План чистовой отделки стен (1 : 25)')
v=View(55,24,25);shell(v,False);furniture(v,False,True)
v.line(0,25,0,L-25,OUT,1.05);v.line(W,25,W,L-25,OUT,1.05)
v.line(0,L,580,L,OUT,1.05);v.line(2850,L,W,L,OUT,1.05)
v.line(0,0,2380,0,OUT,1.05);v.line(3280,0,W,0,OUT,1.05)
for _,b in match(day,'П3 •'):v.stamp(b,fill=WOOD,ink=WOOD)
v.label(305,3830,'П3',10,INK)
v.label(3200,1350,'О1',10,INK)
v.dy(2700,5197,-310,'2497',RED)
head(309,237,'Ведомость чистовой отделки стен')
table(225,229,[17,53,102],['Марка','Поверхность','Материал и привязка'],[
    ('О1','Стены А–Г','Светлая матовая окраска, оттенок по выкрасу'),
    ('П3','Стена А','4 панели, 622 × 42 × 2640, тёмный орех'),
    ('Д1','Входное полотно','Светлая эмаль в цвет стены'),
],10)

notes(225,176,['Направление рисунка панелей вертикальное. Развёртки на листе 14.',
             'Четыре панели с тремя швами по 3 мм занимают 2497 мм.'],10,6)
end()

page('08')
room_schedule()
head(125,275,'План чистового потолка (1 : 25)')
v=View(54,24,25);shell(v,False)
for _,b in match(ceiling,'Потолок • плоскость'):v.stamp(b,fill='#f0ece7')
for _,b in match(ceiling,'Потолок • полоса'):v.stamp(b,fill='#f0ece7')
for pattern in ('К1 • направляющая',):
    for _,b in match(day,pattern):v.stamp(b,ink=BLUE)
v.label(1720,2800,'+2,640',10,INK)
v.label(1715,5310,'К1',9,BLUE)
v.dy(5140,5360,W+190,'220',BLUE)
v.label(1670,5035,'А',9,BLUE);v.label(1670,5470,'А',9,BLUE)
v.line(1670,5080,1670,5435,BLUE,.25,[2,1])
title(220,236,'Чистовой потолок и ниша')
notes(220,225,['Основная плоскость  +2,640. Верх ниши  +2,708.',
    'Карниз К1 расположен вдоль оконной стены Г.',
    'Люстра С7 и ленты показаны на плане света, лист 10.'],11,7)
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
    'Скрытый контур прерывается за шкафом. Сценарии управления показаны на листе 11.'],10,7)
end()


page('09')
room_schedule()
head(126,275,'Существующий радиатор. План и привязка (1 : 25)')
v=View(56,24,25);shell(v,False);plan_dims(v)
furniture(v,False,True)
v.stamp(box_of(day,'Р1  /  Radiator'),fill='#dce7ed',ink=BLUE)
v.label(1720,5100,'Р1',12,BLUE)
v.dx(1018,2415,5090,'1397')
v.dx(0,1018,4840,'1018')
head(309,237,'Ведомость существующего оборудования')
table(225,228,[17,45,115],['Марка','Прибор','Положение / задание'],[
    ('Р1','Радиатор','Под окном. Сохранение положения по модели'),
    ('—','Сантехника','Точек подвода и отвода для комнаты нет'),
],11)
head(304,175,'Оконная стена. Привязка Р1 (1 : 25)')
v=View(237,50,25)
v.rect(0,0,W,H,None,OUT)
v.rect(580,760,2850,2360,None,OUT)
v.stamp(box_of(day,'Р1  /  Radiator'),0,2,'#dce7ed',BLUE)
v.dy(0,670,-120,'670',BLUE);v.dx(1018,2415,230,'1397',BLUE)
notes(226,38,['Зазор под радиатором 110 мм в модели. Реальные размеры, разводку и арматуру проверить.',
             'Перенос радиатора и работы по отоплению в эскизном задании не предусмотрены.'],10,6)
end()

page('10')
room_schedule()
head(125,275,'План размещения светильников (1 : 25)')
v=View(55,24,25);shell(v,False)
furniture(v,False,True)
for _,b in match(ceiling,'Потолок • лента'):
    v.stamp(b,fill=LIGHT,ink=LIGHT)
for _,b in match(day,'С7 • плафон'):
    v.circle((b[0]+b[3])/2,(b[1]+b[4])/2,94,'#f9e3be',LIGHT)
v.circle(1780,3800,63,None,RED)
v.line(1680,3800,1880,3800,RED);v.line(1780,3700,1780,3900,RED)
v.label(1780,4430,'С7',10,RED)
v.dx(0,1780,3800,'1780',RED)
v.dy(0,3800,1780,'3800',RED)
for x,y,k in [(1334,4980,'С6'),(328,2488,'С8')]:
    v.circle(x,y,62,WHITE,LIGHT);v.label(x+210,y+120,k,9,LIGHT)
for x,lo,hi,k in [(116,2800,5000,'Л1 / Л2'),(116,1510,2650,'Л3 / Л4'),(3284,4701,5117,'Л5')]:
    v.line(x,lo,x,hi,LIGHT,.7)
    v.label(x+(300 if x<1000 else -310),(lo+hi)/2,k,8,LIGHT)
v.line(85,5151,3345,5151,LIGHT,.7)
v.label(1730,5310,'К1',8,LIGHT)
head(308,236,'Ведомость осветительных приборов')
table(224,227,[22,64,88],['Марка','Прибор','Привязка / количество'],[
    ('С7','Люстра, 5 плафонов','X 1780, Y 3800. Низ +2,220'),
    ('С6','Торшер','X 1334, Y 4980. Ø320 × 1550'),
    ('С8','Настольная лампа','X 328, Y 2488. На столешнице'),
    ('ПК','Контур потолка','Включая участок над карнизом'),
    ('К1','Свет на шторы','По нише окна, узел на листе 08'),
    ('Л1–Л4','Ленты полок А','2 × 2200 и 2 × 1140 мм'),
    ('Л5','Ленты стеллажа','5 × 414 мм. Отметки на листе 14'),
],9)
head(313,135,'С7. Поперечный габарит и высота')
v2=View(285,57,15)
b=checks['day']['new_light_bbox_mm']
v2.line(-75,420,900,420,INK,.34)
shaft=1780-b[0]
v2.line(shaft,420,shaft,231,INK,.28)
for _,shade in match(day,'С7 • плафон'):
    ellipse(*v2.p(shade[0]-b[0],shade[2]-2220),
            *v2.p(shade[3]-b[0],shade[5]-2220),'#f9e3be',LIGHT)
v2.dy(0,420,940,'420',RED)
v2.dx(0,794,-90,'794 по X',RED)
notes(225,31,['Верх люстры +2,640. Охват около Ø858 мм. Чашка Ø126 мм.'],10,6)
end()

page('11')
room_schedule()
head(126,275,'План привязки групп освещения (1 : 25)')
v=View(55,24,25);shell(v,False);furniture(v,False,True)
for _,b in match(ceiling,'Потолок • лента'):v.stamp(b,fill=LIGHT,ink=LIGHT)
for x,y,k,ink in [(3430,350,'Э1',BLUE),(1780,3800,'С7',RED),(1715,5151,'К1',LIGHT),
                  (116,3850,'Л1/Л2',LIGHT),(116,2060,'Л3/Л4',LIGHT),(3284,4910,'Л5',LIGHT)]:
    v.circle(x,y,64,WHITE,ink);v.label(x+(-290 if x>2900 else 300),y+105,k,9,ink)
head(310,235,'Функциональные группы')
table(225,226,[23,63,90],['Группа','Состав','Привязка к органу управления'],[
    ('Г1','Люстра С7','Отдельное включение, клавиша уточняется'),
    ('Г2','Контур ПК','Клавиша или драйвер уточняется'),
    ('Г3','Лента К1','Клавиша или драйвер уточняется'),
    ('Г4','Полки Л1, Л2','Орган управления уточняется'),
    ('Г5','Полки Л3, Л4','Орган управления уточняется'),
    ('Г6','Стеллаж Л5','Орган управления уточняется'),
    ('Г7','Торшер С6, лампа С8','Управление на приборе, модель уточняется'),
],10)
notes(225,129,['Э1. В модели у входа две клавиши. Их назначение нужно согласовать.',
    'Г1–Г7 обозначают функции. Число клавиш и способ объединения пока открыты.',
    'Места драйверов и схемы подключения определяются рабочим разделом электрики.',
    'Днём С7 выключена, вечером включена в сцене.'],11,7)
end()

# Centres in model coordinates, with a separate status for the design proposals.
points = (
    ('Э1','В',3430,350,900,'Две клавиши у входа',('К','К'),False),
    ('Э3','А',0,2080,615,'Компьютер. 2 розетки + RJ45 под столом',('Р','Р','RJ'),False),
    ('Э4','В',3430,3800,1106,'ТВ. 2 розетки + RJ45 за экраном',('RJ','Р','Р'),False),
    ('Э5','А',0,2820,950,'У дивана. 2 розетки',('Р','Р'),True),
    ('Э6','Г',850,5530,300,'Торшер. 1 розетка под окном',('Р',),True),
)
electrical = {p[0]: p for p in points}

def electrical_symbol(v,u,z,tag,du=0,dz=0):
    proposed=electrical[tag][-1]
    colour=RED if proposed else BLUE
    v.circle(u,z,55 if proposed else 49,WHITE,colour)
    if du or dz:
        v.line(u,z,u+du*.82,z+dz*.82,colour,.18)
    v.label(u+du,z+dz,tag,8.5,colour)

page('12')
room_schedule()
head(125,275,'План электрических точек (1 : 25)')
v=View(55,24,25);shell(v,False)
furniture(v,False,True)
offsets={'Э1':(-260,100),'Э3':(350,-90),'Э4':(-315,120),'Э5':(350,100),'Э6':(-320,-290)}
for tag,wall,x,y,z,use,modules,proposed in points:
    electrical_symbol(v,x,y,tag,*offsets[tag])
title(224,234,'Ведомость блоков')
table(222,221,[17,16,30,22,93],['Марка','Стена','X / Y, мм','Z, мм','Состав и назначение'],[
    (tag,wall,f'X {x}' if wall=='Г' else f'Y {y}',z,use)
    for tag,wall,x,y,z,use,modules,proposed in points
],9)
for i,(tag,wall,px,py,z,use,modules,proposed) in enumerate(points):
    x=230+(i%3)*57; y=147-(i//3)*21
    colour=RED if proposed else BLUE
    text(x,y-1,tag,10,colour,True)
    for j,k in enumerate(modules):
        rect(x+12+j*10,y-4,9,8,None,colour,.25)
        text(x+16.5+j*10,y-1.6,k,8,colour,True,'center')
notes(223,105,[
    'Синим — блоки из сцены. Красным — проектные точки у дивана и торшера.',
    'Э5 у подлокотника со стороны стола. Э6 сбоку от радиатора.',
    'К — клавиша, Р — розетка, RJ — сетевой порт.',
    'Привязки до центра блока. X от стены А, Y от стены Б, Z от чистового пола.',
    'Э5 и Э6 сверить по месту после выбора мебели и штор.',
],10,7)
end()

def elevation(v,width):
    v.rect(0,0,width,H,WHITE,OUT)
    v.line(0,0,width,0,INK,.45)
    v.line(0,H,width,H,INK,.43)
    v.dy(0,H,-190,'2640')
def tag_e(v,u,z,label,ink=MUTE):
    v.label(u,z,label,9,ink)


page('13')
room_schedule()
head(126,275,'План направлений развёрток (1 : 25)')
v=View(56,24,25);shell(v,False);furniture(v,False,True)
for key,x,y,u,t in [('А',1570,3150,420,3150),('В',1850,3150,3020,3150),
                   ('Б',1715,2990,1715,850),('Г',1715,3340,1715,4850)]:
    v.line(x,y,u,t,RED,.36)
    angle=math.atan2(t-y,u-x)
    for da in (-.43,.43):
        v.line(u,t,u-130*math.cos(angle+da),t-130*math.sin(angle+da),RED,.38)
    v.label(u+(-140 if key=='А' else 150),t+105,key,11,RED)
table(224,230,[17,109,47],['Вид','Стена / состояние','Лист'],[
    ('А','Рабочий стол и диван','14'),
    ('В','Телевизор и стеллаж','14'),
    ('А/В','Диванная зона, контрольный разрез поперёк','15'),
    ('Б','Вход и шкаф','16'),
    ('Г','Окно и радиатор','16'),
],10)
notes(225,153,['Стрелки показывают направление развёрток из комнаты.'],11)
end()

page('14')
head(144,280,'А. Стена рабочего места и дивана (1 : 25)')
v=View(44,168,25);elevation(v,L)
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
for tag,du,dz in [('Э3',260,-140),('Э5',415,150)]:
    _,_,_,y,z,*_=electrical[tag]
    electrical_symbol(v,y,z,tag,du,dz)
v.dx(1480,2680,2330,'1200')
v.dx(2700,5197,2370,'2497',WHITE)
notes(270,255,['М2. Верх столешницы +0,750.',
    'М8 / М9. Низ полок +1,489 и +1,999.',
    'П3. Четыре панели по 622 мм, швы по 3 мм.',
    'Э3. Компьютер: Y = 2080, Z = 615.',
    'Э5. Розетки у дивана: Y = 2820, Z = 950 (проект).',
    'Шпон панелей вертикально, на полках вдоль длины.'],10.5,7)
head(151,149,'В. Стена ТВ и стеллажа (1 : 25)')
v=View(44,37,25);elevation(v,L)
# Looking at wall V from the room places the window on the left.
def mirrored(b):return [b[0],L-b[4],b[2],b[3],L-b[1],b[5]]
for k,fill in [('Графика  /  Frame',PALE),('М10 • стеллаж',WOOD),('М7  /',INK)]:
    for _,b in match(day,k):v.stamp(mirrored(b),1,2,fill)
for b in bounds_item('М6'):v.stamp(mirrored(b),1,2,'#b5868d')
for _,b in match(day,'М10 • алюминиевый'):
    b=mirrored(b);v.line(b[1],b[2],b[4],b[2],LIGHT,.55)
for a,b in [(0,4680),(5138,L)]:
    v.line(L-b,64,L-a,64,PL,.65)
v.dx(0,L,-295,'5530')
v.dx(L-4669,L-2931,2040,'1738')
v.dx(L-5138,L-4680,2340,'458',WHITE)
_,_,_,y,z,*_=electrical['Э4']
electrical_symbol(v,L-y,z,'Э4',620,160)
v.label(1710,1635,'М7',9)
v.label(1770,245,'М6',9)
v.label(3910,1240,'Графика',12)
notes(270,121,['М6. Тумба 1738 × 300 × 445 мм, утопленный цоколь 38 мм.',
    'М7. Экран 1370 × 790 мм, низ +0,711, центр +1,106.',
    'М10. Стеллаж 458 × 300 × 2640 мм, основание 100 мм.',
    'Л5. Пять рассеивателей, низ от пола:',
    '+0,586 / +1,094 / +1,602 / +2,110 / +2,618.',
    'Э4. Блок за экраном, Y = 3800, Z = 1106.'],10.5,7)
end()


page('15')
head(211,279,'Диванная зона. Развёртка А и поперечный разрез')
v=View(43,155,25);elevation(v,L)
v.dx(0,L,-245,'5530')
for _,b in match(day,'П3 •'):v.stamp(b,1,2,WOOD)
for k,fill in [('М8',STONE),('М9',STONE),('Module sofa',FABRIC),('М2  /',STONE)]:
    for _,b in match(day,k):v.stamp(b,1,2,fill)
for a,b in [(650,2700),(5197,5530)]:v.line(a,64,b,64,PL,.6)
v.label(3875,454,'М4',9)
notes(279,239,['М4. Диван в вишнёвой обивке.',
               'М8. Две полки по ореховым панелям.',
               'Л1 и Л2 встроены в полки. См. лист 10.'],11,7)
v=View(43,33,25);elevation(v,W)
for mark,col in [('М4',FABRIC),('М6','#b5868d'),('М7',INK)]:
    for b in bounds_item(mark):
        if b[1]<=3900<=b[4]:v.stamp(b,0,2,col)
x,y,z,u,t,h=checks['day']['table_bounds_mm'][0]
v.rect(x,z,u,h,STONE,INK)
v.dx(u,3130,510,'1100',RED);v.dx(0,W,-240,'3430')
head(122,140,'Поперечный разрез по Y = 3900 (1 : 25)')
table(220,106,[18,96,59],['Марка','Положение в разрезе','Размер / отметка'],[
    ('М4','Сложенный диван','Глубина 1059 мм'),
    ('М5','Столик в сечении','Ø500, верх +0,385'),
    ('М6','ТВ-тумба','Глубина 300, верх +0,445'),
    ('ПЛ-2','В плоскости стены В','Узел на листе 6'),
],8)
end()

page('16')
v=View(44,111,25);elevation(v,W)
title(44,234,'Б. Вход и шкаф')
# From inside looking south, model X increases toward the left.
def reverse_x(b):return [W-b[3],b[1],b[2],W-b[0],b[4],b[5]]
v.rect(W-2340,0,W,H,'#ece5dc')
for mark,fill in [('М1 • створка',PALE),('М1 • торцевой профиль',INK),('Д1 • скрытый монтаж',WHITE),('Д1 • алюминиевый кант',INK),('Д1 • ручка',INK)]:
    for _,b in match(day,mark):v.stamp(reverse_x(b),0,2,fill)
v.line(0,64,150,64,PL,.55);v.line(1050,64,1090,64,PL,.55)
v.dx(150,1050,-285,'900');v.dx(1090,W,-285,'2340')
v.label(600,1500,'Д1',10)
v.label(2180,1400,'М1',10)
v=View(233,111,25);elevation(v,W)
title(233,234,'Г. Окно и радиатор')
v.rect(580,760,2850,2360,'#e2e8e8',BLUE)
v.line(1322,760,1322,2360,BLUE)
v.stamp(box_of(day,'ОК • подоконник'),0,2,PALE,INK)
v.stamp(box_of(day,'Р1  /  Radiator'),0,2,PALE,INK)
v.rect(36,0,535,2640,'#e6d9cd',OUT)
v.rect(2890,0,3394,2640,'#e6d9cd',OUT)
v.line(0,64,W,64,PL,.55)
v.dx(0,580,-285,'580');v.dx(580,2850,-285,'2270');v.dx(2850,W,-285,'580')
v.label(1770,1700,'ОК',10,BLUE)
v.label(1715,360,'Р1',9)
_,_,x,_,z,*_=electrical['Э6']
electrical_symbol(v,x,z,'Э6',-175,140)
notes(29,83,['Четыре распашных фасада, два чёрных захвата.',
              'Цоколь и фриз в цвет шкафа. Скрытая дверь в цвет стены.',
              'Направление открывания и коробку подтвердить на объекте.'],10.5,7)
notes(229,83,['Низ проёма +0,760. Верх +2,360.',
               'Радиатор по модели +0,110…+0,670. Существующий.',
               'Э6. Торшер: X = 850, Z = 300 (проект).'],10.5,7)
end()


items = [
    ('М1','Шкаф','2340 × 650 × 2640','1 шт.','Четыре фасада, два торцевых захвата','16'),
    ('Д1','Дверь скрытого монтажа','Проём 900 × 2100','1 шт.','В цвет стены, чёрный кант','02, 16'),
    ('М2','Рабочий стол','1200 × 700 × 750','1 шт.','Светлая минеральная столешница, стальные опоры','14'),
    ('М3','Кресло','628 × 612 × 775','1 шт.','Светлое букле, чёрное основание','04, 04.1'),
    ('М4','Диван','2400 × 1059 × 840','1 шт.','Вишнёвая ткань с направленным ворсом','04, 15'),
    ('М5','Тёмный столик','Ø500 × 376','1 шт.','Габарит изделия от основания, без ковра','04, 04.1'),
    ('М5б','Светлый столик','Ø390 × 263','1 шт.','Каменная фактура, часть под столешницей М5','04, 04.1'),
    ('М6','ТВ-тумба','1738 × 300 × 445','1 шт.','Вишнёвая матовая эмаль','14'),
    ('М7','Экран','1370 × 790','1 шт.','Ось ТВ Y = 3800, Z = 1106','12, 14'),
    ('М8 / 9','Полки из ореха','2260 / 1200 × 240 × 38','2 + 2 шт.','Продольное направление шпона','14'),
    ('М10','Стеллаж','458 × 300 × 2640','1 шт.','Тёмный орех, пять подсвеченных ниш','14'),
    ('С7','Люстра','Ø858 × 420, охват','1 шт.','Пять опаловых плафонов, бронза / латунь','08, 10'),
    ('С6','Торшер','Ø320 × 1550','1 шт.','Тёплый свет у окна','04, 10'),
    ('С8','Настольная лампа','296 × 296 × 437','1 шт.','Купол с направленным вниз светом','10, 14'),
    ('П1','Дубовый пол','Планка 120 × 600','18,97 м²','Ёлка. Площадь контура без запаса','05'),
    ('П3','Стеновые панели','622 × 42 × 2640','4 шт.','Тёмный орех. Вертикальный рисунок','07, 14'),
    ('ПЛ-2','Скрытый плинтус','13 × 70, включая шов','11,075 м','Сумма вставок, 7 участков, без запаса','06'),
    ('К1','Портьеры и вуаль','Ниша 220 × 68','2 ряда','Подбор ткани и полноты сборки по месту','08, 16'),
]

# Four full-width horizontal views, then three pairs of vertical details.
visuals = [
    ('Horizontal/01-Window.jpg',),
    ('Horizontal/03-Entry.jpg',),
    ('Horizontal/02-Desk-and-sofa-wall.jpg',),
    ('Horizontal/04-TV-wall.jpg',),
    ('Vertical/01-Tables.jpg','Vertical/02-Desk.jpg'),
    ('Vertical/03-Sofa-and-floor-lamp.jpg','Vertical/04-Cherry-console.jpg'),
    ('Appendix/09-Walnut.jpg','Appendix/10-TV.jpg'),
]
assert len({file for row in visuals for file in row})==10
for index,row in enumerate(visuals,1):
    page(f'19.{index}')
    frames=[(26,28,383,255)] if len(row)==1 else [(26,35,188,235),(219,35,188,235)]
    for file,frame in zip(row,frames,strict=True):
        picture(file,*frame)
    end()
assert issued==[key for key,_,_ in pages],issued
C.save()
with (root/'Technical/Schedule.csv').open('w',encoding='utf-8-sig',newline='') as f:
    writer=csv.writer(f,delimiter=';',lineterminator='\n')
    writer.writerow(['Марка','Позиция','Габарит, мм','Количество','Описание','Лист'])
    writer.writerows(items)
print(target)
