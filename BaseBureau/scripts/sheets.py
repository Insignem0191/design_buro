"""Сборка листов для ОВ-01. Модель в миллиметрах, лист А3. Требуются model.py и axon.py."""
import os, re, json, math
from pathlib import Path
from xml.etree import ElementTree as ET
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import ImageReader
from PIL import Image
from io import BytesIO

D=Path(os.environ['D'])
root=Path(__file__).resolve().parents[1]
out=root/'output/pdf'
out.mkdir(parents=True,exist_ok=True)
G,N=json.loads((D/'geom.json').read_text())
V=json.loads((D/'views.json').read_text())
W,L,H=map(int,G['01'][0][3:6])
door,win=G['ПР1'][0],G['ПР2'][0]
def bounds(g,k):
    lo=[min(a[i] for a in g[k]) for i in range(3)]
    hi=[max(a[i]+a[i+3] for a in g[k]) for i in range(3)]
    return [int(round(v)) for v in lo+hi]
desk=bounds(G,'М2');sofa=bounds(G,'М4');panel=bounds(G,'П3')
shelf=bounds(G,'М6');low=bounds(N,'М4')
gap=sofa[1]-desk[4]
day=shelf[0]-bounds(G,'М5')[3]
night=shelf[0]-low[3]
assert (gap,day,night)==(20,1250,1080)
chain_y=[0,650,desk[1],desk[4],sofa[1],sofa[4],L]
assert [int(b-a) for a,b in zip(chain_y,chain_y[1:])]==[650,830,1200,20,2400,430]
assert G['Э4.3'][0][1]>G['Э4.1'][0][1] and G['Э6'][0][1]+G['Э6'][0][4] <=desk[4]
area=f'{L*W/1e6:.2f}'.replace('.',',')
codes=[('1','Общие данные'),('2','Обмерные данные'),('3','Схема монтажа панелей'),
 ('4','Планировочное решение. День'),('4.1','Планировочное решение. Ночь'),
 ('4.2','Аксонометрия. Гостиная'),('4.3','Аксонометрия. Спальное место'),
 ('4.4','Аксонометрия. Хранение и работа'),('5','План чистовой отделки пола'),
 ('6','План примыканий пола'),('7','План чистовой отделки стен'),('8','План чистовой отделки потолка'),
 ('9','Существующее отопление'),('10','План осветительных приборов'),
 ('11','План управления освещением'),('12','План электрических точек'),('13','План развёрток'),
 ('15','Развёртки. Гостиная-спальня'),('18.1','Схема 1. Встроенный шкаф'),('18.2','Схема 2. Рабочий стол'),
 ('18.3','Ведомость мебели и отделки')]
titles=dict(codes)
for name,font,index in [('n','Supplemental/Arial Narrow.ttf',0),('b','Supplemental/Arial Narrow Bold.ttf',0),('h','HelveticaNeue.ttc',0),('l','HelveticaNeue.ttc',7)]:
    fm.registerFont(TTFont(name,'/System/Library/Fonts/'+font,subfontIndex=index))
C=Canvas(str(out/'Base-Bureau-A3.pdf'),pagesize=(420*mm,297*mm),pageCompression=1)
C.setTitle('Base Bureau  /  Орех и вишня  /  Чертежи гостиной-спальни')
C.setAuthor('Base Bureau')
K='#151515';white='#ffffff';gray='#585858';light='#eaeaea';brown='#735c42'
red='#ba2624';blue='#165caf';sand='#eee5d4';wal='#785f50';orange='#cc6c22'
scene='';issued=[];sizes=[]
def line(x,y,r,t,w=.17,c=K,dash=None):
    C.saveState();C.setStrokeColor(HexColor(c));C.setLineWidth(w*mm)
    if dash:C.setDash([u*mm for u in dash])
    C.line(x*mm,(297-y)*mm,r*mm,(297-t)*mm);C.restoreState()
def rect(x,y,w,h,fill=None,c=K,lw=.16,r=0):
    C.saveState();C.setLineWidth(lw*mm)
    if fill:C.setFillColor(HexColor(fill))
    if c:C.setStrokeColor(HexColor(c))
    C.roundRect(x*mm,(297-y-h)*mm,w*mm,h*mm,r*mm,stroke=bool(c),fill=bool(fill));C.restoreState()
def dot(x,y,r=1.0,fill=K,c=None,lw=.17):
    C.saveState();C.setLineWidth(lw*mm)
    if fill:C.setFillColor(HexColor(fill))
    if c:C.setStrokeColor(HexColor(c))
    C.circle(x*mm,(297-y)*mm,r*mm,stroke=bool(c),fill=bool(fill));C.restoreState()
def txt(x,y,t,h=3.45,a='c',c=K,f='n',rot=0,bg=None,limit=None):
    t=str(t);C.saveState();C.translate(x*mm,(297-y)*mm);C.rotate(rot)
    if limit and t:h=min(h,limit/fm.stringWidth(t,f,1))
    w=fm.stringWidth(t,f,h)
    dx={'c':-w/2,'l':0,'r':-w}[a]
    if bg:
        C.setFillColor(HexColor(bg));C.rect((dx-.38)*mm,-h*.5*mm,(w+.76)*mm,h*mm,stroke=0,fill=1)
    C.setFont(f,h*mm);C.setFillColor(HexColor(c));C.drawString(dx*mm,-h*.335*mm,t)
    C.restoreState()
def pic(key,x,y,w,h):
    im=Image.open(D/'axon'/(key+'.png')).convert('RGB')
    mem=BytesIO();im.save(mem,'JPEG',quality=93,subsampling=0,optimize=True)
    s=min(w/im.width,h/im.height);rw,rh=im.width*s,im.height*s
    C.drawImage(ImageReader(mem),(x+(w-rw)/2)*mm,(297-y-(h+rh)/2)*mm,rw*mm,rh*mm)
def note(x,y,rows,c=K,size=3.7):
    for j,row in enumerate(rows):txt(x,y+5.25*j,row,size,'l',c)
def table(x,y,ws,heads,rows,title='',height=7,sz=3.5,left=(0,)):
    w=sum(ws)
    if title:
        rect(x,y,w,9,white,K,.23);txt(x+w/2,y+4.5,title,4.55);y+=9
    for j,row in enumerate([heads]+rows):
        yy=y+j*height;xx=x
        for i,(cw,v) in enumerate(zip(ws,row)):
            rect(xx,yy,cw,height,white,K,.15)
            al='l' if i in left and j else 'c'
            txt(xx+(1.6 if al=='l' else cw/2),yy+height*.5,v,sz,al,K,'n' if j else 'b',limit=cw-2.5)
            xx+=cw
    rect(x,y,w,(1+len(rows))*height,None,K,.24)
    return y+height*(len(rows)+1)
