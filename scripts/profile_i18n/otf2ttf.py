import sys
from fontTools.ttLib import TTFont, newTable
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
def conv(src, dst):
    f = TTFont(src)
    gs = f.getGlyphSet(); order = f.getGlyphOrder()
    glyf = newTable('glyf'); glyf.glyphOrder = order; glyf.glyphs = {}
    for g in order:
        pen = TTGlyphPen(gs)
        gs[g].draw(Cu2QuPen(pen, 1.0, reverse_direction=True))
        glyf.glyphs[g] = pen.glyph()
    f['glyf'] = glyf; f['loca'] = newTable('loca')
    for t in ('CFF ', 'VORG'):
        if t in f: del f[t]
    f['maxp'].tableVersion = 0x00010000
    for k in ('maxZones','maxTwilightPoints','maxStorage','maxFunctionDefs','maxInstructionDefs','maxStackElements','maxSizeOfInstructions','maxComponentElements'):
        setattr(f['maxp'], k, 0)
    f['maxp'].maxZones = 1
    f['head'].glyphDataFormat = 0
    post = f['post']; post.formatType = 3.0
    f.sfntVersion = '\x00\x01\x00\x00'
    f.save(dst)
conv(sys.argv[1], sys.argv[2])
