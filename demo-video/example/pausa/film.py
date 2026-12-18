"""Build the 23-second Pausa promo from real UI states and an illustrated journal."""

import argparse
import json
import math
import random
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
import skia as sk

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from promo import proof, render

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("language", choices=["en", "es"])
parser.add_argument("action", choices=["proof", "render"])
args = parser.parse_args()
lang = args.language
en = lang == "en"
work = Path.cwd()
shots = work / "shots" / lang
meta = json.loads((shots / "meta.json").read_text())
navy = "1B2440"
gold = "F5B82E"
white = "FFFFFF"
paper = "FFFAEE"


def tr(a, b):
    return a if en else b


def clip(v):
    return min(1, max(0, v))


def ease(t, a, b):
    u = clip((t - a) / (b - a))
    return u**3 * (10 + u * (-15 + 6 * u))


def mix(a, b, u):
    return a + (b - a) * u


def paint(col, alpha=1):
    return sk.Paint(
        Color=(round(clip(alpha) * 255) << 24) | int(col, 16), AntiAlias=True
    )


def box(x, y, w, h, r, col, alpha=1):
    if h <= 0 or w <= 0:
        return
    c.drawRoundRect(sk.Rect.MakeXYWH(x, y, w, h), r, r, paint(col, alpha))


def line(points, color, width=1, opacity=1):
    p = sk.Path()
    p.moveTo(*points[0])
    for xy in points[1:]:
        p.lineTo(*xy)
    pen = paint(color, opacity)
    pen.setStyle(sk.Paint.kStroke_Style)
    pen.setStrokeWidth(width)
    pen.setStrokeCap(sk.Paint.kRound_Cap)
    pen.setStrokeJoin(sk.Paint.kRound_Join)
    c.drawPath(p, pen)


def poly(points, color, alpha=1):
    p = sk.Path()
    p.moveTo(*points[0])
    for xy in points[1:]:
        p.lineTo(*xy)
    p.close()
    c.drawPath(p, paint(color, alpha))


def disc(x, y, r, col, a=1):
    c.drawCircle(x, y, r, paint(col, a))


def clipbox(x, y, w, h, r=0):
    c.clipRRect(sk.RRect.MakeRectXY(sk.Rect.MakeXYWH(x, y, w, h), r, r), True)


def shadow(x, y, w, h, r, dy, sigma, a):
    pen = paint("081329", a)
    pen.setMaskFilter(sk.MaskFilter.MakeBlur(sk.BlurStyle.kNormal_BlurStyle, sigma))
    c.drawRoundRect(sk.Rect.MakeXYWH(x, y + dy, w, h), r, r, pen)


@lru_cache(None)
def face(name):
    pattern = "Liberation Serif" if name == "serif" else f"Inter Display:style={name}"
    path = subprocess.check_output(["fc-match", "-f", "%{file}", pattern], text=True)
    return sk.Typeface.MakeFromFile(path)


def txt(s, x, y, size, weight="Medium", color=navy, align="left", alpha=1, spacing=0):
    font = sk.Font(face(weight), size)
    font.setHinting(sk.FontHinting.kNone)
    font.setSubpixel(True)
    font.setEdging(sk.Font.Edging.kAntiAlias)
    width = font.measureText(s) + max(0, len(s) - 1) * spacing
    if align == "center":
        x -= width / 2
    if align == "right":
        x -= width
    pen = paint(color, alpha)
    if spacing:
        for ch in s:
            c.drawString(ch, x, y, font, pen)
            x += font.measureText(ch) + spacing
    else:
        c.drawString(s, x, y, font, pen)
    return width


@lru_cache(None)
def shot(name):
    return sk.Image.open(str(shots / (name + ".png"))).makeRasterImage()


def blit(im, x, y, w, h):
    c.drawImageRect(
        im, sk.Rect.MakeXYWH(x, y, w, h), sk.SamplingOptions(sk.FilterMode.kLinear)
    )


