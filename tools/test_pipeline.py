import subprocess
import sys
import tempfile
from pathlib import Path
from PIL import Image, ImageDraw


def test_planet_circular_mask():
    with tempfile.TemporaryDirectory() as d:
        src, dst = Path(d) / 'p.jpg', Path(d) / 'p.webp'
        im = Image.new('RGB', (400, 400), (0, 0, 0))
        ImageDraw.Draw(im).ellipse((60, 60, 340, 340), fill=(40, 140, 220))
        im.save(src, 'JPEG')
        subprocess.run(
            [sys.executable, 'tools/process_assets.py', 'planet', str(src), str(dst)],
            check=True,
        )
        out = Image.open(dst)
        assert out.size == (256, 256) and out.mode == 'RGBA'
        assert out.getpixel((0, 0))[3] == 0
        assert out.getpixel((255, 255))[3] == 0
        assert out.getpixel((128, 128))[3] > 240


def test_sprite_chroma_magenta_and_green():
    with tempfile.TemporaryDirectory() as d:
        for chroma, bg, fg in [
            ('magenta', (255, 0, 255), (60, 190, 255)),
            ('green', (0, 255, 0), (176, 124, 255)),
        ]:
            src, dst = Path(d) / f'{chroma}.jpg', Path(d) / f'{chroma}.webp'
            im = Image.new('RGB', (300, 300), bg)
            ImageDraw.Draw(im).polygon(
                [(240, 150), (70, 90), (100, 150), (70, 210)], fill=fg
            )
            im.save(src, 'JPEG', quality=95)
            subprocess.run(
                [
                    sys.executable,
                    'tools/process_assets.py',
                    'sprite',
                    str(src),
                    str(dst),
                    '--chroma',
                    chroma,
                ],
                check=True,
            )
            out = Image.open(dst)
            assert out.size == (128, 128) and out.mode == 'RGBA'
            assert out.getpixel((0, 0))[3] <= 5
            assert out.getpixel((127, 127))[3] <= 5
            assert out.getpixel((64, 64))[3] > 230


def test_sprite_black_glow():
    with tempfile.TemporaryDirectory() as d:
        src, dst = Path(d) / 'bh.jpg', Path(d) / 'bh.webp'
        im = Image.new('RGB', (300, 300), (0, 0, 0))
        ImageDraw.Draw(im).ellipse((80, 80, 220, 220), fill=(255, 160, 60))
        ImageDraw.Draw(im).ellipse((125, 125, 175, 175), fill=(0, 0, 0))
        im.save(src, 'JPEG', quality=95)
        subprocess.run(
            [
                sys.executable,
                'tools/process_assets.py',
                'sprite',
                str(src),
                str(dst),
                '--size',
                '256',
                '--chroma',
                'black-glow',
            ],
            check=True,
        )
        out = Image.open(dst)
        assert out.size == (256, 256) and out.mode == 'RGBA'
        assert out.getpixel((0, 0))[3] <= 5
        assert out.getpixel((128, 80))[3] > 180


def test_opaque_and_pwa_icons():
    with tempfile.TemporaryDirectory() as d:
        src, dst = Path(d) / 'bg.jpg', Path(d) / 'bg.webp'
        Image.new('RGB', (1000, 1600), (10, 20, 45)).save(src, 'JPEG')
        subprocess.run(
            [
                sys.executable,
                'tools/process_assets.py',
                'opaque',
                str(src),
                str(dst),
                '--width',
                '720',
                '--height',
                '1280',
            ],
            check=True,
        )
        assert Image.open(dst).size == (720, 1280)
        subprocess.run(
            [sys.executable, 'tools/process_assets.py', 'pwa-icon', str(src), d],
            check=True,
        )
        for sz in (180, 192, 512):
            assert Image.open(Path(d) / f'icon-{sz}.png').size == (sz, sz)


def test_contact_sheet_and_verifier_missing():
    with tempfile.TemporaryDirectory() as d:
        i1 = Path(d) / 'a.webp'
        Image.new('RGBA', (128, 128), (60, 190, 255, 255)).save(i1, 'WEBP')
        sheet = Path(d) / 'sheet.png'
        subprocess.run(
            [
                sys.executable,
                'tools/process_assets.py',
                'contact-sheet',
                str(sheet),
                str(i1),
            ],
            check=True,
        )
        assert sheet.exists() and Image.open(sheet).size[0] >= 128
        res = subprocess.run(
            [sys.executable, 'tools/verify_assets.py', '--group', 'ships', '--root', d],
            capture_output=True,
            text=True,
        )
        assert res.returncode != 0


def test_slice_grid():
    with tempfile.TemporaryDirectory() as d:
        src = Path(d) / 'grid.png'
        im = Image.new('RGB', (600, 400), (255, 0, 255))
        dr = ImageDraw.Draw(im)
        for r in range(2):
            for c in range(3):
                cx, cy = c * 200 + 100, r * 200 + 100
                dr.ellipse((cx - 45, cy - 30, cx + 45, cy + 30), fill=(60, 190, 255))
        im.save(src, 'PNG')
        outs = [Path(d) / f's{i}.webp' for i in range(6)]
        subprocess.run(
            [
                sys.executable, 'tools/process_assets.py', 'slice-grid', str(src),
                '--cols', '3', '--rows', '2', '--mode', 'sprite', '--size', '128', '--chroma', 'magenta',
                *[str(o) for o in outs],
            ],
            check=True,
        )
        for o in outs:
            img = Image.open(o)
            assert img.size == (128, 128) and img.mode == 'RGBA'
            assert img.getpixel((0, 0))[3] <= 5
            assert img.getpixel((64, 64))[3] > 230


def test_sprite_interior_green_hole_cleanup():
    with tempfile.TemporaryDirectory() as d:
        src, dst = Path(d) / 'ring.jpg', Path(d) / 'ring.webp'
        im = Image.new('RGB', (300, 300), (0, 255, 0))
        dr = ImageDraw.Draw(im)
        # Violet ring enclosing an interior bright-green hole (reproduces violet_2 cutout)
        dr.ellipse((40, 40, 260, 260), fill=(176, 124, 255))
        dr.ellipse((110, 110, 190, 190), fill=(95, 190, 118))
        dr.ellipse((125, 125, 175, 175), fill=(0, 255, 0))
        im.save(src, 'JPEG', quality=90)
        subprocess.run(
            [sys.executable, 'tools/process_assets.py', 'sprite', str(src), str(dst), '--chroma', 'green', '--tol', '86'],
            check=True,
        )
        out = Image.open(dst)
        px = out.load()
        w, h = out.size
        bad = sum(
            1
            for yy in range(h)
            for xx in range(w)
            if (p := px[xx, yy])[3] > 40 and p[1] > 130 and p[1] > max(p[0], p[2]) + 35
        )
        assert bad == 0, f'Expected 0 opaque green chroma pixels inside cutout, got {bad}'


if __name__ == '__main__':
    test_planet_circular_mask()
    test_sprite_chroma_magenta_and_green()
    test_sprite_black_glow()
    test_opaque_and_pwa_icons()
    test_contact_sheet_and_verifier_missing()
    test_slice_grid()
    test_sprite_interior_green_hole_cleanup()
    print('ALL PASS')
