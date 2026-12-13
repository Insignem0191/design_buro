"""Сборка комплекта, независимая проверка PDF и выдача отдельных изображений."""
from pathlib import Path
import os,json,shutil,re,subprocess
from xml.etree import ElementTree as ET
from pypdf import PdfReader
from PIL import Image
from html import escape
from zipfile import ZipFile,ZIP_DEFLATED

D=Path(os.environ['D'])
root=Path(__file__).resolve().parents[1]
pdf=root/'output/pdf/Base-Bureau-A3.pdf'
album=root/'Mobile'
models=root/'Models'
draw=models/'drawings'
for path in [album,draw/'assets']:
    path.mkdir(parents=True,exist_ok=True)
def load(name):
    return json.loads((D/(name+'.json')).read_text())

# Проверить формат, переходы и длину векторов на листе независимо от подписей.
doc=PdfReader(str(pdf))
codes=load('codes')
mm=72/25.4
assert len(codes)==len(doc.pages)==len(doc.outline)==22
assert sum(len(p.get('/Annots',[])) for p in doc.pages)==41
for p,(_,name) in zip(doc.pages,codes):
    assert max(abs(p.mediabox.width/mm-420),abs(p.mediabox.height/mm-297))<.001
    assert (name if name!='Обложка' else 'Орех и вишня') in p.extract_text()
def vector(i,x,y,u,v):
    raw=doc.pages[i-1].get_contents().get_data()
    segments=re.findall(rb'([0-9.]+) ([0-9.]+) m\s+([0-9.]+) ([0-9.]+) l',raw)
    assert any(all(abs(float(num)/mm-a)<.002 for num,a in zip(values,(x,297-y,u,297-v))) for values in segments),(i,x,y,u,v)
vector(2,31,225,131,225)
# На размерной линии с каждой стороны выступ 1,6 мм.
vector(3,68.4,17.8,208.8,17.8)
vector(3,52,33.2,52,257.6)
vector(19,55.4,24.25,196.85,24.25)
vector(21,46.4,16.5,169.6,16.5)
sizes=load('dims')
assert all(str(v)==str(t) for _,v,t in sizes)
for i,n in [(5,'1250'),(6,'1080')]:
    labels=doc.pages[i-1].extract_text().splitlines()
    assert n in labels and '20' in labels
assert 'RJ45' in doc.pages[16].extract_text()
quality=load('quality')
assert len(quality)==10 and all(not row['errors'] for row in quality.values())
assert all(w.startswith(('hidden back-to-back faces','asset lowest point')) for r in quality.values() for w in r['warnings'])

# Копии с относительными ссылками IFC, без служебного кэша построения видов.
for src in [D/'BB-01.blend',D/'build/BB-01.ifc',D/'build/BB-01-Night.ifc']:
    shutil.copyfile(src,models/src.name)
style="""
/* Base Bureau. Изменения 14.12.2026. Читаемость контуров при печати с листа. */
.IfcWall.cut, .IfcSlab.cut {stroke:#191919;stroke-width:.4;fill:#777;}
.IfcFurniture.projection, .IfcCovering.projection {fill:none;stroke:#675345;stroke-width:.16;}
.IfcWindow.projection, .IfcDoor.projection {stroke:#262626;stroke-width:.2;}
.IfcOutlet.projection, .IfcSwitchingDevice.projection {stroke:#b12923;stroke-width:.2;}
.PredefinedType-DIMENSION {stroke-width:.15;}
tspan.DIMENSION {font-family:"Arial Narrow",Arial,sans-serif;font-size:3.35px;}
"""
def write(path,s):
    path.write_text('\n'.join(line.rstrip() for line in s.strip().splitlines())+'\n')
for src in (D/'build/drawings/assets').iterdir():
    if src.name not in ['default.css','markers.svg','patterns.svg','symbols.svg','shading_styles.json']:continue
    dest=draw/'assets'/src.name
    write(dest,src.read_text()+(style if src.suffix=='.css' else ''))
    if src.suffix=='.svg':ET.parse(dest)
    if src.suffix=='.json':json.loads(dest.read_text())
