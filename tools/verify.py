"""Audit every outline, width, mapping and alternate in both distributions."""
import json
from pathlib import Path
import string


import freetype
import numpy as np
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from build import FACES, SUFFIXES, sources, area_of, license_fields

ROOT = Path(__file__).resolve().parents[1]
ITEMS = json.loads((ROOT/'web/families.js').read_text().split('=',1)[1].strip().rstrip(';'))
RU = 'АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ'
COMMON = '''0123456789-–—.,;:()!?«»“”‘’„…'"'''
SPACE = ' \xa0\u202f'


def shape(engine,text,enabled):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(engine,buf,{'calt':enabled})
    return [g.codepoint for g in buf.glyph_infos], [pos.x_advance for pos in buf.glyph_positions]


def inspect_family(item, model):
    key=model['key']
    chars=item['characters']
    pitch=round(model['pitchMm']*600)
    assert set(model['chars']) <= set(chars)
    assert set(COMMON) <= set(chars)
    if key not in ('latin','sholes','simplex'):
        assert set(RU+RU.lower()) <= set(chars)
    if key not in ('cyrillic','bambino'):
        assert set(string.ascii_letters) <= set(chars)
    assert set(item['sample']) <= set(chars+' \n')
    areas={}
    margin=pitch
    for style in ('digital','print'):
        name=item[style]
        stem=name.replace(' ','')
        desktop=ROOT/'desktop'/style.capitalize()/(stem+'.ttf')
        web=ROOT/'web'/(stem+'.woff2')
        font,other=TTFont(desktop),TTFont(web)
        cmap=font.getBestCmap()
        assert cmap==other.getBestCmap() and font.getGlyphOrder()==other.getGlyphOrder()
        assert font['hmtx'].metrics==other['hmtx'].metrics
        assert font['name'].getDebugName(1)==name==other['name'].getDebugName(1)
        assert font['name'].getDebugName(5)=='Version 1.200'
        metadata=license_fields(model)
        for tag,field in [(0,'copyright'),(9,'designer'),(11,'vendorURL'),
                          (13,'licenseDescription'),(14,'licenseInfoURL')]:
            for f in (font,other):
                assert f['name'].getName(tag,3,1,1033).toUnicode()==metadata[field], (name,tag)
        assert font['OS/2'].fsType==0 and font['OS/2'].yStrikeoutSize>0
        assert font['post'].underlineThickness>0 and font['post'].isFixedPitch
        assert set(map(chr,cmap))==set(chars+SPACE)
        assert set(w for w,_ in font['hmtx'].metrics.values())=={pitch}
        assert font['head'].unitsPerEm==2540
        assert font['hhea'].ascent>=font['head'].yMax and font['hhea'].descent<=font['head'].yMin
        suffixes=SUFFIXES if style=='print' else ('',)
        if style=='print':
            assert font.getTableData('GSUB')==other.getTableData('GSUB')
        engine=hb.Font(hb.Face(desktop.read_bytes()))
        raster=freetype.Face(str(desktop))
        assert len(font.getGlyphOrder())==len(chars)*len(suffixes)+2
        for space in SPACE:
            assert cmap[ord(space)]=='space' and not font['glyf']['space'].numberOfContours
        visible=[]
        for ch in chars:
            base=cmap[ord(ch)]
            ids=[font.getGlyphID(base+suf) for suf in suffixes]
            for enabled in (False,True):
                gids,advances=shape(engine,ch*8,enabled)
                assert set(advances)=={pitch} and len(gids)==8
                assert gids==([ids[0]]*8 if not enabled else gids[:4]*2), (name,ch,gids)
                assert set(gids)==(set(ids) if enabled else {ids[0]}), (name,ch,gids)
            samples=[]
            for suf,gid in zip(suffixes,ids):
                label=base+suf
                glyph=font['glyf'][label]
                ref=other['glyf'][label]
                assert glyph.numberOfContours>0
                assert glyph.coordinates==ref.coordinates and glyph.endPtsOfContours==ref.endPtsOfContours
                assert all((a&1)==(b&1) for a,b in zip(glyph.flags,ref.flags))
                assert 0<glyph.xMin<glyph.xMax<pitch,(name,label,glyph.xMin,glyph.xMax)
                margin=min(margin,glyph.xMin,pitch-glyph.xMax)
                assert font['hmtx'][label][1]==glyph.xMin
                start=0
                for end in glyph.endPtsOfContours:
                    ring=glyph.coordinates[start:end+1]
                    assert len(ring)==len(set(ring))>=3,(name,label,ring)
                    start=end+1
                area=area_of(glyph)
                assert area>0
                if style=='digital':
                    areas[ch]=area
                else:
                    assert .60<area/areas[ch]<1.65,(name,label,area/areas[ch])
                visible.append(gid)
                samples.append(area)
            assert len(set(samples))==len(ids)
            if style=='print' and key in ('simplex','bambino'):
                assert samples==sorted(samples,reverse=True)
                assert gids==ids*2
        for pt in (9,10,11,12,14,16,18,24,36,48,72):
            raster.set_char_size(pt*64,0,96,96)
            for gid in visible:
                raster.load_glyph(gid,freetype.FT_LOAD_RENDER|freetype.FT_LOAD_NO_HINTING)
                bmp=raster.glyph.bitmap
                pixels=np.ctypeslib.as_array(bmp._FT_Bitmap.buffer,shape=(bmp.pitch*bmp.rows,))
                assert pixels.size and pixels.max()>=25,(name,gid,pt)
        if style=='digital':
            def coords(c):
                return font['glyf'][cmap[ord(c)]].coordinates
            assert coords('–')!=coords('—')
            if key=='latin':
                assert coords('1')==coords('l') and coords('1')!=coords('I')
            if key=='underwood':
                for a,b in zip('013','ОІЗ'):
                    assert coords(a)==coords(b)
    print(f"{key:12} {len(model['keys']):3} machine | {len(chars):3} Digital | {4*len(chars):3} Print | {margin:3} min bearing",flush=True)


def check_fonts():
    data=sources()
    assert len(ITEMS)==len(FACES)==10
    for item,(key,_,label) in zip(ITEMS,FACES):
        assert item['label']==label
        inspect_family(item,data[key])
    n=sum(len(item['characters']) for item in ITEMS)
    print(f'{n} Digital, {4*n} Print, {55*n} size checks')


if __name__=='__main__':
    check_fonts()
