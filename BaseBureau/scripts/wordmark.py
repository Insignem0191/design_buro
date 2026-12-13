"""Белый фон, наборный знак. Выход SVG с кривыми и PNG для экрана."""
from pathlib import Path
import os,sys,subprocess
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase.ttfonts import TTFont as RLFont
from reportlab.pdfbase import pdfmetrics
from reportlab.lib.colors import HexColor
D=Path(os.environ['D'])
res=Path(__file__).resolve().parents[1]/'brand'
res.mkdir(exist_ok=True)
sys.path.append(os.environ['BB_SITE'])
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
font='/System/Library/Fonts/HelveticaNeue.ttc'
f=TTFont(font,fontNumber=0)
pdfmetrics.registerFont(RLFont('BB',font,subfontIndex=0))
glyphs=f.getGlyphSet()
cmap=f.getBestCmap()
scale=158/f['head'].unitsPerEm
word='Base Bureau'
adv=[glyphs[cmap[ord(c)]].width*scale-3.9 for c in word]
adv[4]+=7
x=(1200-sum(adv)-3.9)/2
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="360" viewBox="0 0 1200 360" role="img"><title>Base Bureau</title><rect width="1200" height="360" fill="white"/><g fill="#20201f">']
page=Canvas(str(D/'wordmark.pdf'),pagesize=(1200,360))
page.setFillColor(HexColor('#20201f'))
page.setFont('BB',158)
for i,c in enumerate(word):
    if c!=' ':
        pen=SVGPathPen(glyphs)
        glyphs[cmap[ord(c)]].draw(pen)
        svg.append(f'<path transform="translate({x:.4f} 236.5) scale({scale} {-scale})" d="{pen.getCommands()}"/>')
        page.drawString(x,123.5,c)
    x+=adv[i]
svg.append('</g></svg>')
(res/'Base-Bureau.svg').write_text('\n'.join(svg)+'\n')
page.showPage();page.save()
subprocess.run(['pdftoppm','-singlefile','-scale-to','2000','-png',str(D/'wordmark.pdf'),str(res/'Base-Bureau')],check=True)
