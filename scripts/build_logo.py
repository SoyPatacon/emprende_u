"""Prepare web and Android icons from the original Emprende U logo."""
from pathlib import Path
from PIL import Image, ImageChops, ImageOps

ROOT = Path(__file__).resolve().parents[1]
source = ImageOps.exif_transpose(Image.open(ROOT / 'web/assets/LOGO_EMPRENDE_U.jpg')).convert('RGB')
# Ignore near-white JPEG noise when locating the artwork.
mask = ImageChops.difference(source, Image.new('RGB', source.size, 'white')).convert('L').point(lambda p: 255 if p > 40 else 0)
art = source.crop(mask.getbbox() or (0, 0, *source.size))


def icon(size, fraction):
    canvas = Image.new('RGB', (size, size), 'white')
    image = ImageOps.contain(art, (round(size * fraction), round(size * fraction)), Image.Resampling.LANCZOS)
    canvas.paste(image, ((size - image.width) // 2, (size - image.height) // 2))
    return canvas


icon(160, .92).save(ROOT / 'web/assets/logo-emprende-u.webp', quality=95)
for density, size in [('mdpi', 48), ('hdpi', 72), ('xhdpi', 96), ('xxhdpi', 144), ('xxxhdpi', 192)]:
    folder = ROOT / 'android/app/src/main/res' / f'mipmap-{density}'
    folder.mkdir(parents=True, exist_ok=True)
    icon(size, .78).save(folder / 'ic_launcher.png')
    # Artwork fits inside the adaptive icon's central safe circle (66/108 dp).
    icon(round(size * 108 / 48), .44).save(folder / 'ic_launcher_foreground.png')
print('Web logo and Android launcher icons generated.')
