# Plusvalía SCZ: página pública

Página de una consultoría inmobiliaria en Santa Cruz de la Sierra. HTML, CSS y un poco de JavaScript, sin dependencias ni paso de construcción.

**Este repositorio es público.** No van datos privados, avisos reales, nombres de clientes ni honorarios. Todas las cifras de los ejemplos son inventadas y lo dicen.

| Archivo | Qué es |
|---|---|
| `index.html` | Portada con los dos recorridos |
| `comprar.html` | Para compradores, con el comparador (`ejemplo.js`) |
| `constructoras.html` | Para constructoras y dueños de terrenos |
| `estudio-ejemplo.html` | Estudio ficticio para una constructora (`estudio.js`) |
| `muestras/` | Informe de compra ficticio en PDF y su vista previa |
| `contacto.js` | Copia el correo; no envía nada |
| `compartir.png` | Imagen que aparece al compartir el enlace |

## Ver y probar

```bash
python -m http.server 8000        # http://localhost:8000
pip install playwright            # usa el Chrome instalado
python pruebas/probar.py
```

Las pruebas necesitan Google Chrome y `pdftotext` (paquete `poppler-utils`). Revisan cuatro anchos: pedidos externos, consola, desborde, enlaces, contraste, foco, metadatos, privacidad y que cada cifra de los ejemplos coincida con una cuenta escrita aparte.

- `PLUSVALIA_CHROME`: ruta de Chrome, si no es `/usr/bin/google-chrome`.
- `PLUSVALIA_PALABRAS`: archivo **fuera del repositorio** con una palabra prohibida por línea. Sin él, esa revisión se omite y la salida lo avisa.

Si cambia un supuesto de un ejemplo, hay que cambiarlo en el `.js`, en el texto del HTML y en la prueba.

## Publicar

GitHub Pages publica lo que hay en `main`. Se trabaja en una rama, se corren las pruebas, se revisa el PR y se fusiona a mano. No hay GitHub Actions propias. Para volver atrás se revierte el commit en `main`.

Si cambia la dirección del sitio, hay que actualizar `canonical`, `og:url`, `og:image`, los datos estructurados, `sitemap.xml` y `SITIO` en las pruebas. No hay `robots.txt` porque los buscadores solo leen el de la raíz del dominio; conviene agregarlo cuando haya dominio propio.

Tipografías Archivo y Manuale, con licencia OFL (`OFL-*.txt`).
