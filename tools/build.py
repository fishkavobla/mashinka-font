"""Generate desktop and web fonts from the checked-in masters."""
from pathlib import Path
import io, json
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import cv2
import pathops
from PIL import ImageFont
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.areaPen import AreaPen
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.transformPen import TransformPen
from fontTools.svgLib.path import parse_path
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString

from lettering import prepare

ROOT = Path(__file__).resolve().parents[1]

WEB = ROOT/'web'
FACES = [
    ('moskva','Moskva 8M','Москва 8М'),
    ('underwood','Underwood 5','Underwood № 5'),
    ('rheinmetall','GS','Rheinmetall GS'),
    ('blick','Blick 5','Blickensderfer № 5'),
    ('mignon','Mignon 3','Mignon № 3'),
    ('bambino','Bambino','Optima Bambino'),
    ('cyrillic','Baby RU','Hermes Baby · Кириллица'),
    ('latin','Baby Latin','Hermes Baby · Латиница'),
    ('sholes','Sholes','Sholes & Glidden'),
    ('simplex','Simplex','Simplex Special 1'),
]
# Extra stroke in hundredths of a mm. Keep the cap line and baseline fixed.
WEIGHT = {'moskva':4, 'latin':3, 'mignon':2, 'blick':1.5, 'rheinmetall':1.5}
EM = 2540  # 12 pt gives 6 font units per 0.01 mm
SUFFIXES = ('','.one','.two','.three')


def sources():
    return {k: json.loads((ROOT/'sources'/f'{k}.json').read_text(encoding='utf-8'))
            for k,_,_ in FACES}


def split_loops(points):
    # Pixel contours can pinch at one vertex. Split touching rings at that
    # vertex and discard collapsed points left after TrueType rounding.
    seen={}
    for i,(pt,flag) in enumerate(points):
        if pt in seen:
            j=seen[pt]
            if i-j==1 or i-j==len(points)-1:
                cut=i if not flag or points[j][1] else j
                yield from split_loops(points[:cut]+points[cut+1:])
            else:
                yield from split_loops(points[:j]+points[i:])
                yield from split_loops(points[j:i])
            return
        seen[pt]=i
    if len(points)>=3:
        yield points


def finish(pen):
    glyph=pen.glyph()
    pts,flags,ends=[],bytearray(),[]
    start=0
    for end in glyph.endPtsOfContours:
        ring=list(zip(glyph.coordinates[start:end+1],glyph.flags[start:end+1]))
        start=end+1
        for part in split_loops(ring):
            if len(part)<12 and all(flag for _,flag in part):
                area=sum(p[0]*q[1]-p[1]*q[0] for (p,_),(q,_) in zip(part,part[1:]+part[:1]))
                if abs(area)<40: continue
            for point,flag in part:
                pts.append(point)
                flags.append(flag)
            ends.append(len(pts)-1)
    glyph.coordinates=GlyphCoordinates(pts)
    glyph.flags=flags
    glyph.endPtsOfContours=ends
    glyph.numberOfContours=len(ends)
    return glyph


def area_of(glyph):
    pen=AreaPen(None)
    glyph.draw(pen,None)
    return -pen.value


def outline(svg, step, weight=0):
    path = pathops.Path()
    parse_path(svg, TransformPen(path.getPen(),(6,0,0,-6,step/2,0)))
    path = pathops.simplify(path,clockwise=True)
    pen = TTGlyphPen(None)
    y_scale, y_off = 1, 0
    if weight:
        x,y,r,b = path.bounds
        w = min(6*weight, .09*min(r-x,b-y))
        edge = pathops.Path(path)
        edge.stroke(w,pathops.LineCap.ROUND_CAP,pathops.LineJoin.MITER_JOIN,2)
        path = pathops.op(path,edge,pathops.PathOp.UNION,clockwise=True)
        _,low,_,high = path.bounds
        y_scale = (b-y)/(high-low)
        y_off = y-low*y_scale
    quad = Cu2QuPen(pen,1)
    path.draw(TransformPen(quad,(1,0,0,y_scale,0,y_off)))
    return finish(pen)


def license_fields(model):
    terms = (ROOT/model['license']).read_text(encoding='utf-8')
    notice = terms.partition('This Font Software is licensed')[0].strip()
    if 'Bitstream Vera Fonts Copyright' in notice:
        notice = '\n'.join(line for line in terms.splitlines()
                           if line.startswith(('Copyright', 'Fonts are', 'Glyphs imported')))
        notice = notice.replace('Bitstream Vera is\n', 'Bitstream Vera is a trademark of Bitstream, Inc.\n')
    return dict(copyright=notice, licenseDescription=terms, licenseInfoURL=model['licenseURL'],
                manufacturer='Mashinka',designer='Ivan Vukolov',vendorURL='https://ivuk.su/mashinka/')


