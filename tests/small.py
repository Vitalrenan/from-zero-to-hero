"""Small files for the tests, made by hand. So a test shows exactly what is in a file, and needs no other program."""
import hashlib
import io
import zipfile
from pathlib import Path

# PDF

PAD = bytes.fromhex("28BF4E5E4E758A4164004E56FFFA01082E2E00B6D0683E802F0CA9FE6453697A")
FONTS = {"": "Helvetica", "bold": "Helvetica-Bold", "mono": "Courier", "math": "CMMI10", "sign": "Wingdings"}


def _rc4(key, data):
    s, j, out = list(range(256)), 0, bytearray()
    for i in range(256):
        j = (j + s[i] + key[i % len(key)]) % 256
        s[i], s[j] = s[j], s[i]
    i = j = 0
    for b in data:
        i = (i + 1) % 256
        j = (j + s[i]) % 256
        s[i], s[j] = s[j], s[i]
        out.append(b ^ s[(s[i] + s[j]) % 256])
    return bytes(out)


def pdf(path, *pages, contents=(), password=None, size=(720, 540)):
    """A page is a list of things. (0, 0) is the corner at the bottom on the left.
    (x, y, size, "text") or (x, y, size, "text", "mono"); a text can be a list with steps to the left, ["A", 120, "B"]; ("turned", x, y, size, "text"), ("box", x, y, w, h), ("dot", x, y, w),
    ("line", x, y, x2, y2), ("picture", x, y, w, h, number), ("note", "text"), ("ink",), ("rotate", 90), ("raw", "what stands in the file").
    Only for "raw" there is the font /Fpiece: a = a letter without its accent, b = the accent, which reaches to the left, back over the letter."""
    objects = [b"", b""]                                                    # 1 = catalog, 2 = pages

    def add(text, stream=None):
        data = text.encode("latin-1") if isinstance(text, str) else text
        objects.append(data if stream is None else data[:-2] + b"/Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream")
        return len(objects)

    fonts = {k: add(f"<< /Type /Font /Subtype /Type1 /BaseFont /{v} /Encoding /WinAnsiEncoding >>") for k, v in FONTS.items()}
    if any(t[0] == "raw" for things in pages for t in things):
        a, b = add("<< >>", b"250 0 0 0 200 430 d1 0 0 200 430 re f"), add("<< >>", b"0 0 -260 480 -60 640 d1 -260 480 200 160 re f")
        fonts["piece"] = add("<< /Type /Font /Subtype /Type3 /FontBBox [-260 0 200 640] /FontMatrix [.001 0 0 .001 0 0] /FirstChar 97 /LastChar 98 /Widths [250 0] "
                             f"/Encoding << /Type /Encoding /Differences [97 /a /b] >> /Resources << >> /CharProcs << /a {a} 0 R /b {b} 0 R >> >>")
    pictures, kids = {}, []
    for things in pages:
        out, notes, extra, used = [], [], "", set()
        for t in things:
            if t[0] == "box":
                out.append("0 0 0 RG %g %g %g %g re S" % t[1:])
            elif t[0] == "dot":
                out.append("0 0 0 rg %g %g %g %g re f" % (*t[1:], t[3]))
            elif t[0] == "line":
                out.append("0 0 0 RG %g %g m %g %g l S" % t[1:])
            elif t[0] == "picture":
                n = t[5]
                if n not in pictures:
                    pictures[n] = add("<< /Type /XObject /Subtype /Image /Width 4 /Height 4 /ColorSpace /DeviceGray /BitsPerComponent 8 >>",
                                      bytes((n * 37 + i * 13) % 256 for i in range(16)))
                used.add(n)
                out.append("q %g 0 0 %g %g %g cm /P%d Do Q" % (t[3], t[4], t[1], t[2], n))
            elif t[0] in ("note", "ink"):
                kind = "/Text" if t[0] == "note" else "/Ink /InkList [[10 10 50 50 90 10]]"
                notes.append(add("<< /Type /Annot /Subtype %s /Rect [10 10 90 90] /Contents (%s) >>" % (kind, t[1] if len(t) > 1 else "")))
            elif t[0] == "rotate":
                extra += f" /Rotate {t[1]}"
            elif t[0] == "raw":
                out.append(t[1])
            else:
                turned = t[0] == "turned"
                x, y, high, text, *font = t[1:] if turned else t
                text = " ".join("(" + s.encode("cp1252").replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)").decode("latin-1") + ")"
                                if isinstance(s, str) else "%g" % s for s in (text if isinstance(text, list) else [text]))
                out.append("BT /F%s %g Tf %s %g %g Tm [%s] TJ ET" % (font[0] if font else "", high, "0 1 -1 0" if turned else "1 0 0 1", x, y, text))
        stream = add("<< >>", "\n".join(out).encode("latin-1"))
        names = " ".join(f"/F{k} {n} 0 R" for k, n in fonts.items())
        kids.append(add("<< /Type /Page /Parent 2 0 R /MediaBox [0 0 %g %g] /Contents %d 0 R /Resources << /Font << %s >> /XObject << %s >> >>%s%s >>" % (
            *size, stream, names, " ".join(f"/P{n} {pictures[n]} 0 R" for n in used), extra, f" /Annots [{' '.join(f'{n} 0 R' for n in notes)}]" if notes else "")))
    top = "<< /Type /Catalog /Pages 2 0 R"
    if contents:
        first = len(objects) + 2
        root = add(f"<< /Type /Outlines /First {first} 0 R /Last {first + len(contents) - 1} 0 R /Count {len(contents)} >>")
        for i, (title, n) in enumerate(contents):
            near = (f" /Prev {first + i - 1} 0 R" if i else "") + (f" /Next {first + i + 1} 0 R" if i + 1 < len(contents) else "")
            add(f"<< /Title ({title}) /Parent {root} 0 R /Dest [{kids[n - 1]} 0 R /Fit]{near} >>")
        top += f" /Outlines {root} 0 R"
    objects[0] = (top + " >>").encode()
    objects[1] = f"<< /Type /Pages /Count {len(kids)} /Kids [{' '.join(f'{k} 0 R' for k in kids)}] >>".encode()
    end, name = "", hashlib.md5(b"small").digest()
    if password is not None:                                                # the oldest kind: 40 bits. Enough to need the password
        user = (password.encode() + PAD)[:32]
        o = _rc4(hashlib.md5(user).digest()[:5], user)
        key = hashlib.md5(user + o + b"\xfc\xff\xff\xff" + name).digest()[:5]
        n = add(f"<< /Filter /Standard /V 1 /R 2 /P -4 /O <{o.hex()}> /U <{_rc4(key, PAD).hex()}> >>")
        end = f" /Encrypt {n} 0 R /ID [<{name.hex()}> <{name.hex()}>]"
    data, places = b"%PDF-1.4\n", []
    for i, x in enumerate(objects, 1):
        places.append(len(data))
        data += b"%d 0 obj\n" % i + x + b"\nendobj\n"
    table = "".join(f"{p:010} 00000 n \n" for p in places)
    data += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n{table}trailer\n<< /Size {len(objects) + 1} /Root 1 0 R{end} >>\nstartxref\n{len(data)}\n%%EOF\n".encode()
    Path(path).write_bytes(data)
    return Path(path)


