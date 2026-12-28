# Plusvalía SCZ: página pública

Sitio de una consultoría inmobiliaria en Santa Cruz de la Sierra, con tres piezas que calculan en vivo. HTML, CSS y JavaScript propios, sin librerías ni pedidos a otros servidores.

**Este repositorio es público.** No van datos privados, avisos, nombres de clientes ni honorarios. Las cifras de los simuladores son inventadas y lo dicen.

| Página | Qué tiene | Código |
|---|---|---|
| `index.html` | La ciudad en 3D: 35.279 manzanos y tiempo en auto desde cualquier punto | `js/ciudad.js`, `js/gl.js` |
| `index.html#anios` | Superficie urbana de Bolivia, 1985 a 2025, por departamento | `js/bolivia.js` |
| `comprar.html` | Precio máximo con 4.000 escenarios | `js/precio.js` |
| `constructoras.html` | Edificio según el terreno y la mezcla, vendido mes a mes | `js/torre.js` |
| `estudio-ejemplo.html` | Estudio ficticio para una constructora | `js/estudio.js` |
| `datos.html` | Fuentes, licencias, supuestos y límites | |

## Cambiar algo

Las páginas salen de una plantilla: se edita `fuente/construir.py` y se corre `python fuente/construir.py`. No editar los `.html` a mano.

```bash
python -m http.server 8000              # http://localhost:8000
python pruebas/probar.py                # Chrome y pdftotext (poppler-utils)
python fuente/video/grabar.py bolivia 1080 1920 salida.mp4
```

Las pruebas revisan cuatro anchos: consola, desborde, enlaces, contraste, foco y privacidad. También comparan las cuentas con otra implementación: precio, edificio, estudio y tiempos de viaje.

- `PLUSVALIA_CHROME`: ruta de Chrome, si no es `/usr/bin/google-chrome`.
- `PLUSVALIA_PALABRAS`: archivo **fuera del repositorio** con una palabra prohibida por línea.

## Datos

`datos/` se genera con `fuente/preparar.py` desde fuentes públicas; `fuente/crecimiento.py` repite la prueba del modelo de crecimiento, que no se adoptó.

| Archivo | Fuente | Licencia |
|---|---|---|
| `bolivia.json` | MapBiomas Bolivia, colección 4; Natural Earth; Wikidata; GeoNames | CC BY 4.0 (MapBiomas y GeoNames) |
| `ciudad.bin`, `ciudad.json` | Censo 2024 del INE, elaboración propia no oficial; © colaboradores de OpenStreetMap | ODbL 1.0 |

## Publicar

GitHub Pages publica lo que hay en `main`. Se trabaja en una rama, se corren las pruebas y se fusiona a mano. Para volver atrás se revierte el commit. Si cambia la dirección del sitio, se cambia en `fuente/construir.py`, `sitemap.xml` y `SITIO` en las pruebas.

Tipografía Archivo, licencia OFL (`OFL-Archivo.txt`).
