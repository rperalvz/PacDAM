#!/usr/bin/env python3
"""Genera los recursos gráficos propios del juego.

Salidas (en assets/skins/):
  - uiskin.png     Hoja de sprites de 165x120. Respeta las posiciones de celda
                   declaradas en uiskin.atlas (personaje, enemigos, punto y cursor).
  - laberinto.png  Fondo de 560x620 (28x31 celdas de 20 px) dibujado a partir de la
                   matriz de core/src/vrrz/pacdam/engine/actors/Laberinto.kt.
  - pacfont.fnt / pacfont.png
                   Fuente bitmap (formato texto de BMFont, el que lee libGDX)
                   rasterizada desde una TTF libre. Por defecto, DejaVu Sans Bold.

Uso:
  python3 tools/generar_recursos.py [--ttf RUTA_A_FUENTE.ttf]

Requiere Pillow (pip install Pillow). La salida es determinista: ejecutar el
script dos veces produce los mismos ficheros.
"""

import argparse
import math
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

RAIZ = Path(__file__).resolve().parent.parent
SKINS = RAIZ / "assets" / "skins"
ATLAS = SKINS / "uiskin.atlas"
LABERINTO_KT = RAIZ / "core" / "src" / "vrrz" / "pacdam" / "engine" / "actors" / "Laberinto.kt"
TTF_POR_DEFECTO = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
TAM_HOJA = (165, 120)  # mismo tamaño que la hoja original a la que sustituye

SS = 8  # factor de supermuestreo para los sprites

# Paleta propia
PROTA = (255, 140, 66)
PROTA_BORDE = (122, 46, 14)
OJO = (250, 250, 250)
PUPILA = (20, 16, 40)
ENEMIGOS = {
    "bly": (142, 68, 236),   # violeta
    "pyn": (214, 51, 108),   # rosa frambuesa
    "ink": (61, 125, 216),   # azul acero
    "cly": (143, 154, 43),   # oliva
}
ASUSTADO = (154, 160, 181)
ASUSTADO_FLASH = (235, 235, 245)
PUNTO = (255, 232, 163)
CURSOR = (27, 27, 58)
MURO_RELLENO = (25, 18, 51)
MURO_BORDE = (46, 196, 182)

# Desplazamiento de la mirada según la dirección (en unidades de celda 0..1)
MIRADA = {"r": (1, 0), "l": (-1, 0), "u": (0, -1), "d": (0, 1)}


def oscurecer(c, f=0.45):
    return tuple(int(v * f) for v in c)


def leer_atlas(ruta):
    """Devuelve {nombre: (x, y, ancho, alto)} y el tamaño esperado de la hoja."""
    regiones, nombre = {}, None
    xy = size = None
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        if not linea.strip() or linea.strip().endswith(".png"):
            continue
        if not linea.startswith(" "):
            nombre = linea.strip()
            continue
        clave, _, valor = linea.strip().partition(":")
        if clave == "xy":
            xy = tuple(int(v) for v in valor.split(","))
        elif clave == "size":
            size = tuple(int(v) for v in valor.split(","))
            regiones[nombre] = (*xy, *size)
    ancho = max(x + w for x, y, w, h in regiones.values())
    alto = max(y + h for x, y, w, h in regiones.values())
    return regiones, (ancho, alto)


def lienzo(w, h):
    img = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
    return img, ImageDraw.Draw(img)


def reducir(img, w, h):
    return img.resize((w, h), Image.BOX)


# --- Personaje -------------------------------------------------------------

