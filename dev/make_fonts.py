"""Makes the two fonts of the pages out of Recursive (OFL, @fontsource-variable/recursive), a large font with many axes:

  assets/text.woff2    straight letters for everything that is read
  assets/label.woff2   letters of one width with a pen in the hand: titles, buttons, labels, numbers

Only needed for a new version of the font. It needs two packages that nobody else needs: pip install fonttools brotli
  python -I dev/make_fonts.py <recursive.tgz>
"""
import io
import sys
import tarfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ASSETS = Path(__file__).resolve().parents[1] / "plugin/skills/from-zero-to-hero" / "assets"
FONTS = {"text": {"MONO": 0, "CASL": .25, "slnt": 0, "CRSV": .5, "wght": (400, 800)}, "label": {"MONO": 1, "CASL": 1, "slnt": 0, "CRSV": .5, "wght": (500, 800)}}
KEEP = ["kern", "mark", "mkmk", "ccmp", "locl", "tnum"]


def make(name, data):
    from fontTools import subset
    from fontTools.ttLib import TTFont
    from fontTools.varLib import instancer
    small = instancer.instantiateVariableFont(TTFont(io.BytesIO(data)), FONTS[name])
    small.flavor, half = None, io.BytesIO()
    small.save(half)                                                        # read again: the next step wants complete tables
    font = TTFont(io.BytesIO(half.getvalue()))
    o = subset.Options(layout_features=KEEP, hinting=False, notdef_outline=True)
    s = subset.Subsetter(o)
    s.populate(unicodes=list(font.getBestCmap()))
    s.subset(font)
    font.flavor = "woff2"
    font.save(ASSETS / f"{name}.woff2")
    return f"{name}: {len(font.getBestCmap())} letters, {(ASSETS / f'{name}.woff2').stat().st_size // 1024} KB"


if __name__ == "__main__":
    with tarfile.open(sys.argv[1]) as t:
        large = t.extractfile("package/files/recursive-latin-full-normal.woff2").read()
        (ASSETS / "licences/recursive-font.txt").write_bytes(t.extractfile("package/LICENSE").read().replace(b"\r\n", b"\n"))
    with ProcessPoolExecutor(2) as pool:
        print("\n".join(pool.map(make, FONTS, [large] * 2)))
