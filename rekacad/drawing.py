"""First-angle A4 templates. All layout coordinates in paper millimetres."""

import math
from pathlib import Path

import ezdxf
import ezdxf.zoom
import reportlab
from ezdxf.enums import TextEntityAlignment
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

from .design import Flange, Issue

pdfmetrics.registerFont(
    TTFont("Vera", str(Path(reportlab.__file__).parent / "fonts/Vera.ttf"))
)
weights = {
    "OUTLINE": 0.50,
    "CENTER": 0.25,
    "HIDDEN": 0.25,
    "DIM": 0.25,
    "SECTION": 0.25,
    "FRAME": 0.7,
    "CUT": 0.5,
    "TEXT": 0.25,
}


def num(v):
    return f"{v:.3f}".rstrip("0").rstrip(".")


class Sheet:
    def __init__(self, path, k, width=297, height=210):
        self.w, self.h = width, height
        self.k = k
        self.path = path
        self.pdf = canvas.Canvas(
            str(path / "drawing.pdf"),
            pagesize=(width * mm, height * mm),
            invariant=True,
        )
        self.pdf.scale(mm, mm)
        self.pdf.setStrokeColorRGB(0, 0, 0)
        self.pdf.setFillColorRGB(0, 0, 0)
        self.doc = ezdxf.new("R2010", setup=True, units=4)
        self.ms = self.doc.modelspace()
        self.doc.header["$MEASUREMENT"] = 1
        for prefix, scale in [("", k), ("P", 1)]:
            self.doc.header[f"${prefix}EXTMIN"] = (0, 0, 0)
            self.doc.header[f"${prefix}EXTMAX"] = (width / scale, height / scale, 0)
        self.labels = []
        self.doc.linetypes.add("RC_AXIS", pattern=[12.75, 10, -1, 0.75, -1])
        self.doc.linetypes.add("RC_HIDDEN", pattern=[4, 3, -1])
        for layer, w in weights.items():
            self.doc.layers.add(
                layer,
                lineweight=round(w * 100),
                linetype={
                    "CUT": "RC_AXIS",
                    "CENTER": "RC_AXIS",
                    "HIDDEN": "RC_HIDDEN",
                }.get(layer, "Continuous"),
            )
        self.doc.header["$LTSCALE"] = 1 / k
        layout = self.doc.layout()
        layout.page_setup(size=(width, height), margins=(0, 0, 0, 0), units="mm")
        layout.add_viewport(
            center=(width / 2, height / 2),
            size=(width, height),
            view_center_point=(width / 2 / k, height / 2 / k),
            view_height=height / k,
        )

    def style(self, layer):
        self.pdf.setLineWidth(weights[layer])
        self.pdf.setDash(
            {"CUT": [10, 1, 0.75, 1], "CENTER": [10, 1, 0.75, 1], "HIDDEN": [3, 1]}.get(
                layer, []
            )
        )
        return dict(layer=layer)

    def line(self, x, y, u, v, layer="OUTLINE", pdfonly=False):
        attrs = self.style(layer)
        self.pdf.line(x, y, u, v)
        if not pdfonly:
            self.ms.add_line(
                (x / self.k, y / self.k), (u / self.k, v / self.k), dxfattribs=attrs
            )

    def poly(self, pts, layer="OUTLINE"):
        for a, b in zip(pts, pts[1:]):
            self.line(*a, *b, layer)

    def circle(self, x, y, r, layer="OUTLINE", start=None):
        attrs = self.style(layer)
        if start is None:
            self.pdf.circle(x, y, r)
            self.ms.add_circle((x / self.k, y / self.k), r / self.k, dxfattribs=attrs)
        else:
            self.pdf.arc(x - r, y - r, x + r, y + r, start, 90)
            self.ms.add_arc(
                (x / self.k, y / self.k),
                r / self.k,
                start,
                start + 90,
                dxfattribs=attrs,
            )

    def text(self, x, y, value, h=3, vertical=False, pdfonly=False):
        width = pdfmetrics.stringWidth(value, "Vera", h)
        w, l = (h, width) if vertical else (width, h)
        if min(
            x - w / 2 - 20,
            y - l / 2 - 10,
            self.w - x - w / 2 - 10,
            self.h - y - l / 2 - 10,
        ) < 0.35 or any(
            abs(x - a) < (w + c) / 2 and abs(y - b) < (l + d) / 2
            for a, b, c, d in self.labels
        ):
            raise Issue("SHEET_OVERFLOW", label=value)
        self.labels.append((x, y, w, l))
        g = self.pdf
        g.saveState()
        g.translate(x, y)
        g.rotate(90 if vertical else 0)
        g.setFont("Vera", h)
        g.drawCentredString(0, -0.35 * h, value)
        g.restoreState()
        if not pdfonly:
            self.ms.add_text(
                value,
                height=0.74 * h / self.k,
                rotation=90 if vertical else 0,
                dxfattribs=dict(layer="TEXT"),
            ).set_placement(
                (x / self.k, y / self.k), align=TextEntityAlignment.MIDDLE_CENTER
            )

    def arrow(self, x, y, dx, dy, pdfonly=False):
        length = math.hypot(dx, dy)
        dx, dy = dx / length, dy / length
        for sign in (-0.33, 0.33):
            self.line(
                x, y, x + 2.5 * dx + sign * dy, y + 2.5 * dy - sign * dx, "DIM", pdfonly
            )

    def dim(self, a, b, edge, pos, label, vertical=False):
        def xy(x, y):
            return (y, x) if vertical else (x, y)

        direction = 1 if pos > edge else -1
        outside = b - a < pdfmetrics.stringWidth(label, "Vera", 3) + 6
        for x, sign in [(a, 1), (b, -1)]:
            self.line(
                *xy(x, edge + direction), *xy(x, pos + direction * 1.5), "DIM", True
            )
            self.arrow(*xy(x, pos), *xy(-sign if outside else sign, 0), True)
        self.line(*xy(a - 4 * outside, pos), *xy(b + 4 * outside, pos), "DIM", True)
        self.text(
            *xy((a + b) / 2, pos + (-2.5 if vertical else 2.5)),
            label,
            3.45,
            vertical,
            True,
        )

        def model(x, y):
            return tuple(v / self.k for v in xy(x, y))

        self.ms.add_linear_dim(
            base=model(a, pos),
            p1=model(a, edge),
            p2=model(b, edge),
            angle=90 if vertical else 0,
            text=label,
            override={
                "dimtxt": 2.5 / self.k,
                "dimasz": 2.5 / self.k,
                "dimgap": 0.75 / self.k,
                "dimexo": 1 / self.k,
                "dimexe": 1.5 / self.k,
                "dimtad": 1,
            },
            dxfattribs={"layer": "DIM"},
        ).render()

    def lead(self, x, y, u, v, label):
        side = 1 if u > x else -1
        length = pdfmetrics.stringWidth(label, "Vera", 3) + 3
        self.poly([(x, y), (u, v), (u + side * length, v)], "DIM")
        self.arrow(x, y, u - x, v - y)
        self.text(u + side * length / 2, v + 2.6, label)

    def finish(self, s):
        frame(self, s, round(1 / self.k))
        self.save(s.pattern.count)

    def save(self, min_circles=0, min_dimensions=3):
        self.pdf.save()
        dest = self.path / "drawing.dxf"
        # Retain editable DIMENSION entities but use simple TEXT in anonymous
        # blocks for readers that skip MTEXT inside a dimension.
        for dim in self.ms.query("DIMENSION"):
            block = dim.get_geometry_block()
            for label in list(block.query("MTEXT")):
                block.add_text(
                    label.plain_text(),
                    height=label.dxf.char_height,
                    rotation=label.dxf.rotation,
                    dxfattribs={"layer": "DIM"},
                ).set_placement(
                    label.dxf.insert, align=TextEntityAlignment.MIDDLE_CENTER
                )
                block.delete_entity(label)
        ezdxf.zoom.extents(self.ms)
        for layout, scale in [(self.ms, self.k), (self.doc.layout(), 1)]:
            layout.dxf.extmin = (15 / scale, 5 / scale, 0)
            layout.dxf.extmax = ((self.w - 5) / scale, (self.h - 5) / scale, 0)
        self.doc.saveas(dest)
        read = ezdxf.readfile(dest)
        audit = read.audit()
        if (
            audit.has_errors
            or read.header["$EXTMAX"][0] < (self.w - 5) / self.k
            or audit.has_fixes
            or read.units != 4
            or len(read.modelspace().query("DIMENSION")) < min_dimensions
            or len(read.modelspace().query("CIRCLE")) < min_circles
        ):
            raise Issue("EXPORT_MISMATCH", check="DXF audit")