def dim(a,b,base,offset,vert=False,c=K,label=None,shift=0,sc=None,height=3.35):
    a,b=sorted([a,b])
    length=round((b-a)*(sc or scale))
    value=str(length) if label is None else label
    sizes.append([scene,value,length])
    def l(x1,y1,x2,y2,t=.13):line(*((y1,x1,y2,x2) if vert else (x1,y1,x2,y2)),t,c)
    sign=1 if offset>=base else -1
    for i in [a,b]:
        l(i,base,i,offset+sign*1.6)
        l(i-1,offset+1,i+1,offset-1,.37)
    l(a-1.6,offset,b+1.6,offset)
    mid=(a+b)/2+shift
    if shift:l((a+b)/2,offset,mid,offset)
    if vert:txt(offset-1.95,mid,value,height,c=c,rot=90,bg=white)
    else:txt(mid,offset-1.95,value,height,c=c,bg=white)
def chain(v,base,y,vert=False,c=K):
    for a,z in zip(v,v[1:]):dim(a,z,base,y,vert,c)
def lead(x,y,r,t,label,c=K,right=True,h=3.65):
    s=1 if right else -1
    dot(x,y,.5,c);j=r-3*s
    line(x,y,j,t,.15,c);line(j,t,r,t,.15,c)
    txt(r+s*.9,t,label,h,'l' if right else 'r',c,bg=white)
def view(x,y,sc):
    global X,Y,scale,ox,oy
    ox,oy=x,y;scale=sc
    X=lambda a:x+a/sc
    Y=lambda a:y-a/sc
def R(x,y,w,h,fc=None,lc=K,z=.17,r=0):rect(X(x),Y(y+h),w/scale,h/scale,fc,lc,z,r/scale)
def L0(x,y,a,d,w=.17,c=K,ds=None):line(X(x),Y(y),X(a),Y(d),w,c,ds)
def DX(u,v,y,y2,c=K,shift=0):dim(X(u),X(v),Y(y),Y(y2),False,c,shift=shift)
def DY(u,v,x,x2,c=K,shift=0):dim(Y(u),Y(v),X(x),X(x2),True,c,shift=shift)
def begin(tag):
    global scene
    scene=tag;issued.append(tag)
    C.bookmarkPage('p'+tag);C.addOutlineEntry(tag+'   '+titles[tag],'p'+tag)
    rect(20,5,395,287,None,K,.38)
    rect(230,277,185,15,white,K,.3)
    for x in (240,252,262,278,290,300,405):line(x,277,x,292,.2)
    for y in (282,287):line(230,y,300,y,.18)
    line(405,283,415,283)
    for x,t in zip((235,246,257,270,284,295),('Изм.','Кол. уч.','Лист','№ док.','Подп.','Дата')):
        txt(x,289.45,t,2.4)
    txt(352.5,284.3,titles[tag],4.6,limit=101)
    txt(410,280,'Лист',2.55);txt(410,287.3,tag,3.8)
    txt(25,294.5,'Base Bureau',2.42,'l',K,'h')
    txt(59,294.5,'ОВ-01   /   Эскиз   /   Ред. 02',2.5,'l',gray)
    txt(405,294.5,'Формат А3',2.55)
    if tag!='1':C.linkRect('Ведомость','p1',(20*mm,0,95*mm,5*mm),relative=0,thickness=0)
def finish():C.showPage()

def front():
    C.bookmarkPage('front');C.addOutlineEntry('Base Bureau','front')
    C.drawImage(str(root/'brand/Base-Bureau.png'),18*mm,235*mm,113*mm,33.9*mm)
    pic('D1',155,20,246,245)
    txt(34,126,'Орех и вишня',14,'l',K,'l')
    txt(34,146,'Гостиная-спальня',7.4,'l',K,'h')
    txt(34,161,'Минск    /    18,97 м²',5.5,'l',gray,'h')
    line(34,238,140,238,.2)
    note(34,247,['Эскизный альбом чертежей     ОВ-01','Вариант 01     /     Редакция 02     /     14.12.2026'],gray,4.05)
    finish()
    begin('1')
    for j,block in enumerate((codes[:12],codes[12:])):
        x=29+193*j
        table(x,12,[17,122,44],['Лист','Наименование','Примечание'],[
            (n,t,'Без масштаба' if n in ('4.2','4.3','4.4') else 'По видам' if n.startswith('18.') and n!='18.3' else '1 : 40' if n=='15' else '1 : 25' if n not in ('1','18.3') else '') for n,t in block],
            'Ведомость чертежей основного комплекта',9.2,4.1,(1,))
        for k,(n,_) in enumerate(block):
            y=21+(k+1)*9.2
            C.linkRect(n,'p'+n,(x*mm,(297-y-9.2)*mm,(x+183)*mm,(297-y)*mm),relative=0,thickness=0)
    txt(30,165,'Общие указания',5.4,'l')
    note(30,178,['1. Помещение 3430 × 5530 мм, высота 2640 мм. Размеры заданы для учебного проекта.',
        '2. За отметку 0,000 принят чистый пол. Линейные размеры в мм. Высотные отметки в м.',
        '3. Марки листов соответствуют разделам альбома «Авиационная». Показана одна комната.',
        '4. Виды без масштаба поясняют объём. Скрытые для обзора стены остаются на плане.',
        '5. Печатать на А3 без подгонки. Внизу дан контрольный отрезок длиной 100 мм.'],K,3.9)
    line(31,225,131,225,.32)
    for j in range(11):line(31+10*j,222,31+10*j,226,.21)
    txt(81,231,'100 мм',3.65)
    note(30,253,['До заказа мебели и монтажа требуются обмер, подбор изделий, проверка механизмов,','креплений и инженерных решений профильными специалистами.'],red,3.9)
    table(222,146,[100,83],['Показатель','Значение'],[['Проект','Орех и вишня'],['Город','Минск'],['Разработал','Base Bureau'],['Стадия','Учебный эскиз'],['Количество листов без обложки',len(codes)],['Дата выпуска','14.12.2026']],'Сведения о проекте',8.4,4.1)
    note(223,230,['Нажмите на строку ведомости для перехода к листу.','Для возврата нажмите на название бюро под рамкой.'],gray)
    finish()

