"""Build an outlined, self-contained SVG typewriter for a GitHub profile.

Requires fontTools and the selected locally installed fonts. The output uses
paths rather than shipping font files or requesting remote fonts.
"""
from pathlib import Path
import argparse
import html
import json
import xml.etree.ElementTree as ET
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.boundsPen import BoundsPen

ITEMS = [
    ('Pure Mathematics', 'georgiai.ttf', 58, 0.2, '#8BD9F5', '#C3B6FF'),
    ('Yu-Gi-Oh!', 'ALGER.TTF', 60, 1.0, '#F7D779', '#D7A3FF'),
    ('Shoegaze', 'segoescb.ttf', 59, 0.2, '#F298CF', '#B4A1FF'),
    ('Metal', 'OLDENGL.TTF', 68, 1.8, '#F4F2F7', '#EF777D'),
    ('Post-Punk', 'impact.ttf', 58, 4.5, '#98E7D0', '#D0E9EE'),
    ('Manchester City', 'bahnschrift.ttf', 55, 0.8, '#6CABDD', '#A3E6FF'),
    ('History', 'BOOKOSBI.TTF', 59, 0.4, '#E8C18A', '#EBAA92'),
]
DURATION = 42

def number(v):
    return format(v, '.5f').rstrip('0').rstrip('.') or '0'

def animation(attribute, pairs, discrete=False):
    merged = dict(pairs)
    pairs = sorted(merged.items())
    return '<animate attributeName="%s" values="%s" keyTimes="%s" dur="42s" repeatCount="indefinite"%s/>' % (
        attribute, ';'.join(number(v) for _, v in pairs),
        ';'.join(number(t) for t, _ in pairs),
        ' calcMode="discrete"' if discrete else '')

def draw_word(text, font_path, size, spacing):
    font = TTFont(font_path)
    glyphs = font.getGlyphSet()
    cmap = font.getBestCmap()
    scale = size / font['head'].unitsPerEm
    x = 0
    paths, advances, bounds = [], [0], []
    for char in text:
        glyph = glyphs[cmap[ord(char)]]
        pen = SVGPathPen(glyphs)
        glyph.draw(pen)
        if pen.getCommands():
            paths.append('<path transform="translate(%s 0)" d="%s"/>' % (number(x), pen.getCommands()))
        bp = BoundsPen(glyphs)
        glyph.draw(bp)
        if bp.bounds:
            bounds.append(bp.bounds)
        x += glyph.width + spacing / scale
        advances.append(x * scale)
    width = advances[-1]
    ymin, ymax = min(b[1] for b in bounds), max(b[3] for b in bounds)
    baseline = 48 + (ymax + ymin) * scale / 2
    left = (960 - width) / 2
    drawing = '<g transform="translate(%s %s) scale(%s -%s)">%s</g>' % (
        number(left), number(baseline), number(scale), number(scale), ''.join(paths))
    return drawing, left, width, advances

def build(font_dir):
    defs, groups, previews, manifest = [], [], [], []
    for index, (text, file, size, spacing, color1, color2) in enumerate(ITEMS):
        drawing, left, width, advances = draw_word(text, font_dir / file, size, spacing)
        assert width < 850, (text, width)
        s = index / 7
        opacity = animation('opacity', [(0,0),(s,0),(s+.006,1),(s+.136,1),(s+.142,0),(1,0)])
        widths = [(0,0),(s,0),(s+.008,0)]
        count = len(advances)-1
        widths += [(s+.008+.038*k/count,w) for k,w in enumerate(advances)]
        widths += [(s+.105,width)]
        widths += [(s+.105+.029*k/count,w) for k,w in enumerate(reversed(advances))]
        widths += [(1,0)]
        clip = animation('width', widths, True)
        cursor = animation('x', [(t,left+w+3) for t,w in widths], True)
        defs.append('<linearGradient id="color%d" x1="0" y1="0" x2="1" y2="0"><stop stop-color="%s"><animate attributeName="stop-color" values="%s;%s;%s" dur="8s" repeatCount="indefinite"/></stop><stop offset="1" stop-color="%s"/></linearGradient>' % (index,color1,color1,color2,color1,color2))
        defs.append('<clipPath id="reveal%d"><rect x="%s" y="0" width="0" height="96">%s</rect></clipPath>' % (index,number(left-1),clip))
        dots = ''.join('<rect x="%d" y="86" width="23" height="2" rx="1" fill="%s"/>' % (373+k*32,color1 if k==index else '#303744') for k in range(7))
        groups.append('<g class="word word%d" data-phrase="%s" opacity="0">%s<g clip-path="url(#reveal%d)" fill="url(#color%d)">%s</g><rect x="%s" y="27" width="2" height="40" rx="1" fill="%s">%s<animate attributeName="opacity" values="1;0;1" dur="1s" repeatCount="indefinite"/></rect>%s</g>' % (index,html.escape(text,quote=True),opacity,index,index,drawing,number(left+3),color1,cursor,dots))
        previews.append('<g transform="translate(0 %d)" fill="url(#color%d)">%s</g>' % (index*104,index,drawing))
        manifest.append({'phrase':text,'font':file,'colors':[color1,color2],'width':round(width,2)})
    title = 'Pure Mathematics · Yu-Gi-Oh! · Shoegaze · Metal · Post-Punk · Manchester City · History'
    header = '<svg xmlns="http://www.w3.org/2000/svg" width="960" height="96" viewBox="0 0 960 96" role="img" aria-labelledby="title desc"><title id="title">%s</title><desc id="desc">Seven interests rotate through individually outlined typefaces and changing colors, with a typewriter reveal.</desc>' % html.escape(title)
    reduced = '<style>@media(prefers-reduced-motion:reduce){.word{display:none}.word0{display:inline;opacity:1}.word0 animate{display:none}.word0 [clip-path]{clip-path:none}.word0 rect{display:none}}</style>'
    svg = header+'<defs>'+''.join(defs)+'</defs>'+reduced+''.join(groups)+'</svg>\n'
    preview = '<svg xmlns="http://www.w3.org/2000/svg" width="960" height="728" viewBox="0 0 960 728"><rect width="960" height="728" fill="#0D1119"/><defs>'+''.join(defs)+'</defs>'+''.join(previews)+'</svg>\n'
    ET.fromstring(svg)
    return svg, preview, manifest

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--font-dir',type=Path,default=Path('C:/Windows/Fonts'))
    parser.add_argument('--output',type=Path,default=Path(__file__).resolve().parents[1]/'assets/interests.svg')
    args=parser.parse_args()
    svg,preview,manifest=build(args.font_dir)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(svg,encoding='utf-8')
    args.output.with_name('interests-preview.svg').write_text(preview,encoding='utf-8')
    print(json.dumps({'bytes':len(svg.encode('utf-8')),'duration':DURATION,'items':manifest},ensure_ascii=False))

if __name__ == '__main__':
    main()
