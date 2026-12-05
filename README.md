# video-producto 🎬

Convierte las fotos de un producto en un **video vertical (1080x1920) listo para TikTok, Reels o Shorts**, con título, beneficios, precio y llamada a la acción. Gratis, sin marcas de agua y sin pagar suscripciones.

Pensado para personas que hacen dropshipping o venden por redes y necesitan sacar videos de producto rápido.

![Vista previa](ejemplo/vista_previa.png)

## Qué hace

- Pone cada foto centrada sobre un fondo desenfocado (sin bandas negras).
- Agrega una escena por cada texto: título y beneficios.
- Termina con el precio y tu llamada a la acción.
- Aplica un zoom suave y fundidos entre escenas.
- Música de fondo opcional.

## Instalación

1. Instala [Python 3.9 o superior](https://www.python.org/downloads/).
2. Instala [ffmpeg](https://ffmpeg.org/download.html):
   - Windows: `winget install ffmpeg`
   - macOS: `brew install ffmpeg`
   - Linux: `sudo apt install ffmpeg`
3. Descarga este repositorio e instala lo necesario:

```bash
pip install -r requirements.txt
```

## Uso

1. Crea una carpeta con las fotos de tu producto.
2. Copia `ejemplo/producto.json` dentro de esa carpeta y cambia los textos.
3. Ejecuta:

```bash
python video_producto.py mi_producto/producto.json -o mi_video.mp4
```

Para probar con el ejemplo incluido:

```bash
python video_producto.py ejemplo/producto.json
```

Si solo quieres las imágenes (para un carrusel de Instagram, por ejemplo):

```bash
python video_producto.py ejemplo/producto.json --solo-imagenes
```

## Opciones del archivo JSON

| Campo | Qué es | Obligatorio |
|---|---|---|
| `fotos` | Lista de fotos (rutas relativas al JSON) | Sí |
| `titulo` | Texto de la primera escena | No |
| `etiqueta` | Etiqueta arriba en la primera escena, ej. "Lo más vendido" | No |
| `beneficios` | Lista de textos, uno por escena | No |
| `precio` | Precio en la escena final | No |
| `llamada_accion` | Texto final, ej. "Link en la bio" | No |
| `segundos_por_escena` | Duración de cada escena (por defecto 2.5) | No |
| `musica` | Archivo de audio de fondo (mp3, m4a…) | No |
| `color_texto`, `color_caja`, `color_acento` | Colores en formato `#RRGGBB` | No |
| `fuente` | Ruta a una fuente `.ttf` propia | No |
| `salida` | Nombre del video | No |

> Usa solo música y fotos que tengas derecho a usar.

## Contribuir

¿Ideas o errores? Abre un *issue* o envía un *pull request*. Todo aporte es bienvenido, especialmente nuevas plantillas de diseño.

## Licencia

MIT
