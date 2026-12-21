"""Build the download archives and verify the included fonts and PDF subsets."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

import pikepdf
from fontTools.ttLib import TTFont

# Pass a distribution checkout to package its README, LICENSE and samples.
import sys
ROOT = Path(sys.argv[1]).resolve() if __name__ == '__main__' and len(sys.argv)>1 else Path(__file__).resolve().parents[1]
OUT = ROOT / 'dist'
VERSION = '1.2.1'
FAMILIES = json.loads((ROOT/'web/families.js').read_text().split('=',1)[1].strip().rstrip(';'))
CSS = (ROOT/'web/fonts.css').read_text()


def digest(data):
    return sha256(data).hexdigest()


def check_pdfs():
    expected = {f[s].replace(' ', ''): len(f['characters'])*(4 if s=='print' else 1)
                for f in FAMILIES for s in ('digital','print')}
    for filename, pages in [('Mashinka.pdf',10), ('Print-Tests.pdf',10), ('Glyphs.pdf',21)]:
        seen = {}
        with pikepdf.open(ROOT/'docs'/filename) as pdf:
            assert len(pdf.pages)==pages
            for index,page in enumerate(pdf.pages):
                names=set()
                for font in page.Resources.Font.values():
                    name = str(font.get('/BaseFont','')).split('+')[-1].split('-')[0]
                    if name not in expected:
                        continue
                    names.add(name)
                    if name not in seen:
                        raw = font.DescendantFonts[0].FontDescriptor.FontFile2.read_bytes()
                        subset = TTFont(BytesIO(raw))
                        seen[name] = sum(subset['glyf'][n].numberOfContours>0
                                         for n in subset.getGlyphOrder()[1:])
                if pages==10:
                    assert names=={FAMILIES[index][s].replace(' ','') for s in ('digital','print')}
        assert seen.keys()==expected.keys()
        if filename=='Glyphs.pdf':
            assert seen==expected
    print('PDF checks passed,',sum(expected.values()),'visible glyphs in atlas')


def bundle(name, payload):
    target = OUT / (name+'.zip')
    with ZipFile(target,'w') as archive:
        for rel,data in sorted(payload.items()):
            info = ZipInfo(name+'/'+rel, date_time=(2026,12,22,0,0,0))
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data, compress_type=ZIP_DEFLATED, compresslevel=9)
    with ZipFile(target) as archive:
        assert archive.testzip() is None
        assert len(archive.namelist()) == len(payload)
        for rel,data in payload.items():
            assert archive.read(name+'/'+rel)==data
    return target


def package():
    check_pdfs()
    OUT.mkdir(exist_ok=True)
    full={n:(ROOT/n).read_bytes() for n in [
        'README.md','docs/README.ru.md','CHANGELOG.md','LICENSE','licenses/Code.txt','specimen.html',
        'web/families.js','web/fonts.css','docs/Guide.md',
        'docs/Glyphs.pdf','docs/Mashinka.pdf','docs/Print-Tests.pdf']}
    for filename in ['mashinka.png','digital-print.png','typefaces.png','ru.svg','en.svg']:
        rel='docs/images/'+filename
        full[rel]=(ROOT/rel).read_bytes()
    assert len(FAMILIES)==10 and CSS.count('@font-face')==20
    files=[]
    for f in FAMILIES:
        stem=f['digital'].removesuffix(' Digital').replace(' ','')
        terms=f['license']
        assert terms=='licenses/'+stem.removeprefix('Mashinka')+'.txt'
        payload={terms:(ROOT/terms).read_bytes()}
        styles=[]
        for style in ('Digital','Print'):
            name=f[style.lower()].replace(' ','')
            for n in [f'desktop/{style}/{name}.ttf',f'web/{name}.woff2']:
                data=(ROOT/n).read_bytes()
                font=TTFont(BytesIO(data))
                assert font['name'].getDebugName(13)==payload[terms].decode()
                assert font['name'].getDebugName(1)==f[style.lower()]
                assert font['name'].getDebugName(5)=='Version 1.200'
                payload[n]=data
            rule,=[c for c in CSS.split('}') if name+'.woff2' in c]
            styles.append(rule.strip()+'}\n')
        full.update(payload)
        payload['web/fonts.css']=''.join(styles).encode()
        payload['licenses/Code.txt']=full['licenses/Code.txt']
        payload['README.txt']=(f"{f['digital']} + {f['print']}\nhttps://ivuk.su/mashinka/\n\n"
            "Install the TTF files for documents. For websites use web/fonts.css.\n"
            f"Suggested reading size — {f['recommendedPt']} pt.\n"
            f"Character pitch at 12 pt — {f['pitchMm']} mm.\n"
            f"Font license — {terms}\n"
            "CSS — licenses/Code.txt\n").encode()
        files.append(bundle(stem+'-'+VERSION,payload))
    assert len(full)==67
    files.append(bundle('Mashinka-'+VERSION,full))
    (OUT/'SHA256SUMS.txt').write_text(''.join(f'{digest(f.read_bytes())}  {f.name}\n' for f in sorted(files)))
    print('Verified',len(files),'ZIP archives')


if __name__=='__main__':
    package()