shutil.copyfile(root.parent/'.agents/skills/bonsai-drawings/LICENSE',draw/'COPYING')
for key,(filename,scale,labels) in load('views').items():
    dest=models/filename
    s=(D/'build'/filename).read_text()
    assert ']]></style>' in s
    write(dest,s.replace(']]></style>',style+']]></style>',1))
    svg=ET.parse(dest).getroot()
    assert svg.get('data-scale')=='1:'+str(scale)
    assert [a.text for a in svg.iter() if a.tag.endswith('tspan')]==labels
    assert 'file:///' not in s and '/Users/' not in s
refs=set(re.findall(r"drawings/assets/[^']+",(models/'BB-01.ifc').read_text()))
assert len(refs)==5 and all((models/a).is_file() for a in refs)

subprocess.run(['pdftoppm','-scale-to','2180','-jpeg','-jpegopt','quality=85,progressive=y,optimize=y',str(pdf),str(album/'BB')],check=True)
cards=[]
files=sorted(album.glob('BB-*.jpg'))
assert len(files)==22
for i,(file,(tag,name)) in enumerate(zip(files,codes),1):
    img=Image.open(file)
    assert file.stem=='BB-%02d'%i and img.format=='JPEG' and img.width==2180 and abs(img.height-1542)<=1
    img.load()
    assert file.stat().st_size<500000
    cards.append(f'<a href="Mobile/{file.name}"><img width="2180" height="{img.height}" src="Mobile/{file.name}" alt="{escape(name)}" loading="lazy"><span>{tag}　{escape(name)}<small>{round(file.stat().st_size/1024)} КБ</small></span></a>')
write(root/'index.html','''<!doctype html>
<html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Base Bureau · Орех и вишня</title>
<style>
*{box-sizing:border-box}body{max-width:1340px;margin:auto;padding:3vw 4%;font:16px/1.45 "Helvetica Neue",Arial,sans-serif;color:#231f1c}
header{font-size:26px;letter-spacing:-.05em;border-bottom:1px solid;padding:0 0 16px}
h1{font-size:clamp(35px,5vw,68px);font-weight:400;line-height:1;letter-spacing:-.045em;margin-bottom:12px}
a{color:inherit;text-underline-offset:3px}nav a{display:inline-block;margin:0 20px 10px 0;color:#833d2e}
main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(345px,100%),1fr));gap:32px 22px;margin:2em 0}
img{width:100%;height:auto;display:block;border:1px solid #d5cfc9}main a{text-decoration:none}a:hover img{border-color:#833d2e}
span{display:flex;justify-content:space-between;margin-top:8px}small,footer{color:#736f69}footer{margin-bottom:20px}
</style><header>Base Bureau</header><h1>Орех и вишня</h1><p>Минск　/　Гостиная-спальня 18,97 м²　/　Учебный проект　/　14.12.2026</p>
<nav><a href="output/pdf/Base-Bureau-A3.pdf">Альбом А3</a><a href="study/index.html">Учебные материалы</a>
<a href="brand/Base-Bureau.svg">Логотип</a><a href="Models/BB-01.blend">Blender</a><a href="Models/BB-01.ifc">IFC · день</a><a href="Models/BB-01-Night.ifc">IFC · ночь</a></nav>
<main>'''+'\n'.join(cards)+'''</main>
<footer>Нажмите на лист, чтобы открыть его отдельно. Размеры условные. Для строительства и заказа мебели необходима рабочая документация.</footer></html>''')
print('OK',len(files),'pages',len(sizes),'dimensions','JPEG up to',max(a.stat().st_size for a in files),'bytes')
if os.environ.get('BB_ZIP'):
    dest=root/'Base-Bureau.zip'
    with ZipFile(dest,'w',compression=ZIP_DEFLATED) as z:
        for folder in ('Models','Mobile','brand','study','scripts','output/pdf'):
            for f in sorted((root/folder).rglob('*')):
                if f.is_file() and not f.name.startswith('.') and '__pycache__' not in f.parts:z.write(f,'BaseBureau/'+str(f.relative_to(root)))
        for f in ('index.html','README.md','Checks.md'):
            z.write(root/f,'BaseBureau/'+f)
        for f in ('Room/References.md','Room/OV-01/README.md','Room/OV-01/Models/Day.ifc','Room/OV-01/Models/Night.ifc'):
            z.write(root.parent/f,f)
    with ZipFile(dest) as z:assert z.testzip() is None
    print(dest,dest.stat().st_size)