# Word and PowerPoint: a zip file with XML

NS = " ".join(f'xmlns:{k}="{v}"' for k, v in {
    "w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main", "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main", "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "m": "http://schemas.openxmlformats.org/officeDocument/2006/math", "c": "http://schemas.openxmlformats.org/drawingml/2006/chart",
    "wp": "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing", "wps": "http://schemas.microsoft.com/office/word/2010/wordprocessingShape",
    "pic": "http://schemas.openxmlformats.org/drawingml/2006/picture", "mc": "http://schemas.openxmlformats.org/markup-compatibility/2006",
    "dgm": "http://schemas.openxmlformats.org/drawingml/2006/diagram"}.items())


def package(path, parts, rels):
    """parts: {name: content}, rels: {part: {id: (kind, target)}}"""
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"/>')
        for name, data in parts.items():
            z.writestr(name, data)
        for part, some in rels.items():
            folder, _, file = part.rpartition("/")
            lines = "".join(f'<Relationship Id="{i}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/{kind}" Target="{to}"/>' for i, (kind, to) in some.items())
            z.writestr(f"{folder}/_rels/{file}.rels", f'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">{lines}</Relationships>')
    return Path(path)


def png(number=1, size=(40, 30)):
    from PIL import Image
    out = io.BytesIO()
    Image.new("RGB", size, (number * 40 % 256, number * 90 % 256, 120)).save(out, "PNG")
    return out.getvalue()


