# the lettering of the title: own drawings (units: 1000 = one em, baseline 0, y up), set with optical spacing. Out: list of shapely polygons per language, all in one frame
# skeleton of the small letters e d r a s: a narrow broken pen letter in the manner of the game's heading face (Pirata One, OFL), redrawn; E, V and the gull accent are new
import sys,os
import re,math,numpy as np
from shapely.geometry import Polygon,MultiPolygon,LineString
from shapely.ops import unary_union
from shapely import affinity
def flat(d,tol=.6):
    """svg path (M L Q C Z, absolute) -> closed rings"""
    tk=re.findall(r'[MLQCZHV]|-?\d+\.?\d*',d); i=0; rings=[]; cur=[]; c='M'; P=(0,0)
    def num(n):
        nonlocal i; v=[float(x) for x in tk[i:i+n]]; i+=n; return v
    while i<len(tk):
        if tk[i].isalpha():
            c=tk[i]; i+=1
            if c=='Z':
                if cur: rings.append(cur); cur=[]
                continue
        if c=='M': P=tuple(num(2)); cur=[P]; c='L'
        elif c=='L': P=tuple(num(2)); cur.append(P)
        elif c=='H': P=(num(1)[0],P[1]); cur.append(P)
        elif c=='V': P=(P[0],num(1)[0]); cur.append(P)
        else:
            k=2 if c=='Q' else 3; q=num(2*k); pts=[P]+[(q[2*j],q[2*j+1]) for j in range(k)]; a=np.array(pts); L=np.abs(np.diff(a,axis=0)).sum(); n=max(3,int(L/7)); t=np.linspace(0,1,n+1)[1:,None]
            b=((1-t)**2*a[0]+2*t*(1-t)*a[1]+t*t*a[2]) if k==2 else ((1-t)**3*a[0]+3*t*(1-t)**2*a[1]+3*t*t*(1-t)*a[2]+t**3*a[3]); cur+= [tuple(x) for x in b]; P=pts[-1]
    if cur: rings.append(cur)
    return rings
def poly(d):
    """even-odd fill of the rings, so counters are simply second rings"""
    g=None
    for r in flat(d):
        p=Polygon(r).buffer(0); g=p if g is None else g.symmetric_difference(p)
    return g