# SVG, полученные через Bonsai. Учитываем реальный viewBox с округлением пикселей.
def native(key,allowed=None,weight=.15,color=K):
    filename,den,measure=V[key]
    assert den==scale
    src=D/'build/drawings/cache'/(Path(filename).stem+'-linework.svg')
    svg=ET.parse(src).getroot()
    sw,sh=map(float,svg.get('viewBox').split()[-2:])
    isp=key=='Plan'
    w=(W if key in ['Plan','B','D'] else L)
    bx=ox-(sw-w/den)*.5
    by=oy-sh*.5-(2520 if isp else H*.5)/den
    for group in svg.findall('.//{*}g'):
        nm=group.get('{http://www.ifcopenshell.org/ns}name','').split(' • ')[0]
        if not nm or (allowed is not None and nm not in allowed):continue
        for shape in group.findall('{*}path'):
            data=shape.get('d','')
            for path in data.split('M')[1:]:
                coords=[float(v) for v in re.findall(r'[-+]?(?:\d*\.)?\d+(?:e[+-]?\d+)?',path,re.I)]
                for i in range(2,len(coords),2):
                    a,z,r,t=coords[i-2:i+2]
                    line(bx+a,by+z,bx+r,by+t,weight,color)
def roomtable():
    table(276,5,[18,76,45],['Номер','Помещение','Площадь, м²'],[['1','Гостиная-спальня',area]],'Спецификация помещений',7.3,3.75,(1,))
def shell(plain=False):
    for a in (-100,W):R(a,0,100,L,'#777777',K,.32)
    for x,z,w in [(-100,0,2480),(3280,0,250),(-100,L,680),(2850,L,680)]:
        R(x,z if z else -100,w,100,'#777777',K,.32)
    for x in [580,1322,2794]:R(x,L,56,85,white,K,.24)
    for x,r in [(636,1322),(1378,2794)]:
        for dy in [10,32,55,78]:L0(x,L+dy,r,L+dy,.14)
    R(550,5350,2330,180,'#f8f8f8','#777777')
    if plain:
        R(1015,5375,1400,150,white,gray)
        for i in range(1025,2410,55):L0(i,5375,i,5525,.14,gray)
    for x in [2380,3250]:R(x,-100,30,100,white,K,.2)
    L0(3250,-30,3250,-870,.44)
    for j in range(0,90,3):
        p=lambda a:(X(3250-840*math.cos(math.radians(a))),Y(-30-840*math.sin(math.radians(a))))
        line(*p(j),*p(j+3),.12,gray)
def dims(full=True):
    dim(Y(L),Y(0),X(0)-4,X(0)-18,True)
    chain([X(a) for a in (0,580,2850,W)],Y(L)-4,Y(L)-10)
    dim(X(0),X(W),Y(L)-4,Y(L)-17)
    if full:chain([X(a) for a in (0,2380,3280,W)],Y(0),Y(0)-8)
def pbase(t,ttl,x=70,withdims=True):
    begin(t);view(x,256,25)
    txt(X(W/2),10.2,ttl+'  (1 : 25)',5.7)
    shell(True)
    if withdims:dims()
def badge():
    x,y=X(1715),Y(3140)
    dot(x,y,3.85,white,K,.21);txt(x,y,'1',3.6)
    txt(x,y+7,area+' м²',4.35);line(x-8,y+10,x+8,y+10,.24)
    txt(x,y+15,'Н = 2640',3.4)
def obmer():
    pbase('2','План обмерный')
    native('Plan',{'ОК','Р1'},.14)
    DX(1015,2415,5375,5120)
    badge()
    table(252,5,[19,79,34,31],['№','Наименование','Площадь, м²','Высота, мм'],[['1','Гостиная-спальня',area,'2640']],
          'Экспликация помещений. Обмерный план',7.6,3.7,(1,))
    table(252,35,[65,33,33,32],['Элемент','Ширина','Высота','Низ'],[['Окно','2270','1600','760'],['Проём двери','900','2100','0'],['Радиатор','1400','560','110']],height=6.9,sz=3.5)
    txt(330,79,'3D-вид. Обмер',5.7)
    pic('02',236,88,173,149)
    note(234,250,['1. Габариты приняты по учебному заданию. Обмер на объекте не проводился.',
        '2. Диагональ по расчёту 6507 мм. Толщину стен уточнить по месту.',
        '3. Дверь открывается в коридор. Расчётный просвет коробки 840 мм.'],red)
    finish()
    pbase('3','План монтируемых панелей')
    for j,part in enumerate(G['П3']):
        x,y,z,w,d,h=part[:6];R(x,y,w,d,'#438bc6',blue,.22)
        L0(x+42,y+d/2,360,y+d/2,.16,blue)
        txt(X(395),Y(y+d/2),'ПН-'+str(j+1),3.7,'l',blue)
    chain([Y(y) for y in [L,5197,2700,0]],X(0)-4,X(0)-10,True,blue)
    badge()
    table(248,5,[35,31,34,32,35],['Марка','Кол., шт.','Ширина','Высота','Толщина'],[['ПН-1…ПН-4','4','622','2640','42']],'Ведомость стеновых панелей',8,3.8)
    txt(329,58,'3D-вид. Монтаж панелей',5.7)
    pic('03',237,68,170,152)
    note(239,234,['1. Стены и проёмы сохраняются. Демонтаж перегородок не предусмотрен.',
      '2. Синим показана облицовка за диваном. Длина с тремя швами по 3 мм',
      '    составляет 4 × 622 + 3 × 3 = 2497 мм.',
      '3. До заказа сверить крепление полок и выводы подсветки с изготовителем.'],K,3.9)
    finish()

