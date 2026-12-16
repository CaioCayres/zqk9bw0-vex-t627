#!/usr/bin/env python3
"""Manifest verifier for all 48 WebP assets + 3 PWA PNG icons of Órbita."""
import argparse
import sys
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent

# (relative_path, expected_size, requires_transparent_corners)
MANIFEST = {
    'world': [
        ('assets/planets/gas.webp', (256, 256), True),
        ('assets/planets/rocha.webp', (256, 256), True),
        ('assets/planets/oceano.webp', (256, 256), True),
        ('assets/planets/lava.webp', (256, 256), True),
        ('assets/planets/gelo.webp', (256, 256), True),
        ('assets/planets/tempestade.webp', (256, 256), True),
        ('assets/planets/deserto.webp', (256, 256), True),
        ('assets/planets/core.webp', (256, 256), True),
        ('assets/bg/space_1.webp', (720, 1280), False),
        ('assets/bg/space_2.webp', (720, 1280), False),
        ('assets/bg/space_3.webp', (720, 1280), False),
        ('assets/hazards/ast_1.webp', (128, 128), True),
        ('assets/hazards/ast_2.webp', (128, 128), True),
        ('assets/hazards/ast_3.webp', (128, 128), True),
        ('assets/hazards/ast_4.webp', (128, 128), True),
        ('assets/hazards/ast_5.webp', (128, 128), True),
        ('assets/hazards/blackhole.webp', (256, 256), True),
        ('assets/hazards/nebula_zone.webp', (256, 256), True),
        ('assets/hazards/comet.webp', (256, 96), True),
    ],
    'ships': [
        ('assets/ships/std.webp', (128, 128), True),
        ('assets/ships/delta.webp', (128, 128), True),
        ('assets/ships/agulha.webp', (128, 128), True),
        ('assets/ships/disco.webp', (128, 128), True),
        ('assets/ships/cristal.webp', (128, 128), True),
        ('assets/ships/fenix.webp', (128, 128), True),
        ('assets/ships/red_1.webp', (128, 128), True),
        ('assets/ships/red_2.webp', (128, 128), True),
        ('assets/ships/red_3.webp', (128, 128), True),
        ('assets/ships/violet_1.webp', (128, 128), True),
        ('assets/ships/violet_2.webp', (128, 128), True),
        ('assets/ships/violet_3.webp', (128, 128), True),
        ('assets/ships/green_1.webp', (128, 128), True),
        ('assets/ships/green_2.webp', (128, 128), True),
        ('assets/ships/green_3.webp', (128, 128), True),
        ('assets/ships/pirata_1.webp', (128, 128), True),
        ('assets/ships/pirata_2.webp', (128, 128), True),
        ('assets/ships/neutral.webp', (128, 128), True),
    ],
    'ui': [
        ('assets/portraits/et_player.webp', (192, 192), False),
        ('assets/portraits/et_red.webp', (192, 192), False),
        ('assets/portraits/et_violet.webp', (192, 192), False),
        ('assets/portraits/et_green.webp', (192, 192), False),
        ('assets/portraits/et_pirate.webp', (192, 192), False),
        ('assets/portraits/et_boss.webp', (192, 192), False),
        ('assets/ui/hero_banner.webp', (720, 360), False),
        ('assets/ui/ic_shield.webp', (128, 128), True),
        ('assets/ui/ic_shock.webp', (128, 128), True),
        ('assets/ui/ic_freeze.webp', (128, 128), True),
        ('assets/ui/ic_coin.webp', (128, 128), True),
        ('icon-180.png', (180, 180), False),
        ('icon-192.png', (192, 192), False),
        ('icon-512.png', (512, 512), False),
    ],
}

MAX_ASSETS_BYTES = 4 * 1024 * 1024  # 4.0 MB


def verify(group: str, root: Path = ROOT) -> int:
    groups = ['world', 'ships', 'ui'] if group == 'all' else [group]
    errors = []
    checked = 0
    total_assets_bytes = 0

    for g in groups:
        for rel, expected_size, need_alpha in MANIFEST[g]:
            checked += 1
            path = root / rel
            if not path.exists():
                errors.append(f'MISSING: {rel}')
                continue
            if rel.startswith('assets/'):
                total_assets_bytes += path.stat().st_size
            try:
                im = Image.open(path)
                im.load()
            except Exception as exc:
                errors.append(f'CORRUPT: {rel} ({exc})')
                continue
            if im.size != expected_size:
                errors.append(f'SIZE: {rel} got {im.size}, expected {expected_size}')
            if need_alpha:
                if im.mode != 'RGBA':
                    errors.append(f'MODE: {rel} got {im.mode}, expected RGBA')
                else:
                    w, h = im.size
                    corners = [
                        im.getpixel((0, 0))[3],
                        im.getpixel((w - 1, 0))[3],
                        im.getpixel((0, h - 1))[3],
                        im.getpixel((w - 1, h - 1))[3],
                    ]
                    if max(corners) > 10:
                        errors.append(f'CORNERS NOT TRANSPARENT: {rel} alpha={corners}')
                    alpha_extrema = im.split()[3].getextrema()
                    if alpha_extrema[1] < 120:
                        errors.append(f'EMPTY ALPHA: {rel} max_alpha={alpha_extrema[1]}')
                    # Non-green ships must not retain opaque bright-green chroma cutouts
                    if rel.startswith('assets/ships/') and not Path(rel).name.startswith('green_'):
                        px = im.load()
                        bad_green = sum(
                            1
                            for yy in range(h)
                            for xx in range(w)
                            if (p := px[xx, yy])[3] > 40 and p[1] > 130 and p[1] > max(p[0], p[2]) + 35
                        )
                        if bad_green > 0:
                            errors.append(f'GREEN CHROMA RESIDUE: {rel} has {bad_green} opaque green pixel(s)')

    if group == 'all' and total_assets_bytes > MAX_ASSETS_BYTES:
        errors.append(
            f'PAYLOAD TOO LARGE: assets/ is {total_assets_bytes / (1024*1024):.2f} MB (max 4.00 MB)'
        )

    if errors:
        for e in errors:
            print(f'[FAIL] {e}')
        print(f'Summary: {checked - len(errors)}/{checked} ok, {len(errors)} error(s)')
        return 1

    print(
        f'[PASS] group={group}: {checked}/{checked} assets verified, '
        f'assets/ subset size = {total_assets_bytes / 1024:.1f} KB'
    )
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--group', choices=['world', 'ships', 'ui', 'all'], default='all')
    ap.add_argument('--root', type=Path, default=ROOT)
    args = ap.parse_args()
    return verify(args.group, args.root)


if __name__ == '__main__':
    sys.exit(main())