G={}      # name -> (path, left edge, right edge for spacing)
G['E']='''M302 812 C318 776 330 706 354 668 Q370 642 404 638 L404 612 L284 546 Q264 548 246 612 Q226 688 200 692 Q186 692 178 678 L178 444 C214 448 246 456 272 474 L316 524 L356 448 L304 368 C266 392 222 398 178 390 L178 262 C178 162 216 104 290 104 C334 104 376 130 414 184 L428 172 C392 66 306 -12 216 -12 C110 -12 40 82 40 216 L44 420 L38 668 C38 686 150 738 210 766 C252 784 284 802 302 812 Z'''
G['V']='''M-14 712 C22 716 38 744 50 806 C106 796 170 772 192 742 C208 720 206 690 214 650 L300 262 C305 238 315 238 321 262 L396 634 C404 682 390 700 354 706 L354 730 C416 744 474 778 514 826 L528 810 C512 774 516 726 508 690 L474 512 L450 494 L400 228 L374 208 L340 36 L300 78 L258 -48 L206 148 L184 168 L132 420 L108 442 L68 640 C60 672 34 686 -14 688 Z'''
G['e']='''M296 574 Q322 562 348 530 Q388 488 388 454 L384 300 Q382 276 330 250 Q256 214 180 188 Q182 110 246 92 Q282 84 328 88 L332 58 Q166 -10 150 -10 Q114 -10 80 40 Q46 88 46 144 L50 310 L44 472 Q46 486 160 528 Q274 570 296 574 Z M174 462 L176 236 Q260 262 260 342 L262 410 Q262 440 248 460 Q234 480 214 480 Q194 480 174 462 Z'''
G['s']='''M100 214 Q72 214 54 254 Q36 296 36 350 L38 456 Q40 478 144 526 Q250 574 266 574 Q276 572 288 548 Q312 500 334 480 Q346 470 366 470 L366 448 L242 386 Q226 390 206 438 Q190 484 176 484 Q158 482 158 454 L158 344 Q160 306 178 306 Q190 306 238 330 Q292 356 308 356 Q334 354 352 314 Q370 274 370 216 L366 104 Q364 82 250 34 Q138 -12 122 -12 Q112 -8 100 18 Q82 62 64 84 Q50 98 30 100 L30 124 L146 190 Q164 186 184 130 Q206 76 220 76 Q246 78 246 104 L244 216 Q244 262 222 262 Q212 262 158 238 Q112 214 100 214 Z'''
G['d']='''M150 838 C150 838 268 806 306 742 C350 662 388 552 388 458 L384 310 L386 152 Q388 118 410 98 Q422 88 440 84 L440 60 L322 -10 Q298 2 280 24 Q264 44 262 64 Q152 -10 136 -10 Q126 -10 106 8 Q50 58 50 124 L54 310 L48 478 Q48 490 224 552 C196 630 162 700 118 726 C70 752 0 744 -62 700 L-70 716 C-20 800 60 842 150 838 Z M264 110 L262 300 L264 456 Q258 500 240 502 Q212 504 174 478 L176 300 L170 168 Q172 92 222 92 Q244 92 264 110 Z'''
G['r']='''M0 512 L114 576 Q142 566 160 542 Q174 526 176 510 Q256 574 276 574 Q306 572 334 528 Q364 484 364 450 L366 402 L258 338 L240 356 Q242 440 226 452 Q208 466 174 466 L176 300 L172 150 Q174 92 214 82 L216 58 L110 -10 Q86 2 68 26 Q50 48 48 70 L52 240 L48 400 Q48 446 34 466 Q20 488 0 490 Z'''
G['a']='''M374 440 L370 300 L374 158 Q376 120 392 106 Q404 94 424 90 L424 66 L312 -10 Q286 2 268 26 Q250 48 250 66 L124 -10 Q108 -2 70 40 Q38 76 38 122 L40 286 Q42 304 96 328 Q172 362 250 386 Q250 442 222 464 Q190 488 104 488 L104 518 Q258 574 280 574 Q312 572 342 528 Q374 484 374 440 Z M250 116 L248 228 L250 340 Q212 328 186 304 Q160 280 158 222 L158 158 Q160 98 210 98 Q232 98 250 116 Z'''
# the grave accent: a gull that banks over the last letter, high wing left, low wing right; and as a falling drop of ink
G['gull']='''M4 858 C76 876 154 838 190 768 C196 762 202 762 208 768 C262 776 322 742 352 660 C306 694 262 696 226 676 C214 664 204 648 186 636 C166 646 150 670 138 700 C112 764 66 820 4 858 Z'''
G['drop']='''M96 852 C150 806 262 760 262 686 C262 650 236 626 204 626 C168 626 144 652 146 690 C148 744 124 806 96 852 Z'''
# the small line: the same hand, cut for a small size
G['o']='''M292 574 Q318 562 346 528 Q386 486 386 452 L382 286 L386 112 Q384 92 270 38 Q160 -12 142 -12 Q112 -10 78 38 Q46 82 46 116 L50 286 L46 450 Q48 472 160 522 Q274 574 292 574 Z M262 108 L258 286 L262 424 Q262 452 244 466 Q224 480 206 478 Q186 476 172 460 L176 286 L172 142 Q174 110 192 94 Q210 82 228 84 Q248 90 262 108 Z'''
G['c']='''M284 574 Q294 572 306 548 Q330 498 352 482 Q364 474 380 474 L380 450 L262 386 Q246 390 226 438 Q210 480 196 482 Q180 480 176 462 L178 230 Q180 108 246 90 Q282 82 334 88 L338 60 Q166 -10 150 -10 Q114 -10 80 40 Q46 88 46 144 L50 310 L44 472 Q46 486 156 528 Q266 574 284 574 Z'''
G['h']='''M0 742 L112 812 Q150 800 164 772 Q176 750 176 728 L174 506 Q256 574 276 574 Q308 572 338 528 Q374 480 374 438 L370 290 L372 196 Q370 120 332 60 Q300 10 246 -70 L228 -60 Q254 20 250 96 L246 290 L250 420 Q250 446 232 458 Q212 468 174 462 L176 300 L172 150 Q174 92 206 84 L206 58 L110 -10 Q86 2 68 26 Q50 48 48 70 L52 330 L48 640 Q48 690 34 710 Q20 724 0 722 Z'''
G['k']='''M0 742 L112 812 Q150 800 164 772 Q176 750 176 728 L174 500 Q250 574 272 574 Q300 572 328 530 Q354 492 354 456 L354 414 L272 348 Q306 326 322 294 Q334 268 334 230 L334 150 Q336 104 356 92 Q370 84 390 84 L390 58 L274 -10 Q250 2 232 26 Q210 52 210 76 L212 226 Q210 284 174 296 L172 150 Q174 92 198 84 L198 56 L110 -10 Q86 2 68 26 Q50 48 48 70 L52 330 L48 640 Q48 690 34 710 Q20 724 0 722 Z M174 464 Q204 464 220 446 Q234 428 234 392 L230 364 L174 340 Z'''
G['f']='''M56 488 L-10 488 L-10 512 L56 562 L54 650 Q56 694 108 742 Q170 800 236 812 Q248 810 266 778 Q290 734 332 734 L332 710 L226 638 Q206 646 198 680 Q190 706 180 702 Q172 696 172 670 L174 562 L296 562 L258 498 L174 488 L176 300 L170 150 Q172 92 210 82 L212 58 L108 -10 Q84 2 66 26 Q48 48 46 70 L52 300 Z'''
G['T']='''M-22 690 Q-14 772 42 802 Q92 826 164 800 Q252 766 332 792 Q374 806 398 838 L414 828 Q408 742 354 700 Q312 668 254 676 L250 300 L246 150 Q248 92 292 82 L294 58 L184 -10 Q160 2 142 26 Q122 48 122 70 L128 300 L124 690 Q80 706 44 692 Q14 680 -6 650 Z'''
G['R']='''M-6 738 L110 806 Q140 796 160 772 Q172 760 176 746 Q262 806 286 806 Q316 802 348 760 Q382 716 382 676 L380 520 Q378 494 282 436 Q322 420 334 388 Q344 360 344 300 L344 156 Q346 110 366 96 Q382 86 404 86 L404 60 L286 -10 Q260 2 242 28 Q220 54 220 80 L222 290 Q222 372 174 394 L176 270 L172 150 Q174 92 204 82 L204 56 L110 -10 Q86 2 68 26 Q50 48 48 70 L52 330 L48 640 Q48 686 34 706 Q20 718 -6 718 Z M176 688 Q196 704 218 702 Q256 698 258 656 L260 560 Q258 512 176 474 Z'''
G['L']='''M-6 738 L112 806 Q142 796 160 770 Q176 746 176 722 L176 270 Q178 156 228 118 Q260 94 326 96 Q358 98 392 126 L408 114 Q382 30 306 4 Q268 -10 200 -10 Q120 -8 82 50 Q48 100 48 200 L52 420 L48 640 Q48 686 34 706 Q20 718 -6 718 Z'''
# a thin tapered stroke of the pen left and right of the small line
G['rule']='''M0 0 C200 16 520 20 690 12 C716 34 742 34 760 6 C742 -24 716 -24 690 -2 C520 -14 200 -12 0 0 Z'''
def glyph(n): return poly(G[n])
# ---------------- setting
HERE=os.path.dirname(os.path.abspath(__file__))
def font_text(font,text,size,track=0.,kern={}):
    """outlines of a line of type from an open font (for the small line and for sketches)"""
    from fontTools.ttLib import TTFont
    from fontTools.pens.svgPathPen import SVGPathPen
    f=TTFont(f'{HERE}/fonts/{font}.ttf'); gs=f.getGlyphSet(); cm=f.getBestCmap(); k=size/f['head'].unitsPerEm; x=0; out=[]
    for i,ch in enumerate(text):
        g=gs[cm[ord(ch)]]; p=SVGPathPen(gs); g.draw(p); c=p.getCommands(); x+=kern.get(text[i-1:i+1] if i else '',0)*size/1000
        if c: out.append((ch,affinity.translate(affinity.scale(poly(c),k,k,origin=(0,0)),x,0)))
        x+=g.width*k+track*size
    return out
