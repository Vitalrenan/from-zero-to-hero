"""Puts the pages that Claude must see into a few images. Every page has its address above it.

4 wide pages (slides) or 2 high pages (a book) in one image. Photos and scans, where Claude reads the text, are alone.
With `big`, one page is cut into 4 large images, for very small text.
"""
from pathlib import Path

SIDE, GAP, BAR = 1568, 8, 34                                                # more pixels would be made smaller anyway
INK, PAPER, LINE = "#10203c", "#ffffff", "#9aa7bd"


def _page(docs, pdf, n, width, height):
    """One page of a PDF as a picture that fits into the box."""
    import pypdfium2 as pdfium
    if pdf not in docs:
        docs[pdf] = pdfium.PdfDocument(pdf)
        try:
            docs[pdf].init_forms()
        except pdfium.PdfiumError:
            pass
    p = docs[pdf][n - 1]
    w, h = p.get_size()
    return p.render(scale=min(width / w, height / h)).to_pil().convert("RGB")


def _file(path, width, height):
    from PIL import Image, ImageOps
    with Image.open(path) as im:
        im.draft("RGB", (2 * width, 2 * height))
        im = ImageOps.exif_transpose(im)
        if im.mode in ("RGBA", "LA", "P"):                                  # nothing behind it: put it on white paper
            im = im.convert("RGBA")
            paper = Image.new("RGBA", im.size, PAPER)
            paper.alpha_composite(im)
            im = paper
        im = im.convert("RGB")
    k = min(width / im.width, height / im.height, 3)
    return im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS) if abs(k - 1) > .01 else im


def _sheet(cells, columns, path):
    """[(address, picture)] -> one image."""
    from PIL import Image, ImageDraw, ImageFont
    try:
        font = ImageFont.load_default(24)
    except TypeError:                                                       # an old Pillow has only one size
        font = ImageFont.load_default()
    rows = [cells[i:i + columns] for i in range(0, len(cells), columns)]
    width = max(sum(im.width + GAP for _, im in row) + GAP for row in rows)
    height = sum(BAR + max(im.height for _, im in row) + GAP for row in rows)
    out, y = Image.new("RGB", (width, height), LINE), 0
    draw = ImageDraw.Draw(out)
    for row in rows:
        x = GAP
        for where, im in row:
            draw.rectangle([x, y, x + im.width - 1, y + BAR], fill=INK)
            draw.text((x + 10, y + 3), where, fill=PAPER, font=font)
            out.paste(im, (x, y + BAR))
            x += im.width + GAP
        y += BAR + max(im.height for _, im in row) + GAP
    out.save(path, quality=86, subsampling=0)


def make(wanted, folder, big=False, most=8):
    """wanted: [(address, look, ("pdf", file, page) or ("file", [files]))]
    Returns ([(image, [addresses])], addresses that did not fit, addresses that cannot be shown)."""
    docs, jobs, lost = {}, [], []                                           # a job: [(address, what)], columns, box of one cell
    half = (SIDE - 3 * GAP) // 2

    def wide(what):
        if what[0] != "pdf":
            return None
        import pypdfium2 as pdfium
        if what[1] not in docs:
            docs[what[1]] = pdfium.PdfDocument(what[1])
        w, h = docs[what[1]][what[2] - 1].get_size()
        return w > 1.1 * h

    for where, look, what in wanted:
        if big:
            jobs += [([(where, what)], 1, None)]
            continue
        items = [(where, ("file", [f])) for f in what[1]] if what[0] == "file" else [(where, what)]
        for item in items:
            alone = look in ("scan", "photo") and what[0] == "pdf" or look == "photo"
            try:
                slide = wide(what) in (True, None)
            except Exception:                                               # a damaged page, or a damaged PDF
                lost.append(where)
                continue
            shape = (1, (SIDE - 2 * GAP, SIDE - BAR)) if alone else (2, (half, 560)) if slide else (2, (half, SIDE - BAR))
            most_cells = 1 if alone else 4 if shape[1][1] == 560 else 2
            if jobs and jobs[-1][1:] == shape and len(jobs[-1][0]) < most_cells:
                jobs[-1][0].append(item)
            else:
                jobs.append(([item], *shape))
    made, folder = [], Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    keep = set()
    for cells, columns, box in jobs[:most]:
        names = list(dict.fromkeys(where for where, _ in cells))
        name = "look-" + names[0] + "".join("+" + x.split("-", 1)[-1] for x in names[1:])
        if big:
            try:
                made += _quarters(docs, cells[0], folder, name + "-big", keep)
            except Exception:
                lost.append(cells[0][0])
            continue
        path = folder / (name + ".jpg")
        if path in keep:                                                    # one page with many pictures needs several images
            path = folder / f"{name}-{len(keep) + 1}.jpg"
        keep.add(path)
        if not path.exists():
            shown = []
            for where, what in cells:
                try:
                    shown.append((where, _page(docs, *what[1:], *box) if what[0] == "pdf" else _file(what[1][0], *box)))
                except Exception:                                           # a damaged picture, or an old format that only Windows knows
                    lost.append(where)
            if not shown:
                continue
            _sheet(shown, columns, path)
        made.append((path, names))
    for old in folder.glob("look-*.jpg"):
        if old not in keep:
            old.unlink()
    for d in docs.values():
        d.close()
    seen = {x for _, names in made for x in names}
    return made, [where for where, _, _ in wanted if where not in seen and where not in lost], lost


def _quarters(docs, cell, folder, name, keep):
    where, what = cell
    full = 2 * SIDE - 160
    im = _page(docs, *what[1:], full, full) if what[0] == "pdf" else _file(what[1][0], full, full)
    w, h, lap = im.width, im.height, 60
    made = []
    for i, (x, y) in enumerate(((0, 0), (1, 0), (0, 1), (1, 1)), 1):
        path = folder / f"{name}-{i}.jpg"
        im.crop((max(0, x * w // 2 - lap), max(0, y * h // 2 - lap), min(w, (x + 1) * w // 2 + lap), min(h, (y + 1) * h // 2 + lap))).save(path, quality=88, subsampling=0)
        keep.add(path)
        made.append((path, [where]))
    return made
