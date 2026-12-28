"""Uso: openmono.py <carpeta con las OpenMono originales>"""
import os,sys,io
sys.stdout.reconfigure(encoding='utf8')
from fontTools.ttLib import TTFont
from fontTools import subset
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.transformPen import TransformPen
P=sys.argv[1].rstrip('/')+'/'; O=os.path.join(os.path.dirname(__file__),'../../sitio/public/fuentes/')
U=list(range(0x20,0x7f))+list(range(0xa0,0x180))+[0x2013,0x2014,0x2018,0x2019,0x201c,0x201d,0x2022,0x2026,0x2192,0x2190,0x2197,0x25b8,0xb5]
def sub(f,o,feats=('*',),uni=U):
    op=subset.Options(); op.flavor='woff2'; op.layout_features=list(feats); op.name_IDs=['*']; op.notdef_outline=True
    s=subset.Subsetter(op); s.populate(unicodes=uni); s.subset(f); f.flavor='woff2'; f.save(o); print(o)
c=TTFont(P+'openmono-cond-500.woff2'); b=TTFont(P+'openmono-brand-500.woff2')
print('cond',c['hmtx']['A'],c['head'].unitsPerEm,'brand',b['hmtx']['A'],b['head'].unitsPerEm,list(b.keys()))
# condensada con acentos: las letras que faltan salen de la 500 a 0,875 de ancho, como el resto
from fontTools.misc.transform import Transform
g=b['glyf']; cm=b.getBestCmap(); gs=b.getGlyphSet(); k=525/600
from fontTools.pens.recordingPen import DecomposingRecordingPen
nuevos={}
for n in b.getGlyphOrder():
    r=DecomposingRecordingPen(gs); gs[n].draw(r); pen=TTGlyphPen(None); r.replay(TransformPen(pen,(k,0,0,1,0,0))); nuevos[n]=pen.glyph()
for n,x in nuevos.items(): g[n]=x; w,l=b['hmtx'][n]; b['hmtx'][n]=(round(w*k),x.xMin if hasattr(x,'xMin') and x.numberOfContours else 0)
for t in ('GDEF','GPOS','GSUB','fpgm','prep','cvt '): 
    if t in b: del b[t]
for r in b['name'].names:
    if r.nameID in (1,4,16): r.string='OpenMono Cond Latin'
    if r.nameID==6: r.string='OpenMonoCondLatin-Medium'
for r in b['name'].names: pass
b['hhea'].advanceWidthMax=525
sub(b,O+'openmono-cond-500.woff2',())
for a in ('kinky-400','kinky-400i','brand-500','brand-700'): sub(TTFont(P+f'openmono-{a}.woff2'),O+f'openmono-{a}.woff2')
sub(TTFont(P+'anton.woff2'),O+'anton.woff2',uni=list(range(0x41,0x5b))+[0x20])
import shutil; shutil.copy(P+'OpenMono-OFL.txt',O); shutil.copy(P+'anton-OFL.txt',O+'Anton-OFL.txt')
import os; print({x:os.path.getsize(O+x) for x in os.listdir(O)})