def dibujar_prota(apertura_grados, direccion):
    """Círculo con boca en cuña, contorno oscuro y un ojo."""
    n = 15
    img, d = lienzo(n, n)
    c = n * SS / 2
    r = 6.6 * SS
    angulo_dir = {"r": 0, "d": 90, "l": 180, "u": 270, None: 0}[direccion]
    caja = [c - r, c - r, c + r, c + r]
    borde = 1.1 * SS
    if apertura_grados <= 0:
        d.ellipse(caja, fill=PROTA_BORDE)
        d.ellipse([caja[0] + borde, caja[1] + borde, caja[2] - borde, caja[3] - borde], fill=PROTA)
    else:
        a = apertura_grados / 2
        d.pieslice(caja, angulo_dir + a, angulo_dir - a + 360, fill=PROTA_BORDE)
        ri = r - borde
        cajai = [c - ri, c - ri, c + ri, c + ri]
        d.pieslice(cajai, angulo_dir + a + 6, angulo_dir - a - 6 + 360, fill=PROTA)
    # Ojo: por encima de la boca (o a un lado si mira arriba/abajo)
    ox, oy = {"r": (0.15, -0.42), "l": (-0.15, -0.42), "u": (0.42, 0.1),
              "d": (-0.42, -0.1), None: (0.0, -0.42)}[direccion]
    ex, ey = c + ox * r, c + oy * r
    ro = 1.9 * SS
    d.ellipse([ex - ro, ey - ro, ex + ro, ey + ro], fill=OJO)
    mx, my = MIRADA.get(direccion, (0, 0))
    rp = 1.0 * SS
    px, py = ex + mx * 0.7 * SS, ey + my * 0.7 * SS
    d.ellipse([px - rp, py - rp, px + rp, py + rp], fill=PUPILA)
    return reducir(img, n, n)


# --- Enemigo: "babosa" de un solo ojo --------------------------------------

def dibujar_enemigo(color, direccion, fotograma, asustado=False):
    n = 15
    img, d = lienzo(n, n)
    s = SS
    aplast = 0.6 if fotograma == 1 else 0.0  # el fotograma 1 se aplasta un poco
    izq, der = (1.6 - aplast) * s, (13.4 + aplast) * s
    arriba, abajo = (2.2 + aplast) * s, 13.6 * s
    borde = 1.0 * s
    cuerpo_borde = oscurecer(color)

    def silueta(dd, inset, relleno):
        l, rr, t, b = izq + inset, der - inset, arriba + inset, abajo - inset
        radio = (rr - l) / 2
        # cúpula
        dd.ellipse([l, t, rr, t + 2 * radio], fill=relleno)
        # cuerpo
        dd.rectangle([l, t + radio, rr, b - 1.2 * s], fill=relleno)
        # base con tres gotas redondas
        gotas = 3
        ancho_gota = (rr - l) / gotas
        for i in range(gotas):
            gx = l + ancho_gota * (i + 0.5)
            alto = 1.5 * s if (i + fotograma) % 2 == 0 else 0.9 * s
            dd.ellipse([gx - ancho_gota / 2, b - 2.4 * s, gx + ancho_gota / 2, b - 2.4 * s + 2 * alto],
                       fill=relleno)

    silueta(d, 0, cuerpo_borde if not asustado else oscurecer(color, 0.6))
    silueta(d, borde, color)

    cx = (izq + der) / 2
    cy = arriba + 5.0 * s
    if asustado:
        # ojos cerrados y boca recta
        for dx in (-2.2, 2.2):
            d.line([cx + (dx - 1.1) * s, cy, cx + (dx + 1.1) * s, cy], fill=PUPILA, width=int(0.9 * s))
        d.line([cx - 2.0 * s, cy + 3.4 * s, cx + 2.0 * s, cy + 3.4 * s], fill=PUPILA, width=int(0.8 * s))
    else:
        ro = 3.0 * s
        d.ellipse([cx - ro, cy - ro, cx + ro, cy + ro], fill=OJO)
        mx, my = MIRADA[direccion]
        rp = 1.4 * s
        px, py = cx + mx * 1.4 * s, cy + my * 1.4 * s
        d.ellipse([px - rp, py - rp, px + rp, py + rp], fill=PUPILA)
        # ceja inclinada para darle carácter
        d.line([cx - 3.0 * s, cy - 3.8 * s, cx + 3.0 * s, cy - 3.0 * s], fill=cuerpo_borde, width=int(0.9 * s))
    return reducir(img, n, n)


