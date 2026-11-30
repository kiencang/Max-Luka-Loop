"""Build Radon_Kit_Scan_Demo.pdf — a 3-page *scanned* (image-only, no text layer) Letter PDF.

Simulated public-health radon test kit packet (submission form, instructions, procedures) for
manually testing the scanned-PDF path of Luka-Loop / Max-Luka-Loop (OCR-style reading, Group B
figures, fallback `RenderPages` / `CropFromJson`).

Pipeline: clean pages (HTML -> Chrome PDF -> 200 dpi raster) -> scanner simulation (paper tone,
skew, blur, shadows, dust, noise, row jitter, JPEG at 150 dpi) -> image-only PDF.
Dependencies: Pillow, NumPy, PyMuPDF, a Chrome/Edge executable (no OCR/text layer is ever written).
All organisations, people and addresses below are fictional.
"""

from __future__ import annotations

import base64
import io
import math
import shutil
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import pymupdf
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

DEMO_DIR = Path(__file__).resolve().parent
OUT_PDF = DEMO_DIR / "Radon_Kit_Scan_Demo.pdf"

BROWSER_CANDIDATES = (
    Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
)
FONT_ARIAL = r"C:\Windows\Fonts\arial.ttf"
FONT_ARIAL_BOLD = r"C:\Windows\Fonts\arialbd.ttf"

RENDER_DPI = 200
SCAN_DPI = 150
JPEG_QUALITY = 62


def find_browser() -> Path:
    for path in BROWSER_CANDIDATES:
        if path.exists():
            return path
    for name in ("chrome", "msedge", "chromium"):
        found = shutil.which(name)
        if found:
            return Path(found)
    raise RuntimeError("Neither Chrome nor Edge executable was found on this machine.")


def png_uri(img: Image.Image) -> str:
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


# =============================================================================
# Artwork: barcodes, line-art icons, logos, canister "photograph"
# =============================================================================


def barcode_svg(seed: int, width: int = 120, height: int = 20) -> str:
    rng = np.random.default_rng(seed)
    x = 0.0
    parts = []
    while x < width - 2:
        w = float(rng.choice([1.0, 1.0, 2.0, 3.0]))
        if rng.random() < 0.55:
            parts.append(f'<rect x="{x:.1f}" y="0" width="{w:.1f}" height="{height}" fill="#000"/>')
        x += w + float(rng.choice([1.0, 1.0, 2.0]))
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">{"".join(parts)}</svg>'


def _canvas(size: int = 360) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    img = Image.new("RGBA", (size, size), (255, 255, 255, 0))
    return img, ImageDraw.Draw(img)


