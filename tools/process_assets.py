#!/usr/bin/env python3
"""Pillow-based asset processing pipeline for Órbita WebP sprites & PWA icons."""
import argparse
import math
import sys
from collections import deque
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageOps


def ensure_parent(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def sample_corner_color(im: Image.Image) -> tuple[float, float, float]:
    rgb = im.convert('RGB')
    w, h = rgb.size
    px = rgb.load()
    pts = []
    m = max(2, min(10, w // 20, h // 20))
    for cx, cy in [(0, 0), (w - m, 0), (0, h - m), (w - m, h - m)]:
        for y in range(cy, cy + m):
            for x in range(cx, cx + m):
                pts.append(px[x, y])
    n = len(pts)
    return (
        sum(p[0] for p in pts) / n,
        sum(p[1] for p in pts) / n,
        sum(p[2] for p in pts) / n,
    )


def color_dist(a: tuple[float, float, float], b: tuple[float, float, float]) -> float:
    return math.sqrt((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2)


def process_planet(src: Path, dst: Path, size: int = 256, feather: float = 2.0, inset: float = 0.015) -> None:
    im = Image.open(src).convert('RGB')
    w, h = im.size
    # Detect bright non-black planet disc on blurred grayscale copy
    gray = im.convert('L').filter(ImageFilter.GaussianBlur(radius=2))
    gpx = gray.load()
    min_x, min_y, max_x, max_y = w, h, -1, -1
    thresh = 20
    for y in range(h):
        for x in range(w):
            if gpx[x, y] > thresh:
                if x < min_x:
                    min_x = x
                if x > max_x:
                    max_x = x
                if y < min_y:
                    min_y = y
                if y > max_y:
                    max_y = y
    if max_x <= min_x or max_y <= min_y:
        # Fallback: full centered square
        side = min(w, h)
        cx, cy = w / 2, h / 2
    else:
        cx = (min_x + max_x) / 2
        cy = (min_y + max_y) / 2
        side = min(max_x - min_x, max_y - min_y) * (1.0 - inset * 2.0)

    half = max(8.0, side / 2.0)
    box = (
        int(round(cx - half)),
        int(round(cy - half)),
        int(round(cx + half)),
        int(round(cy + half)),
    )
    cropped = im.crop(box).resize((size, size), Image.Resampling.LANCZOS).convert('RGBA')

    # Supersampled circular mask with soft feather
    s4 = size * 4
    mask = Image.new('L', (s4, s4), 0)
    pad = max(4, int(round(feather * 4)))
    ImageDraw.Draw(mask).ellipse((pad, pad, s4 - pad - 1, s4 - pad - 1), fill=255)
    mask = mask.resize((size, size), Image.Resampling.LANCZOS)
    if feather > 0:
        mask = mask.filter(ImageFilter.GaussianBlur(radius=feather * 0.65))
    cropped.putalpha(mask)

    ensure_parent(dst)
    cropped.save(dst, 'WEBP', quality=90, method=6)


def is_chroma_dominant(r: int, g: int, b: int, mode: str) -> bool:
    if mode == 'magenta':
        return (r > 130 and b > 130 and g < min(r, b) - 35)
    if mode == 'green':
        return (g > 130 and g > max(r, b) + 35)
    return False


def despill_pixel(r: int, g: int, b: int, mode: str) -> tuple[int, int, int]:
    if mode == 'magenta':
        # Suppress excess magenta spill where R & B both exceed G
        if r > g and b > g:
            excess = min(r - g, b - g)
            r = max(g, int(r - excess * 0.85))
            b = max(g, int(b - excess * 0.85))
        return (r, g, b)
    if mode == 'green':
        rb = max(r, b)
        if g > rb:
            g = int(rb + (g - rb) * 0.15)
        return (r, g, b)
    return (r, g, b)


def process_sprite(
    src: Path,
    dst: Path,
    width: int = 128,
    height: int = 128,
    chroma: str = 'auto',
    tol: float = 68.0,
    rotate: float = 0.0,
    pad_frac: float = 0.06,
    keep_center_opaque: bool = False,
) -> None:
    im = Image.open(src).convert('RGB')
    if rotate:
        im = im.rotate(rotate, expand=True, resample=Image.Resampling.BICUBIC)
    w, h = im.size
    rgba = im.convert('RGBA')
    px = rgba.load()

    if chroma == 'black-glow':
        # Smooth luminance alpha from exterior black; optional opaque inner core (for blackhole)
        visited = bytearray(w * h)
        q = deque()
        for x in range(w):
            for y in (0, h - 1):
                idx = y * w + x
                if not visited[idx]:
                    visited[idx] = 1
                    q.append((x, y))
        for y in range(h):
            for x in (0, w - 1):
                idx = y * w + x
                if not visited[idx]:
                    visited[idx] = 1
                    q.append((x, y))

        ext_dark = bytearray(w * h)
        dark_cut = 28
        while q:
            x, y = q.popleft()
            r, g, b, _ = px[x, y]
            lum = max(r, g, b)
            if lum <= dark_cut:
                ext_dark[y * w + x] = 1
                for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                    if 0 <= nx < w and 0 <= ny < h:
                        nidx = ny * w + nx
                        if not visited[nidx]:
                            visited[nidx] = 1
                            q.append((nx, ny))

        cx, cy = w / 2.0, h / 2.0
        max_r = min(w, h) * 0.49
        for y in range(h):
            for x in range(w):
                r, g, b, _ = px[x, y]
                lum = max(r, g, b)
                d_edge = math.hypot((x - cx) / max(1.0, w * 0.49), (y - cy) / max(1.0, h * 0.49))
                edge_fade = 1.0 if d_edge < 0.78 else max(0.0, (1.0 - d_edge) / 0.22)
                if ext_dark[y * w + x]:
                    a = 0
                elif keep_center_opaque and math.hypot(x - cx, y - cy) < max_r * 0.35:
                    a = 255
                else:
                    raw_a = min(255, max(0, int((lum - 10) * 3.4)))
                    a = int(raw_a * edge_fade)
                px[x, y] = (r, g, b, a)
    else:
        bg_col = sample_corner_color(im)
        mode = chroma
        if mode == 'auto':
            r0, g0, b0 = bg_col
            if r0 > 150 and b0 > 150 and g0 < 100:
                mode = 'magenta'
            elif g0 > 150 and r0 < 100 and b0 < 100:
                mode = 'green'
            elif max(r0, g0, b0) < 40:
                mode = 'black'
            else:
                mode = 'solid'

        bg_mask = bytearray(w * h)
        q = deque()
        for x in range(w):
            for y in (0, h - 1):
                idx = y * w + x
                if not bg_mask[idx]:
                    r, g, b, _ = px[x, y]
                    if color_dist((r, g, b), bg_col) <= tol * 1.15 or is_chroma_dominant(r, g, b, mode):
                        bg_mask[idx] = 1
                        q.append((x, y))
        for y in range(h):
            for x in (0, w - 1):
                idx = y * w + x
                if not bg_mask[idx]:
                    r, g, b, _ = px[x, y]
                    if color_dist((r, g, b), bg_col) <= tol * 1.15 or is_chroma_dominant(r, g, b, mode):
                        bg_mask[idx] = 1
                        q.append((x, y))

        while q:
            x, y = q.popleft()
            for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                if 0 <= nx < w and 0 <= ny < h:
                    nidx = ny * w + nx
                    if not bg_mask[nidx]:
                        r, g, b, _ = px[nx, ny]
                        if color_dist((r, g, b), bg_col) <= tol or is_chroma_dominant(r, g, b, mode):
                            bg_mask[nidx] = 1
                            q.append((nx, ny))

        # Interior pure chroma holes (e.g., wing/ring cutouts) expanded via BFS flood-fill
        if mode in ('magenta', 'green'):
            hole_tol = tol * 0.8
            hq = deque()
            for y in range(h):
                for x in range(w):
                    idx = y * w + x
                    if not bg_mask[idx]:
                        r, g, b, _ = px[x, y]
                        if (color_dist((r, g, b), bg_col) <= hole_tol and is_chroma_dominant(r, g, b, mode)) or (
                            mode == 'green' and g > 145 and g > max(r, b) + 45
                        ):
                            bg_mask[idx] = 1
                            hq.append((x, y))
            while hq:
                x, y = hq.popleft()
                for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                    if 0 <= nx < w and 0 <= ny < h:
                        nidx = ny * w + nx
                        if not bg_mask[nidx]:
                            r, g, b, _ = px[nx, ny]
                            if color_dist((r, g, b), bg_col) <= tol or is_chroma_dominant(r, g, b, mode):
                                bg_mask[nidx] = 1
                                hq.append((nx, ny))

        # Apply alpha + smooth 2px border transition + 5x5 despill
        for y in range(h):
            for x in range(w):
                idx = y * w + x
                r, g, b, _ = px[x, y]
                if bg_mask[idx]:
                    px[x, y] = (0, 0, 0, 0)
                    continue
                near_bg = False
                for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                    if 0 <= nx < w and 0 <= ny < h and bg_mask[ny * w + nx]:
                        near_bg = True
                        break
                if near_bg:
                    d = color_dist((r, g, b), bg_col)
                    nr, ng, nb = despill_pixel(r, g, b, mode)
                    if d < tol * 1.65:
                        a = max(0, min(255, int((d - tol * 0.75) / (tol * 0.9) * 255)))
                    else:
                        a = 210
                    px[x, y] = (nr, ng, nb, a)
                elif mode in ('magenta', 'green'):
                    near5 = False
                    for dy in (-2, -1, 0, 1, 2):
                        ny = y + dy
                        if ny < 0 or ny >= h:
                            continue
                        row_off = ny * w
                        for dx in (-2, -1, 0, 1, 2):
                            nx = x + dx
                            if 0 <= nx < w and bg_mask[row_off + nx]:
                                near5 = True
                                break
                        if near5:
                            break
                    if near5 or is_chroma_dominant(r, g, b, mode):
                        nr, ng, nb = despill_pixel(r, g, b, mode)
                        px[x, y] = (nr, ng, nb, 255)

    # Tight crop non-transparent bounding box & center-fit into (width, height)
    alpha = rgba.split()[3]
    bbox = alpha.point(lambda v: 255 if v > 12 else 0).getbbox()
    if bbox:
        cropped = rgba.crop(bbox)
    else:
        cropped = rgba

    cw, ch = cropped.size
    inner_w = max(1, int(round(width * (1.0 - pad_frac * 2))))
    inner_h = max(1, int(round(height * (1.0 - pad_frac * 2))))
    scale = min(inner_w / max(1, cw), inner_h / max(1, ch))
    nw = max(1, int(round(cw * scale)))
    nh = max(1, int(round(ch * scale)))
    resized = cropped.resize((nw, nh), Image.Resampling.LANCZOS)

    canvas = Image.new('RGBA', (width, height), (0, 0, 0, 0))
    canvas.paste(resized, ((width - nw) // 2, (height - nh) // 2), resized)

    ensure_parent(dst)
    canvas.save(dst, 'WEBP', quality=90, method=6)


def process_opaque(src: Path, dst: Path, width: int, height: int, quality: int = 82) -> None:
    im = Image.open(src).convert('RGB')
    fitted = ImageOps.fit(im, (width, height), method=Image.Resampling.LANCZOS)
    ensure_parent(dst)
    fitted.save(dst, 'WEBP', quality=quality, method=6)


def process_pwa_icons(src: Path, out_dir: Path) -> None:
    im = Image.open(src).convert('RGBA')
    out_dir.mkdir(parents=True, exist_ok=True)
    for sz in (512, 192, 180):
        icon = ImageOps.fit(im, (sz, sz), method=Image.Resampling.LANCZOS)
        icon.save(out_dir / f'icon-{sz}.png', 'PNG', optimize=True)


def make_contact_sheet(dst: Path, inputs: list[Path], cols: int = 6, tile: int = 160) -> None:
    if not inputs:
        raise ValueError('No input images for contact-sheet')
    rows = math.ceil(len(inputs) / cols)
    label_h = 22
    cell_h = tile + label_h
    sheet = Image.new('RGB', (cols * tile, rows * cell_h), (8, 16, 36))
    draw = ImageDraw.Draw(sheet)

    # Subtle checkerboard background per tile so alpha halos show up clearly
    for idx, p in enumerate(inputs):
        r, c = divmod(idx, cols)
        x0, y0 = c * tile, r * cell_h
        for yy in range(0, tile, 16):
            for xx in range(0, tile, 16):
                col = (12, 22, 44) if ((xx // 16 + yy // 16) % 2 == 0) else (18, 30, 58)
                draw.rectangle((x0 + xx, y0 + yy, x0 + xx + 15, y0 + yy + 15), fill=col)
        im = Image.open(p).convert('RGBA')
        scale = min((tile - 12) / im.width, (tile - 12) / im.height)
        nw, nh = max(1, int(im.width * scale)), max(1, int(im.height * scale))
        thumb = im.resize((nw, nh), Image.Resampling.LANCZOS)
        sheet.paste(thumb, (x0 + (tile - nw) // 2, y0 + (tile - nh) // 2), thumb)
        draw.rectangle((x0, y0 + tile, x0 + tile - 1, y0 + cell_h - 1), fill=(5, 10, 24))
        draw.text((x0 + 6, y0 + tile + 5), p.name[:22], fill=(160, 220, 255))

    ensure_parent(dst)
    sheet.save(dst, 'PNG')


def slice_grid(
    src: Path,
    cols: int,
    rows: int,
    outputs: list[Path],
    mode: str = 'sprite',
    size: int = 128,
    width: int = 0,
    height: int = 0,
    chroma: str = 'auto',
    tol: float = 68.0,
    margin: float = 0.03,
    quality: int = 85,
) -> None:
    im = Image.open(src).convert('RGB')
    w, h = im.size
    cw, ch = w / cols, h / rows
    if len(outputs) > cols * rows:
        raise ValueError(f'Too many outputs ({len(outputs)}) for {cols}x{rows} grid')
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        for idx, dst in enumerate(outputs):
            r, c = divmod(idx, cols)
            mx, my = cw * margin, ch * margin
            box = (
                int(round(c * cw + mx)),
                int(round(r * ch + my)),
                int(round((c + 1) * cw - mx)),
                int(round((r + 1) * ch - my)),
            )
            cell = im.crop(box)
            tmp = Path(td) / f'cell_{idx}.png'
            cell.save(tmp, 'PNG')
            if mode == 'sprite':
                process_sprite(tmp, dst, width=width or size, height=height or size, chroma=chroma, tol=tol)
            elif mode == 'planet':
                process_planet(tmp, dst, size=size, feather=1.5)
            elif mode == 'opaque':
                process_opaque(tmp, dst, width=width or size, height=height or size, quality=quality)
            else:
                raise ValueError(f'Unknown slice-grid mode: {mode}')


def main() -> int:
    ap = argparse.ArgumentParser(description='Process Órbita game assets')
    sub = ap.add_subparsers(dest='cmd', required=True)

    p_pl = sub.add_parser('planet')
    p_pl.add_argument('src', type=Path)
    p_pl.add_argument('dst', type=Path)
    p_pl.add_argument('--size', type=int, default=256)
    p_pl.add_argument('--feather', type=float, default=2.0)
    p_pl.add_argument('--inset', type=float, default=0.015)

    p_sp = sub.add_parser('sprite')
    p_sp.add_argument('src', type=Path)
    p_sp.add_argument('dst', type=Path)
    p_sp.add_argument('--size', type=int, default=128)
    p_sp.add_argument('--width', type=int, default=0)
    p_sp.add_argument('--height', type=int, default=0)
    p_sp.add_argument('--chroma', choices=['auto', 'magenta', 'green', 'black', 'black-glow'], default='auto')
    p_sp.add_argument('--tol', type=float, default=68.0)
    p_sp.add_argument('--rotate', type=float, default=0.0)
    p_sp.add_argument('--pad', type=float, default=0.06)
    p_sp.add_argument('--keep-center-opaque', action='store_true')

    p_op = sub.add_parser('opaque')
    p_op.add_argument('src', type=Path)
    p_op.add_argument('dst', type=Path)
    p_op.add_argument('--width', type=int, required=True)
    p_op.add_argument('--height', type=int, required=True)
    p_op.add_argument('--quality', type=int, default=82)

    p_pw = sub.add_parser('pwa-icon')
    p_pw.add_argument('src', type=Path)
    p_pw.add_argument('out_dir', type=Path)

    p_cs = sub.add_parser('contact-sheet')
    p_cs.add_argument('dst', type=Path)
    p_cs.add_argument('inputs', nargs='+', type=Path)
    p_cs.add_argument('--cols', type=int, default=6)
    p_cs.add_argument('--tile', type=int, default=160)

    p_sg = sub.add_parser('slice-grid')
    p_sg.add_argument('src', type=Path)
    p_sg.add_argument('--cols', type=int, required=True)
    p_sg.add_argument('--rows', type=int, required=True)
    p_sg.add_argument('--mode', choices=['sprite', 'planet', 'opaque'], default='sprite')
    p_sg.add_argument('--size', type=int, default=128)
    p_sg.add_argument('--width', type=int, default=0)
    p_sg.add_argument('--height', type=int, default=0)
    p_sg.add_argument('--chroma', choices=['auto', 'magenta', 'green', 'black', 'black-glow'], default='auto')
    p_sg.add_argument('--tol', type=float, default=68.0)
    p_sg.add_argument('--margin', type=float, default=0.03)
    p_sg.add_argument('--quality', type=int, default=85)
    p_sg.add_argument('outputs', nargs='+', type=Path)

    args = ap.parse_args()
    if args.cmd == 'planet':
        process_planet(args.src, args.dst, args.size, args.feather, args.inset)
    elif args.cmd == 'sprite':
        w = args.width or args.size
        h = args.height or args.size
        process_sprite(
            args.src,
            args.dst,
            width=w,
            height=h,
            chroma=args.chroma,
            tol=args.tol,
            rotate=args.rotate,
            pad_frac=args.pad,
            keep_center_opaque=args.keep_center_opaque,
        )
    elif args.cmd == 'opaque':
        process_opaque(args.src, args.dst, args.width, args.height, args.quality)
    elif args.cmd == 'pwa-icon':
        process_pwa_icons(args.src, args.out_dir)
    elif args.cmd == 'contact-sheet':
        make_contact_sheet(args.dst, args.inputs, args.cols, args.tile)
    elif args.cmd == 'slice-grid':
        slice_grid(
            args.src,
            args.cols,
            args.rows,
            args.outputs,
            mode=args.mode,
            size=args.size,
            width=args.width,
            height=args.height,
            chroma=args.chroma,
            tol=args.tol,
            margin=args.margin,
            quality=args.quality,
        )
    return 0


if __name__ == '__main__':
    sys.exit(main())