def frame(g, s, factor):
    """Sheet layout in paper units, independent of the model-space scale."""
    w, h = g.w, g.h
    right = w - 10
    g.poly([(20, 10), (right, 10), (right, h - 10), (20, h - 10), (20, 10)], "FRAME")
    for x, sign in [(20, 1), (right, -1)]:
        g.line(x - sign * 5, h / 2, x + sign * 5, h / 2, "FRAME")
    for y, sign in [(10, 1), (h - 10, -1)]:
        g.line(w / 2, y - sign * 5, w / 2, y + sign * 5, "FRAME")
    base = right - 180
    g.poly([(base, 10), (base, 42), (right, 42)], "OUTLINE")
    g.line(base, 26, right, 26, "DIM")
    first = s.sheet.projection == "first_angle"
    title = getattr(
        s, "title", "Flange bertingkat" if isinstance(s, Flange) else "Pelat pemasangan"
    )

    def cell(x, y, width, label, value):
        if x:
            g.line(base + x, y, base + x, y + 16, "DIM")
        mid = base + x + width / 2
        g.text(mid, y + 12, label, 2.55)
        size = min(3.65, (width - 3) / pdfmetrics.stringWidth(value, "Vera", 1))
        if size < 2.4:
            raise Issue("SHEET_OVERFLOW", label=label)
        g.text(mid, y + 5.3, value, size)

    cell(0, 26, 68, "NAMA KOMPONEN", title.upper())
    cell(68, 26, 54, "NOMOR GAMBAR", s.part_id)
    cell(122, 26, 15, "REV", s.revision)
    cell(137, 26, 18, "LEMBAR", "1 / 1")
    cell(0, 10, 43, "PEMILIK", s.sheet.owner)
    cell(43, 10, 34, "DIGAMBAR", s.sheet.author)
    cell(77, 10, 34, "DIPERIKSA", s.sheet.checker)
    cell(111, 10, 27, "TANGGAL", s.sheet.date)
    cell(138, 10, 22, "SKALA", f"1:{factor}")
    cell(160, 10, 20, s.sheet.size, "mm")
    g.line(base + 155, 26, base + 155, 42, "DIM")
    u, v = (right - 23, right - 6) if first else (right - 12, right - 19)
    g.poly([(u, 33), (u, 37), (u + 9, 39), (u + 9, 31), (u, 33)], "OUTLINE")
    for r in (2, 4):
        g.circle(v, 35, r)
    g.line(right - 24, 35, right - 1, 35, "CENTER")
    g.line(v, 30.5, v, 39.5, "CENTER")
    g.text(right - 12.5, 28.5, "SUDUT I" if first else "SUDUT III", 2.5)
    g.line(20, 42, base, 42, "OUTLINE")
    x = (20 + base) / 2
    g.text(x, 36.5, "RekaCAD    /    DRAFT", 3.8)
    for y, label in [
        (29, "Material   " + s.sheet.material_name),
        (22, "Toleransi   " + s.sheet.tolerance),
        (15, "Periksa sebelum produksi"),
    ]:
        if pdfmetrics.stringWidth(label, "Vera", 3) > base - 24:
            raise Issue("SHEET_OVERFLOW", label=label)
        g.text(x, y, label, 3)