def logo(x, y, d):
    c.save()
    c.translate(x, y)
    c.scale(d / 128, d / 128)
    clipbox(0, 0, 128, 128, 28)
    box(0, 0, 128, 128, 0, navy)
    box(0, 70, 128, 58, 0, gold)
    for x in [36, 72]:
        box(x, 30, 20, 68, 5, white)
    c.restore()


def cursor(x, y, tap, scale=1):
    c.save()
    c.translate(x, y)
    c.scale(scale, scale)
    if 0 <= tap < 0.5:
        r = 13 + 60 * (1 - (1 - tap * 2) ** 3)
        pen = paint(navy, (1 - 2 * tap) ** 2 * 0.8)
        pen.setStyle(sk.Paint.kStroke_Style)
        pen.setStrokeWidth(5)
        c.drawCircle(0, 0, r, pen)
    k = 1 - 0.19 * math.exp(-(((tap + 0.04) / 0.085) ** 2))
    c.scale(k, k)
    arrow = [(-2, -3), (44, 34), (23, 36), (10, 54)]
    line(arrow + arrow[:1], white, 8)
    poly(arrow, "10162A")
    c.restore()


# A print-style lake panorama, reused on the journal page and in the closing shot.
@lru_cache(None)
def lake():
    global c
    original = c
    surf = sk.Surface(3200, 1200)
    c = surf.getCanvas()
    c.scale(2, 2)
    rng = random.Random(93)
    box(0, 0, 1600, 600, 0, "F9E6B9")
    disc(1040, 218, 134, gold)
    for x, y, w in [
        (32, 129, 315),
        (240, 118, 180),
        (757, 143, 242),
        (995, 151, 108),
        (1117, 111, 250),
        (1361, 93, 136),
        (581, 195, 235),
    ]:
        box(x, y, w, 4, 2, paper, 0.82)

    def ridge(points, col, noise):
        path = []

        def segment(x, y, X, Y):
            if X - x < 3:
                path.append((x, y))
                return
            u = rng.uniform(0.36, 0.64)
            a, b = (
                mix(x, X, u),
                mix(y, Y, u) + rng.uniform(-1, 1) * noise * (X - x) ** 0.66,
            )
            segment(x, y, a, b)
            segment(a, b, X, Y)

        for a, b in zip(points, points[1:]):
            segment(*a, *b)
        path.append(points[-1])
        poly(path + [(points[-1][0], 600), (points[0][0], 600)], col)

    ridge(
        [
            (0, 174),
            (188, 215),
            (300, 161),
            (411, 214),
            (540, 139),
            (641, 213),
            (689, 198),
            (824, 289),
            (946, 236),
            (1090, 300),
            (1261, 177),
            (1320, 210),
            (1550, 100),
            (1600, 115),
        ],
        "D8A256",
        0.96,
    )
    ridge(
        [
            (0, 169),
            (375, 315),
            (478, 267),
            (695, 340),
            (780, 317),
            (861, 348),
            (1235, 269),
            (1347, 188),
            (1447, 266),
            (1600, 210),
        ],
        "9B8069",
        0.7,
    )
    ridge(
        [
            (0, 125),
            (154, 207),
            (215, 209),
            (453, 321),
            (585, 341),
            (750, 393),
            (1100, 397),
            (1290, 318),
            (1487, 312),
            (1600, 238),
        ],
        "536676",
        0.57,
    )
    box(0, 391, 1600, 209, 0, "B3CFCE")
    for i in range(420):
        x = rng.uniform(0, 1600)
        y = rng.uniform(393, 600)
        box(
            x,
            y,
            rng.uniform(7, 94),
            rng.uniform(1, 3),
            1,
            rng.choice(["789BA4", "E9EBD6", "DDE3D8"]),
            0.58,
        )
    for i in range(53):
        y = rng.uniform(392, 596)
        w = rng.uniform(16, 123)
        box(
            1040 - w / 2 + rng.gauss(0, 27),
            y,
            w,
            3,
            1,
            rng.choice(["FFF5C9", "FFDD8E"]),
            0.97,
        )

    def trees(x0, x1, y0, y1, col, h):
        for i in range(int((x1 - x0) * 0.45)):
            x = rng.uniform(x0, x1)
            y = mix(y0, y1, (x - x0) / (x1 - x0))
            size = (
                rng.uniform(0.16, 1)
                * h
                * min(1, abs(x - (x1 if y1 > y0 else x0)) / 130)
            )
            poly(
                [(x - size * 0.17, y + 14), (x, y - size), (x + size * 0.17, y + 14)],
                col,
            )
        poly([(x0, y0), (x1, y1), (x1, max(y0, y1) + 18), (x0, max(y0, y1) + 18)], col)

    trees(0, 642, 299, 397, "2E4A5E", 56)
    trees(1190, 1600, 388, 295, "334B5A", 45)
    trees(0, 453, 349, 442, navy, 98)
    trees(1343, 1600, 446, 368, navy, 89)
    for x, y, h in [
        (74, 480, 334),
        (119, 515, 279),
        (165, 540, 349),
        (233, 530, 229),
        (295, 560, 202),
        (1411, 540, 177),
        (1490, 502, 259),
        (1559, 506, 325),
    ]:
        box(x - 4, y - h, 8, h + 70, 1, navy)
        for k in range(20):
            j = k / 20
            w = (0.02 + j * 0.16) * h * rng.uniform(0.56, 1.04)
            b = y - h + j * h * 0.85
            poly(
                [
                    (x, b - h * 0.07),
                    (x - w, b + h * 0.075),
                    (x, b + 0.05 * h),
                    (x + w, b + h * 0.075),
                ],
                navy,
            )
    ridge(
        [
            (0, 429),
            (255, 502),
            (512, 573),
            (627, 600),
            (1180, 600),
            (1353, 546),
            (1600, 447),
        ],
        navy,
        0.6,
    )
    for x, y, s in [
        (690, 134, 1),
        (745, 100, 0.72),
        (782, 125, 0.52),
        (1314, 129, 0.6),
    ]:
        line(
            [
                (x - 18 * s, y - 6 * s),
                (x - 7 * s, y - 4 * s),
                (x, y + 2 * s),
                (x + 6 * s, y - 4 * s),
                (x + 16 * s, y - 8 * s),
            ],
            navy,
            3 * s,
        )
    c = original
    pixels = surf.makeImageSnapshot().toarray()
    grain = np.random.default_rng(42).normal(0, 4, (1200, 3200, 1))
    pixels[:, :, :3] = np.clip(pixels[:, :, :3] + grain, 0, 255)
    return sk.Image.fromarray(pixels, colorType=sk.ColorType.kBGRA_8888_ColorType)