def par(text, style="", numbers=None, bold=False, inside=""):
    """A paragraph of a Word file."""
    about = (f'<w:pStyle w:val="{style}"/>' if style else "") + (f'<w:numPr><w:ilvl w:val="{numbers[1]}"/><w:numId w:val="{numbers[0]}"/></w:numPr>' if numbers else "")
    run = f'<w:r>{"<w:rPr><w:b/></w:rPr>" if bold else ""}<w:t xml:space="preserve">{text}</w:t></w:r>' if text else ""
    return f"<w:p><w:pPr>{about}</w:pPr>{run}{inside}</w:p>"


def grid(rows):
    return "<w:tbl>" + "".join("<w:tr>" + "".join(f"<w:tc>{x if x.startswith('<w:') else par(x)}</w:tc>" for x in r) + "</w:tr>" for r in rows) + "</w:tbl>"


def drawing(rel, cm=(5, 4)):
    return (f'<w:r><w:drawing><wp:inline><wp:extent cx="{cm[0] * 360000}" cy="{cm[1] * 360000}"/><a:graphic><a:graphicData><pic:pic><pic:blipFill><a:blip r:embed="{rel}"/>'
            "</pic:blipFill></pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r>")


STYLES = "".join(f'<w:style w:styleId="{i}"><w:name w:val="{n}"/></w:style>' for i, n in (("H1", "heading 1"), ("H2", "heading 2"), ("T", "Title"), ("TOC", "toc 1")))
LISTS = ('<w:abstractNum w:abstractNumId="0"><w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="decimal"/></w:lvl><w:lvl w:ilvl="1"><w:start w:val="1"/><w:numFmt w:val="lowerLetter"/></w:lvl></w:abstractNum>'
         '<w:abstractNum w:abstractNumId="1"><w:lvl w:ilvl="0"><w:numFmt w:val="bullet"/></w:lvl><w:lvl w:ilvl="1"><w:numFmt w:val="bullet"/></w:lvl></w:abstractNum>'
         '<w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num><w:num w:numId="2"><w:abstractNumId w:val="1"/></w:num>')


def docx(path, *body, notes=(), pictures=0, parts=None, rels=None):
    """The body is XML: par(), grid(), drawing("r1")."""
    files = {"word/document.xml": f"<w:document {NS}><w:body>{''.join(body)}<w:sectPr/></w:body></w:document>",
             "word/styles.xml": f"<w:styles {NS}>{STYLES}</w:styles>", "word/numbering.xml": f"<w:numbering {NS}>{LISTS}</w:numbering>", **(parts or {})}
    if notes:
        files["word/footnotes.xml"] = f"<w:footnotes {NS}>" + "".join(f'<w:footnote w:id="{i}">{par(x)}</w:footnote>' for i, x in enumerate(notes, 1)) + "</w:footnotes>"
    links = {f"r{n}": ("image", f"media/image{n}.png") for n in range(1, pictures + 1)}
    files |= {f"word/media/image{n}.png": png(n) for n in range(1, pictures + 1)}
    return package(path, files, {"word/document.xml": {**links, **(rels or {})}})


