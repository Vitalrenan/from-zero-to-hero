"""python make.py [pdf] [photos] [excel] [word] [powerpoint] [old]   (nothing = all)

Makes the files that the students of the three sample courses "send". They go to tests/courses/<course>/1-sources.
`old` makes the same Word and Excel file in the old types, three files with a password, and slides with a hidden one.
They go to tests/office.
Needs Windows with Microsoft Office, Chrome, Node and Pillow. The finished files are saved with the skill, so this is
only needed after a change of the texts. Facts: checked in Wikipedia (es, pt) on 2026-12-27. Drawings: our own.
"""
import random
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
COURSES, OLD = HERE.parents[1] / "tests" / "courses", HERE.parents[1] / "tests" / "office"
FONTS = Path("C:/Windows/Fonts")
MONEY, HEART, BRAZIL = (COURSES / n / "1-sources" for n in ("money-basics", "el-corazon", "independencia-do-brasil"))
random.seed(7)                                                              # the same photos every time


def node(*args):
    subprocess.run(["node", *map(str, args)], check=True, timeout=120)


# PDF

def pdf(work):
    from PIL import Image, ImageDraw, ImageFont
    k = 2                                                                   # time.png: 1,000 at 10% a year for 30 years
    im = Image.new("RGB", (880 * k, 440 * k), "#ffffff")
    d, big, small = ImageDraw.Draw(im), ImageFont.truetype(str(FONTS / "arialbd.ttf"), 20 * k), ImageFont.truetype(str(FONTS / "arial.ttf"), 16 * k)
    x, y = (lambda n: (80 + n * 22) * k), (lambda v: (390 - v / 18000 * 350) * k)
    for v in (0, 5000, 10000, 15000):
        d.line([x(0), y(v), x(30), y(v)], fill="#d9dee7", width=k)
        d.text((x(0) - 10 * k, y(v)), f"{v:,}", fill="#5b6780", font=small, anchor="rm")
    for n in (0, 10, 20, 30):
        d.text((x(n), y(0) + 10 * k), f"year {n}", fill="#5b6780", font=small, anchor="mt")
    for color, name, amount in (("#0b6e99", "compound: 17,449", lambda n: 1000 * 1.1 ** n), ("#b3541e", "simple: 4,000", lambda n: 1000 + 100 * n)):
        d.line([(x(n), y(amount(n))) for n in range(31)], fill=color, width=4 * k, joint="curve")
        d.text((x(30) + 8 * k, y(amount(30))), name.split(": ")[0], fill="#1b2a41", font=small, anchor="lm")
        d.text((x(30) - 6 * k, y(amount(30)) - 14 * k), name.split(": ")[1], fill="#1b2a41", font=big, anchor="rm")
    d.text((x(0), 4 * k), "1,000 at 10% a year", fill="#1b2a41", font=big)
    shutil.copy(HERE / "money-basics.html", work)
    page = (work / "money-basics.html").read_text("utf8").replace("../../assets", (HERE.parents[1] / "plugin/skills/from-zero-to-hero" / "assets").as_uri())
    (work / "money-basics.html").write_text(page, "utf8")
    im.quantize(32).save(work / "time.png", optimize=True)
    node(HERE / "print.mjs", work / "money-basics.html", MONEY / "money-basics.pdf")
    node(HERE / "print.mjs", HERE / "apostila.html", BRAZIL / "apostila.pdf", "contents")


# Photos of a whiteboard and of two notebooks

