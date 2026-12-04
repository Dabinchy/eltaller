"""
El Taller en vector a partir del JPG original (llave, franjas roja y azul y "EL TALLER" dentro de un
círculo negro). Saca el círculo y deja el logo transparente, en dos versiones:
  el-taller.svg         letras negras (fondo claro, impresiones)
  el-taller-oscuro.svg  letras blancas (modo oscuro de la web)

Uso: python vectorizar_taller.py marca/originales/el-taller.jpg carpeta_de_salida
"""
import pathlib
import sys

import numpy as np
import potrace
from PIL import Image
from scipy import ndimage

ESC = 4
src = sys.argv[1]
salida = pathlib.Path(sys.argv[2])
salida.mkdir(parents=True, exist_ok=True)
im0 = Image.open(src).convert("RGB")
a0 = np.asarray(im0).astype(int)
oscuro0 = a0.max(axis=2) < 110
lab, n = ndimage.label(oscuro0)
tam = ndimage.find_objects(lab)
circulo = [i + 1 for i, sl in enumerate(tam) if (sl[1].stop - sl[1].start) > 300]
# Borrar el círculo (y su borde suavizado) pintándolo de blanco
mascara_circulo = ndimage.binary_dilation(np.isin(lab, circulo), iterations=3)
a0[mascara_circulo] = 255
im = Image.fromarray(a0.astype(np.uint8)).resize((im0.width * ESC, im0.height * ESC), Image.LANCZOS)
a = np.asarray(im).astype(int)
r, g, b = a[..., 0], a[..., 1], a[..., 2]
def suave(m, sigma):
    m = ndimage.binary_closing(ndimage.binary_opening(m, iterations=2), iterations=2)
    return ndimage.gaussian_filter(m.astype(float), sigma) > 0.5
mascaras = {
    "rojo": suave((r > 110) & (r - g > 40) & (r - b > 40), 5.0),
    "azul": suave((b > 90) & (b - r > 50), 5.0),
    "texto": suave(a.max(axis=2) < 120, 3.2),
}
def franja(m):
    filas = np.nonzero(m.sum(axis=1) > 0.6 * m.shape[1] * 0.5)[0]
    # el bloque de filas más largo y continuo es la franja
    grupos = np.split(filas, np.nonzero(np.diff(filas) > 1)[0] + 1)
    g = max(grupos, key=len)
    cols = np.nonzero(m[g[len(g) // 2]])[0]
    return g[0], g[-1] + 1, cols.min(), cols.max() + 1

FRANJAS = {}
for color in ("rojo", "azul"):
    fy0, fy1, fx0, fx1 = franja(mascaras[color])
    FRANJAS[color] = (fy0, fy1, fx0, fx1)
    m = mascaras[color].copy()
    m[fy0 + 3 * ESC:fy1 - 3 * ESC, :] = False          # la franja se dibuja aparte; queda la llave
    mascaras[color] = m | False
union = mascaras["rojo"] | mascaras["azul"] | mascaras["texto"]
for fy0, fy1, fx0, fx1 in FRANJAS.values():
    union[fy0:fy1, fx0:fx1] = True
ys, xs = np.nonzero(union)
pad = 6 * ESC
x0, y0, x1, y1 = xs.min() - pad, ys.min() - pad, xs.max() + pad, ys.max() + pad

def calcar(m, alphamax=1.2):
    plist = potrace.Bitmap(~m[y0:y1, x0:x1]).trace(turdsize=80, alphamax=alphamax, opticurve=True, opttolerance=0.6)
    P = lambda p: f"{p.x / ESC:.1f} {p.y / ESC:.1f}"
    out = []
    for c in plist:
        d = [f"M{P(c.start_point)}"]
        for s in c.segments:
            d.append(f"L{P(s.c)}L{P(s.end_point)}" if s.is_corner else f"C{P(s.c1)} {P(s.c2)} {P(s.end_point)}")
        out.append("".join(d) + "Z")
    return "".join(out)

w, h = (x1 - x0) / ESC, (y1 - y0) / ESC
caminos = {k: calcar(m, 0.9 if k == "texto" else 1.25) for k, m in mascaras.items()}
def rect(color):
    fy0, fy1, fx0, fx1 = FRANJAS[color]
    return (f'<rect x="{(fx0 - x0) / ESC:.1f}" y="{(fy0 - y0) / ESC:.1f}" width="{(fx1 - fx0) / ESC:.1f}" '
            f'height="{(fy1 - fy0) / ESC:.1f}" rx="1.5"/>')
for nombre, color_texto in (("el-taller.svg", "#141414"), ("el-taller-oscuro.svg", "#FFFFFF")):
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:.0f} {h:.0f}" role="img" aria-label="El Taller">'
        '<title>El Taller</title>'
        f'<g fill="#A54441"><path fill-rule="evenodd" d="{caminos["rojo"]}"/>{rect("rojo")}</g>'
        f'<g fill="#06639B"><path fill-rule="evenodd" d="{caminos["azul"]}"/>{rect("azul")}</g>'
        f'<path fill="{color_texto}" fill-rule="evenodd" d="{caminos["texto"]}"/>'
        '</svg>\n'
    )
    (salida / nombre).write_text(svg)
    print(nombre, f"{w:.0f}x{h:.0f}", f"{len(svg)/1024:.1f} KB")
