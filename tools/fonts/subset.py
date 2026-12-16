import sys
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from fontTools import subset
src, out = sys.argv[1], sys.argv[2]
extra = "«»−×∞…“”‘’–—•¡·→←↑↓½°¿©ÀÁÂÃÄÅÆÇÈÉÊËÌÍÎÏÑÒÓÔÕÖØÙÚÛÜßàáâãäåæçèéêëìíîïñòóôõöøùúûüÿœŒ"
text = "".join(chr(c) for c in range(32, 127)) + extra
def sub(font, dst):
    o = subset.Options(); o.layout_features = ["kern", "liga", "mark", "mkmk"]; o.name_IDs = ["*"]; o.notdef_outline = True; o.hinting = False
    s = subset.Subsetter(o); s.populate(text=text); s.subset(font); font.save(dst)
    have = set(font.getBestCmap()); print(dst, "missing:", "".join(c for c in text if ord(c) not in have))
sub(TTFont(src + "/Caprasimo-Regular.ttf"), out + "/Caprasimo-Regular.ttf")
f = instancer.instantiateVariableFont(TTFont(src + "/Nunito[wght].ttf"), {"wght": 900}, updateFontNames=False); sub(f, out + "/Nunito-Black.ttf")
f = instancer.instantiateVariableFont(TTFont(src + "/Baloo2[wght].ttf"), {"wght": 800}, updateFontNames=False, overlap=instancer.OverlapMode.REMOVE); sub(f, out + "/Baloo2-ExtraBold.ttf")      # its strokes lie across each other (needs skia-pathops)