title = tr(["Set aside", "25 minutes."], ["Reserva", "25 minutos."])
motto = tr("Five seconds to think twice.", "Cinco segundos para pensártelo.")


def opening(t):
    box(0, 0, 1920, 1080, 0, paper)
    y = 808 - 73 * ease(t, 0, 3.8)
    box(0, y, 1920, 1080 - y, 0, gold)
    c.save()
    c.translate(138, 209 + 28 * (1 - ease(t, -0.25, 0.75)))
    logo(0, 0, 90)
    txt("Pausa", 110, 72, 78, "Bold", spacing=-2)
    for i, words in enumerate(title):
        a = ease(t, -0.23 + 0.14 * i, 0.62 + 0.14 * i)
        txt(
            words,
            -5,
            290 + i * 145 + 34 * (1 - a),
            145,
            "Bold",
            alpha=0.75 + 0.25 * a,
            spacing=-3.6,
        )
    c.restore()
    scale = 2.39 + 0.08 * ease(t, 0, 3.4)
    popup = shot("popup")
    popup_height = 300 * popup.height() / popup.width()
    x = 1396 - 150 * scale
    y = 547 - popup_height / 2 * scale + 68 * (1 - ease(t, -0.18, 0.85))
    c.save()
    c.translate(x, y)
    c.scale(scale, scale)
    shadow(0, 0, 300, popup_height, 13, 13, 13, 0.19)
    clipbox(0, 0, 300, popup_height, 13)
    blit(popup, 0, 0, 300, popup_height)
    c.restore()
    u = ease(t, 0.76, 2.42)
    pt = meta["start"]
    cursor(
        x + scale * (pt["x"] + pt["width"] * 0.75) + 860 * (1 - u),
        y
        + scale * (pt["y"] + pt["height"] * 0.65)
        + 540 * (1 - u)
        - 154 * math.sin(math.pi * u),
        t - 2.67,
        1.14,
    )
    cover = ease(t, 2.83, 3.43)
    box(0, 1080 * (1 - cover), 1920, 1080, 0, navy)