def makefont(family, step, cmap, glyphs, metrics, model):
    fb=FontBuilder(EM,isTTF=True)
    fb.setupGlyphOrder(list(glyphs))
    fb.setupCharacterMap(cmap)
    fb.setupGlyf(glyphs)
    fb.setupHorizontalMetrics({n:(step,getattr(g,'xMin',0)) for n,g in glyphs.items()})
    fb.setupHorizontalHeader(ascent=2470,descent=-880)
    fb.setupNameTable(dict(familyName=family,styleName='Regular',fullName=family,
        uniqueFontIdentifier='1.200;IVUK;'+family.replace(' ',''),
        psName=family.replace(' ','')+'-Regular',version='Version 1.200',
        **license_fields(model)))
    cap,lower=map(round,metrics)
    fb.setupOS2(version=4,sTypoAscender=2470,sTypoDescender=-880,usWinAscent=max(2470,max(g.yMax for g in glyphs.values())),
                usWinDescent=max(880,-min(g.yMin for g in glyphs.values())),fsType=0,fsSelection=0xc0,
                achVendID='IVUK', yStrikeoutSize=110, yStrikeoutPosition=round(lower/2),
                sxHeight=lower, sCapHeight=cap, ySubscriptXSize=1651,ySubscriptYSize=1778,
                ySubscriptYOffset=360,ySuperscriptXSize=1651,ySuperscriptYSize=1778,ySuperscriptYOffset=890)
    fb.font['OS/2'].recalcCodePageRanges(fb.font)
    if ord('H') in cmap:
        fb.font['OS/2'].ulCodePageRange1 |= 1
    fb.setupPost(isFixedPitch=1,underlinePosition=-440,underlineThickness=110)
    fb.font.recalcTimestamp=False
    fb.font['head'].created=3880742400
    fb.font['head'].modified=3880742402
    fb.font['head'].fontRevision=1.2
    return fb.font