# --- Punto ------------------------------------------------------------------

def dibujar_punto():
    n = 15
    img, d = lienzo(n, n)
    c = n * SS / 2
    r = 2.6 * SS
    d.polygon([(c, c - r), (c + r, c), (c, c + r), (c - r, c)], fill=PUNTO)
    return reducir(img, n, n)


def generar_hoja():
    regiones, tam = leer_atlas(ATLAS)
    assert tam[0] <= TAM_HOJA[0] and tam[1] <= TAM_HOJA[1], f"El atlas no cabe en {TAM_HOJA}"
    hoja = Image.new("RGBA", TAM_HOJA, (0, 0, 0, 0))

    def poner(nombre, sprite):
        x, y, w, h = regiones[nombre]
        assert sprite.size == (w, h), (nombre, sprite.size, (w, h))
        hoja.alpha_composite(sprite, (x, y))

    for dr in "rlud":
        poner(f"pac_{dr}0", dibujar_prota(80, dr))
        poner(f"pac_{dr}1", dibujar_prota(38, dr))
    poner("pac_o", dibujar_prota(0, None))

    for base, color in ENEMIGOS.items():
        for dr in "rlud":
            for f in (0, 1):
                poner(f"{base}_{dr}{f}", dibujar_enemigo(color, dr, f))
    poner("f_00", dibujar_enemigo(ASUSTADO, "r", 0, asustado=True))
    poner("f_01", dibujar_enemigo(ASUSTADO, "r", 1, asustado=True))
    poner("f_10", dibujar_enemigo(ASUSTADO_FLASH, "r", 0, asustado=True))
    poner("f_11", dibujar_enemigo(ASUSTADO_FLASH, "r", 1, asustado=True))

    poner("pacdot", dibujar_punto())
    x, y, w, h = regiones["cursor"]
    hoja.alpha_composite(Image.new("RGBA", (w, h), (*CURSOR, 255)), (x, y))

    faltan = set(regiones) - {n for n in regiones if hoja.crop(
        (regiones[n][0], regiones[n][1], regiones[n][0] + regiones[n][2],
         regiones[n][1] + regiones[n][3])).getbbox()}
    assert not faltan, f"Regiones sin dibujar: {faltan}"
    hoja.save(SKINS / "uiskin.png", optimize=True)
    print(f"uiskin.png {hoja.size}, {len(regiones)} regiones")


# --- Laberinto ----------------------------------------------------------------

def leer_matriz(ruta):
    texto = ruta.read_text(encoding="utf-8")
    bloque = texto[texto.index("val laberinto"):texto.index("var pacdots")]
    filas = re.findall(r"arrayOf\(\s*([\d,\s]+?)\s*\)", bloque)
    matriz = [[int(v) for v in f.replace("\n", "").split(",") if v.strip()] for f in filas]
    assert len({len(f) for f in matriz}) == 1, "Filas de longitud distinta"
    return matriz