def furniture(g=G,ghost=False):
    c='#a7a7a7' if ghost else brown
    f='#f7f7f7' if ghost else sand
    def shape(x,y,w,d,r=0,clr=None):
        R(x,y,w,d,clr or f,c,.16,r)
    shape(0,0,2340,650)
    for x,w in [(20,738),(780,758),(1560,760)]:
        shape(x,16,w,540,0,'#faf8f3' if not ghost else white)
        if x==20:
            for j in range(3):L0(x+26,70+165*j,x+w-26,70+165*j,.12,c)
        else:
            L0(x,270,x+w,270,.14,c)
            for i in range(7):L0(x+78+i*99,68,x+115+i*99,506,.15,c)
    for j in (0,1,2):shape(20+756*j,630 if j==1 else 600,788,20)
    shape(0,1480,700,1200)
    if not ghost:
        shape(90,1830,40,580);shape(140,2030,80,209)
        shape(395,1900,146,388,9,white)
        for i in range(4):L0(427+i*27,1920,427+i*27,2266,.1,c)
        shape(440,2370,92,57,24,white)
    cx,cy=bounds(g,'М3')[:2]
    shape(cx,cy,600,600,130)
    shape(cx+492,cy+18,108,564,49)
    for y in (cy+10,cy+510):shape(cx+105,y,344,80,34)
    for j,(x,y,z,w,d,h,k,r) in enumerate(g['М4']):
        if j<3 or g is G:shape(x,y,w,d,52)
    if g is N:
        shape(200,3000,2000,1800,58,white)
        for y in [3110,3930]:shape(241,y,428,760,58)
        shape(730,3000,1470,1800,58);shape(1680,3000,420,1800,15,'#ccbba9')
        txt(X(1280),Y(3900),'1800 × 2000',4)
    shape(3280,3100,150,1600)
    shape(3335,3215,58,1370,0,c)
    if g is G:
        dot(X(1780),Y(3900),250/scale,f,c)
        dot(X(1780),Y(3900),236/scale,None,c,.12)
    else:
        C.saveState();C.setDash([2*mm,1*mm])
        C.setLineWidth(.2*mm);C.circle(X(350)*mm,(297-Y(1750))*mm,250/scale*mm);C.restoreState()
    for x0 in [20,2870]:
        for j in range(44):
            y1=5270+math.sin(j*math.pi/4)*51;y2=5270+math.sin((j+1)*math.pi/4)*51
            L0(x0+j*12,y1,x0+(j+1)*12,y2,.15,c)
def layout(n=False):
    g=N if n else G
    begin('4.1' if n else '4')
    view(91,256,25)
    txt(X(W/2),10.2,('Спальное место' if n else 'План расположения мебели')+'  (1 : 25)',5.7)
    R(0,0,W,L,'#f1f0ee',None)
    shell(True);furniture(g)
    if not n:native('Plan',{'М5','М6','М7'},.12,brown)
    dims(False);roomtable()
    for a,z in zip(chain_y,chain_y[1:]):
        if z-a>50:DY(a,z,-100,-245)
    lead(X(0)-9.8,Y(2690),X(0)-25,Y(2690)+9,'20',K,False,3.8)
    DX(0,2340,0,-260)
    for x,y,r,t,label in [(1530,180,302,231,'Встроенный шкаф М1'),(390,1810,302,205,'Столик М5 под столом' if n else 'Рабочий стол М2'),
          (1000,2230,302,175,'Стул М3'),(3390,4420,302,69,'Телевизор М7'),(3310,3400,302,125,'Полка М6'),(1300,5420,302,46,'Радиатор под окном')]:
        lead(X(x),Y(y),r,t,label,brown,True,4.0)
    lead(X(450),Y(4600),53,63,'Диван М4',brown,False,4.0)
    if not n:
        lead(X(1780),Y(4100),302,92,'Столик М5',brown,True,4.0)
        DX(1110,1530,3900,3900);DX(2030,3280,3900,3900)
    else:DX(2200,3280,3900,3900)
    DY(655,1480,370,370)
    DX(2380,3280,470,470)
    note(277,250,(['1. Столик под столом показан штриховой линией.','2. До полки в раскрытом положении 1080 мм.','3. Ход механизма уточнить по паспорту дивана.'] if n else
        ['1. От шкафа до стола 830 мм, от ручки 825 мм.','2. Зазор между столом и диваном 20 мм.','3. Размер 900 у входа дан до вычета коробки и полотна.']),red,3.7)
    finish()
def isos():
    for key,tag in [('D','4.2'),('N','4.3')]:
        begin(tag);pic(key+'1',26,55,216,213);pic(key+'2',228,12,181,187)
        txt(130,271,'К рабочему месту и шкафу',4.3)
        txt(320,196,'К окну и телевизору',4.3)
        note(250,229,(['Диван сложен. Столик расположен перед сиденьем.',
             'Между краем столика и полкой под телевизором 1250 мм.'] if key=='D' else
             ['Спальное место 1800 × 2000 мм. Подход со стороны ног.',
              'Перед раскрытием столик убирают под рабочий стол.'])+
             ['Ближние стены и часть обстановки скрыты для обзора.'],gray,3.7)
        finish()
    begin('4.4')
    pic('Open',25,20,211,217);pic('Closet',239,17,85,134);pic('Work',325,17,83,134)
    txt(129,232,'Шкаф и рабочая зона со стороны окна',4.75)
    txt(281,153,'М1. Внутренние секции',3.9);txt(366,153,'М2. Рабочее место',3.9)
    note(247,188,['На общем виде фасады шкафа условно сняты.',
        'Наполнение и размеры секций показаны на листе 18.1.',
        'Чертёж стола и настенной полки приведён на листе 18.2.'],gray,3.9)
    finish()