def strike(mask,left,top,step,model,ch,variant):
    key=model['key']
    seed=[model['seed'],ord(ch)]
    rng=np.random.default_rng(seed)
    dx,dy,tilt=rng.uniform(-1,1,3)*[model['lateralErrorMm']*100,model['verticalErrorMm']*100,model['tilt']]
    if ch in model['seats']:
        x,y=model['seats'][ch]
        dx,dy=x*100,-y*100
    rng=np.random.default_rng(seed+[variant+1])
    play={'simplex':(6.8,11.8,.0145),'sholes':(4.2,10.9,.003),
          'latin':(3.2,4.25,.003),'cyrillic':(3.2,4.25,.003)}
    jx,jy,jt=rng.uniform(-1,1,3)*play.get(key,(3.25,4,.003))
    dx,dy,tilt=dx+jx,dy+jy,tilt+jt
    h,w=mask.shape
    def noise(scale):
        return cv2.resize(rng.standard_normal((h//scale+2,w//scale+2),dtype=np.float32),(w,h),interpolation=cv2.INTER_CUBIC)
    roller=key in ('blick','bambino','simplex')
    pressure=[1.55,-.25,2.95,.65][variant]+rng.uniform(-.6,.6)
    if key in ('bambino','simplex'):
        pressure=[3.05,1.8,.55,-.7][variant]+rng.uniform(-.2,.2)
    field=mask+pressure+noise(41)*1.45+noise(10)*1.28+noise(4)*(.95 if roller else 1.55)
    dry=noise(5 if roller else 4)+noise(22)*.42
    ink=(field>0)&(dry<=2.16+pressure*.11)
    # Protect the core of thin strokes without filling counters or erasing
    # edge wear. Restrict defects to local pinholes inside heavy stems.
    core=(mask>2.3)&(mask>=cv2.dilate(mask,np.ones((3,3),np.uint8)))
    ink |= (cv2.dilate(core.astype('uint8'),np.ones((4,4),np.uint8))>0)&(mask>1)
    contours,_=cv2.findContours(ink.astype('uint8'),cv2.RETR_LIST,cv2.CHAIN_APPROX_SIMPLE)
    parts=[]
    for c in contours:
        if abs(cv2.contourArea(c))<8: continue
        p=cv2.approxPolyDP(c,1.12,True).reshape(-1,2)
        if len(p)<3: continue
        x,y=p.T
        x=x+left+.5
        y=-y-top-.5
        parts.append(np.column_stack((6*(x+dx-tilt*(y-120)),6*(y+dy+tilt*(x-step/12)))))
    # Move the whole strike back into the type cell. A wide underline may
    # also need horizontal compression. Never truncate a serif at the margin.
    lo=min(p[:,0].min() for p in parts)
    hi=max(p[:,0].max() for p in parts)
    pad=34
    scale=min(1.,(step-2*pad)/(hi-lo))
    offset=max(pad-lo*scale,min(0.,step-pad-hi*scale))
    path=pathops.Path()
    for points in parts:
        points[:,0]=points[:,0]*scale+offset
        p=np.rint(points).astype(int).tolist()
        path.moveTo(*p[0])
        for pt in p[1:]: path.lineTo(*pt)
        path.close()
    pen=TTGlyphPen(None)
    pathops.simplify(path,clockwise=True).draw(pen)
    return finish(pen)


def alternates(font,names,fade):
    groups=[[n+suffix for n in names] for suffix in SUFFIXES]
    fea='languagesystem DFLT dflt; languagesystem latn dflt; languagesystem cyrl dflt;\n'
    for i,group in enumerate(groups):
        fea+=f'@v{i} = [{" ".join(group)}];\n'
        for j in range(2):
            fea+=f'@p{i}{j} = [{" ".join(group[j::2])}];\n'
    fea+='feature calt {\n'
    if fade:
        # Only consecutive strikes of the same type use a drying sequence.
        for i in range(4):
            for prev,base,next_name in zip(groups[i],names,groups[(i+1)%4]):
                if i==3:
                    fea+=f"ignore sub {prev} {base}';\n"
                else:
                    fea+=f"sub {prev} {base}' by {next_name};\n"
    for i in range(4):
        for j in range(2):
            target=(i+1+2*j)%4
            if target:
                fea+=f"sub @p{i}{j} @v0' by @v{target};\n"
    addOpenTypeFeaturesFromString(font,fea+'} calt;')

def build(args):
    face,model=args
    key,short,label=face
    step=round(model['pitchMm']*600)
    chars,aliases=prepare(model)
    glyphs={'.notdef':outline('M-65 0V-190H65V0ZM-49 -16H49V-174H-49Z',step),'space':TTGlyphPen(None).glyph()}
    cmap={32:'space',160:'space',8239:'space'}
    names={}
    for ch,svg in sorted(chars.items()):
        n=f'uni{ord(ch):04X}'
        cmap[ord(ch)]=n
        weight=WEIGHT.get(key,0)
        if key=='moskva' and ch not in model['keys'] and ch.isascii() and ch.isalpha():
            weight=0
        glyphs[n]=outline(svg,step,weight)
        names[n]=ch
    cap,lower=('Н','н') if 'Н' in chars else ('H','x')
    metrics=tuple(glyphs[cmap[ord(c)]].coordinates.calcBounds()[3] for c in (cap,lower))
    recommended=max(12,round(12*1890/metrics[0]))
    info=dict(label=label,license=model['license'],pitchMm=round(model['pitchMm'],5),recommendedPt=recommended,
              characters=''.join(sorted(chars)),added=''.join(sorted(set(chars)-set(model['chars']))))
    info['sample']=('Письмо № 22. Москва, май 1965.\nЕщё одно письмо. Строка за строкой.\nМама мыла раму. оооо аааа 2222' if 'я' in chars else
                    'LETTER NO. 22. MAY 1965.\nTHE QUICK BROWN FOX JUMPS OVER\nTHE LAZY DOG. OOOO AAAA 2222')
    info['sample']=info['sample'].replace('№ ','' if '№' not in chars else '№ ')
    for style in ['Digital','Print']:
        family='Mashinka '+short+' '+style
        info[style.lower()]=family
        if style=='Print':
            out=io.BytesIO()
            font.flavor=None
            font.save(out)
            ft=ImageFont.truetype(io.BytesIO(out.getvalue()),423)
            for name,ch in names.items():
                m,(x,y)=ft.getmask2(ch,anchor='ls')
                a=np.pad(np.asarray(m,dtype='uint8').reshape(m.size[::-1]),20)
                b=(a>127).astype('uint8')
                field=cv2.distanceTransform(b,cv2.DIST_L2,5)-cv2.distanceTransform(1-b,cv2.DIST_L2,5)
                variants=[strike(field,x-20,y-20,step,model,aliases.get(ch,ch),i)
                          for i in range(4)]
                if key in ('bambino','simplex'):
                    variants.sort(key=area_of,reverse=True)
                for suf,g in zip(SUFFIXES,variants):
                    glyphs[name+suf]=g
        font=makefont(family,step,cmap,glyphs,metrics,model)
        if style=='Print': alternates(font,list(names),key in ('bambino','simplex'))
        stem=family.replace(' ','')
        font.save(ROOT/'desktop'/style/(stem+'.ttf'))
        font.flavor='woff2'
        font.save(WEB/(stem+'.woff2'))
    print(label,flush=True)
    return info

if __name__=='__main__':
    cv2.setNumThreads(1)
    data=sources()
    for folder in (WEB,ROOT/'desktop/Digital',ROOT/'desktop/Print'):
        folder.mkdir(parents=True,exist_ok=True)

    with ProcessPoolExecutor(4) as pool:
        families=list(pool.map(build,[(f,data[f[0]]) for f in FACES]))
    (WEB/'families.js').write_text('window.families = '+json.dumps(families,ensure_ascii=False,indent=2)+';\n')
    with (WEB/'fonts.css').open('w') as css:
        for item in families:
            for style in ['digital','print']:
                name=item[style]
                css.write(f"""/* {name} | ../{item['license']} */
@font-face {{
  font-family: '{name}';
  src: url('./{name.replace(' ','')}.woff2') format('woff2');
  font-weight: 400;
  font-style: normal;
  font-display: swap;
}}
""")