def photo(size, paper, draw, corners, table, light=None):
    """Draws on paper, and then takes a "photo" of it: turned a little, with shadow, noise and a table under it."""
    import numpy as np
    from PIL import Image, ImageFilter
    w, h = size
    sheet = Image.new("RGB", size, paper)
    draw(sheet)
    out_w, out_h = 1600, 1200
    a, b = [], []                                                           # perspective: 8 numbers from 4 corners
    for (x, y), (u, v) in zip(corners, ((0, 0), (w, 0), (w, h), (0, h))):
        a += [[x, y, 1, 0, 0, 0, -u * x, -u * y], [0, 0, 0, x, y, 1, -v * x, -v * y]]
        b += [u, v]
    c = np.linalg.solve(np.array(a, float), np.array(b, float))
    flat = sheet.transform((out_w, out_h), Image.PERSPECTIVE, tuple(c), Image.BICUBIC)
    mask = Image.new("L", size, 255).transform((out_w, out_h), Image.PERSPECTIVE, tuple(c), Image.BICUBIC)
    ground = Image.new("RGB", (out_w, out_h), table)
    shadow = Image.new("RGB", (out_w, out_h), "#000000")
    ground.paste(shadow, (14, 18), mask.filter(ImageFilter.GaussianBlur(16)).point(lambda p: p // 3))
    ground.paste(flat, (0, 0), mask)
    pixels = np.asarray(ground.filter(ImageFilter.GaussianBlur(.7)), float)
    yy, xx = np.mgrid[0:out_h, 0:out_w]
    pixels *= (.80 + .24 * (1 - xx / out_w) + .04 * yy / out_h)[..., None]   # one side is darker
    if light:                                                               # a lamp in the board: nothing can be read there
        x, y, r = light
        glow = np.clip(1.5 - np.hypot(xx - x, (yy - y) * 1.2) / r, 0, 1)[..., None]
        pixels = pixels * (1 - glow) + 255 * glow
    pixels += np.random.default_rng(7).normal(0, 4, pixels.shape)
    return Image.fromarray(np.clip(pixels, 0, 255).astype("uint8"))


def write(sheet, lines, name="segoepr.ttf"):
    """[(x, y, size, color, text)] as handwriting. The letters jump a little."""
    from PIL import ImageDraw, ImageFont
    d = ImageDraw.Draw(sheet)
    for x, y, size, color, text in lines:
        font = ImageFont.truetype(str(FONTS / name), size)
        for i, word in enumerate(re.split(r"(?<= )", text)):
            d.text((x, y + random.randint(-2, 2) + i % 2), word, fill=color, font=font)
            x += font.getlength(word)
    return d


def ruled(sheet, step=58):
    from PIL import ImageDraw
    d = ImageDraw.Draw(sheet)
    for y in range(150, sheet.height, step):
        d.line([0, y, sheet.width, y], fill="#b9cbe6", width=2)
    d.line([120, 0, 120, sheet.height], fill="#e2a0a0", width=3)
    return d


def photos(work):
    from PIL import Image, ImageFont

    def board(s):
        d = write(s, [(70, 40, 62, "#1c3d8f", "You get 1,000"), (70, 190, 54, "#222222", "Loan 1:  12 × 90 = 1,080"), (70, 300, 54, "#222222", "Loan 2:  24 × 50 = 1,200"),
                      (1010, 192, 54, "#b3261e", "costs 80"), (1010, 302, 54, "#b3261e", "costs 200"), (70, 480, 54, "#1c6b3a", "Smaller payment,"), (70, 565, 54, "#1c6b3a", "more months = more money!"),
                      (1080, 640, 50, "#222222", "Homework: page"), (1130, 720, 50, "#222222", "and 7")])
        for y in (232, 342):
            d.line([905, y, 985, y], fill="#b3261e", width=6)
            d.line([962, y - 16, 985, y, 962, y + 16], fill="#b3261e", width=6)
        d.rounded_rectangle([50, 470, 905, 660], 24, outline="#1c6b3a", width=5)
    photo((1440, 860), "#f7f8f7", board, ((70, 95), (1540, 60), (1515, 1110), (110, 1075)), "#8a8f94", (1430, 930, 330)).save(MONEY / "whiteboard.jpg", quality=72)

    def tricks(s):
        ruled(s)
        d = write(s, [(150, 30, 66, "#8f1c3d", "El corazón: mis trucos"), (150, 160, 48, "#1b2a6b", "Las venas VUELVEN al corazón."), (150, 276, 48, "#1b2a6b", "Las arterias se ALEJAN."),
                      (150, 450, 48, "#222222", "TRIcúspide = TRES valvas (lado derecho)"), (150, 566, 48, "#222222", "mitral = dos valvas (lado izquierdo)"),
                      (150, 740, 48, "#1c6b3a", "El camino:")])
        x = 160
        for i, name in enumerate(("cuerpo", "AD", "VD", "pulmones", "AI", "VI", "cuerpo")):
            wide = 36 + round(ImageFont.truetype(str(FONTS / "segoepr.ttf"), 42).getlength(name))
            d.rounded_rectangle([x, 840, x + wide, 920], 16, outline="#c94a4a" if i > 3 else "#3b78c9", width=5)
            write(s, [(x + 16, 842, 42, "#222222", name)])
            x += wide
            if i < 6:
                d.line([x + 6, 880, x + 40, 880], fill="#222222", width=5)
                d.line([x + 26, 868, x + 40, 880, x + 26, 892], fill="#222222", width=5)
                x += 46
    photo((1440, 1060), "#fdfcf5", tricks, ((95, 60), (1500, 110), (1520, 1130), (60, 1140)), "#a9794f").save(HEART / "cuaderno.jpg", quality=72)

    def review(s):
        ruled(s)
        d = write(s, [(150, 30, 66, "#1c5e3d", "Revisão: 4 datas"), (150, 160, 50, "#222222", "1808  a corte chega ao Brasil"), (150, 276, 50, "#222222", "1815  o Brasil vira reino"),
                      (150, 392, 50, "#222222", "1820  Revolução do Porto"), (150, 508, 50, "#222222", "1822  Fico + Independência"), (150, 740, 50, "#8f1c3d", "FICO = janeiro"), (150, 856, 50, "#8f1c3d", "GRITO = setembro")])
        d.line([140, 640, 900, 640], fill="#8f1c3d", width=5)
        d.arc([690, 745, 830, 905], 280, 80, fill="#8f1c3d", width=5)
        write(s, [(850, 798, 46, "#1b2a6b", "oito meses depois")])
    im = photo((1440, 1060), "#fdfcf5", review, ((80, 90), (1510, 60), (1530, 1120), (95, 1150)), "#6f7f6a")
    about = Image.Exif()
    about[0x0112] = 6                                                       # the phone was held upright: the picture is stored on its side
    im.rotate(90, expand=True).save(BRAZIL / "caderno.jpg", quality=72, exif=about)


# Office

def office(program):
    import win32com.client
    name = {"Excel": "EXCEL.EXE", "Word": "WINWORD.EXE", "PowerPoint": "POWERPNT.EXE"}[program]
    if name in subprocess.run(["tasklist", "/NH", "/FI", f"IMAGENAME eq {name}"], capture_output=True, text=True, errors="replace").stdout:
        raise SystemExit(f"Please close {program} first: this script must not touch your open files.")
    return win32com.client.DispatchEx(program + ".Application")


def nobody(path):
    """Takes the name of the person at this computer out of an Office file, and checks that it is gone."""
    import getpass
    path, who = Path(path), getpass.getuser().lower()
    if path.read_bytes()[:2] == b"PK":                                      # the new types are zip files
        new = path.with_suffix(".new")
        with zipfile.ZipFile(path) as a, zipfile.ZipFile(new, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as b:
            for name in a.namelist():
                data = a.read(name)
                if name.startswith("docProps/") and name.endswith(".xml"):
                    for t in ("dc:creator", "cp:lastModifiedBy", "Company", "Manager"):
                        data = re.sub(rf"<{t}>[^<]*</{t}>".encode(), f"<{t}></{t}>".encode(), data)
                assert who.encode() not in data.lower(), f"{path.name}: {name} has the user name"
                b.writestr(zipfile.ZipInfo(name, (2026, 12, 27, 0, 0, 0)), data, zipfile.ZIP_DEFLATED)
        new.replace(path)
    data = path.read_bytes().lower()
    assert who.encode() not in data and who.encode("utf-16-le") not in data, f"{path.name} has the user name"


def excel(work):
    app = office("Excel")
    try:
        app.DisplayAlerts = False
        b = app.Workbooks.Add()
        while b.Worksheets.Count < 2:
            b.Worksheets.Add(None, b.Worksheets(b.Worksheets.Count))
        s = b.Worksheets(1)
        s.Name = "Savings"
        s.Range("A1").Value = "Savings with compound interest"
        s.Range("A3:B4").Value = (("Starting amount", 1000), ("Interest rate", .1))
        s.Range("A6:D6").Value = (("Year", "Start", "Interest", "End"),)
        for n in range(1, 6):
            r = 6 + n
            s.Range(f"A{r}").Value = n
            s.Range(f"B{r}:D{r}").Formula = ((("=B3" if n == 1 else f"=D{r - 1}"), f"=B{r}*$B$4", f"=B{r}+C{r}"),)
        s.Range("A13").Value, s.Range("C13").Formula = "Total interest", "=SUM(C7:C11)"
        s.Range("B3,B7:D13").NumberFormat, s.Range("B4").NumberFormat = "#,##0.00", "0%"
        s.Range("A1,A6:D6,A13:D13").Font.Bold = True
        c = s.Shapes.AddChart2(201, 51, 300, 20, 380, 220).Chart
        while c.SeriesCollection().Count:
            c.SeriesCollection(1).Delete()
        row = c.SeriesCollection().NewSeries()
        row.Name, row.Values, row.XValues = "Savings at the end of the year", s.Range("D7:D11"), s.Range("A7:A11")
        s = b.Worksheets(2)
        s.Name = "Loans"
        s.Range("A1:F1").Value = (("Loan", "You get", "Kind", "Rate", "Periods", "You pay back"),)
        s.Range("A2:E4").Value = (("A", 10000, "simple, by year", .12, 2), ("B", 10000, "compound, by year", .12, 2), ("C", 10000, "compound, by month", .01, 24))
        s.Range("F2").Formula, s.Range("F3").Formula, s.Range("F4").Formula = "=B2*(1+D2*E2)", "=B3*(1+D3)^E3", "=B4*(1+D4)^E4"
        s.Range("B2:B4,F2:F4").NumberFormat, s.Range("D2:D4").NumberFormat = "#,##0.00", "0%"
        s.Range("A1:F1").Font.Bold = True
        for s in b.Worksheets:
            s.Columns("A:F").AutoFit()
        b.RemoveDocumentInformation(99)
        b.SaveAs(str(work / "savings.xlsx"), 51)
        b.Close(False)
    finally:
        app.Quit()
    nobody(work / "savings.xlsx")
    shutil.move(work / "savings.xlsx", MONEY / "savings.xlsx")


def word(work):
    from PIL import Image, ImageDraw, ImageFont
    im = Image.new("RGB", (1200, 330), "#ffffff")                           # a picture for the document: the two years 1821 and 1822
    d, f, b = ImageDraw.Draw(im), ImageFont.truetype(str(FONTS / "arial.ttf"), 30), ImageFont.truetype(str(FONTS / "arialbd.ttf"), 34)
    d.line([60, 170, 1140, 170], fill="#1f5a3c", width=8)
    for x, date, what, up in ((120, "abr 1821", "o rei parte", 1), (480, "jan 1822", "Dia do Fico", 0), (840, "set 1822", "Independência", 1), (1060, "dez 1822", "coroação", 0)):
        d.ellipse([x - 16, 154, x + 16, 186], fill="#f2c14e", outline="#1f5a3c", width=5)
        d.text((x, 60 if up else 215), date, fill="#1f5a3c", font=b, anchor="mt")
        d.text((x, 105 if up else 260), what, fill="#222222", font=f, anchor="mt")
    im.quantize(32).save(work / "linha.png", optimize=True)
    app = office("Word")
    try:
        app.DisplayAlerts = 0
        doc = app.Documents.Add()
        doc.Content.LanguageID = 1046

        def add(text, style=-1, bold=False):
            at = doc.Content.End - 1
            doc.Content.InsertAfter(text + "\r")
            r = doc.Range(at, at + len(text))
            r.Style = doc.Styles(style)
            r.ListFormat.RemoveNumbers()
            r.Font.Bold = bold or style != -1
            return r

        add("Datas para a prova", -63)
        add("A corte no Brasil", -2)
        add("Estas datas caem muito na prova. Treine até saber sem olhar.")
        rows = (("Data", "O que aconteceu", "Por que importa"), ("28 jan 1808", "Abertura dos portos", "Fim do monopólio dos portugueses no comércio"),
                ("1º abr 1808", "Fábricas permitidas", "Acaba a proibição de 1785"), ("16 dez 1815", "Reino Unido", "O Brasil deixa de ser colônia"), ("6 mar 1817", "Revolução Pernambucana", "O Recife cria uma república"))
        t = doc.Tables.Add(doc.Range(doc.Content.End - 1, doc.Content.End - 1), len(rows), 3)
        t.Borders.Enable = True
        for i, r in enumerate(rows, 1):
            for j, x in enumerate(r, 1):
                t.Cell(i, j).Range.Text = x
        t.Rows(1).Range.Font.Bold = True
        add("O caminho até 1822", -2)
        some = []
        for x in ("Revolução do Porto (24 de agosto de 1820)", "O rei volta para Lisboa (26 de abril de 1821)", "Dia do Fico (9 de janeiro de 1822)", "Independência (7 de setembro de 1822)"):
            some.append(add(x))
        doc.Range(some[0].Start, some[-1].End).ListFormat.ApplyNumberDefault()
        add("A linha do tempo de 1821 e 1822:")
        doc.InlineShapes.AddPicture(str(work / "linha.png"), False, True, doc.Range(doc.Content.End - 1, doc.Content.End - 1)).Width = 420
        doc.Content.InsertAfter("\r")
        add("Depois de 1822", -2)
        at = add("A Constituição é de 1824 e foi outorgada. Portugal só reconheceu a Independência em 1825.")
        at.Find.Execute("outorgada")
        at.Collapse(0)
        doc.Footnotes.Add(at).Range.Text = "Outorgada: imposta pelo imperador, sem votação."
        add("Dica para a prova", bold=True)
        add("O Fico foi em janeiro e a Independência em setembro do mesmo ano.")
        doc.RemoveDocumentInformation(99)
        doc.SaveAs2(str(work / "datas.docx"), 16)
        doc.Close(0)
    finally:
        app.Quit(0)
    nobody(work / "datas.docx")
    shutil.move(work / "datas.docx", BRAZIL / "datas.docx")


SLIDES = """
El corazón
- Es un músculo hueco. Funciona como una bomba
- Impulsa la sangre por todo el cuerpo
- Tamaño: como un puño
- Lugar: en el centro del pecho. La punta mira hacia la izquierda

El lado derecho
- Recibe la sangre que vuelve del cuerpo
- Esa sangre tiene poco oxígeno
- La envía a los pulmones

El lado izquierdo
- Recibe la sangre que vuelve de los pulmones
- Esa sangre tiene mucho oxígeno
- La envía a todo el cuerpo

Aurículas y ventrículos
- Aurículas: las dos cavidades de arriba
-- Reciben la sangre
- Ventrículos: las dos cavidades de abajo
-- Envían la sangre fuera del corazón
- Cada lado tiene una aurícula y un ventrículo

Las cuatro cavidades
!heart
- 1 Aurícula derecha
- 2 Ventrículo derecho
- 3 Aurícula izquierda
- 4 Ventrículo izquierdo
> El dibujo muestra el corazón de frente. Por eso su lado derecho está a la izquierda de quien mira.

Las válvulas
- Son puertas de un solo sentido
- Se abren para que pase la sangre y se cierran para que no vuelva
- El corazón tiene cuatro válvulas

Las cuatro válvulas en una tabla
!table | Válvula, Lado, Está entre | Tricúspide, derecho, aurícula y ventrículo | Mitral, izquierdo, aurícula y ventrículo | Pulmonar, derecho, ventrículo y arteria pulmonar | Aórtica, izquierdo, ventrículo y aorta

La tricúspide y la mitral
- Tricúspide: lado derecho, con tres valvas
- Mitral: lado izquierdo, con dos valvas. También se llama bicúspide
- Las dos están entre la aurícula y el ventrículo
> Preguntar en clase: ¿qué válvula está en el lado derecho?

Las válvulas de salida
- Pulmonar: a la salida del ventrículo derecho
- Aórtica: a la salida del ventrículo izquierdo
- Evitan que la sangre vuelva al ventrículo

El tabique
- Es la pared entre el lado derecho y el izquierdo
- Por eso la sangre con poco oxígeno no se mezcla con la sangre con mucho oxígeno

Las venas cavas
- Son las dos venas mayores del cuerpo
- Superior: trae la sangre de la mitad de arriba del cuerpo
- Inferior: trae la sangre de la mitad de abajo
- Las dos llegan a la aurícula derecha

La arteria pulmonar
- Sale del ventrículo derecho y va a los pulmones
- Tiene dos ramas: una para cada pulmón
- ¡Ojo! Es una arteria, pero lleva sangre con poco oxígeno

Las venas pulmonares
- Son cuatro
- Llevan la sangre de los pulmones a la aurícula izquierda
- ¡Ojo! Son venas, pero llevan sangre con mucho oxígeno

La aorta
- Es la arteria principal del cuerpo
- Sale del ventrículo izquierdo
- Reparte la sangre con mucho oxígeno

Sangre con poco oxígeno
- El cuerpo ya usó el oxígeno
- La sangre lleva ahora dióxido de carbono
- Vuelve por las venas cavas a la aurícula derecha

La circulación pulmonar
!arrows | Ventrículo derecho | Arteria pulmonar | Pulmones | Venas pulmonares | Aurícula izquierda

El oxígeno entra en los pulmones
- El oxígeno pasa de los pulmones a la sangre
- El dióxido de carbono sale de la sangre
- Ocurre en los capilares de los alvéolos

Sangre con mucho oxígeno
- Llega a la aurícula izquierda por las venas pulmonares
- Pasa por la válvula mitral al ventrículo izquierdo

La circulación mayor
!arrows | Ventrículo izquierdo | Aorta | Todo el cuerpo | Venas cavas | Aurícula derecha

El circuito completo
!numbers
- Las venas cavas traen la sangre del cuerpo
- Aurícula derecha y ventrículo derecho
- Arteria pulmonar, pulmones y venas pulmonares
- Aurícula izquierda y ventrículo izquierdo
- La aorta lleva la sangre al cuerpo, y todo empieza otra vez

La sístole
- El músculo del corazón se contrae
- Primero las aurículas, después los ventrículos

La diástole
- El músculo del corazón se relaja
- Las cavidades se llenan de sangre

El latido
- Un latido es una sístole y una diástole
- Suena «lub-dub»
- «Lub»: se cierran la tricúspide y la mitral
- «Dub»: se cierran la aórtica y la pulmonar

El pulso
- Cada latido empuja la sangre, y eso se nota en las arterias
- Se mide en la muñeca o en el cuello
- Se usan los dedos índice y medio, nunca el pulgar

La frecuencia cardíaca
!chart | El pulso de Lucía (latidos por minuto) | En reposo, 70 | Caminar, 95 | Correr, 140
- Es el número de latidos por minuto
- Adulto en reposo: entre 60 y 100
"""

PULSE = """
Medir el pulso en casa
- La persona está en reposo: sentada o acostada
- Material: un reloj con segundos

Paso a paso
!numbers
- Pon los dedos índice y medio en la muñeca
- Cuenta los latidos durante 30 segundos
- Multiplica el resultado por 2
> Ejemplo: 36 latidos en 30 segundos son 72 latidos por minuto.

Dos errores
- Usar el pulgar: tiene su propio pulso, y te puedes confundir
- Medir justo después de correr: ese no es el pulso en reposo
"""


def chart(path, slide, title, rows):
    """Puts a column chart on a slide."""
    def points(some):
        return f'<c:ptCount val="{len(some)}"/>' + "".join(f'<c:pt idx="{i}"><c:v>{x}</c:v></c:pt>' for i, x in enumerate(some))

    xml = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<c:chartSpace xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><c:chart>
<c:title><c:tx><c:rich><a:bodyPr/><a:p><a:r><a:rPr lang="es-ES" sz="1600"/><a:t>{title}</a:t></a:r></a:p></c:rich></c:tx><c:overlay val="0"/></c:title><c:autoTitleDeleted val="0"/>
<c:plotArea><c:layout/><c:barChart><c:barDir val="col"/><c:grouping val="clustered"/><c:varyColors val="0"/><c:ser><c:idx val="0"/><c:order val="0"/>
<c:tx><c:strRef><c:f>Sheet1!$B$1</c:f><c:strCache>{points([title])}</c:strCache></c:strRef></c:tx>
<c:spPr><a:solidFill><a:srgbClr val="C94A4A"/></a:solidFill></c:spPr><c:invertIfNegative val="0"/>
<c:dLbls><c:txPr><a:bodyPr/><a:p><a:pPr><a:defRPr sz="1600"/></a:pPr><a:endParaRPr lang="es-ES"/></a:p></c:txPr><c:showLegendKey val="0"/><c:showVal val="1"/><c:showCatName val="0"/><c:showSerName val="0"/><c:showPercent val="0"/><c:showBubbleSize val="0"/></c:dLbls>
<c:cat><c:strRef><c:f>Sheet1!$A$2:$A${len(rows) + 1}</c:f><c:strCache>{points([r[0] for r in rows])}</c:strCache></c:strRef></c:cat>
<c:val><c:numRef><c:f>Sheet1!$B$2:$B${len(rows) + 1}</c:f><c:numCache><c:formatCode>General</c:formatCode>{points([r[1] for r in rows])}</c:numCache></c:numRef></c:val></c:ser>
<c:gapWidth val="80"/><c:axId val="111"/><c:axId val="222"/></c:barChart>
<c:catAx><c:axId val="111"/><c:scaling><c:orientation val="minMax"/></c:scaling><c:delete val="0"/><c:axPos val="b"/><c:tickLblPos val="nextTo"/><c:crossAx val="222"/></c:catAx>
<c:valAx><c:axId val="222"/><c:scaling><c:orientation val="minMax"/><c:min val="0"/></c:scaling><c:delete val="1"/><c:axPos val="l"/><c:crossAx val="111"/></c:valAx></c:plotArea><c:plotVisOnly val="1"/></c:chart></c:chartSpace>"""
    frame = ('<p:graphicFrame><p:nvGraphicFramePr><p:cNvPr id="99" name="Chart"/><p:cNvGraphicFramePr/><p:nvPr/></p:nvGraphicFramePr><p:xfrm><a:off x="6100000" y="1650000"/><a:ext cx="5460000" cy="4190000"/></p:xfrm>'
             '<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/chart"><c:chart xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart" '
             'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" r:id="rId99"/></a:graphicData></a:graphic></p:graphicFrame>')
    change = {f"ppt/slides/slide{slide}.xml": ("</p:spTree>", frame + "</p:spTree>"),
              f"ppt/slides/_rels/slide{slide}.xml.rels": ("</Relationships>", '<Relationship Id="rId99" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/chart" Target="../charts/chart1.xml"/></Relationships>'),
              "[Content_Types].xml": ("</Types>", '<Override PartName="/ppt/charts/chart1.xml" ContentType="application/vnd.openxmlformats-officedocument.drawingml.chart+xml"/></Types>')}
    new = path.with_suffix(".new")
    with zipfile.ZipFile(path) as a, zipfile.ZipFile(new, "w", zipfile.ZIP_DEFLATED) as b:
        for name in a.namelist():
            data = a.read(name).decode("utf8") if name in change else a.read(name)
            b.writestr(name, data.replace(*change[name]) if name in change else data)
        b.writestr("ppt/charts/chart1.xml", xml)
    new.replace(path)


def powerpoint(work):
    svg = (HERE.parent / "look" / "heart.svg").read_text("utf8")
    (work / "heart.html").write_text(f"<!doctype html><meta charset=utf-8><style>body{{margin:0;background:#fff}}svg{{width:760px;height:830px;padding:10px}}</style>{svg}", "utf8")
    (work / "shot.mjs").write_text(f"import {{ open }} from '{(HERE.parent / 'browser.mjs').as_uri()}'; const b = await open();"
                                   f"try {{ const p = await b.page('{(work / 'heart.html').as_uri()}', {{ width: 780, height: 850 }}); await p.wait(500); await p.shot('heart.png', {{ full: true }}); }} finally {{ await b.close(); }}", "utf8")
    subprocess.run(["node", "shot.mjs"], cwd=work, check=True, timeout=60)
    app = office("PowerPoint")

    def rgb(x):
        return int(x[4:6] + x[2:4] + x[0:2], 16)

    def make(text, file, kind, color):
        p = app.Presentations.Add(False)
        p.PageSetup.SlideWidth, p.PageSetup.SlideHeight = 960, 540
        master, charts = p.SlideMaster, []
        master.Theme.ThemeFontScheme.MajorFont(1).Name = master.Theme.ThemeFontScheme.MinorFont(1).Name = "Segoe UI"
        for n, block in enumerate(re.split(r"\n\n+", text.strip()), 1):
            title, *lines = block.split("\n")
            points, notes = [x for x in lines if x.startswith("-")], [x[2:] for x in lines if x.startswith("> ")]
            what, *parts = [x.strip() for x in next((x[1:] for x in lines if x.startswith("!")), "").split("|")]
            s = p.Slides.AddSlide(n, master.CustomLayouts(2 if points else 6))
            head = s.Shapes.Title
            head.TextFrame.TextRange.Text = title
            head.TextFrame.TextRange.Font.Size, head.TextFrame.TextRange.Font.Bold = 36, True
            head.TextFrame.TextRange.Font.Color.RGB = rgb(color)
            head.Top, head.Height = 24, 80
            if points:
                body = s.Shapes(2)
                body.Top, body.Height = 120, 380
                body.TextFrame.TextRange.Text = "\r".join(x.lstrip("- ") for x in points)
                body.TextFrame.TextRange.Font.Size = 26
                for i, x in enumerate(points, 1):
                    para = body.TextFrame.TextRange.Paragraphs(i)
                    para.IndentLevel = 2 if x.startswith("--") else 1
                    if what == "numbers":
                        para.ParagraphFormat.Bullet.Type = 2
                if what in ("heart", "chart"):
                    body.Width = 400
            if what == "heart":
                s.Shapes.AddPicture(str(work / "heart.png"), False, True, 500, 95, 385, 420)
            elif what == "table":
                rows = [x.split(", ") for x in parts]
                t = s.Shapes.AddTable(len(rows), len(rows[0]), 70, 130, 820, 300).Table
                for i, r in enumerate(rows, 1):
                    for j, x in enumerate(r, 1):
                        t.Cell(i, j).Shape.TextFrame.TextRange.Text = x
            elif what == "arrows":
                before = None
                for i, x in enumerate(parts):
                    box = s.Shapes.AddShape(5, 40 + i * 182, 230, 150, 90)
                    box.TextFrame.TextRange.Text, box.TextFrame.TextRange.Font.Size = x, 19
                    box.TextFrame.MarginLeft = box.TextFrame.MarginRight = 2
                    box.Fill.ForeColor.RGB = rgb("3b78c9" if (i < 3) == (parts[0].endswith("derecho")) else "c94a4a")
                    if before:
                        a = s.Shapes.AddConnector(1, 0, 0, 10, 10)
                        a.ConnectorFormat.BeginConnect(before, 4)
                        a.ConnectorFormat.EndConnect(box, 2)
                        a.Line.EndArrowheadStyle, a.Line.Weight, a.Line.ForeColor.RGB = 2, 3, rgb("333333")
                    before = box
            elif what == "chart":
                charts.append((n, parts[0], [x.split(", ") for x in parts[1:]]))
            if notes:
                s.NotesPage.Shapes.Placeholders(2).TextFrame.TextRange.Text = "\r".join(notes)
        p.RemoveDocumentInformation(99)
        p.SaveAs(str(work / file), kind)
        p.Close()
        for some in charts:                                                 # a presentation without a window cannot make a chart
            chart(work / file, *some)
        if charts:                                                          # PowerPoint reads it and writes its own version
            p = app.Presentations.Open(str(work / file), False, False, False)
            p.SaveCopyAs(str(work / ("new-" + file)), kind)
            p.Close()
            (work / ("new-" + file)).replace(work / file)
        nobody(work / file)
        shutil.move(work / file, HEART / file)

    try:
        make(SLIDES, "corazon.pptx", 24, "9b2f2f")
        make(PULSE, "pulso.ppt", 1, "1f5a7a")
    finally:
        app.Quit()


def old(work):
    app = office("Word")
    try:
        d = app.Documents.Open(str(BRAZIL / "datas.docx"), False, True, False)
        d.SaveAs2(str(work / "datas.doc"), 0)
        d.Password = "secret"
        d.SaveAs2(str(work / "locked.doc"), 0)
        d.Close(0)
    finally:
        app.Quit(0)
    app = office("Excel")
    try:
        app.DisplayAlerts = False
        b = app.Workbooks.Open(str(MONEY / "savings.xlsx"), 0, True)
        b.SaveAs(str(work / "savings.xls"), 56)
        b.SaveAs(str(work / "locked.xls"), 56, "secret")
        b.Close(False)
    finally:
        app.Quit()
    app = office("PowerPoint")
    try:
        p = app.Presentations.Open(str(HEART / "pulso.ppt"), True, False, False)
        p.Password = "secret"
        p.SaveCopyAs(str(work / "locked.ppt"), 1)
        p.Close()
        p = app.Presentations.Open(str(HEART / "corazon.pptx"), True, False, False)
        for n in range(p.Slides.Count, 0, -1):                              # three slides stay: text, the heart (hidden) and the arrows
            if n not in (4, 5, 16):
                p.Slides(n).Delete()
        p.Slides(2).SlideShowTransition.Hidden = True
        p.SaveCopyAs(str(work / "hidden.pptx"), 24)
        p.Close()
    finally:
        app.Quit()
    for file in ("datas.doc", "savings.xls", "locked.doc", "locked.xls", "locked.ppt", "hidden.pptx"):
        nobody(work / file)
        shutil.move(work / file, OLD / file)


if __name__ == "__main__":
    PARTS = {"pdf": pdf, "photos": photos, "excel": excel, "word": word, "powerpoint": powerpoint, "old": old}
    for folder in (MONEY, HEART, BRAZIL, OLD):
        folder.mkdir(parents=True, exist_ok=True)
    shutil.copy(HERE / "words.txt", MONEY / "words.txt")
    with tempfile.TemporaryDirectory(prefix="mastery-samples-") as t:
        for name in sys.argv[1:] or PARTS:
            PARTS[name](Path(t))
            print("ready:", name, flush=True)
