# Marca: logos para imprimir y cómo se generan

## stickers/

| Archivo | Para qué |
|---|---|
| `el-taller.svg` | El Taller en vector, letras negras. Es el que hay que mandar a la imprenta: se imprime nítido en cualquier tamaño. |
| `el-taller-letras-blancas.svg` | El Taller con las letras en blanco, para fondos oscuros. |
| `el-taller-4000px.png` | El Taller, PNG transparente de 4000 px de ancho (hasta ~34 cm a 300 dpi). |
| `el-prepa.svg` | El Prepa en vector. |
| `el-prepa-4000px.png` | El Prepa, PNG transparente de 4000 px. |
| `el-prepa-contorno-blanco.svg` / `-4000px.png` | El Prepa con un borde blanco alrededor, para stickers troquelados (el corte va por afuera del blanco). |

El Taller se calcó de `originales/el-taller.jpg`, sin el círculo negro: las franjas son rectángulos exactos y la
llave y las letras tienen los bordes suavizados. Si aparece el archivo original del diseño (en vector o en alta
resolución), conviene volver a generarlo desde ahí: va a quedar más fiel.
El Prepa se calcó de `static/img/brand/el-prepa.jpg`.

Colores: rojo `#A54441`, azul `#06639B` (El Taller) · rojo `#D6050B` (El Prepa) · amarillo `#F5B700` (Campeonatos).

## scripts/

Generan los logos. Necesitan, además de `requirements.txt`:
`pip install numpy scipy fonttools potracer` (y Playwright sólo para exportar PNG desde el SVG).

- `vectorizar_taller.py originales/el-taller.jpg carpeta`: El Taller en vector (`el-taller.svg` y `el-taller-oscuro.svg`).
  Las dos van a `static/img/brand/` (la web muestra una u otra según el tema claro u oscuro).
- `quitar_fondo.py original.jpg salida.png ancho area_min`: quita el fondo gris de un JPG (PNG transparente).
- `vectorizar_prepa.py prepa_limpio.png salida.svg`: El Prepa en vector, a partir del PNG de `quitar_fondo.py`.
- `logo_campeonatos.py salida.svg`: logo de Campeonatos.
- `favicons.py carpeta`: íconos de pestaña de las tres partes.