def set_word(names,gaps,y=0.):
    """letters one after the other; gaps = distance in units between the nearest points of neighbours (optical spacing by hand)"""
    out=[]; x=0.
    for i,n in enumerate(names):
        g=glyph(n)
        if i==0: x=-g.bounds[0]
        else:
            prev=out[-1][1]; lo,hi=-600.,3000.          # bisect the shift so that the true distance between both shapes is the wanted gap
            for _ in range(26):
                m=(lo+hi)/2; q=affinity.translate(g,m,y); bad=(q.distance(prev)<gaps[i-1]) or q.centroid.x<prev.centroid.x; lo,hi=(m,hi) if bad else (lo,m)
            x=hi
        out.append((n,affinity.translate(g,x,y)))
    return out
def bbox(L): b=np.array([p.bounds for _,p in L]); return b[:,0].min(),b[:,1].min(),b[:,2].max(),b[:,3].max()
def move(L,dx,dy,s=1.): return [(n,affinity.translate(affinity.scale(p,s,s,origin=(0,0)),dx,dy)) for n,p in L]
SMALL={'en':[('The',(53,47)),('Rock',(51,47,45)),('of',(37,))],'es':[('La',(41,)),('Roca',(51,47,47)),('de',(47,))]}
def small_line(lang,word=205):
    out=[]; x=0
    for w,g in SMALL[lang]: L=set_word(list(w),g); b=bbox(L); L=move(L,x-b[0],0); out+=L; x=bbox(L)[2]+word
    return out