urltimes = [6, 6.08, 6.22, 6.32, 6.45, 6.54, 6.73, 6.83, 6.91, 7.04]
ending = tr(" a mirror.", " un espejo.")
endtimes = [16.32, 16.46, 16.58, 16.72, 16.8, 16.88, 17.04, 17.1, 17.24, 17.38, 17.55]


def journal(t):
    box(0, 0, 900, 500, 0, "FFFDFA")
    txt(
        tr("FIELD NOTES", "CUADERNO DE VIAJE"),
        122,
        64,
        14,
        "SemiBold",
        "526779",
        spacing=2.5,
    )
    line([(122, 80), (778, 80)], "D1D8D8", 1)
    txt(
        tr("A morning in the Pyrenees", "Una mañana en los Pirineos"),
        120,
        143,
        45,
        "serif",
    )
    c.save()
    clipbox(122, 175, 656, 209, 5)
    blit(lake(), 122, 156, 656, 246)
    c.restore()
    n = sum(t >= ts for ts in endtimes)
    phrase = tr("By sunrise, the lake was", "Al amanecer, el lago era") + ending[:n]
    w = txt(phrase, 122, 442, 28, "serif")
    if (t < 5.4 or t > 15.5) and (16.2 < t < 17.5 or int(t * 2.7) % 2 == 0):
        box(124 + w, 419, 1.5, 29, 0, navy)


def toolbar(t, gate):
    box(0, -58, 900, 58, 0, "FAFBFD")
    for i, col in enumerate(("F19080", "F4C459", "76BF9B")):
        disc(22 + i * 16, -29, 5.1, col)
    line([(93, -36), (85, -29), (93, -22)], navy, 1.8)
    line([(86, -29), (102, -29)], navy, 1.8)
    line([(126, -36), (134, -29), (126, -22)], "8992A1", 1.8)
    line([(118, -29), (133, -29)], "8992A1", 1.8)
    active = 5.56 <= t < 8
    if active:
        box(154, -50, 605, 42, 21, "6882AB")
    box(156, -48, 601, 38, 19, white if active else "EAF0F5")
    if active:
        path = "reddit.com"[: sum(t >= ts for ts in urltimes)]
        w = txt(path, 176, -23, 18, "Medium")
        if t < 7.36 or t > 7.72:
            box(177 + w, -39, 1.25, 21, 0, navy)
    else:
        if gate:
            logo(169, -38, 18)
        else:
            for j in range(2):
                line([(170, -32 + 7 * j), (184, -32 + 7 * j)], "556277", 1.5)
                disc(174 + j * 6, -32 + 7 * j, 2.4, "556277")
        txt("Pausa" if gate else "notes.test", 197, -23, 17, "Medium")
    logo(786, -42, 25)
    box(796, -29, 23, 15, 3, gold)
    txt("25", 807, -17, 13, "Bold", align="center")
    disc(851, -29, 13, "B2C7CD")
    for j in range(3):
        disc(882, -35 + j * 6, 1.45, navy)
    line([(0, -0.5), (900, -0.5)], "CBD4E0", 1)


def pause(t):
    n = max(0, 5 - int(t - 8))
    blit(shot(f"blue{n}"), 0, 0, 900, 500)
    if n:
        c.save()
        clipbox(0, 100 * (t - 8), 900, 500)
        blit(shot(f"yellow{n}"), 0, 0, 900, 500)
        c.restore()