def shape(*lines, kind=None, size=(3_000_000, 1_000_000), fill=False):
    """A shape of a slide. kind: title, body, dt, sldNum or None (a text box). A line can be (level, "text")."""
    text = "".join(f'<a:p><a:pPr lvl="{x[0] if isinstance(x, tuple) else 0}"/><a:r><a:t>{x[1] if isinstance(x, tuple) else x}</a:t></a:r></a:p>' for x in lines)
    place = f'<p:nvPr><p:ph type="{kind}"/></p:nvPr>' if kind and kind != "body" else '<p:nvPr><p:ph idx="1"/></p:nvPr>' if kind else "<p:nvPr/>"
    return (f'<p:sp><p:nvSpPr><p:cNvPr id="1" name="x"/><p:cNvSpPr/>{place}</p:nvSpPr><p:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{size[0]}" cy="{size[1]}"/></a:xfrm>'
            f'{"<a:solidFill/>" if fill else ""}</p:spPr><p:txBody>{text}</p:txBody></p:sp>')


def picture(rel, size=(4_000_000, 3_000_000)):
    return f'<p:pic><p:blipFill><a:blip r:embed="{rel}"/></p:blipFill><p:spPr><a:xfrm><a:ext cx="{size[0]}" cy="{size[1]}"/></a:xfrm></p:spPr></p:pic>'


def pptx(path, *slides, notes=None, hidden=(), pictures=0, parts=None, rels=None, order=None):
    """A slide is XML: shape("Title", kind="title") + shape("a", (1, "b"), kind="body"). notes: {slide: "text"}"""
    files, links = dict(parts or {}), {}
    for n, body in enumerate(slides, 1):
        name = f"ppt/slides/slide{n}.xml"
        files[name] = f'<p:sld {NS}{" show=" + chr(34) + "0" + chr(34) if n in hidden else ""}><p:cSld><p:spTree>{body}</p:spTree></p:cSld></p:sld>'
        links[name] = {f"r{i}": ("image", f"../media/image{i}.png") for i in range(1, pictures + 1)} | (rels or {}).get(n, {})
        if notes and n in notes:
            files[f"ppt/notesSlides/notesSlide{n}.xml"] = f"<p:notes {NS}><p:cSld><p:spTree>{shape(notes[n], kind='body')}{shape(str(n), kind='sldNum')}</p:spTree></p:cSld></p:notes>"
            links[name]["n"] = ("notesSlide", f"../notesSlides/notesSlide{n}.xml")
    files |= {f"ppt/media/image{i}.png": png(i) for i in range(1, pictures + 1)}
    order = order or range(1, len(slides) + 1)
    files["ppt/presentation.xml"] = f'<p:presentation {NS}><p:sldIdLst>{"".join(f"<p:sldId r:id={chr(34)}s{n}{chr(34)}/>" for n in order)}</p:sldIdLst><p:sldSz cx="12192000" cy="6858000"/></p:presentation>'
    links["ppt/presentation.xml"] = {f"s{n}": ("slide", f"slides/slide{n}.xml") for n in range(1, len(slides) + 1)}
    return package(path, files, links)


CHART = (f'<c:chartSpace {NS}><c:chart><c:title><c:tx><c:rich><a:p><a:r><a:t>Rain</a:t></a:r></a:p></c:rich></c:tx></c:title><c:plotArea><c:lineChart>'
         "<c:ser><c:tx><c:v>Lima</c:v></c:tx><c:cat><c:strCache><c:pt><c:v>May</c:v></c:pt><c:pt><c:v>June</c:v></c:pt></c:strCache></c:cat>"
         "<c:val><c:numCache><c:pt><c:v>1.50</c:v></c:pt><c:pt><c:v>2</c:v></c:pt></c:numCache></c:val></c:ser></c:lineChart></c:plotArea></c:chart></c:chartSpace>")