def material():
    pbase('5','План чистовой отделки пола')
    R(0,0,W,L,'#b49576',K)
    C.saveState()
    cp=C.beginPath();cp.rect(X(0)*mm,(297-Y(0))*mm,W/scale*mm,L/scale*mm)
    C.clipPath(cp,stroke=0)
    for j in range(-1,11):
        for i in range(-14,15):
            u,v=600*j+120*i,600*j-120*i
            for x,y,w,h in ((u,v,600,120),(u+600,v,120,600)):
                def tr(a,b):return (1715+(a-b)/2**.5,(a+b)/2**.5)
                for a,b,r,t in [(x,y,x+w,y),(x,y,x,y+h)]:
                    L0(*tr(a,b),*tr(r,t),.12,'#694d37')
    C.restoreState()
    L0(1715,0,1715,L,.3,white,[4,1,1,1])
    DX(0,1715,4900,4900);DX(1715,W,4900,4900)
    txt(X(1715),Y(3050),'П-1    /    18,97 м²',4.1,bg=white)
    roomtable()
    table(249,49,[30,94,42],['Марка','Покрытие','Площадь, м²'],[['П-1','Ламинированный пол, ёлка',area]],'Ведомость покрытия пола',8,3.9,(1,))
    note(246,219,['1. Рисунок направлен к центру окна. Угол к оси 45°.',
         '2. Площадь дана по всему контуру без запаса на подрезку.',
         '3. Плашки 120 × 600 показаны условно. Раскладку и устройство пола',
         '    у шкафа проверить по инструкции выбранного производителя.',
         '4. Ламинат предложен как бюджетная замена паркета.'],K,3.83)
    finish()
    pbase('6','План примыканий пола')
    for x,y,w,h in [(0,0,2340,650),(0,2700,42,2497)]:R(x,y,w,h,light,K)
    for x,a,b in [(0,650,2700),(W,0,L)]:L0(x,a,x,b,.88,red)
    L0(2380,0,3280,0,.92,blue)
    DY(650,2700,0,342,red);txt(X(W/2),Y(3070),'Подогрев пола не предусмотрен',4.05)
    roomtable()
    table(257,49,[28,91,39],['Код','Позиция','Длина, м'],[['ПЛ-1','Плинтус 75 × 15','7,58'],['У-1','Стык в дверном проёме','0,90']],'Ведомость примыканий',8,3.85,(1,))
    for j,(c,n) in enumerate([(red,'Участки плинтуса ПЛ-1'),(blue,'Стык покрытия У-1')]):
        line(268,111+j*10,290,111+j*10,.82,c);txt(295,111+j*10,n,3.9,'l')
    note(244,215,['1. На стене со столом 2050 мм, на стене с ТВ 5530 мм.',
             '2. В зоне шкафа, за панелями и у окна плинтус не учтён.',
             '3. Место стыка уточнить по закрытому дверному полотну.',
             '4. Состав основания и уровень пола в коридоре не определены.'])
    finish()
    pbase('7','План чистовой отделки стен')
    for x,y,r,t in [(0,0,0,2700),(0,5197,0,L),(0,L,580,L),(2850,L,W,L),(W,0,W,L),(0,0,2380,0),(3280,0,W,0)]:
        L0(x,y,r,t,1.12,blue)
    for x,y,z,w,d,*_ in G['П3']:R(x,y,w,d,'#9b523a',red)
    chain([Y(y) for y in (L,5197,2700,0)],X(0)-4,X(0)-10,True)
    lead(X(32),Y(3950),X(1030),Y(3900),'Отд-2',red)
    lead(X(W),Y(1650),X(2300),Y(1600),'Отд-1',blue,False)
    roomtable()
    table(237,49,[29,111,38],['Марка','Покрытие','Площадь, м²'],[['Отд-1','Светлая матовая краска','35,19'],['Отд-2','Панели с декором под орех','6,59']],'Отделка стен',8,3.9,(1,))
    for j,c in enumerate([blue,red]):
        line(247,107+j*10,270,107+j*10,1,c);txt(274,107+j*10,'Отд-'+str(j+1),3.9,'l')
    note(239,215,['1. За вычетом окна и двери площадь стен 41,79 м². Площади округлены отдельно.',
             '2. В облицовку включены швы. Чистая площадь четырёх панелей 6,57 м².',
             '3. Откосы не учтены. ЛДСП или МДФ под орех выбрать по образцу.',
             '4. За шкафом учтена окраска. Монтаж панелей см. на листе 3.'])
    finish()
    pbase('8','План чистовой отделки потолка')
    R(0,0,W,L,'#eff2f4',K)
    for i in range(-5600,3500,210):
        a=max(0,-i);z=min(L,W-i)
        if a<z:L0(i+a,a,i+z,z,.11,'#abb8c0')
    R(0,0,2340,650,'#e1d7c8',K)
    R(0,L-320,W,110,'#dfaf91',K)
    L0(0,L-265,W,L-265,.19,red,[3,1])
    DY(L-265,L,2220,2220,red)
    txt(X(1715),Y(3150),'Пт-1     +2,640',4.25,bg=white)
    roomtable()
    table(237,49,[28,91,23,36],['Код','Элемент','Ед.','Кол.'],[['Пт-1','Окраска потолка','м²',area],['К-1','Карниз для штор','м','3,43']],'Ведомость потолка',8,3.9,(1,))
    note(242,213,['1. Отметка чистого потолка +2,640. Понижение не предусмотрено.',
             '2. Ось карниза принята в 265 мм от стены. Ширина зоны 110 мм.',
             '3. Верхний добор М1 от отметки +2,580 до +2,640.',
             '4. Выводы освещения сверить с листами 10 и 11.'])
    finish()
    pbase('9','План отопления',withdims=False)
    furniture(ghost=True);native('Plan',{'Р1'},.18,blue)
    chain([X(a) for a in [0,1015,2415,W]],Y(L),Y(L)-12,False,blue)
    DY(5100,L,430,430,red)
    roomtable()
    table(256,48,[32,46,46,35],['Марка','Длина','Высота','Низ'],[['Р-1','1400','560','110']],'Существующий радиатор',8,3.85)
    note(253,197,['1. Р-1 сохраняется по центру оконного проёма.',
           '2. От торца дивана до стены 430 мм. До зоны карниза 110 мм.',
           '3. Сторону подключения и доступ к арматуре проверить на объекте.',
           '4. Новые точки водоснабжения и канализации не предусмотрены.'])
    finish()


# Набор механизмов при взгляде на стену. Координата на плане берётся от стены Б.
units=[('Э1','В',350,900,'TT','У входа'),('Э2','А',1660,950,'PPPT','Над столом'),
       ('Э3','А',2350,400,'PPR','Под столом'),('Э4','В',3900,650,'RPP','Телевизор'),
       ('Э5','В',1150,300,'PP','У входа'),('Э6','А',2540,950,'PT','Край стола'),('Э7','А',980,300,'P','У шкафа')]
def centre(k):
    x,y,z,u,v,t=bounds(G,k)
    return (x+u)/2,(y+v)/2,z
for k,side,y,z,parts,_ in units:
    b=bounds(G,k)
    assert (b[1]+b[4])/2==y and (b[2]+b[5])/2==z
    assert len(parts)==len([tag for tag in G if tag.startswith(k+'.')])
def module(x,y,typ,w):
    col={'T':gray,'P':red,'R':blue}[typ]
    rect(x-w*.48,y-w*.48,w*.96,w*.96,white,col,.18,.1*w)
    if typ=='T':line(x-w*.23,y+w*.23,x+w*.23,y-w*.23,.2,col)
    if typ=='R':rect(x-.24*w,y-.15*w,.48*w,.3*w,col,None)
    if typ=='P':
        for s in [-1,1]:dot(x+s*w*.16,y,.068*w,col)
