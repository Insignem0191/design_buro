"""Check the issued PDF against the model extracts, approved scope and page geometry."""
import hashlib
import json
import math
from pathlib import Path
import re
from PIL import Image, JpegImagePlugin
from pypdf import PdfReader
import pdfplumber

root=Path(__file__).resolve().parents[1]
folder=root/'Technical'
def read(filename):
    return json.loads((folder/filename).read_text())

bounds=read('bounds06.json')['1']
room=read('layout06.json')
test=read('clearance06.json')['states']['day']
ceiling=read('ceiling-and-services.json')
floor=read('floor-faces.json')
assert room['room']['xy']==[[0,0],[3430,0],[3430,5530],[0,5530]]
assert room['room']['z']==[0,2640]
assert round(3430*5530/1e6,2)==18.97
assert round(math.hypot(3430,5530))==6507
assert test['tv_stand_bounds_mm'][0]-test['table_bounds_mm'][0][3]==1100
assert test['ceiling_fixture_xy_mm']==[1780,3800]
assert test['new_light_bbox_mm'][2]==2220
assert test['insert_sum_mm']==11075 and len(test['insert_lengths_mm'])==7
assert len(floor['joints'])==1386 and floor['faces']==626
assert floor['top_z_mm']==0
for a,b in floor['joints']:
    assert all(-.02<=p[0]<=3430.02 and -.02<=p[1]<=5530.02 for p in (a,b))
with (root/'Model/BB-Walnut-R06.blend').open('rb') as f:
    assert hashlib.file_digest(f,'sha256').hexdigest()==floor['scene_sha256']
assert bounds['ОК • подоконник  /  Cube.001'][2:3]==[720]
assert bounds['Р1  /  Radiator.001'][2]==110 and bounds['Р1  /  Radiator.001'][5]==670
assert ceiling['К1 • передний борт  /  Wood_Surface'][4]==5140
assert ceiling['К1 • задний борт  /  Wood_Surface'][1]==5360

target=root/'output/pdf/OV-01-R12-A3.pdf'
pdf=PdfReader(target)
keys=['00','01','02','03','04','04.1','05','06','07','08','09','10','11','12','13','14','15','16']
keys += [f'19.{i}' for i in range(1,8)]
assert len(pdf.pages)==len(pdf.outline)==len(keys)==25
assert len(pdf.pages[1]['/Annots'])==24
links=pdf.pages[1]['/Annots']
actual_links=set()
page_numbers={p.indirect_reference.idnum:i for i,p in enumerate(pdf.pages)}
for ref in links:
    annot=ref.get_object()
    dest=annot['/Dest']
    assert dest[0].idnum in page_numbers
    actual_links.add(page_numbers[dest[0].idnum])
assert actual_links==set(range(1,25))

evidence={
 '02':['3430','5530','6507'],
 '04':['1100','4680'],
 '05':['120 × 600','1 : 10','18,97'],
 '06':['11 075','Скрытый плинтус'],
 '07':['2497'],
 '08':['+2,640','220','68'],
 '09':['1397','110'],
 '10':['1780','3800','+2,220'],
 '12':['Э3','Э4','Э5','Э6','2820','950','850','300'],
 '14':['Э3','Э4','Э5'],
 '15':['1100'],
 '16':['Э6','2270'],
}
visual_hashes=set()
for i,(page,key,dest) in enumerate(zip(pdf.pages,keys,pdf.outline,strict=True)):
    assert dest.title.split()[0]==key and pdf.get_destination_page_number(dest)==i
    assert abs(float(page.mediabox.width)*25.4/72-420)<.01
    assert abs(float(page.mediabox.height)*25.4/72-297)<.01
    body=' '.join(page.extract_text().split())
    assert all(term in body for term in evidence.get(key,())),key
    if key=='05':
        assert not list(page.images)
    if i>=18:
        images=list(page.images)
        assert len(images)==(1 if i<=21 else 2),key
        for obj in images:
            image=obj.image
            assert (image.width>image.height)==(i<=21),key
            digest=hashlib.sha256(image.tobytes()).hexdigest()
            assert digest not in visual_hashes
            visual_hashes.add(digest)

assert len(visual_hashes)==10
with pdfplumber.open(target) as formatted:
    for idx in (15,17):
        page=formatted.pages[idx]
        labels=[g for g in page.extract_words() if g['top']<272/297*page.height
                and re.fullmatch(r'\d{3,4}',g['text'])]
        low=min(g['x0']*25.4/72 for g in labels)
        high=max(g['x1']*25.4/72 for g in labels)
        assert low>30 and high<404,(idx,low,high)
    for idx in range(1,len(keys)):
        for char in formatted.pages[idx].chars:
            assert 0<=char['x0']<=char['x1']<=420*72/25.4+1,keys[idx]
            assert -1<=char['y0']<=char['y1']<=297*72/25.4+1,keys[idx]

for image in (root/'Visuals').glob('*/*.jpg'):
    with Image.open(image) as jpg:
        assert jpg.info.get('icc_profile') and JpegImagePlugin.get_sampling(jpg)==0
        assert all(q==1 for table in jpg.quantization.values() for q in table),image.name
print(f'OK: {len(keys)} sheets, {len(actual_links)} links, {len(visual_hashes)} visuals, {len(floor["joints"])} parquet edges.')