def hatch(g, x, y, w, h):
    for i in range(math.floor((x - y - h) / 2.4) + 1, math.ceil((x + w - y) / 2.4)):
        a = i * 2.4 - x + y + h
        g.line(
            x + max(0, a - h),
            y + max(0, h - a),
            x + min(w, a),
            y + min(h, h + w - a),
            "SECTION",
        )


def flange(g, s):
    p, b, k = s.pattern, s.base, g.k
    if p.count % 2 or p.start_deg != 0:
        raise Issue(
            "ANNOTATION_AMBIGUOUS", detail="A-A requires opposed holes aligned to X"
        )
    cx, cy, z = 153, 94, 151
    r, h, a, q, d = [
        v * k / 2
        for v in (b.diameter, s.hub.diameter, s.bore.diameter, p.pcd, p.diameter)
    ]
    t = b.thickness * k
    height = t + s.hub.height * k
    for v in (r, h, a):
        g.circle(cx, cy, v)
    g.circle(cx, cy, q, "CENTER")
    for i in range(p.count):
        angle = 2 * math.pi * i / p.count
        x, y = cx + q * math.cos(angle), cy + q * math.sin(angle)
        g.circle(x, y, d)
        g.line(x - d - 1.5, y, x + d + 1.5, y, "CENTER")
        g.line(x, y - d - 1.5, x, y + d + 1.5, "CENTER")
    g.line(cx, cy - r - 3, cx, cy + r + 3, "CENTER")
    g.line(cx - r - 10, cy, cx + r + 10, cy, "CUT")
    g.line(cx, z - 3, cx, z + height + 3, "CENTER")
    for sign in (-1, 1):

        def xx(v):
            return cx + sign * v

        x = xx(r + 9)
        g.line(x, cy, x, cy - 7, "DIM")
        g.arrow(x, cy, 0, -1)
        g.text(x, cy - 10, "A")
        g.line(xx(q), z - 2, xx(q), z + t + 2, "CENTER")
        g.poly(
            [
                (xx(a), z),
                (xx(a), z + height),
                (xx(h), z + height),
                (xx(h), z + t),
                (xx(q - d), z + t),
                (xx(q - d), z),
                (xx(a), z),
            ]
        )
        g.poly(
            [
                (xx(q + d), z),
                (xx(r), z),
                (xx(r), z + t),
                (xx(q + d), z + t),
                (xx(q + d), z),
            ]
        )
        for left, right, y, u in [
            (a, h, z, height),
            (h, q - d, z, t),
            (q + d, r, z, t),
        ]:
            hatch(g, min(xx(left), xx(right)), y, right - left, u)
    g.text(53, 165, "POTONGAN  A-A", 3.5)
    g.dim(cx - r, cx + r, z, 139, "Ø" + num(b.diameter))
    g.dim(cx - h, cx + h, z + height, 186, "Ø" + num(s.hub.diameter))
    g.dim(z, z + t, cx + r, cx + r + 11, num(b.thickness), True)
    g.dim(z, z + height, cx - h, cx - r - 11, num(b.thickness + s.hub.height), True)
    g.lead(
        cx - 0.7071 * a,
        cy + 0.7071 * a,
        78,
        115,
        "Ø" + num(s.bore.diameter) + " TEMBUS",
    )
    g.lead(cx + 0.7071 * q, cy - 0.7071 * q, 214, 56, "PCD Ø" + num(p.pcd))
    g.lead(
        cx + q + 0.7071 * d,
        cy + 0.7071 * d,
        214,
        116,
        f"{p.count} × Ø{num(p.diameter)} TEMBUS",
    )
    g.text(230, 109, "Jarak sudut sama", 2.8)