def lighting():
    spots=['С1','С2','С3','С4','С5']
    lamps=spots+['Л1','Л2','Л3']
    rows=[]
    for k in lamps:
        x,y,z=centre(k)
        label='Накладной Ø96' if k in spots[:4] else 'Подвес Ø830' if k=='С5' else 'Лента '+str(round(G[k][0][4]))
        rows.append([k,label,int(x),int(y),int(z)])
    for tag in ['10','11','12','13']:
        pbase(tag,{'10':'Привязка приборов','11':'Управление светом','12':'Электрические точки','13':'Направление видов'}[tag],withdims=False)
        dims(False);roomtable()
        furniture(G,True)
        if tag in ['10','11']:
            for k in lamps:
                x,y,z=centre(k)
                if k in spots:
                    r=(415 if k=='С5' else 48)/scale
                    dot(X(x),Y(y),r,'#fffdf3',K,.32)
                    L0(x-r*scale-65,y,x+r*scale+65,y,.15,K)
                    L0(x,y-r*scale-65,x,y+r*scale+65,.15,K)
                    txt(X(x)+4.8,Y(y)-4.5,k,3.8,c=K,bg=white)
                elif k!='Л2':
                    h=G[k][0][4]
                    L0(x,y-h/2,x,y+h/2,1.3,orange)
                    txt(X(240),Y(y),'Л3' if k=='Л3' else 'Л1, Л2',3.65,'l',orange,bg=white)
        if tag=='10':
            DX(0,1715,5140,4840);DX(1715,W,5140,4840)
            for a,b in zip([0,1170,2400],[1170,2400,W]):DX(a,b,1010,675)
            for a,b in zip([0,1010,2330,3900],[1010,2330,3900,L]):DY(a,b,W+100,W+325)
            table(247,46,[19,53,30,30,36],['Марка','Тип, мм','X, мм','Y, мм','Низ, мм'],rows,'Ведомость осветительных приборов',8,3.8,(1,))
            note(248,156,['1. Начало координат в углу А–Б по чистовым поверхностям.',
                 '2. Ось X направлена вправо, ось Y — к окну. Низ дан от чистого пола.',
                 '3. Л1 и Л2 установлены друг над другом под полками М8.',
                 '4. Л3 крепится под полкой М9. Выводы уточнить по выбранному профилю.'])
            dot(X(0),Y(0),1.0,red)
            for x,y,s in [(350,0,'X'),(0,350,'Y')]:
                L0(0,0,x,y,.35,red);txt(X(x)+2.4,Y(y)-2,s,3.8,c=red,bg=white)
            txt(247,221,'Низ подвеса в эскизе — 2224 мм. Уточнить с выбранной моделью.',3.8,'l',red)
        if tag=='11':
            paths=[([(3430,350),(2820,350),(2820,1010),(2400,1010),(1170,1010),(1170,2330),(2400,2330),(2400,1010)],red),
                   ([(3430,350),(3050,350),(3050,3900),(2130,3900)],blue),
                   ([(0,2540),(645,2540),(645,3350),(116,3350)],'#347856'),
                   ([(0,1660),(450,1660),(450,1840),(116,1840)],'#8d629a')]
            for j,(points,clr) in enumerate(paths):
                for a,b in zip(points,points[1:]):L0(*a,*b,.35,clr,[2,.75])
                x,y=[(1660,1010),(3050,2800),(645,2900),(450,1840)][j]
                txt(X(x),Y(y),'Г'+str(j+1),4.3,c=clr,bg=white)
            table(249,51,[22,43,43,58],['Группа','Клавиша','Марки','Назначение'],
                 [['Г1','Э1, правая','С1–С4','Общий свет'],['Г2','Э1, левая','С5','Подвес'],['Г3','Э6','Л1, Л2','Полки за диваном'],['Г4','Э2','Л3','Подсветка стола']],'Группы управления',8.8,3.85,(3,))
            for j,(_,c) in enumerate(paths):
                line(251,127+j*10,277,127+j*10,.4,c,[2,.75])
                txt(282,127+j*10,['Г1. Общий свет','Г2. Подвес','Г3. Подсветка полок','Г4. Рабочий свет'][j],4.1,'l',c)
            note(250,203,['1. Цветные связи обозначают управление. Трассы кабелей не показаны.',
               '2. Привязка блоков дана на листе 12. Высота указана до центра рамки.',
               '3. Место для обслуживаемых блоков питания предусмотреть при подборе лент.'])
        if tag in ['11','12']:
            for k,side,y,z,parts,label in units:
                if tag=='11' and 'T' not in parts:continue
                l=side=='А';x=X(0 if l else W)
                yy=Y(y);s=1 if l else -1
                rect(x-1,yy-2,2,4,red,None)
                if tag=='12':
                    lead(x,yy,x+s*14,yy+(3 if k=='Э3' else -3),k+'   h '+str(z),red,l,3.65)
                else:txt(x+s*4,yy-3,k,3.7,'l' if l else 'r',red,bg=white)
        if tag=='12':
            for nums,x,xo in [([0,980,1660,2350,2540],-100,-269),([0,350,1150,3900],W+100,W+280)]:
                for a,b in zip(nums,nums[1:]):DY(a,b,x,xo,red)
            table(238,46,[18,20,22,22,46,49],['Блок','Стена','Y, мм','h, мм','Спереди','Назначение'],
                  [[k,side,y,z,'',label] for k,side,y,z,parts,label in units],'Состав блоков при взгляде на стену',11,3.85,(5,))
            for i,(_,_,_,_,parts,_) in enumerate(units):
                for j,p in enumerate(parts):module(343+(j-(len(parts)-1)/2)*7.4,71.5+i*11,p,7)
            for j,(kind,t) in enumerate([('P','Розетка — 11 шт.'),('R','Сетевой порт RJ45 — 2 шт.'),('T','Клавиша — 4 шт.')]):
                module(246,164+j*11,kind,6.6);txt(254,164+j*11,t,4,'l')
            note(239,215,['1. Y измеряется от стены Б. Высота h — до центра блока от чистого пола.',
                     '2. В Э4 слева сетевой порт, справа две розетки. См. вид В на листе 15.',
                     '3. Э6 размещён над краем стола, рядом с диваном.',
                     '4. Состав блоков эскизный. Схемы подключения разрабатывает профильный специалист.'])
        if tag=='13':
            x,y=X(1715),Y(2765)
            for side,u,v in [('А',-1,0),('Б',0,1),('В',1,0),('Г',0,-1)]:
                x1=x+u*24;y1=y+v*24
                line(x+u*6,y+v*6,x1,y1,.34)
                for z in [-2,2]:line(x1,y1,x1-u*5+v*z,y1-v*5+u*z,.4)
                dot(x1+u*7,y1+v*7,4.6,white,K,.28);txt(x1+u*7,y1+v*7,side,4.5)
            dot(x,y,6,white,K,.3);txt(x,y,'15',4.4)
            table(253,53,[25,92,45],['Вид','Стена','Длина, мм'],[['А','Рабочее место, диван','5530'],['Б','Шкаф и дверь','3430'],['В','Телевизор','5530'],['Г','Окно и радиатор','3430']],'Ведомость развёрток',9,4,(1,))
            pic('D2',252,120,151,131)
            note(252,259,['Стрелки показывают направление взгляда из комнаты. Развёртки см. на листе 15.'])
        finish()


