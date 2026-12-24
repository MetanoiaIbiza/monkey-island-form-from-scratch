# makes vedra-text.woff2: the letters of the captions out of IM Fell Great Primer (Igino Marini, OFL), with a clearer figure 1 (the old one looks like a capital I). Renamed, as the licence wants it for changed fonts
import sys,os; T=os.path.dirname(os.path.abspath(__file__))
from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.boundsPen import BoundsPen
src=sys.argv[1] if len(sys.argv)>1 else 'IMFeGPrm28P'; out=sys.argv[2] if len(sys.argv)>2 else T+'/vedra-text.woff2'
chars=''.join(sorted(set('abcdefghijklmnopqrstuvwxyz ACEILSTY 0123456789 .,;:!?¡¿…’“”«»–áéíóúñ')))      # all small letters of both languages, the capitals that are used
f=TTFont(f'{T}/fonts/{src}.ttf'); cm=f.getBestCmap(); miss=[c for c in chars if ord(c) not in cm]; print('missing',miss)
o=subset.Options(); o.layout_features=['kern','liga','mark','mkmk','ccmp']; o.hinting=False; o.desubroutinize=True; o.name_IDs=[0,1,2,3,4,5,6,13,14]; o.notdef_outline=True; o.drop_tables+=['DSIG','FFTM','GDEF'] if False else ['DSIG','FFTM']
s=subset.Subsetter(o); s.populate(text=chars); s.subset(f); cm=f.getBestCmap(); gs=f.getGlyphSet(); n=cm[ord('1')]; b=BoundsPen(gs); gs[n].draw(b); x0,y0,x1,y1=b.bounds; print('one',b.bounds,gs[n].width,'upm',f['head'].unitsPerEm)
if 'glyf' in f:      # flag of the 1
    p=TTGlyphPen(gs); u=f['head'].unitsPerEm; w=gs[n].width; h=y1-y0; cx=(x0+x1)/2; st=h*.145/2; hh=h*1.0
    def R(pts): p.moveTo(pts[0]); [p.lineTo(q) for q in pts[1:]]; p.closePath()
    p.moveTo((cx-st,y0+h*.075)); p.lineTo((cx-st*1.02,y0+hh*.80)); p.qCurveTo((cx-st*1.6,y0+hh*.80),(cx-st*4.1,y0+hh*.70)); p.lineTo((cx-st*4.3,y0+hh*.745)); p.qCurveTo((cx-st*1.2,y0+hh*.90),(cx+st*.72,y0+hh*1.03)); p.lineTo((cx+st*1.02,y0+hh*1.0)); p.lineTo((cx+st*.98,y0+h*.075)); p.qCurveTo((cx+st*1.6,y0+h*.045),(cx+st*3.2,y0+h*.04)); p.lineTo((cx+st*3.2,y0)); p.lineTo((cx-st*3.2,y0+h*.006)); p.lineTo((cx-st*3.2,y0+h*.045)); p.qCurveTo((cx-st*1.6,y0+h*.048),(cx-st,y0+h*.075)); p.closePath(); g=p.glyph(); g.recalcBounds(f['glyf']); f['glyf'][n]=g; f['hmtx'][n]=(f['hmtx'][n][0],g.xMin)
for r in f['name'].names:
    if r.nameID in (1,4): r.string='Vedra Text'
    if r.nameID==6: r.string='VedraText-Regular'
    if r.nameID==3: r.string='Vedra Text; changed subset of IM FELL Great Primer Roman'
f.flavor='woff2'; f.save(out); print(out,round(os.path.getsize(out)/1024,1),'KB',len(f.getGlyphOrder()),'glyphs'); f.close()
