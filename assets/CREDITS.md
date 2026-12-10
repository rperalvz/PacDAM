# Créditos y licencias de los recursos

| Fichero | Origen | Licencia |
|---|---|---|
| `skins/uiskin.png` | Generado por `tools/generar_recursos.py` (dibujo propio: personaje, enemigos, punto y cursor). | GPL-3.0-or-later, igual que el código |
| `skins/laberinto.png` | Generado por `tools/generar_recursos.py` a partir de la matriz de `Laberinto.kt`. | GPL-3.0-or-later |
| `skins/pacfont.png`, `skins/pacfont.fnt` | Generados por `tools/generar_recursos.py` rasterizando **DejaVu Sans Bold** (https://dejavu-fonts.github.io/). | Licencia de Bitstream Vera / DejaVu: ver [`licencias/DejaVu-LICENSE.txt`](licencias/DejaVu-LICENSE.txt) |
| `skins/uiskin.atlas`, `skins/uiskin.json` | Escritos para este proyecto (formato de atlas y de skin de libGDX). | GPL-3.0-or-later |

Para regenerar los recursos:

```bash
pip install Pillow
python3 tools/generar_recursos.py            # usa DejaVu Sans Bold del sistema
python3 tools/generar_recursos.py --ttf otra-fuente-libre.ttf
```

## Icono de la aplicación

`android/res/drawable-hdpi/ic_launcher.png`: icono del proyecto. Su origen no está documentado.
