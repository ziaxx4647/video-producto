#!/usr/bin/env python3
"""
video-producto: convierte las fotos de un producto en un video vertical
(1080x1920) listo para TikTok, Reels o Shorts.

Uso:
    python video_producto.py ejemplo/producto.json
    python video_producto.py ejemplo/producto.json -o mi_video.mp4
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

ANCHO, ALTO = 1080, 1920
FPS = 30

FUENTES_POSIBLES = [
    # Windows
    "C:/Windows/Fonts/arialbd.ttf",
    "C:/Windows/Fonts/arial.ttf",
    # macOS
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/Library/Fonts/Arial Bold.ttf",
    # Linux
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
]


def buscar_fuente(ruta_config=None):
    candidatas = ([ruta_config] if ruta_config else []) + FUENTES_POSIBLES
    for ruta in candidatas:
        if ruta and os.path.exists(ruta):
            return ruta
    print("Aviso: no encontré una fuente TrueType; usaré la fuente básica.")
    return None


def cargar_fuente(ruta, tamano):
    if ruta:
        return ImageFont.truetype(ruta, tamano)
    return ImageFont.load_default(size=tamano)


def color_hex(valor, defecto):
    valor = (valor or defecto).lstrip("#")
    return tuple(int(valor[i:i + 2], 16) for i in (0, 2, 4))


def partir_texto(draw, texto, fuente, ancho_max):
    """Divide el texto en líneas que quepan en ancho_max."""
    palabras, lineas, actual = texto.split(), [], ""
    for palabra in palabras:
        prueba = f"{actual} {palabra}".strip()
        if draw.textlength(prueba, font=fuente) <= ancho_max:
            actual = prueba
        else:
            if actual:
                lineas.append(actual)
            actual = palabra
    if actual:
        lineas.append(actual)
    return lineas


def fondo_con_foto(ruta_foto):
    """Foto centrada sobre una versión desenfocada de sí misma (sin bandas negras)."""
    foto = ImageOps.exif_transpose(Image.open(ruta_foto)).convert("RGB")
    fondo = ImageOps.fit(foto, (ANCHO, ALTO)).filter(ImageFilter.GaussianBlur(40))
    fondo = Image.blend(fondo, Image.new("RGB", (ANCHO, ALTO), (0, 0, 0)), 0.35)
    frente = ImageOps.contain(foto, (ANCHO - 80, int(ALTO * 0.62)))
    x = (ANCHO - frente.width) // 2
    y = int(ALTO * 0.47) - frente.height // 2
    fondo.paste(frente, (x, y))
    return fondo


def dibujar_bloque(lienzo, texto, fuente, y_centro, color_texto, color_caja):
    """Texto centrado dentro de una caja redondeada."""
    draw = ImageDraw.Draw(lienzo)
    lineas = partir_texto(draw, texto, fuente, ANCHO - 200)
    alto_linea = int(fuente.size * 1.2)
    alto_total = alto_linea * len(lineas)
    ancho_total = max(draw.textlength(l, font=fuente) for l in lineas)
    pad = 36
    caja = (
        (ANCHO - ancho_total) / 2 - pad,
        y_centro - alto_total / 2 - pad,
        (ANCHO + ancho_total) / 2 + pad,
        y_centro + alto_total / 2 + pad,
    )
    draw.rounded_rectangle(caja, radius=28, fill=color_caja)
    y = y_centro - alto_total / 2
    for linea in lineas:
        ancho = draw.textlength(linea, font=fuente)
        draw.text(((ANCHO - ancho) / 2, y), linea, font=fuente, fill=color_texto)
        y += alto_linea


def crear_escenas(cfg, carpeta_base, carpeta_tmp, fuente_ruta):
    color_texto = color_hex(cfg.get("color_texto"), "#FFFFFF")
    color_caja = color_hex(cfg.get("color_caja"), "#111111")
    color_acento = color_hex(cfg.get("color_acento"), "#FF3B5C")

    f_titulo = cargar_fuente(fuente_ruta, 78)
    f_texto = cargar_fuente(fuente_ruta, 64)
    f_precio = cargar_fuente(fuente_ruta, 110)

    fotos = [carpeta_base / f for f in cfg["fotos"]]
    for foto in fotos:
        if not foto.exists():
            sys.exit(f"Error: no encuentro la foto {foto}")

    textos = [cfg.get("titulo", "")] + cfg.get("beneficios", [])
    escenas = []

    # Una escena por texto (título + beneficios), repitiendo fotos si hacen falta
    for i, texto in enumerate(textos):
        lienzo = fondo_con_foto(fotos[i % len(fotos)])
        fuente = f_titulo if i == 0 else f_texto
        dibujar_bloque(lienzo, texto, fuente, int(ALTO * 0.85), color_texto, color_caja)
        if i == 0 and cfg.get("etiqueta"):
            dibujar_bloque(lienzo, cfg["etiqueta"], f_texto, int(ALTO * 0.1),
                           color_texto, color_acento)
        escenas.append(lienzo)

    # Escena final: precio y llamada a la acción
    lienzo = fondo_con_foto(fotos[-1])
    if cfg.get("precio"):
        dibujar_bloque(lienzo, cfg["precio"], f_precio, int(ALTO * 0.12),
                       color_texto, color_acento)
    dibujar_bloque(lienzo, cfg.get("llamada_accion", "¡Pídelo ya! Link en la bio"),
                   f_titulo, int(ALTO * 0.85), color_texto, color_caja)
    escenas.append(lienzo)

    rutas = []
    for i, escena in enumerate(escenas):
        ruta = carpeta_tmp / f"escena_{i:02d}.png"
        escena.save(ruta)
        rutas.append(ruta)
    return rutas


def ejecutar(cmd):
    resultado = subprocess.run(cmd, capture_output=True, text=True)
    if resultado.returncode != 0:
        print(resultado.stderr[-2000:])
        sys.exit("Error: ffmpeg falló (arriba está el detalle).")


def renderizar(escenas, cfg, carpeta_base, salida, carpeta_tmp):
    seg = float(cfg.get("segundos_por_escena", 2.5))
    frames = int(seg * FPS)
    clips = []

    for i, escena in enumerate(escenas):
        clip = carpeta_tmp / f"clip_{i:02d}.mp4"
        # Zoom suave (efecto Ken Burns) + fundido de entrada y salida
        filtro = (
            f"scale={ANCHO * 2}:{ALTO * 2},"
            f"zoompan=z='min(zoom+0.0008,1.08)':d={frames}"
            f":x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={ANCHO}x{ALTO}:fps={FPS},"
            f"fade=t=in:st=0:d=0.25,fade=t=out:st={seg - 0.25}:d=0.25,format=yuv420p"
        )
        ejecutar([
            "ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-i", str(escena),
            "-vf", filtro, "-t", str(seg), "-r", str(FPS),
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", str(clip),
        ])
        clips.append(clip)

    lista = carpeta_tmp / "lista.txt"
    lista.write_text("".join(f"file '{c.as_posix()}'\n" for c in clips), encoding="utf-8")

    musica = cfg.get("musica")
    if musica:
        ruta_musica = carpeta_base / musica
        if not ruta_musica.exists():
            sys.exit(f"Error: no encuentro la música {ruta_musica}")
        duracion = seg * len(clips)
        ejecutar([
            "ffmpeg", "-y", "-loglevel", "error",
            "-f", "concat", "-safe", "0", "-i", str(lista),
            "-i", str(ruta_musica),
            "-filter_complex", f"[1:a]afade=t=out:st={max(duracion - 1, 0)}:d=1[a]",
            "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac",
            "-shortest", "-movflags", "+faststart", str(salida),
        ])
    else:
        ejecutar([
            "ffmpeg", "-y", "-loglevel", "error",
            "-f", "concat", "-safe", "0", "-i", str(lista),
            "-c", "copy", "-movflags", "+faststart", str(salida),
        ])


def main():
    parser = argparse.ArgumentParser(
        description="Convierte fotos de un producto en un video vertical para TikTok/Reels.")
    parser.add_argument("config", help="Archivo JSON con los datos del producto")
    parser.add_argument("-o", "--salida", help="Nombre del video (por defecto: video.mp4)")
    parser.add_argument("--solo-imagenes", action="store_true",
                        help="Solo genera las imágenes de cada escena, sin video")
    args = parser.parse_args()

    if not args.solo_imagenes and not shutil.which("ffmpeg"):
        sys.exit("Error: necesitas instalar ffmpeg (mira el README).")

    ruta_cfg = Path(args.config)
    cfg = json.loads(ruta_cfg.read_text(encoding="utf-8"))
    if not cfg.get("fotos"):
        sys.exit("Error: el JSON necesita al menos una foto en \"fotos\".")

    carpeta_base = ruta_cfg.parent
    salida = Path(args.salida or cfg.get("salida") or "video.mp4")
    fuente = buscar_fuente(cfg.get("fuente"))

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        escenas = crear_escenas(cfg, carpeta_base, tmp, fuente)
        if args.solo_imagenes:
            destino = salida.with_suffix("")
            destino.mkdir(parents=True, exist_ok=True)
            for e in escenas:
                shutil.copy(e, destino / e.name)
            print(f"Listo: {len(escenas)} imágenes en {destino}/")
            return
        renderizar(escenas, cfg, carpeta_base, salida, tmp)

    print(f"Listo: {salida} ({len(escenas)} escenas)")


if __name__ == "__main__":
    main()