AR=2.          # width : height of the frame
SIZE=.315      # height of the small line against the large one
def layout(lang,size=SIZE,y=934,mx=112,rule=0,top=None):
    '''both words in one frame that is the same for all languages: big letters, small letters, frame (x0,y0,x1,y1)'''
    W=set_word(['E','s','V','e','d','r','a'],[24,112,30,22,34,20]); a=dict(W)['a'].bounds; W.append(('gull',affinity.translate(glyph('gull'),a[0]+52,14))); b=bbox(W); w=b[2]-b[0]
    L=small_line(lang); q=bbox(L); cx=b[0]+w*.5; L=[(n,p.buffer(1.7,join_style=2,mitre_limit=3)) for n,p in move(L,cx-(q[0]+q[2])/2*size,y,size)]      # small sizes need a little more weight
    if rule:
        q=bbox(L); r=glyph('rule'); k=rule/760.; yy=y+.36*size*800
        L+=[('rule',affinity.translate(affinity.scale(r,k,k*1.25,origin=(0,0)),q[0]-70-rule,yy)),('rule',affinity.translate(affinity.scale(r,-k,k*1.25,origin=(0,0)),q[2]+70+rule,yy))]
    fw=w+2*mx; fh=fw/AR; t=y+size*835; mid=(t+b[1])/2; return [p for _,p in W],[p for _,p in L],(b[0]-mx,mid-fh/2,b[2]+mx,mid+fh/2)