def _finish(img: Image.Image) -> Image.Image:
    return img.resize((img.width // 2, img.height // 2), Image.LANCZOS)


def icon_house_closed() -> Image.Image:
    img, d = _canvas()
    k = (0, 0, 0, 255)
    d.polygon([(40, 170), (180, 60), (320, 170)], outline=k, width=7)
    d.rectangle([70, 170, 290, 310], outline=k, width=7)
    d.rectangle([160, 220, 205, 310], outline=k, width=6)
    d.rectangle([90, 195, 140, 245], outline=k, width=5)
    d.line([(115, 195), (115, 245)], fill=k, width=4)
    d.line([(90, 220), (140, 220)], fill=k, width=4)
    d.rectangle([225, 195, 275, 245], outline=k, width=5)
    d.line([(250, 195), (250, 245)], fill=k, width=4)
    d.line([(225, 220), (275, 220)], fill=k, width=4)
    d.line([(40, 330), (320, 330)], fill=k, width=5)
    return _finish(img)


def icon_canister_on_table() -> Image.Image:
    img, d = _canvas()
    k = (0, 0, 0, 255)
    d.rectangle([40, 190, 320, 214], outline=k, width=6)
    d.line([(70, 214), (70, 330)], fill=k, width=7)
    d.line([(290, 214), (290, 330)], fill=k, width=7)
    d.ellipse([135, 110, 225, 135], outline=k, width=5)
    d.line([(135, 122), (135, 180)], fill=k, width=5)
    d.line([(225, 122), (225, 180)], fill=k, width=5)
    d.arc([135, 168, 225, 192], 0, 180, fill=k, width=5)
    d.line([(335, 190), (335, 330)], fill=k, width=4)
    d.polygon([(335, 190), (327, 206), (343, 206)], fill=k)
    d.polygon([(335, 330), (327, 314), (343, 314)], fill=k)
    d.line([(20, 330), (350, 330)], fill=k, width=5)
    return _finish(img)


def icon_no_zones() -> Image.Image:
    img, d = _canvas()
    k = (0, 0, 0, 255)
    d.arc([70, 90, 250, 200], 180, 360, fill=k, width=8)
    d.line([(160, 90), (160, 60)], fill=k, width=8)
    d.line([(160, 60), (240, 60)], fill=k, width=8)
    d.line([(240, 60), (240, 80)], fill=k, width=8)
    d.rectangle([232, 80, 248, 110], outline=k, width=5)
    for x in (212, 232, 252):
        d.line([(x, 125), (x - 8, 160)], fill=k, width=5)
    d.rectangle([60, 215, 300, 290], outline=k, width=7)
    d.line([(40, 60), (320, 320)], fill=k, width=13)
    d.line([(320, 60), (40, 320)], fill=k, width=13)
    return _finish(img)


def icon_clock() -> Image.Image:
    img, d = _canvas()
    k = (0, 0, 0, 255)
    d.ellipse([60, 40, 300, 280], outline=k, width=9)
    for i in range(12):
        a = math.radians(i * 30)
        d.line([(180 + 100 * math.sin(a), 160 - 100 * math.cos(a)), (180 + 116 * math.sin(a), 160 - 116 * math.cos(a))], fill=k, width=6)
    d.line([(180, 160), (180, 85)], fill=k, width=8)
    d.line([(180, 160), (235, 190)], fill=k, width=8)
    d.ellipse([172, 152, 188, 168], fill=k)
    font = ImageFont.truetype(FONT_ARIAL_BOLD, 54)
    d.text((180, 318), "48–96 h", font=font, fill=k, anchor="mm")
    return _finish(img)


def icon_seal_canister() -> Image.Image:
    img, d = _canvas()
    k = (0, 0, 0, 255)
    d.ellipse([70, 190, 290, 250], outline=k, width=7)
    d.line([(70, 220), (70, 285)], fill=k, width=7)
    d.line([(290, 220), (290, 285)], fill=k, width=7)
    d.arc([70, 255, 290, 315], 0, 180, fill=k, width=7)
    d.ellipse([85, 80, 275, 140], outline=k, width=7)
    d.line([(85, 110), (85, 150)], fill=k, width=6)
    d.line([(275, 110), (275, 150)], fill=k, width=6)
    d.line([(180, 60), (180, 10)], fill=k, width=6)
    d.polygon([(180, 168), (162, 140), (198, 140)], fill=k)
    d.line([(180, 150), (180, 185)], fill=k, width=6)
    return _finish(img)


def icon_form_pen() -> Image.Image:
    img, d = _canvas()
    k = (0, 0, 0, 255)
    d.rectangle([60, 30, 250, 320], outline=k, width=8)
    for y in (90, 135, 180, 225):
        d.line([(90, y), (220, y)], fill=k, width=5)
    d.line([(90, 275), (170, 275)], fill=k, width=5)
    d.polygon([(235, 300), (330, 150), (350, 165), (255, 315)], outline=k, width=6)
    d.polygon([(235, 300), (225, 335), (258, 318)], fill=k)
    return _finish(img)


def icon_mailer() -> Image.Image:
    img, d = _canvas()
    k = (0, 0, 0, 255)
    d.rectangle([40, 110, 320, 280], outline=k, width=8)
    d.line([(40, 110), (180, 215), (320, 110)], fill=k, width=7)
    d.line([(40, 280), (140, 195)], fill=k, width=5)
    d.line([(320, 280), (220, 195)], fill=k, width=5)
    d.polygon([(300, 40), (340, 70), (300, 100)], fill=k)
    d.line([(230, 70), (300, 70)], fill=k, width=7)
    return _finish(img)


def icon_calendar() -> Image.Image:
    img, d = _canvas()
    k = (0, 0, 0, 255)
    d.rectangle([50, 60, 310, 310], outline=k, width=8)
    d.line([(50, 125), (310, 125)], fill=k, width=8)
    d.line([(110, 35), (110, 85)], fill=k, width=9)
    d.line([(250, 35), (250, 85)], fill=k, width=9)
    for r in range(3):
        for c in range(4):
            x = 78 + c * 58
            y = 148 + r * 52
            d.rectangle([x, y, x + 32, y + 28], outline=k, width=4)
    d.line([(78, 148), (110, 176)], fill=k, width=5)
    d.line([(110, 148), (78, 176)], fill=k, width=5)
    return _finish(img)


def icon_do_not_use(kind: str) -> Image.Image:
    img, d = _canvas()
    k = (0, 0, 0, 255)
    if kind == "sump":
        d.rectangle([70, 140, 290, 290], outline=k, width=7)
        d.ellipse([110, 170, 250, 220], outline=k, width=6)
        d.line([(110, 195), (250, 195)], fill=k, width=4)
    else:
        d.rectangle([60, 230, 300, 300], outline=k, width=7)
        d.line([(100, 230), (100, 150), (150, 150)], fill=k, width=8)
        d.arc([60, 90, 240, 210], 190, 330, fill=k, width=7)
    d.line([(55, 55), (305, 305)], fill=k, width=13)
    d.line([(305, 55), (55, 305)], fill=k, width=13)
    return _finish(img)


def logo_house_radon() -> Image.Image:
    """Round agency seal with house + radiation trefoil motif (original artwork)."""
    s = 520
    img = Image.new("RGBA", (s, s), (255, 255, 255, 0))
    d = ImageDraw.Draw(img)
    k = (0, 0, 0, 255)
    d.ellipse([10, 10, s - 10, s - 10], fill=(40, 40, 40, 255))
    d.ellipse([34, 34, s - 34, s - 34], fill=(255, 255, 255, 255))
    d.ellipse([52, 52, s - 52, s - 52], outline=k, width=6)
    d.polygon([(110, 270), (260, 150), (410, 270)], outline=k, width=14)
    d.rectangle([140, 270, 380, 390], outline=k, width=14)
    cx, cy, r = 260, 330, 42
    d.ellipse([cx - 9, cy - 9, cx + 9, cy + 9], fill=k)
    for base in (90, 210, 330):
        d.pieslice([cx - r, cy - r, cx + r, cy + r], base - 30, base + 30, fill=k)
    font = ImageFont.truetype(FONT_ARIAL_BOLD, 40)
    d.text((s // 2, 98), "GVDHHS", font=font, fill=k, anchor="mm")
    return img.resize((s // 3, s // 3), Image.LANCZOS)


def logo_gv_seal() -> Image.Image:
    s = 360
    img = Image.new("RGBA", (s, s), (255, 255, 255, 0))
    d = ImageDraw.Draw(img)
    k = (0, 0, 0, 255)
    d.rounded_rectangle([8, 8, s - 8, s - 8], radius=48, outline=k, width=9)
    d.polygon([(70, 270), (130, 150), (180, 220), (225, 120), (300, 270)], outline=k, width=9)
    d.ellipse([230, 50, 300, 120], outline=k, width=8)
    d.arc([60, 285, 300, 330], 0, 180, fill=k, width=7)
    return img.resize((s // 3, s // 3), Image.LANCZOS)


def canister_photo(seed: int = 5) -> Image.Image:
    """Photograph-like shaded rendering of a charcoal radon canister (foil seal + red pull strip)."""
    rng = np.random.default_rng(seed)
    W, H = 760, 820
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    img = np.zeros((H, W, 3), np.float32)
    # Table / backdrop: soft gradient with subtle fibre texture.
    base = 0.80 - 0.18 * (yy / H) + 0.05 * np.sin(xx / 70.0)
    img[:] = np.stack([base * 0.96, base * 0.97, base], -1) * 255
    tex = rng.normal(0, 4.0, (H, W)).astype(np.float32)
    tex = np.array(Image.fromarray(np.clip(tex + 128, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.6))).astype(np.float32) - 128
    img += tex[..., None] * 1.5

    cx, cyt, rx, ry, h = 380.0, 330.0, 275.0, 105.0, 190.0
    cyb = cyt + h
    # Soft contact shadow.
    sh = Image.new("L", (W, H), 0)
    ImageDraw.Draw(sh).ellipse([cx - rx - 25, cyb - ry + 20, cx + rx + 55, cyb + ry + 60], fill=130)
    sh = np.array(sh.filter(ImageFilter.GaussianBlur(28))).astype(np.float32) / 255.0
    img *= (1 - 0.55 * sh[..., None])

    dx = (xx - cx) / rx
    s = np.sqrt(np.clip(1 - dx**2, 0, 1))
    side = (np.abs(dx) <= 1) & (yy >= cyt + ry * s) & (yy <= cyb + ry * s)
    # Side wall shading: left-lit plastic with specular band.
    shade = 0.92 - 0.50 * (dx + 0.25) ** 2 + 0.22 * np.exp(-((dx + 0.55) / 0.10) ** 2)
    wall = np.stack([shade * 232, shade * 236, shade * 240], -1)
    # Paper label band on the wall.
    lab = side & (yy > cyt + ry * s + 62) & (yy < cyt + ry * s + 150) & (np.abs(dx) < 0.78)
    wall[lab] = np.stack([shade * 250, shade * 248, shade * 240], -1)[lab]
    img[side] = wall[side]
    # Top face: rim ring, mesh disc, foil seal.
    r2 = dx**2 + ((yy - cyt) / ry) ** 2
    top = r2 <= 1.0
    rim = top & (r2 > 0.80)
    img[rim] = np.array([0.92 * 238, 0.92 * 240, 0.92 * 244], np.float32)
    inner = top & (r2 <= 0.80)
    light = 0.82 + 0.18 * (-dx) * 0.8
    mesh = np.sin(xx / 4.2) * np.sin(yy / 3.6)
    msh = (0.55 + 0.20 * (mesh > 0.25)) * light
    img[inner] = np.stack([msh * 215, msh * 218, msh * 222], -1)[inner]
    foil = top & (r2 <= 0.66) & (xx < cx + 0.50 * rx)
    fshade = (0.80 + 0.20 * np.sin(xx / 17.0 + yy / 31.0)) * light
    img[foil] = np.stack([fshade * 236, fshade * 238, fshade * 242], -1)[foil]
    strip = top & (np.abs(xx - (cx + 8)) < 7) & (yy < cyt + 36) & (yy > cyt - ry * 0.80)
    img[strip] = np.array([150, 28, 30], np.float32)
    tab = top & (xx > cx - 7) & (xx < cx + 23) & (yy > cyt - ry * 0.99) & (yy < cyt - ry * 0.80)
    img[tab] = np.array([165, 36, 38], np.float32)
    out = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(out)
    # Rim outlines + label text for realism.
    d.ellipse([cx - rx, cyt - ry, cx + rx, cyt + ry], outline=(95, 98, 104), width=3)
    d.arc([cx - rx, cyb - ry, cx + rx, cyb + ry], 0, 180, fill=(88, 92, 98), width=3)
    d.ellipse([cx - 0.894 * rx, cyt - 0.894 * ry, cx + 0.894 * rx, cyt + 0.894 * ry], outline=(120, 124, 130), width=2)
    f1 = ImageFont.truetype(FONT_ARIAL_BOLD, 22)
    f2 = ImageFont.truetype(FONT_ARIAL, 17)
    d.text((cx - 30, cyt + ry + 105), "RADON TEST CANISTER", font=f1, fill=(40, 40, 46), anchor="mm")
    d.text((cx - 30, cyt + ry + 134), "ID  RK-208841   EXPOSE 48–96 h", font=f2, fill=(50, 50, 56), anchor="mm")
    out = out.filter(ImageFilter.GaussianBlur(1.1))
    arr = np.array(out).astype(np.float32)
    arr += rng.normal(0, 3.5, arr.shape)
    gray = arr.mean(-1, keepdims=True)
    arr = 0.65 * arr + 0.35 * gray  # photographic desaturation
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGB")


# =============================================================================
# Clean pages (HTML, 612 x 792 pt, absolutely positioned like a scanned form)
# =============================================================================

BASE_CSS = """
@page { size: 612pt 792pt; margin: 0; }
* { box-sizing: border-box; margin: 0; padding: 0; }
html, body { background: #fff; color: #000; }
.page { position: relative; width: 612pt; height: 792pt; overflow: hidden; page-break-after: always; break-after: page; }
.page:last-child { page-break-after: auto; break-after: auto; }
.abs { position: absolute; }
.sans { font-family: Arial, Helvetica, sans-serif; }
.serif { font-family: "Times New Roman", Times, serif; }
.mono { font-family: "Courier New", monospace; }
"""


def form_page(bc1: str, bc2: str, bc3: str, bc4: str) -> str:
    def field(x: int, y: int, label: str, hint: str = "", value: str = "", lw: int = 160, align: str = "right") -> str:
        lx = x - lw - 6 if align == "right" else x
        val = f'<div class="abs mono" style="left:{x + 4}pt; top:{y - 11}pt; font-size:8.6pt; color:#222;">{value}</div>' if value else ""
        return (
            f'<div class="abs sans" style="left:{lx}pt; top:{y - 8}pt; width:{lw}pt; text-align:right; font-size:8.2pt; line-height:9pt; color:#111;">{label}</div>'
            f'<div class="abs" style="left:{x}pt; top:{y + 2}pt; width:150pt; border-top:0.5pt solid #777;"></div>'
            f'<div class="abs sans" style="left:{x + 2}pt; top:{y + 4}pt; font-size:5.6pt; color:#8a8a8a; white-space:nowrap;">{hint}</div>{val}'
        )

    left_fields = "".join([
        field(190, 253, "Test Start Date:", "yyyy-mm-dd", lw=100),
        field(190, 289, "Canister ID:", "printed on canister label", "RK-208841", lw=100),
        field(190, 325, "Test Location<br>(room):", "e.g., finished basement family room", lw=100),
        field(190, 361, "Floor Level:", "basement / 1st / 2nd / other", lw=100),
        field(190, 397, "Collector Phone:", "(555) 555-0100", lw=100),
        field(190, 433, "Test End Date:", "yyyy-mm-dd", lw=100),
        field(190, 469, "Collector<br>Signature:", "I attest the information provided is accurate", lw=100),
    ])
    right_fields = "".join([
        field(405, 253, "Test Start Time:", "24-hour clock, hh:mm", lw=105),
        field(405, 289, "Kit Lot Number:", "", "L2611-04", lw=105),
        field(405, 325, "Foundation Type:", "basement / slab / crawlspace", lw=105),
        field(405, 361, "Placement Height<br>above floor (in):", "20 in minimum", lw=105),
        field(405, 397, "Closed-House<br>Conditions (12 h):", "yes / no", lw=105),
        field(405, 433, "Test End Time:", "24-hour clock, hh:mm", lw=105),
        field(405, 469, "Collector:", "last name, first name", lw=105),
        field(405, 505, "Sample Category:", "", "Indoor Air", lw=105),
        field(405, 541, "County:", "Wells County", "WELLS", lw=105),
    ])
    return f"""
<section class="page sans">
  <div class="abs" style="left:28pt; top:32pt; font-size:9.6pt;">Order #: &nbsp;7412</div>
  <div class="abs" style="left:122pt; top:30pt;">{bc1}</div>
  <div class="abs" style="left:28pt; top:56pt; font-size:9.6pt;">Pages in Order: 1 of &nbsp;1</div>
  <div class="abs" style="left:28pt; top:80pt; font-size:9.6pt;">Containers in Order: 1</div>

  <div class="abs" style="left:212pt; top:33pt; font-size:9.6pt;">REPORT TO:</div>
  <div class="abs" style="left:212pt; top:57pt; font-size:9pt;">1187</div>
  <div class="abs" style="left:262pt; top:55pt;">{bc2}</div>
  <div class="abs mono" style="left:212pt; top:72pt; font-size:7.4pt; line-height:11pt;">HARTWELL, AMY<br>42 MAPLE RIDGE RD<br>ELKTON, GV 51204</div>

  <div class="abs" style="left:395pt; top:33pt; font-size:9.6pt;">BILL TO:</div>
  <div class="abs" style="left:395pt; top:57pt; font-size:9pt;">930</div>
  <div class="abs" style="left:430pt; top:55pt;">{bc3}</div>
  <div class="abs mono" style="left:395pt; top:72pt; font-size:7.4pt; line-height:11pt;">GV DEPT OF HEALTH &amp; HUMAN SERVICES<br>900 CAPITOL SQUARE BLVD<br>GRANITE FALLS, GV 51200</div>

  <div class="abs" style="left:203pt; top:27pt; width:1pt; height:78pt; background:#555;"></div>
  <div class="abs" style="left:387pt; top:27pt; width:1pt; height:78pt; background:#555;"></div>
  <div class="abs" style="left:98pt; top:112pt; width:1pt; height:530pt; background:#333;"></div>
  <div class="abs" style="left:0; top:112pt; width:612pt; height:0.8pt; background:#555;"></div>

  <div class="abs" style="left:226pt; top:128pt; width:176pt; height:14pt; background:#0b0b0b; color:#fff; text-align:center; font-size:8.8pt; line-height:14pt;">Requested Analyses/Tests</div>
  <div class="abs" style="left:108pt; top:152pt; font-size:8.2pt;">SHORT-TERM RADON TEST: ACTIVATED CHARCOAL CANISTER (2&ndash;7 DAY EXPOSURE)</div>
  <div class="abs" style="left:108pt; top:171pt; width:440pt; font-size:7.8pt;">Radon-222 gas concentration by gamma-ray spectrometry (picocuries per liter, pCi/L)</div>
  <div class="abs" style="left:108pt; top:188pt; width:445pt; font-size:8.2pt; line-height:10.4pt;">PRINT LEGIBLY. Instructions for completing form are supplied in the Test Kit. For compliance questions, contact the Granite Valley Environmental Radiation Program at (555) 555-0142 or your regional office. For laboratory results or testing questions, contact the Granite Valley State Public Health Laboratory at (555) 555-0187.</div>

  <div class="abs" style="left:236pt; top:224pt; width:296pt; height:14pt; background:#0b0b0b; color:#fff; text-align:center; font-size:8.8pt; line-height:14pt;">Complete or correct the following information</div>
  {left_fields}{right_fields}

  <div class="abs" style="left:7pt; top:238pt; height:130pt; writing-mode:vertical-rl; transform:rotate(180deg); font-size:15.5pt; line-height:20pt; text-align:center; width:60pt; left:36pt;">Radon Test<br>Submission Form</div>

  <div class="abs" style="left:18pt; top:432pt; height:282pt; width:76pt; writing-mode:vertical-rl; transform:rotate(180deg); font-size:7.4pt; line-height:10.6pt;">
    Granite Valley Department of Health &amp; Human Services<br>State Public Health Laboratory<br>Environmental Radiation Program<br>610 Laboratory Way, Suite 4<br>Granite Falls, GV 51202<br>http://www.health.gv.example/radon<br>Dr. Marisol Okafor, Laboratory Director
  </div>
  <div class="abs" style="left:28pt; top:722pt;">{bc4}</div>
  <div class="abs" style="left:28pt; top:752pt; font-size:6pt;">GV 062026</div>

  <div class="abs" style="left:226pt; top:630pt; width:296pt; height:14pt; background:#0b0b0b; color:#fff; text-align:center; font-size:8.8pt; line-height:14pt;">For Laboratory Use Only - Please do not write below this line</div>
  <div class="abs" style="left:108pt; top:660pt; font-size:8.2pt;">Received By:</div>
  <div class="abs" style="left:170pt; top:670pt; width:150pt; border-top:0.5pt solid #777;"></div>
  <div class="abs" style="left:108pt; top:684pt; font-size:8.2pt;">Canister Seal Intact?&nbsp; &#9744; Yes &nbsp; &#9744; No</div>
  <div class="abs" style="left:108pt; top:702pt; font-size:8.2pt;">Date Printed: 2026-03-14</div>
  <div class="abs" style="left:108pt; top:720pt; font-size:8.2pt;">Canisters Received:</div>
  <div class="abs" style="left:190pt; top:730pt; width:130pt; border-top:0.5pt solid #777;"></div>

  <div class="abs" style="left:374pt; top:660pt; font-size:8.2pt;">Net Mass Gain (g):</div>
  <div class="abs" style="left:454pt; top:670pt; width:90pt; border-top:0.5pt solid #777;"></div>
  <div class="abs" style="left:374pt; top:684pt; font-size:8.2pt;">Evidence of Tampering:&nbsp; &#9744; Yes &nbsp; &#9744; No</div>
  <div class="abs" style="left:374pt; top:702pt; font-size:8.2pt;">Gamma Count Time (min):</div>
  <div class="abs" style="left:482pt; top:712pt; width:62pt; border-top:0.5pt solid #777;"></div>
  <div class="abs" style="left:374pt; top:720pt; font-size:8.2pt;">Detector ID:</div>
  <div class="abs" style="left:424pt; top:730pt; width:120pt; border-top:0.5pt solid #777;"></div>

  <div class="abs" style="left:424pt; top:742pt; width:150pt; height:42pt; border:0.7pt solid #aaa; color:#9a9a9a; text-align:center; font-size:8.6pt; line-height:11pt; padding-top:7pt;">PLACE THE ACCESSION<br>LABEL WITHIN THIS BOX</div>
  <div class="abs" style="left:108pt; top:752pt; font-size:9.4pt;">RUN ID &nbsp;____________</div>
  <div class="abs" style="left:232pt; top:752pt; font-size:9.4pt;">TRAY NO. ___________</div>
</section>
"""


def instructions_page(photo: Image.Image, logo_a: Image.Image, logo_b: Image.Image, logo_c: Image.Image) -> str:
    return f"""
<section class="page serif">
  <img class="abs" src="{png_uri(logo_a)}" style="left:14pt; top:14pt; width:58pt;">
  <img class="abs" src="{png_uri(logo_b)}" style="left:76pt; top:15pt; width:50pt;">
  <div class="abs sans" style="left:134pt; top:12pt; width:282pt; height:46pt; border:1.2pt solid #111; text-align:center; padding-top:4pt;">
    <div style="font-size:15pt; letter-spacing:0.4pt;">RADON TEST INSTRUCTIONS</div>
    <div style="font-size:8pt; margin-top:3pt;">SHORT-TERM INDOOR AIR TEST for RADON GAS ANALYSIS</div>
  </div>
  <img class="abs" src="{png_uri(logo_c)}" style="left:424pt; top:14pt; width:48pt;">
  <div class="abs sans" style="left:476pt; top:19pt; font-size:9pt; line-height:10.6pt; font-weight:700;">GRANITE VALLEY<br><span style="font-weight:400;">DEPARTMENT OF HEALTH<br>&amp; HUMAN SERVICES</span></div>

  <div class="abs" style="left:28pt; top:72pt; width:556pt; font-size:10.4pt; line-height:12.6pt;">
    This test kit and placement method are intended for homeowner screening of indoor radon gas and for special real-estate disclosure testing. Only canisters supplied by the Granite Valley State Public Health Laboratory (GVSPHL) and exposed in accordance with these instructions will be accepted for analysis. PLEASE READ THESE INSTRUCTIONS COMPLETELY BEFORE OPENING THE CANISTER.
  </div>
  <div class="abs" style="left:28pt; top:134pt; font-size:10.4pt; font-weight:700; text-decoration:underline;">Test Canisters:</div>
  <div class="abs" style="left:28pt; top:148pt; width:556pt; font-size:10.4pt; line-height:12.6pt;">
    Each canister from the GVSPHL contains about 70 g of activated coconut-shell charcoal sealed under a foil membrane. The charcoal adsorbs radon from room air and is weighed before and after exposure. <b>Do not open the canister, remove the mesh screen, or breathe into the container until the test is to begin.</b>
  </div>

  <div class="abs" style="left:28pt; top:208pt; font-size:10.4pt; font-weight:700;">Foil Seal &amp; Pull Strip:</div>
  <div class="abs" style="left:28pt; top:222pt; width:262pt; font-size:10.4pt; line-height:12.6pt;">
    Lift the red pull strip and peel the foil membrane completely off the top of the canister. Discard the foil. Do not touch the mesh screen or the charcoal bed. Do not attempt to re-seal the canister with the foil still attached.
  </div>

  <div class="abs" style="left:28pt; top:298pt; font-size:10.4pt; font-weight:700;">Mesh Screen &amp; Label:</div>
  <div class="abs" style="left:28pt; top:312pt; width:262pt; font-size:10.4pt; line-height:12.6pt;">
    The diffusion screen must stay clean and face upward. The ID label on the side wall (for example <b>RK-208841</b>) must match the ID written on the Submission Form.
  </div>

  <img class="abs" src="{png_uri(photo)}" style="left:300pt; top:206pt; width:190pt; border:0.6pt solid #888;">
  <svg class="abs" style="left:0; top:0;" width="612pt" height="792pt" viewBox="0 0 816 1056" fill="none" stroke="#000" stroke-width="1.7">
    <defs><marker id="ah" markerWidth="10" markerHeight="8" refX="9" refY="4" orient="auto"><path d="M0,0 L10,4 L0,8 z" fill="#000" stroke="none"/></marker></defs>
    <line x1="662" y1="335" x2="534" y2="352" marker-end="url(#ah)"/>
    <line x1="662" y1="367" x2="492" y2="376" marker-end="url(#ah)"/>
    <line x1="662" y1="410" x2="598" y2="392" marker-end="url(#ah)"/>
    <line x1="662" y1="522" x2="524" y2="457" marker-end="url(#ah)"/>
  </svg>
  <div class="abs sans" style="left:502pt; top:245pt; font-size:8.4pt;">Pull strip</div>
  <div class="abs sans" style="left:502pt; top:269pt; font-size:8.4pt;">Foil membrane</div>
  <div class="abs sans" style="left:502pt; top:296pt; font-size:8.4pt; line-height:10pt;">Mesh screen<br>(face up)</div>
  <div class="abs sans" style="left:502pt; top:384pt; font-size:8.4pt; line-height:10pt;">ID label<br>(must match form)</div>

  <div class="abs" style="left:28pt; top:384pt; font-size:10.4pt; font-weight:700; text-decoration:underline;">Exposure Window &amp; Closed-House Conditions:</div>
  <div class="abs" style="left:28pt; top:399pt; width:262pt; font-size:10.4pt; line-height:12.6pt;">
    Expose the canister for <b>at least 48 hours and no more than 96 hours</b> (2 to 4 days) for a standard screening test. Radon levels vary with weather, so keep windows and exterior doors closed, except for normal entry and exit, beginning <b>12 hours before</b> the test and throughout the exposure. <b>Tests shorter than 48 hours or longer than 7 days WILL NOT BE ANALYZED</b> because the charcoal either has not reached equilibrium or has become saturated with moisture. Normal heating and cooling may continue.
  </div>

  <div class="abs" style="left:28pt; top:545pt; font-size:10.4pt; font-weight:700;">Why Timing Matters:</div>
  <div class="abs" style="left:28pt; top:559pt; width:270pt; font-size:10.4pt; line-height:12.6pt;">
    Radon-222 decays with a half-life of 3.82 days, so radon captured on the charcoal is lost steadily after the canister is sealed. The laboratory must receive the canister <b>within 6 days of the end of the test</b>. Mail the canister the same day you end the test; do not hold it over a weekend.
  </div>

  <div class="abs" style="left:28pt; top:668pt; font-size:10.4pt; font-weight:700;">Test Record:</div>
  <div class="abs" style="left:28pt; top:682pt; width:270pt; font-size:10.4pt; line-height:12.6pt;">
    There is no pre-printed date on the canister. Please complete one Radon Test Submission Form for each canister. START DATE/TIME and END DATE/TIME and the CANISTER ID are REQUIRED. A form for each canister is included in this test kit.
  </div>

  <div class="abs sans" style="left:312pt; top:436pt; width:272pt; border:1.2pt solid #111; padding:7pt 9pt 9pt;">
    <div style="font-size:10pt; font-weight:700; margin-bottom:6pt;">For More Information, please contact:</div>
    <div class="serif" style="font-size:10.2pt; line-height:12.6pt;">
      Granite Valley Department of Health and Human Services<br>
      State Public Health Laboratory<br>
      Environmental Radiation Program<br>
      610 Laboratory Way, Suite 4<br>
      Granite Falls, GV 51202<br>
      <span style="display:inline-block; width:62pt;">Phone:</span>(555) 555-0187<br>
      <span style="display:inline-block; width:62pt;">FAX:</span>(555) 555-0188<br>
      <span style="display:inline-block; width:62pt;">Email:</span><u>radonlab@health.gv.example</u><br>
      <span style="display:inline-block; width:62pt;">Website:</span><u>www.health.gv.example/radon</u>
    </div>
  </div>

  <div class="abs sans" style="left:312pt; top:606pt; width:272pt; font-size:8.6pt; line-height:10.4pt;">
    <b>Interpreting your result:</b> 1 pCi/L = 37 Bq/m&sup3;. Results at or above 4.0 pCi/L (148 Bq/m&sup3;) call for a follow-up test or mitigation; results of 2.0&ndash;3.9 pCi/L should be considered for mitigation. No level of radon exposure is known to be risk-free.
  </div>

  <div class="abs sans" style="left:68pt; top:757pt; font-size:8.4pt;">Page 1 of 4</div>
  <div class="abs sans" style="left:430pt; top:759pt; font-size:8.2pt; font-weight:700;">RAD 12 Indoor Air (R03-2026)</div>
</section>
"""


def procedures_page(icons: dict[str, Image.Image]) -> str:
    def ic(name: str, left: float, top: float, w: float) -> str:
        return f'<img class="abs" src="{png_uri(icons[name])}" style="left:{left}pt; top:{top}pt; width:{w}pt;">'

    def cap(left: float, top: float, w: float, text: str, size: float = 5.8) -> str:
        return f'<div class="abs sans" style="left:{left}pt; top:{top}pt; width:{w}pt; font-size:{size}pt; line-height:7pt; text-align:center;">{text}</div>'

    return f"""
<section class="page serif">
  <div class="abs" style="left:0; top:24pt; width:612pt; text-align:center; font-size:17pt; font-weight:700; text-decoration:underline; text-underline-offset:2pt;">Radon Test Placement and Exposure Procedures</div>

  <div class="abs" style="left:118pt; top:62pt; width:378pt; font-size:10.1pt; line-height:12pt; font-weight:700;">
    Assemble the test supplies. Before you begin, wash your hands before handling the canister. Read the full instruction sheet and the Submission Form. Plan to start the test on a Monday through Wednesday so that the canister can be mailed before the weekend. <span style="font-weight:400;">The test location should be the <b>lowest level of the home that is lived in</b>. <b>Avoid kitchens, bathrooms, laundry rooms, closets, sump pits, crawl spaces and any space that is drafty or damp</b> because humidity and airflow distort the result. Follow the procedures below when you are ready to begin. Instructions for completing the Submission Form are on the previous page.</span>
  </div>

  <div class="abs" style="left:118pt; top:176pt; width:378pt; font-size:10.35pt; line-height:12.4pt;">
    <div style="margin-bottom:3pt;"><span style="display:inline-block; width:14pt;">1.</span><b>Begin closed-house conditions at least 12 hours before the test.</b> Keep windows and exterior doors closed except for normal entry and exit. Do not run whole-house fans, fireplaces or window air conditioners during the test. Do not begin the test during a severe storm or sustained winds above 30 mph.</div>
    <div style="margin-bottom:3pt;"><span style="display:inline-block; width:14pt;">2.</span><b>Select the test spot.</b> It must be at least <b>3 feet (90 cm)</b> from exterior doors, windows and exterior walls, out of direct sunlight, and away from heaters and humidifiers. <b>Do not</b> use a room with an uncovered sump pit.</div>
    <div style="margin-bottom:3pt;"><span style="display:inline-block; width:14pt;">3.</span><b>Place the canister on a table or shelf</b> so that the mesh screen is <b>20 inches (50 cm)</b> to 6 feet above the floor. Leave at least <b>4 inches (10 cm)</b> of free space on every side. <i>Also, do not place the canister on carpet, in a cabinet, or near an object that could block air movement.</i></div>
    <div style="margin-bottom:3pt;"><span style="display:inline-block; width:14pt;">4.</span>Lift the red pull strip and peel off the foil membrane. <b>Do not touch the charcoal or the screen.</b> Immediately write the <b>START date and time</b> on the form using waterproof ink, and keep the canister face up.</div>
    <div style="margin-bottom:3pt;"><span style="display:inline-block; width:14pt;">5.</span><b>Leave the canister undisturbed for 48 to 96 hours.</b> Do not move it, cover it, or place anything on top of it. A pet or a child should not be able to reach it.</div>
    <div style="margin-bottom:3pt;"><span style="display:inline-block; width:14pt;">6.</span>When the exposure ends, press the <b>plastic lid</b> tightly onto the canister and seal the seam with the supplied <b>tape</b>. Record the <b>END date and time</b> at once. If windows were opened, power failed or unusual weather occurred, note it in the comment box.</div>
    <div style="margin-bottom:3pt;"><span style="display:inline-block; width:14pt;">7.</span><b>Complete the GVDHHS State Public Health Laboratory Radon Test Submission Form</b> using waterproof ink. The canister ID, start time, end time and foundation type are required, and the form must match the canister label exactly.</div>
    <div style="margin-bottom:3pt;"><span style="display:inline-block; width:14pt;">8.</span>Place the sealed canister in the supplied zip bag, fold the form around it, and put both in the prepaid mailer. <b>Mail the package the same day</b>; the laboratory must receive it within 6 days. Do not use bubble pack stuffed around the canister, and do not ship it in a hot vehicle or a mailbox in direct sun.</div>
    <div style="margin-bottom:3pt;"><span style="display:inline-block; width:14pt;">9.</span>Results are reported in 5 to 7 business days by mail or secure e-mail. A result of 4.0 pCi/L (148 Bq/m&sup3;) or higher should be confirmed by a second short-term test or a 90-day test. Contact the Radon Program for guidance; do not attempt to treat your home before consulting a certified mitigation contractor.</div>
  </div>

  {ic('house', 28, 62, 62)}
  {cap(18, 124, 82, 'Closed house<br>(12 hours before)')}
  {ic('zones', 30, 168, 56)}
  {cap(16, 226, 88, 'Avoid kitchen,<br>bath, laundry, sump')}
  {ic('table', 28, 266, 62)}
  {cap(16, 330, 86, 'Mesh screen 20 in<br>(50 cm) above floor')}
  {ic('seal', 30, 384, 56)}
  {cap(14, 444, 92, 'Peel the foil,<br>do not touch charcoal')}
  {ic('clock', 28, 492, 62)}
  {cap(14, 556, 92, 'Expose 48 to 96 hours<br>undisturbed')}

  {ic('form', 518, 372, 54)}
  {cap(504, 430, 84, 'Complete the form<br>(waterproof ink)')}
  {ic('mailer', 518, 478, 56)}
  {cap(504, 538, 84, 'Mail the same day')}
  {ic('calendar', 518, 578, 54)}
  {cap(504, 634, 84, 'Lab receives it within<br>6 days')}

  <div class="abs sans" style="left:508pt; top:62pt; width:92pt; text-align:center; font-size:5.8pt; font-weight:700; line-height:7pt;">DO NOT PLACE HERE</div>
  {ic('nosump', 514, 74, 56)}
  {cap(502, 132, 86, 'SUMP PIT<br>DO NOT USE.', 5.4)}
  {ic('nobath', 514, 168, 56)}
  {cap(502, 226, 86, 'BATHROOM / KITCHEN<br>DO NOT USE.', 5.4)}
  <div class="abs sans" style="left:500pt; top:286pt; width:94pt; font-size:5.8pt; line-height:7pt; text-align:center;">Humid or drafty rooms<br>bias the result high or low.</div>

  <div class="abs sans" style="left:68pt; top:757pt; font-size:8.4pt;">Page 2 of 4</div>
  <div class="abs sans" style="left:430pt; top:759pt; font-size:8.2pt; font-weight:700;">RAD 12 Indoor Air (R03-2026)</div>
</section>
"""


def build_clean_pages(tmp_dir: Path) -> Path:
    icons = {
        "house": icon_house_closed(),
        "zones": icon_no_zones(),
        "table": icon_canister_on_table(),
        "seal": icon_seal_canister(),
        "clock": icon_clock(),
        "form": icon_form_pen(),
        "mailer": icon_mailer(),
        "calendar": icon_calendar(),
        "nosump": icon_do_not_use("sump"),
        "nobath": icon_do_not_use("bath"),
    }
    html = (
        "<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'><style>"
        + BASE_CSS
        + "</style></head><body>"
        + form_page(barcode_svg(11, 38, 15), barcode_svg(23, 30, 14), barcode_svg(31, 30, 14), barcode_svg(47, 46, 22))
        + instructions_page(canister_photo(), logo_house_radon(), logo_gv_seal(), logo_gv_seal())
        + procedures_page(icons)
        + "</body></html>"
    )
    html_path = tmp_dir / "clean.html"
    html_path.write_text(html, encoding="utf-8")
    raw_pdf = tmp_dir / "clean.pdf"
    user_data = tmp_dir / "browser_profile"
    user_data.mkdir(parents=True, exist_ok=True)
    cmd = [
        str(find_browser()), "--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check",
        f"--user-data-dir={user_data}", "--no-pdf-header-footer", f"--print-to-pdf={raw_pdf}", html_path.as_uri(),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=90, check=False)
    if proc.returncode != 0 or not raw_pdf.exists():
        raise RuntimeError(f"Browser PDF print failed (rc={proc.returncode}): {proc.stderr}")
    return raw_pdf


# =============================================================================
# Scanner simulation
# =============================================================================


def _smooth_noise(rng: np.random.Generator, h: int, w: int, scale: int) -> np.ndarray:
    small = rng.normal(0, 1, (max(2, h // scale), max(2, w // scale))).astype(np.float32)
    img = Image.fromarray(((small - small.min()) / (np.ptp(small) + 1e-6) * 255).astype(np.uint8))
    arr = np.array(img.resize((w, h), Image.BICUBIC)).astype(np.float32) / 255.0
    return arr - arr.mean()


def simulate_scan(clean: Image.Image, seed: int, angle_deg: float) -> Image.Image:
    rng = np.random.default_rng(seed)
    w, h = clean.size
    arr = np.array(clean.convert("RGB")).astype(np.float32)

    # 1) Toner / ink look: lift blacks slightly, soften whites, mild bleed from blur.
    arr = 22 + arr * (0.935)
    gray = arr.mean(-1, keepdims=True)
    arr = 0.88 * arr + 0.12 * gray

    # 2) Paper tone: warm off-white, low-frequency mottling, fine grain.
    paper = np.array([0.985, 0.978, 0.955], np.float32)
    arr *= paper
    arr += _smooth_noise(rng, h, w, 90)[..., None] * 16
    arr += rng.normal(0, 2.6, (h, w, 1)).astype(np.float32)

    # 3) Scanner lamp falloff: darker towards edges, soft shadow band along one long edge.
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx, ny = (xx - w / 2) / (w / 2), (yy - h / 2) / (h / 2)
    vign = 1.0 - 0.055 * (nx**2 + ny**2)
    edge = np.exp(-xx / (w * 0.035)) * 0.12 + np.exp(-(w - xx) / (w * 0.02)) * 0.05
    arr *= (vign - edge)[..., None]

    # 4) Faint show-through (mirrored back side) at a few percent.
    ghost = np.array(Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).transpose(Image.FLIP_LEFT_RIGHT).filter(ImageFilter.GaussianBlur(2.2))).astype(np.float32)
    arr = arr * 0.978 + (ghost.mean(-1, keepdims=True)) * 0.022
    arr = arr - 2.6 * (255 - ghost.mean(-1, keepdims=True)) / 255.0

    # 5) Dust specks and hairlines.
    pil = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(pil)
    for _ in range(int(rng.integers(26, 42))):
        x, y = float(rng.uniform(0, w)), float(rng.uniform(0, h))
        r = float(rng.choice([0.8, 1.0, 1.3, 1.8, 2.4]))
        v = int(rng.integers(95, 170))
        d.ellipse([x - r, y - r * float(rng.uniform(0.7, 1.4)), x + r, y + r], fill=(v, v, v))
    for _ in range(int(rng.integers(2, 4))):
        x, y = float(rng.uniform(0, w)), float(rng.uniform(0, h))
        ang = float(rng.uniform(0, math.pi))
        ln = float(rng.uniform(14, 52))
        v = int(rng.integers(150, 205))
        d.line([(x, y), (x + ln * math.cos(ang), y + ln * math.sin(ang))], fill=(v, v, v), width=1)
    sx = int(rng.integers(int(w * 0.08), int(w * 0.92)))
    streak = Image.new("L", (w, h), 0)
    ImageDraw.Draw(streak).line([(sx, 0), (sx + int(rng.integers(-3, 4)), h)], fill=14, width=1)
    pil = ImageChops.subtract(pil, Image.merge("RGB", (streak, streak, streak)))

    # 6) Optics: slight defocus, then mild scanner sharpening.
    pil = pil.filter(ImageFilter.GaussianBlur(0.85))
    pil = pil.filter(ImageFilter.UnsharpMask(radius=1.4, percent=55, threshold=2))

    # 7) Feed-roller jitter (tiny row shifts) + skew with light-gray scanner-lid fill at edges.
    a = np.array(pil)
    shifts = np.round(1.4 * np.sin(np.arange(h) / 53.0 + seed) + 0.7 * np.sin(np.arange(h) / 11.0)).astype(int)
    out = np.empty_like(a)
    for y in range(h):
        out[y] = np.roll(a[y], shifts[y], axis=0)
    pil = Image.fromarray(out)
    pil = pil.rotate(angle_deg, resample=Image.BICUBIC, expand=False, fillcolor=(228, 228, 226))
    pil = pil.transform(pil.size, Image.AFFINE, (1, 0.0008 * (seed % 3 - 1), 0, 0.0006, 1, 0), resample=Image.BICUBIC, fillcolor=(228, 228, 226))

    # 8) Sensor noise + downsample to scan resolution.
    n = np.array(pil).astype(np.float32) + rng.normal(0, 2.2, (h, w, 3))
    pil = Image.fromarray(np.clip(n, 0, 255).astype(np.uint8))
    target = (round(w * SCAN_DPI / RENDER_DPI), round(h * SCAN_DPI / RENDER_DPI))
    return pil.resize(target, Image.LANCZOS)


def build() -> Path:
    with tempfile.TemporaryDirectory(prefix="luka_scan_demo_") as tmp:
        tmp_dir = Path(tmp)
        raw_pdf = build_clean_pages(tmp_dir)
        src = pymupdf.open(raw_pdf)
        if len(src) != 3:
            n = len(src)
            src.close()
            raise RuntimeError(f"expected 3 clean pages, got {n}")

        doc = pymupdf.open()
        angles = (0.42, -0.31, 0.27)
        for i, page in enumerate(src):
            pix = page.get_pixmap(dpi=RENDER_DPI, alpha=False)
            clean = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
            if "--keep-clean" in __import__("sys").argv:
                clean.save(DEMO_DIR / f"_clean_p{i + 1}.png")
            scan = simulate_scan(clean, seed=40 + i, angle_deg=angles[i])
            buf = io.BytesIO()
            scan.save(buf, format="JPEG", quality=JPEG_QUALITY, subsampling=2, dpi=(SCAN_DPI, SCAN_DPI))
            new = doc.new_page(width=612, height=792)
            new.insert_image(new.rect, stream=buf.getvalue())
        src.close()

        doc.set_metadata({"title": "", "author": "", "subject": "", "keywords": "", "creator": "", "producer": "Scanner Capture 2.1"})
        doc.save(OUT_PDF, garbage=4, deflate=True)
        doc.close()

    check = pymupdf.open(OUT_PDF)
    text_chars = sum(len(p.get_text().strip()) for p in check)
    print(f"Built {OUT_PDF.name} ({len(check)}p, {OUT_PDF.stat().st_size / 1024:.1f} KB, text-layer chars: {text_chars})")
    check.close()
    if text_chars:
        raise RuntimeError("Scan PDF unexpectedly contains a text layer")
    return OUT_PDF


if __name__ == "__main__":
    build()