def browser(t):
    box(0, 0, 1920, 1080, 0, navy)
    gate = 8 <= t < 15.5
    intro = ease(t, 3.43, 4.19)
    url = ease(t, 4.8, 6.1) - ease(t, 7.34, 8.25)
    zoom = ease(t, 9.12, 11.38) - ease(t, 15.44, 16.41)
    finish = ease(t, 15.44, 16.41) - ease(t, 18.13, 19.38)
    s = 1.48 + url * 1.08 + zoom * 1.34 + 0.67 * finish
    x = (
        960
        - 450 * 1.48
        - 174 * url
        - 210 * zoom
        - 301 * finish
        - 420 * zoom * (t >= 15.5)
    )
    y = 162 + 930 * (1 - intro) + 112 * url - 670 * zoom - 338 * finish
    c.save()
    clipbox(0, 0, 1920, 922)
    c.translate(x, y)
    c.scale(s, s)
    c.save()
    clipbox(0, -58, 900, 558, 15)
    if gate:
        pause(t)
    else:
        journal(t)
    toolbar(t, gate)
    c.restore()
    c.restore()
    if 11.9 < t < 15.56:
        f = ease(t, 11.9, 13.43)
        g = ease(t, 13.78, 15.21)
        a = meta["enter"]
        b = meta["back"]
        px = mix(a["x"] + a["width"] * 0.76, b["x"] + b["width"] * 0.82, g)
        py = (
            mix(a["y"] + a["height"] * 0.7, b["y"] + b["height"] * 0.7, g)
            - math.sin(math.pi * g) * 13
        )
        cursor(
            x + s * px + (1 - f) * 1210,
            y + s * py - (1 - f) * 295 + 65 * math.sin(math.pi * f),
            t - 15.44,
            1.06 * (1 - ease(t, 15.48, 15.55)),
        )
    for a, b, word in cues:
        if not a < t < b:
            continue
        opacity = ease(t, a, a + 0.37) - ease(t, b - 0.29, b)
        txt(
            word,
            960,
            1010 + 12 * (1 - opacity),
            53,
            "Medium",
            paper,
            "center",
            opacity,
            -0.45,
        )


cues = [
    (3.53, 5.45, tr("You’re mid-sentence.", "Estás a mitad de una frase.")),
    (5.45, 8.06, tr("Just a quick look at Reddit?", "¿Un vistazo rápido a Reddit?")),
    (
        8.06,
        12.76,
        tr(
            "Pausa adds a five-second wait to sites you choose.",
            "Pausa te da cinco segundos en las webs que elijas.",
        ),
    ),
    (
        12.76,
        15.56,
        tr("Go in for five minutes or go back.", "Entra cinco minutos o vuelve."),
    ),
    (15.56, 18.92, tr("Right where you left off.", "Justo donde lo dejaste.")),
]


def closing(t):
    a = ease(t, 18.55, 19.56)
    c.save()
    c.translate(0, 1080 * (1 - a))
    box(0, 0, 1920, 1080, 0, "F9E6B9")
    y = 425 - 25 * ease(t, 19, 23)
    blit(lake(), 0, y, 1920, 720)
    b = ease(t, 19.1, 20.06)
    c.translate(0, 48 * (1 - b))
    logo(596, 137, 177)
    txt("Pausa", 820, 285, 192, "Bold", spacing=-5)
    d = ease(t, 19.36, 20.28)
    txt(motto, 960, 428 + 30 * (1 - d), 69, "Medium", navy, "center", d, -0.8)
    c.restore()


def frame(t):
    global c
    c = surface.getCanvas()
    if t < 3.43:
        opening(t)
    else:
        if t < 19.56:
            browser(t)
        if t > 18.55:
            closing(t)
    return surface.makeImageSnapshot()


surface = sk.Surface(1920, 1080)
if args.action == "proof":
    times = [
        0.48,
        2.58,
        4.35,
        5.9,
        7.22,
        8.14,
        9.6,
        10.8,
        11.8,
        13.55,
        15.35,
        15.8,
        17.65,
        18.54,
        19.6,
        22,
    ]
    proof(frame, times, work / f"pausa-{lang}.jpg")
else:
    subtitles = [(0, 3.10, " ".join(title)), *cues, (19.57, 23, "Pausa\n" + motto)]
    render(frame, 23, work / "score.wav", subtitles, work / f"pausa-{lang}.mp4")