def generar_laberinto(celda=20, margen=4, grosor=2):
    matriz = leer_matriz(LABERINTO_KT)
    filas, cols = len(matriz), len(matriz[0])
    k = 4  # supermuestreo
    W, H = cols * celda * k, filas * celda * k

    # Pasillos (valor 1) ensanchados por el margen; el resto es muro
    pasillo = Image.new("L", (W, H), 0)
    dp = ImageDraw.Draw(pasillo)
    m = margen * k
    for y, fila in enumerate(matriz):
        for x, v in enumerate(fila):
            if v == 1:
                x0, y0 = x * celda * k, y * celda * k
                dp.rectangle([x0 - m, y0 - m, x0 + celda * k + m - 1, y0 + celda * k + m - 1], fill=255)
    # Esquinas redondeadas
    pasillo = pasillo.filter(ImageFilter.GaussianBlur(m * 0.9)).point(lambda v: 255 if v >= 128 else 0)
    muro = pasillo.point(lambda v: 255 - v)
    # Borde: parte del muro que toca un pasillo
    pasillo_ancho = pasillo.filter(ImageFilter.MaxFilter(2 * grosor * k + 1))
    borde = Image.composite(pasillo_ancho, Image.new("L", (W, H), 0), muro)

    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    img.paste(Image.new("RGBA", (W, H), (*MURO_RELLENO, 255)), (0, 0), muro)
    img.paste(Image.new("RGBA", (W, H), (*MURO_BORDE, 255)), (0, 0), borde)
    img = img.resize((cols * celda, filas * celda), Image.BOX)
    img.save(SKINS / "laberinto.png", optimize=True)
    print(f"laberinto.png {img.size} ({cols}x{filas} celdas)")


# --- Fuente -------------------------------------------------------------------

CARACTERES = [chr(c) for c in range(32, 127)] + list("áéíóúÁÉÍÓÚñÑüÜ¿¡")


def generar_fuente(ttf, tam=30, pagina=512, contorno=2):
    fuente = ImageFont.truetype(ttf, tam)
    ascenso, descenso = fuente.getmetrics()
    base = ascenso + contorno
    alto_linea = ascenso + descenso + 2 * contorno
    img = Image.new("RGBA", (pagina, pagina), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    x = y = 1
    fila_alto = 0
    lineas = []
    for ch in CARACTERES:
        avance = round(fuente.getlength(ch))
        if ch == " ":
            lineas.append((ord(ch), 0, 0, 0, 0, 0, 0, avance))
            continue
        l, t, r, b = fuente.getbbox(ch, anchor="ls", stroke_width=contorno)
        w, h = r - l, b - t
        if x + w + 1 > pagina:
            x, y = 1, y + fila_alto + 2
            fila_alto = 0
        assert y + h < pagina, "La página de la fuente se ha quedado pequeña"
        d.text((x - l, y - t), ch, font=fuente, anchor="ls", fill=(255, 255, 255, 255),
               stroke_width=contorno, stroke_fill=(20, 16, 40, 255))
        lineas.append((ord(ch), x, y, w, h, l, base + t, avance))
        x += w + 2
        fila_alto = max(fila_alto, h)
    usado = y + fila_alto + 1
    alto_pagina = 1 << math.ceil(math.log2(usado))
    img = img.crop((0, 0, pagina, alto_pagina))
    img.save(SKINS / "pacfont.png", optimize=True)

    nombre = ImageFont.truetype(ttf, tam).getname()
    salida = [
        f'info face="{" ".join(nombre)}" size={tam} bold=1 italic=0 charset="" unicode=1 '
        f"stretchH=100 smooth=1 aa=1 padding=0,0,0,0 spacing=1,1",
        f"common lineHeight={alto_linea} base={base} scaleW={pagina} scaleH={alto_pagina} pages=1 packed=0",
        'page id=0 file="pacfont.png"',
        f"chars count={len(lineas)}",
    ]
    for cid, cx, cy, w, h, xo, yo, adv in lineas:
        salida.append(f"char id={cid} x={cx} y={cy} width={w} height={h} "
                      f"xoffset={xo} yoffset={yo} xadvance={adv} page=0 chnl=0")
    (SKINS / "pacfont.fnt").write_text("\n".join(salida) + "\n", encoding="utf-8")
    print(f"pacfont.fnt/png {pagina}x{alto_pagina}, {len(lineas)} caracteres, fuente {' '.join(nombre)}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--ttf", default=TTF_POR_DEFECTO, help="Fuente TTF libre para pacfont (por defecto DejaVu Sans Bold)")
    args = p.parse_args()
    generar_hoja()
    generar_laberinto()
    generar_fuente(args.ttf)


if __name__ == "__main__":
    main()
