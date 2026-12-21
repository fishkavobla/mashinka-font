"""Non-keyboard glyphs and optical corrections. Units are hundredths of a mm, y down."""
import string
import unicodedata

import cairo
import cv2
import numpy as np
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.cairoPen import CairoPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.svgLib.path import parse_path


def box(svg):
    pen = BoundsPen(None)
    parse_path(svg, pen)
    return pen.bounds


def transform(svg, sx=1, sy=1, dx=0, dy=0):
    pen = SVGPathPen(None, ntos=lambda n: str(round(n, 3)))
    parse_path(svg, TransformPen(pen, (sx, 0, 0, sy, dx, dy)))
    return pen.getCommands()


def clean_cylinder(svg):
    # The v2 master already includes fibre-scale edge damage. Remove it once
    # before applying the four ink transfers. Follow the centre of each edge
    # with a periodic quadratic spline, preserving counters and detached dots.
    pixels = np.zeros((500, 320), np.uint8)
    surface = cairo.ImageSurface.create_for_data(pixels, cairo.FORMAT_A8, 320, 500)
    ctx = cairo.Context(surface)
    ctx.translate(160, 360)
    parse_path(svg, CairoPen(None, ctx))
    ctx.fill()
    surface.flush()
    field = cv2.GaussianBlur(pixels, (0, 0), 4.5)
    contours, _ = cv2.findContours((field > 128).astype('uint8'), cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
    out = SVGPathPen(None, ntos=lambda n: str(round(n, 2)))
    for c in contours:
        if cv2.contourArea(c) < 12:
            continue
        p = c[:, 0].astype(float) - [159.5, 359.5]
        for _ in range(3):
            p = sum(np.roll(p, i, 0) for i in range(-4, 5))/9
        controls = p[np.linspace(0, len(p), max(5, round(len(p)/9)), endpoint=False).astype(int)]
        out.moveTo(tuple((controls[-1]+controls[0])*.5))
        for a,b in zip(controls, np.roll(controls,-1,0)):
            out.qCurveTo(tuple(a),tuple((a+b)*.5))
        out.closePath()
    svg_out = out.getCommands()
    x,y,r,b = box(svg)
    l,t,u,v = box(svg_out)
    sx,sy = (r-x)/(u-l), (b-y)/(v-t)
    return transform(svg_out,sx,sy,x-l*sx,y-t*sy)


def diaeresis(svg, radius, spacing):
    y = box(svg)[1]-radius-18
    return svg+''.join(
        f'M{x-radius} {y} q0 {-radius} {radius} {-radius}t{radius} {radius}t{-radius} {radius}t{-radius} {-radius}Z'
        for x in (-spacing,spacing))


def accents(chars):
    for base in 'AEIOUaeiou':
        # The lower-case i loses its dot under a dead-key accent.
        body = chars[base].split('ZM')[0]+'Z' if base=='i' else chars[base]
        for mark,combining in zip('^¨´`','\u0302\u0308\u0301\u0300'):
            ch = unicodedata.normalize('NFC',base+combining)
            top = box(body)[1]
            dy = min(0, top-24-box(chars[mark])[3])
            chars[ch] = body+transform(chars[mark],dy=dy)


def punctuation(d,key,keys,pitch):
    # Retain the physical hyphen. Centre the two longer strokes on its axis.
    left,top,right,bottom = box(d['-'])
    width = right-left
    long = max(width+12, pitch*.89)
    short = (long+width)*.5 if width < pitch*.72 else pitch*.60
    for ch,length,weight in [('–',short,.65),('—',long,.80)]:
        h = max(17,round((bottom-top)*weight))
        y = round((top+bottom-h)*.5)
        d[ch] = f'M{-length/2} {y}h{length}v{h}h{-length}Z'
    d['‑'] = d['-']

    cap = -box(d.get('Н',d.get('H')))[1]
    y = round((top+bottom)*.5)
    dot = d['.']
    if ':' not in d:
        d[':'] = dot+transform(dot,dy=-round(cap*.56))
    if ';' not in keys:
        high = min(('M'+s for s in d[':'].split('M') if s), key=lambda s:box(s)[1])
        d[';'] = high+d[',']
    if '!' not in keys:
        r = {'sholes':21,'simplex':22,'cyrillic':25}.get(key,23)
        head = f'M-10 -81L{-r} -221Q{-r} -258 0 -258T{r} -221L10 -81Z'
        d['!'] = transform(head,sy=cap/258)+transform(dot,.84,.84)
    if '?' not in keys:
        d['?'] = transform(d['?'],1.22,cap/-box(d['?'])[1])
    if '(' not in keys:
        paren = 'M45 -270Q-41 -221 -41 -106T45 58H59Q-6 0 -6 -106T59 -270Z'
        for ch,sign in zip('()', (1,-1)):
            d[ch] = transform(paren,sign*cap/260,cap/270)
    if '«' not in d:
        corner = 'M-81 0l52 -70h28l-46 70 46 70h-28ZM-5 0l52 -70h28l-46 70 46 70h-28Z'
        for ch,sign in zip('«»',(1,-1)):
            d[ch] = transform(corner,sign*pitch/246,cap/277,dy=y)
    if '…' not in d:
        size = min(.86, pitch*.19/(box(dot)[2]-box(dot)[0]))
        d['…'] = ''.join(transform(dot,size,size,dx=dx) for dx in (-pitch*.31,0,pitch*.31))
    comma = d[',']
    for ch,sign in [('‘',-1),('’',1)]:
        if ch not in d:
            shape = transform(comma,sign*.91,sign)
            d[ch] = transform(shape,dy=-cap-box(shape)[1])
    d.setdefault("'",d['’'])
    for ch,part in [('“','‘'),('”','’'),('„',','),('"',"'")]:
        if ch not in d:
            d[ch] = ''.join(transform(d[part],.82,1,dx=dx) for dx in (-pitch*.16,pitch*.16))


def prepare(model):
    key,keys = model['key'],model['keys']
    pitch = model['pitchMm']*100
    d = dict(model['chars'])
    if key=='bambino':
        d = {ch:clean_cylinder(svg) for ch,svg in d.items()}
    if key in ('underwood','rheinmetall','moskva'):
        # Match the extension's cap height to the Russian basket without
        # stretching wide letters beyond their fixed sidebearings.
        factor = box(d['Н'])[1]/box(d['H'])[1]
        for ch in string.ascii_letters:
            x,y,r,b = box(d[ch])
            sx = min(factor,pitch*.86/(r-x),1.10 if key=='moskva' else 1.24)
            sy = min(factor, 355/max(1,-y), 112/max(1,b))
            d[ch] = transform(d[ch],sx,sy)
    if 'Е' in d and 'Ё' not in keys:
        radius = {'underwood':19,'rheinmetall':18,'cyrillic':20}.get(key,16)
        for ch,base in [('Ё','Е'),('ё','е')]:
            if ch not in keys:
                d[ch] = diaeresis(d[base],radius,round(pitch*.17))
    if key=='cyrillic':
        # Draw longer flags on the hard signs, with space to the left of the stem.
        for ch,base,top in [('Ъ','Ь',-314),('ъ','ь',-226)]:
            d[ch] = transform(d[base],.8,1,18)+f'M-105 {top}h86v19h-65v53h-21Z'
    if key=='latin':
        accents(d)

    aliases = {
        'underwood':{'0':'О','1':'І','3':'З'},
        'bambino':{'0':'О','3':'З'},
        'mignon':{'0':'О','1':'І'},
        'sholes':{'0':'O','1':'I'},
        'latin':{'0':'O','1':'l'},
    }.get(key,{})
    for ch in list(d):
        if ch.lower() not in d:
            aliases[ch.lower()] = ch
    for ch,base in aliases.items():
        d[ch] = d[base]
    punctuation(d,key,keys,pitch)
    aliases['‑'] = '-'
    return d,aliases
