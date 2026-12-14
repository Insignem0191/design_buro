"""Extract the visible sheet structure from the owner-supplied Aviation PDF."""
import argparse
import hashlib
import json
import re
from pathlib import Path
import pdfplumber
from pypdf import PdfReader

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('source',type=Path)
parser.add_argument('output',type=Path)
args=parser.parse_args()
factor=25.4/72

def millimetres(value):
    return round(value*factor,3)

def segments(page, first_sheet=False):
    """Select the frame and title-block paths from their position on the sheet."""
    chosen=[]
    for obj in page.lines:
        x,y,u,v=(millimetres(obj[k]) for k in ('x0','y0','x1','y1'))
        border=(abs(x-u)<.08 and v-y>278 and 19<x<416 or
                abs(y-v)<.08 and u-x>390 and 4<y<293)
        stamp=(229.8<=x and u<=415.1 and y>=4.9 and v<(45.2 if first_sheet else 20.2))
        inventory=(first_sheet and 4.9<x and u<20.01 and y>=4.9 and v<=156)
        if border or stamp or inventory:
            chosen.append([x,y,u,v,millimetres(obj['linewidth'])])
    return chosen

source=PdfReader(args.source)
assert not source.is_encrypted
with args.source.open('rb') as f:
    fingerprint=hashlib.file_digest(f,'sha256').hexdigest()
report={'sha256':fingerprint,'source_name':args.source.name,'pages':[]}
report['attachments_count']=sum(1 for _ in source.attachment_list)
report['document_catalog_types']=sorted(str(key) for key in source.root_object.keys())

with pdfplumber.open(args.source) as pdf:
    for index,page in enumerate(pdf.pages):
        w,h=page.width,page.height
        if index==0:
            sheet='00'
        elif index==1:
            block=page.crop((365/420*w,264/297*h,415/420*w,279/297*h)).extract_text() or ''
            assert re.search(r'\b1\b',block),block
            sheet='01'
        else:
            block=page.crop((402/420*w,277/297*h,415/420*w,292.5/297*h)).extract_text() or ''
            match=re.search(r'Лист\s+(\d+(?:\.\d+)?)',block)
            if not match:
                raise ValueError(f'Page {index+1}: stamp {block!r}')
            sheet=match.group(1).zfill(2)
        report['pages'].append({
            'page':index+1,'sheet':sheet,'size_mm':[millimetres(w),millimetres(h)],
            'vector_objects':{key:len(page.objects.get(key,[])) for key in ('line','rect','curve')},
            'raster_placements_mm':[[millimetres(im[k]) for k in ('x0','y0','x1','y1')] for im in page.images],
        })
    report['frame_and_stamp']={'general':segments(pdf.pages[1],True),'standard':segments(pdf.pages[2])}
assert len(report['pages'])==35
assert min(len(v) for v in report['frame_and_stamp'].values())>=15
args.output.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
print(f"{len(report['pages'])} pages, {report['attachments_count']} attachments, {fingerprint}")