def plate(g, s):
    b, p, k = s.base, s.pattern, g.k
    w, h, t, r, d, dx, dy = [
        v * k
        for v in (
            b.length,
            b.width,
            b.thickness,
            b.radius,
            p.diameter / 2,
            p.offset_x,
            p.offset_y,
        )
    ]
    x, y, z = 153 - w / 2, 99 - h / 2, 157
    u, v = x + w, y + h
    for a in (x, u):
        g.line(a, y + r, a, v - r)
    for e in (y, v):
        g.line(x + r, e, u - r, e)
    for i, (a, e) in enumerate(
        [(u - r, v - r), (x + r, v - r), (x + r, y + r), (u - r, y + r)]
    ):
        g.circle(a, e, r, start=90 * i)
    g.poly([(x, z), (u, z), (u, z + t), (x, z + t), (x, z)])
    for a in (x + r, u - r):
        g.line(a, z, a, z + t)
    for a in (x + dx, u - dx):
        for e in (y + dy, v - dy):
            g.circle(a, e, d)
            g.line(a - d - 2, e, a + d + 2, e, "CENTER")
            g.line(a, e - d - 2, a, e + d + 2, "CENTER")
        g.line(a, z - 2, a, z + t + 2, "CENTER")
        for ex in (a - d, a + d):
            g.line(ex, z, ex, z + t, "HIDDEN")
    g.dim(x, u, z + t, 186, num(b.length))
    g.dim(z, z + t, u, u + 12, num(b.thickness), True)
    g.dim(y, v, x, x - 16, num(b.width), True)
    g.dim(x, x + dx, y + dy, y - 10, num(p.offset_x))
    g.dim(y, y + dy, u - dx, u + 12, num(p.offset_y), True)
    g.lead(
        u - dx + 0.7071 * d,
        v - dy + 0.7071 * d,
        u + 9,
        v + 3,
        "4 × Ø" + num(p.diameter) + " TEMBUS",
    )
    g.lead(x + r * 0.2929, v - r * 0.2929, x - 9, v + 10, "4 × R" + num(b.radius))
    g.text(153, 48, "Offset pusat simetris terhadap kedua sumbu", 3)


def draw(s, out):
    b = s.base
    flange_view = isinstance(s, Flange)
    w, h, t = (
        (b.diameter, b.diameter, b.thickness + s.hub.height)
        if flange_view
        else (b.length, b.width, b.thickness)
    )
    for factor in (1, 2, 5, 10, 20, 50):
        if (
            w / factor > 160
            or h / factor > (80 if flange_view else 70)
            or t / factor > 26
        ):
            continue
        if min(w, h) / factor < 20 or s.pattern.diameter / factor < 1.5:
            break
        g = Sheet(out, 1 / factor)
        try:
            (flange if flange_view else plate)(g, s)
            g.finish(s)
            return factor
        except Issue as e:
            if e.result["status"] != "SHEET_OVERFLOW":
                raise
    raise Issue("SHEET_OVERFLOW")