def fronts(origin=0,inside=False):
    R(origin,0,2340,H,'#92735e',K,.32)
    R(origin+20,80,2300,2500,'#e5d7c6',K,.23)
    parts=G['М1']
    for i in (list(range(5,18)) if inside else [18,22,20,19,23,21]):
        x,_,z,w,_,h,key,_=parts[i]
        fc=K if i in (19,21,23) else gray if i in (15,16,17) else '#e4dfd4' if key=='stone' else '#957862'
        R(origin+2340-x-w,z,w,h,fc,K,.17)
def sockets(side,dx=0):
    for k,s,y,z,parts,label in units:
        if s!=side:continue
        pos=(y if side=='А' else L-y)-dx
        if not (0<=pos<=L):continue
        for j,t in enumerate(parts):
            module(X(pos+71*(j-(len(parts)-1)*.5)),Y(z),t,71/scale)
def computer(x):
    R(x+210,750,182,12,K,K)
    R(x+270,762,47,114,K,K)
    R(x,875,580,382,'#51575a',K,.32,9)
    R(x+70,750,388,14,gray,K)
def volumes(shift=0):
    R(1480-shift,718,1200,32,wal)
    R(1480-shift,1600,1200,32,wal)
    L0(1510-shift,1596,2650-shift,1596,.35,orange)
    for i in range(5):R(1512-shift+i*40,1632,38,172+17*(i%4),[sand,wal,'#aba293','#565b65'][i%4],K,.1)
    computer(1830-shift)
def elevations():
    begin('15')
    for key,tag,x,y,w,title in [('A','А',57,110,L,'Рабочее место и диван'),('B','Б',265,110,W,'Вход и шкаф'),
                                ('C','В',57,234,L,'Телевизор'),('D','Г',265,234,W,'Окно')]:
        view(x,y,40)
        R(0,0,w,H,'#eeece7',K,.38)
        R(0,H,w,70,'#666662',K,.24)
        R(0,-70,w,70,'#b4a694',K,.17)
        if key=='A':
            R(0,0,650,H,'#967763')
            for i in range(4):R(2700+625*i,0,622,H,'#977a64',K,.17)
            for i in range(2):
                z=1489+510*i
                R(2770,z,2260,38,'#644535')
                L0(2800,z-4,5000,z-4,.33,orange)
                for j in range(8 if i==0 else 6):
                    R(3080+i*1060+40*j,z+38,38,172+17*(j%4),[sand,wal,'#aba293','#565b65'][j%4],K,.1)
            R(2700,20,2400,820,'#a45242',K,.15,18)
            for u in (2700,4800):R(u,20,300,615,'#b66651',K,.16,15)
            for u in (3000,3900):R(u,18,900,427,'#ab5240',K,.17,18)
            R(3040,445,391,302,'#c7bca9',K,.13,93)
            volumes()
            native('A',{'П3','М1','М2','М8','М9','М4'},.125)
            sockets('А')
            DY(0,950,1517,1325,red)
            DY(0,400,2245,2060,red)
            DY(0,1489,5030,5650,red)
            DY(1489,1999,5030,5650,red)
            DY(0,2640,0,-330)
            for u,v in [(0,650),(650,1480),(1480,2680),(2700,5197),(5197,L)]:DX(u,v,H,H+362)
            lead(X(2690),Y(H+360),X(3000),Y(H+574),'20',K)
            DX(0,w,H+360,H+790)
        if key=='B':
            R(110,0,980,2140,'#9b7d68',K,.21)
            R(150,0,900,2100,'#5d4d40',K)
            R(180,10,840,2060,'#94735e',K)
            R(840,990,130,18,K)
            fronts(1090)
            native(key,{'М1','Д1'},.135)
            DX(0,1090,H,H+362);DX(1090,W,H,H+362);DX(0,W,H+362,H+790)
            DY(0,2100,150,-330);DY(0,2640,W,W+320)
            lead(X(1090),Y(1680),X(2020),Y(2010),'Стык с наличником',K,True,3.35)
        if key=='C':
            R(830,466,1600,45,wal,K,.2)
            R(945,831,1370,790,'#52595c',K,.27)
            R(959,845,1342,762,'#4e5357',K,.12)
            native('C',{'М6','М7'},.15)
            sockets('В')
            DY(0,2640,0,-330)
            for z,k,c in [(650,1630,870),(300,4380,4020),(900,5180,4840)]:DY(0,z,k-(106 if k==1630 else 71),c,red)
            for u,v in [(0,830),(830,2430),(2430,L)]:DX(u,v,H,H+362)
            DX(0,L,H+362,H+790)
            lead(X(1736),Y(650),X(3000),Y(650),'Э4   RJ45 + 2 розетки',red)
            DY(0,831,2315,2670)
            DY(831,1621,945,600)
        if key=='D':
            R(580,760,2270,1600,'#c5d5dc',K,.2)
            for a,_,z,u,_,h,k,_ in G['ОК']:
                if k=='white':R(a,z,u,h,white,K,.14)
            R(550,720,2330,40,white,K,.14)
            R(1015,110,1400,560,white,K,.22)
            for j in range(1025,2410,55):R(j,128,24,514,'#efefe9',gray,.1)
            native(key,{'ОК','Р1'},.13)
            for start in [15,2860]:
                for j in range(9):R(start+61*j,25,60,2588,'#ccc1b1' if j%2 else '#e4ddce',gray,.12,22)
            R(0,2614,W,26,gray)
            for a,b in [(0,580),(580,2850),(2850,W)]:DX(a,b,H,H+362)
            DX(0,W,H+362,H+790)
            DY(0,760,580,-330);DY(760,2360,580,-330);DY(2360,H,580,-330)
            DY(0,H,W,W+320)
        txt(X(w/2),y+9,'1–'+tag+'    '+title+'    (1 : 40)',4.35)
    note(36,267,['Условные обозначения и состав электрических блоков см. на листе 12.',
            'Для читаемости скрыты столик, стул и приборы потолочного освещения.'],gray,3.75)
    finish()

