"""Pack the selected Cycles cameras without reframing or altering the light."""
from pathlib import Path
from html import escape
from zipfile import ZipFile, ZIP_STORED
import hashlib
import json
import sys

from PIL import Image, ImageCms

base = Path(__file__).resolve().parents[1]
src = base / 'Local' / 'Rev06' / 'editorial'
dst = base / 'Instagram'
series = {
    'Vertical': [
        ('V02', 'Sofa', 'Диван у окна'),
        ('V01', 'Room', 'От входа к окну'),
        ('V12', 'Walnut', 'Ореховые панели за диваном'),
        ('V04', 'Tables', 'Камень и тёмное дерево'),
        ('V13', 'Ceramics', 'Вазы на открытой полке'),
        ('V05', 'Desk', 'Письменный стол'),
        ('V07', 'Lamp', 'Настольная лампа'),
        ('V03', 'Entry', 'От окна к двери'),
        ('V06', 'TV', 'ТВ-зона'),
        ('V14', 'Console', 'Вишнёвая тумба'),
        ('V08', 'Chandelier', 'Люстра над зоной отдыха'),
        ('V09', 'Treetops', 'Торшер в сумерках'),
        ('V10', 'Evening', 'Вечерняя расстановка'),
    ],
    'Horizontal': [
        ('H01', 'Room', 'Общий вид от входа'),
        ('H15', 'Living', 'Диван и рабочее место'),
        ('H14', 'Window', 'Дневной свет у окна'),
        ('H05', 'Tables', 'Два журнальных столика'),
        ('H12', 'Desk', 'Рабочее место'),
        ('H06', 'Lamp', 'Светильник на столе'),
        ('H03', 'Entry', 'Общий вид от окна'),
        ('H04', 'Art', 'Телевизор и графика'),
        ('H07', 'TV', 'Тумба со стеллажом'),
        ('H08', 'Sculpture', 'Скульптура в вечернем свете'),
        ('H10', 'Evening', 'Спальное место вечером'),
    ],
}

profile = ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB')).tobytes()


def convert():
    outputs = {}
    for folder, photos in series.items():
        (dst / folder).mkdir(parents=True, exist_ok=True)
        for i, (key, name, label) in enumerate(photos, 1):
            file = src / (key + '.png')
            if not file.exists() and '--partial' in sys.argv:
                continue
            out = dst / folder / f'{i:02}-{name}.jpg'
            size = (1080, 1350) if folder == 'Vertical' else (1080, 720)
            with Image.open(file) as im:
                im.load()
                assert im.size == size and im.mode == 'RGB'
                assert im.info['Camera'] == 'IG '+key
                assert int(im.info['cycles.ViewLayer.samples']) == 56
                if not out.exists() or out.stat().st_mtime < file.stat().st_mtime:
                    im.save(out, quality=95, subsampling=0, optimize=True, progressive=True, icc_profile=profile)
            with Image.open(out) as check:
                check.load()
                assert check.size == size and check.info.get('icc_profile') and not check.getexif()
            outputs[key] = {'file': out.relative_to(dst).as_posix(), 'title': label,
                            'sha256': hashlib.sha256(out.read_bytes()).hexdigest()}
    return outputs


def gallery(outputs):
    blocks = []
    for folder, photos in series.items():
        vertical = folder == 'Vertical'
        title = 'Вертикальные' if vertical else 'Горизонтальные'
        height = 1350 if vertical else 720
        figures = []
        for i, (key, name, label) in enumerate(photos, 1):
            url = outputs[key]['file']
            figures.append(f'<figure><a href="{url}"><img width="1080" height="{height}" src="{url}" '
                           f'alt="{escape(label)}" loading="lazy"></a>'
                           f'<figcaption><span>{i:02}</span> {escape(label)}</figcaption></figure>')
        blocks.append(f'<section id="{folder}"><h2>{title} <small>{len(photos)} кадров · 1080 × {height}</small></h2>'
                      f'<div class="grid">{"".join(figures)}</div></section>')
    (dst/'index.html').write_text('''<!doctype html>
<html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Орех и вишня · Base Bureau</title>
<style>
*{box-sizing:border-box}body{max-width:1450px;margin:auto;padding:0 clamp(16px,5vw,76px);font:16px/1.45 Arial,sans-serif;color:#27221f;background:white}
header,footer,nav,h2{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}
header,footer{padding:1.6em 0;border-bottom:1px solid #d6cec9}
nav{gap:1.5em;font-size:14px}a{color:inherit;text-underline-offset:.27em;text-decoration-color:#c5b9ab}a:hover{color:#7a2c30}
h1,h2{font:400 clamp(56px,8.5vw,124px)/1 Georgia,serif;letter-spacing:-.05em;margin:.55em 0}
i{color:#702831}h2{font-size:clamp(34px,4vw,60px);padding-top:.6em;border-top:1px solid #d6cec9}
small,figcaption span{color:#795c50;font:400 13px/1.3 Arial,sans-serif;letter-spacing:.045em}
.grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:36px 2vw}
#Horizontal .grid{grid-template-columns:repeat(2,minmax(0,1fr))}section{margin-bottom:5em}
figure{margin:0}figure a{display:block}img{width:100%;height:auto;display:block;background:#f1eeeb}
figcaption{font-size:15px;margin-top:.7em}figcaption span{display:inline-block;width:2.5em}
footer{border-top:1px solid #d6cec9;border-bottom:none;font-size:14px}
@media(min-width:1000px){
  #Vertical .grid{grid-template-columns:repeat(4,minmax(0,1fr))}
  #Vertical figure:first-child{grid-column:span 2;grid-row:span 2;align-self:start}
}
@media(min-width:681px) and (max-width:999px){#Vertical figure:last-child{grid-column:2}}
@media(min-width:681px){#Horizontal figure:last-child{grid-column:1/-1;width:min(1080px,100%);justify-self:center}}
@media(max-width:680px){.grid,#Horizontal .grid{grid-template-columns:1fr}nav{gap:1em;font-size:13px}h2 small{width:100%}}
</style></head>
<body id="top"><header><b>Base Bureau</b><nav><a href="#Vertical">Вертикальные</a>
<a href="#Horizontal">Горизонтальные</a><a href="output/pdf/Oreh-i-vishnya.pdf">Альбом PDF</a></nav></header>
<h1>Орех <i>и вишня</i></h1>''' + '\n'.join(blocks) + '''
<footer><span>Минск · Гостиная-спальня · 18,97 м²</span><a href="#top">Наверх ↑</a></footer>
</body></html>''', encoding='utf-8')


def assemble(outputs):
    assert len(outputs) == len({row['sha256'] for row in outputs.values()}) == 24
    gallery(outputs)
    with ZipFile(dst/'Instagram.zip', 'w', compression=ZIP_STORED) as z:
        for record in outputs.values():
            z.write(dst/record['file'],record['file'])
    with ZipFile(dst/'Instagram.zip') as z:
        assert len(z.namelist()) == 24 and not z.testzip()
        for row in outputs.values():
            assert hashlib.sha256(z.read(row['file'])).hexdigest() == row['sha256']
    (src.parent/'qa'/'instagram.json').write_text(json.dumps(outputs,ensure_ascii=False,indent=2))


items = convert()
print(len(items), 'JPEG', *items)
if '--partial' not in sys.argv:
    assemble(items)