def joinery():
    begin('18.1')
    for x,inside in [(47,False),(165,True)]:
        view(x,199,25);fronts(inside=inside)
        DX(0,2340,H,H+425);DY(0,H,0,-270)
        if inside:
            for a,b in [(20,780),(802,1560),(1582,2320)]:DX(a,b,H,H+205)
            for a,b in [(0,420),(420,760),(760,1100),(1100,1440),(1440,1780),(1780,2060),(2060,2640)]:DY(a,b,2340,2540)
            DY(0,960,1100,980);DY(960,1930,1100,980)
            DY(0,1930,420,290)
        else:
            DX(20,808,86,-203);DX(1532,2320,86,-203)
            DY(86,2574,2340,2540)
            lead(X(1200),Y(2110),X(1510),Y(2290),'788',K)
            lead(X(1200),Y(40),X(1370),Y(-220),'80',K)
        txt(X(1170),222,'Внутреннее наполнение  (1 : 25)' if inside else 'Фасады  (1 : 25)',4.9)
    view(47,54,25)
    R(0,0,2340,650,sand)
    for x,w in [(20,760),(802,758),(1582,738)]:R(x,94,w,540,white)
    for x,y in [(20,30),(1532,30),(776,0)]:R(x,y,788,20,wal)
    DY(0,650,0,-270);DX(0,2340,650,845)
    txt(X(1170),61,'План  (1 : 25)',4.8)
    note(164,29,['М1   /   Шкаф до потолка','Три раздвижных полотна 788 × 2488 мм.',
             'Размеры секций даны в свету с учётом боковин и стоек.',
             'Фасады показаны со стороны комнаты.'],K,3.9)
    pic('Closet',279,33,125,179)
    txt(341,222,'Общий вид',4.8)
    note(38,244,['1. Габариты корпуса 2340 × 650 × 2640 мм. Ручки выступают за плоскость шкафа до 5 мм.',
                  '2. До дверного проёма 40 мм, по модели место занимает наличник. Проверить зазор и добор при обмере.',
                  '3. Высоты полок указаны до низа. До изготовления согласовать систему направляющих, ход фасадов и доступ к секциям.',
                  '4. Верхняя планка 60 мм. Узлы крепления и конструкцию цоколя разрабатывает изготовитель.'],K,3.85)
    finish()
    begin('18.2')
    view(48,216,10)
    volumes(1480);sockets('А',1480)
    DX(0,1200,1632,1995)
    DY(0,750,0,-107);DY(750,1600,0,-107);DY(0,1632,0,-185)
    DY(0,400,976,1080,red);DY(750,950,39,-24,red)
    L0(-55,0,1255,0,.4)
    for x,z,t in [(180,950,'Э2'),(870,400,'Э3'),(1060,950,'Э6')]:
        txt(X(x),Y(z+112),t,3.4,c=red,bg=white)
    txt(X(600),228,'Вид спереди  (1 : 10)',4.7)
    view(199,216,10)
    L0(0,0,0,1800,.5);L0(0,0,762,0,.35)
    R(0,718,700,32,wal);R(0,1600,240,32,wal);R(109,1596,14,4,orange)
    R(41,750,172,12,K);R(49,762,39,322,K);R(88,875,40,382,'#525659')
    R(395,750,146,14,gray)
    DX(0,700,718,554);DX(0,240,1632,1820)
    DY(0,718,0,-95);DY(750,1600,240,561)
    lead(X(224),Y(1616),X(337),Y(1710),'32 мм')
    lead(X(616),Y(735),X(677),Y(823),'32 мм')
    txt(X(350),228,'Профиль  (1 : 10)',4.7)
    pic('Desk',282,26,119,189)
    txt(341.5,228,'Общий вид',4.7)
    note(35,247,['1. Столешница М2 — 1200 × 700 × 32 мм. Полка М9 — 1200 × 240 × 32 мм. Снизу показана подсветка Л3.',
                  '2. Над столом два отдельных блока Э2 и Э6. Э3 находится под столом. Состав и привязка приведены на листе 12.',
                  '3. Крепление столешницы условно скрыто. Подобрать опоры после проверки основания и нагрузки.'],K,3.85)
    finish()


def spec():
    begin('18.3')
    items=[
    ('М1','Шкаф до потолка','2340 × 650 × 2640',1,'ЛДСП под орех, светлый центральный фасад','18.1'),
    ('М2','Рабочий стол','1200 × 700 × 32',1,'Готовая столешница, декор под орех','18.2'),
    ('М3','Стул','600 × 600 × 850',1,'Серийный, обивка из светлой рогожки','4.4'),
    ('М4','Диван-кровать','2400 × 1060, верх 840',1,'Вишнёвая ткань, спальное место 1800 × 2000','4 и 4.1'),
    ('М5','Столик','Ø500 × 385',1,'Переносной, ламинированная столешница','4 и 4.1'),
    ('М6','Полка под ТВ','1600 × 150 × 45',1,'Пустотелая полка с декором под орех','15'),
    ('М7','Телевизор','1370 × 58 × 790',1,'Проектный габарит с креплением уточнить','15'),
    ('М8','Полка над диваном','2260 × 240 × 38',2,'Декор под орех, профиль для светодиодной ленты','15'),
    ('М9','Полка над столом','1200 × 240 × 32',1,'Из той же заготовки, что и М2, если позволяет раскрой','18.2')]
    table(29,17,[20,78,79,23,144,31],['Марка','Наименование','Габариты, мм','Кол., шт.','Принцип подбора','Лист'],items,'Ведомость мебели и оборудования',9,4.05,(1,4))
    table(29,138,[20,78,79,23,144,31],['Марка','Наименование','Расчётное количество','Ед.','Описание','Лист'],[
        ('П-1','Ламинат',area,'м²','Дуб, укладка ёлкой. Проверить стоимость подрезки и монтажа','5'),
        ('Отд-1','Краска для стен','35,19','м²','Тёплый белый, матовая. Проверить выкрас рядом с деревом','7'),
        ('Отд-2','Панели','4 шт. по 622 × 2640 мм','компл.','Имитация ореха. Толщина облицовки в сборе 42 мм','3 и 7'),
        ('Пт-1','Потолок',area,'м²','Светлая матовая окраска по подготовленному основанию','8')],'Отделочные материалы без запаса',9,3.98,(1,4))
    note(30,214,['Бюджетная комплектация    /    Беларусь и Россия'],K,4.85)
    note(30,227,['Габариты указаны для подбора. Модели изделий, цены и наличие пока не подтверждены.',
      'Начать с дивана. Сверить путь раскладывания, внешнюю глубину 2150 мм и возможность убрать столик под стол.',
      'Для мебели на заказ запросить раскрой, фурнитуру, доставку и сборку. Для серийных изделий сравнить конечную цену с доставкой в Минск.',
      'Светильники и электрические блоки указаны на листах 10 и 12. Текстиль, декор и компьютер в ведомость не включены.'],K,3.95)
    finish()

if __name__=='__main__':
    front();obmer();layout();layout(True);isos();material();lighting();elevations();joinery();spec()
    assert issued==list(titles)
    C.save()
    (D/'dims.json').write_text(json.dumps(sizes,ensure_ascii=False))
    (D/'codes.json').write_text(json.dumps([('','Обложка')]+codes,ensure_ascii=False))
