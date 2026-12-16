#!/usr/bin/env python3
"""Tests for HUD invariants, DOM IDs, CSP integrity, and sw.js CORE asset parity."""
import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
import verify_assets  # noqa: E402

REQUIRED_IDS = [
    'bPause', 'obj', 'clock', 'coinHud', 'bar', 'domPct', 'ais', 'c', 'bFit', 'tutBox',
    'abil', 'ab-shield', 'ab-shock', 'ab-freeze', 'segF', 'segR', 'bClear',
    'vHome', 'vLevels', 'vBrief', 'vSk', 'vRes', 'vEnd', 'vPause', 'vDaily', 'vSurv', 'vCol', 'vRec', 'vSet',
    'hTitle', 'hPts', 'hCamp', 'hDaily', 'hDailyB', 'hSurv', 'hSk', 'hRes', 'hCol', 'hAch', 'hRec', 'hTut', 'hSet',
    'achPop', 'tutPtr',
]


def test_sw_parity(strict_disk: bool) -> None:
    sw = (ROOT / 'sw.js').read_text(encoding='utf-8')
    assert "V='orbita-v6'" in sw or 'V="orbita-v6"' in sw, "sw.js must define V='orbita-v6'"
    assert 'c.addAll(CORE)' in sw, 'sw.js install must use atomic c.addAll(CORE) so offline cache never partially commits'
    m = re.search(r'CORE=\[([\s\S]*?)\]', sw)
    assert m, 'Could not find CORE array in sw.js'
    core_items = set(re.findall(r"['\"]([^'\"]+)['\"]", m.group(1)))

    expected = {'./', 'index.html', 'manifest.webmanifest', 'icon-180.png', 'icon-192.png', 'icon-512.png'}
    for grp in verify_assets.MANIFEST.values():
        for rel, _, _ in grp:
            expected.add(rel)

    missing = sorted(expected - core_items)
    extra = sorted(core_items - expected)
    assert not missing, f'sw.js CORE missing assets: {missing}'
    assert not extra, f'sw.js CORE has unexpected entries: {extra}'

    if strict_disk:
        for rel in sorted(expected - {'./'}):
            assert (ROOT / rel).exists(), f'sw.js CORE entry missing on disk: {rel}'


def test_hud_and_csp() -> None:
    html = (ROOT / 'index.html').read_text(encoding='utf-8')

    # 1. Required DOM IDs intact
    for dom_id in REQUIRED_IDS:
        assert f'id="{dom_id}"' in html, f'Missing critical DOM id={dom_id!r} in index.html'

    # 2. #ais single-row fixed height (no flex-wrap:wrap triggering ResizeObserver on 375px phones)
    m_ais = re.search(r'#ais\{([^}]+)\}', html)
    assert m_ais, 'Missing #ais CSS rule'
    ais_css = m_ais.group(1)
    assert 'flex-wrap:nowrap' in ais_css.replace(' ', ''), f'#ais must enforce flex-wrap:nowrap, got: {ais_css}'
    assert 'justify-content:center' not in ais_css.replace(' ', ''), (
        '#ais must NOT use justify-content:center with overflow-x:auto (clips left tags on 375px screens)'
    )
    assert '.tag:first-child{margin-left:auto}' in html.replace(' ', ''), (
        'Expected safe centering .tag:first-child{margin-left:auto}'
    )
    assert re.search(r'(?:^|;)height:\s*2[68]px', ais_css.replace(' ', '')), (
        f'#ais must have fixed height (26px or 28px), got: {ais_css}'
    )
    assert re.search(r'\.abil button \.ab-med\{[^}]*width:\s*3[02]px', html), (
        '.abil button .ab-med must be <= 32px wide so buttons fit 360px-375px screens without clipping'
    )

    # 3. Hero banner & portrait HUD integration present
    assert 'hero_banner.webp' in html, 'Missing hero_banner.webp on Home view'
    assert 'ic_shield.webp' in html and 'ic_shock.webp' in html and 'ic_freeze.webp' in html, (
        'Missing illustrated ability medallion icons in HUD'
    )
    assert 'brief-et' in html, 'Missing alien commander portrait container in mission briefings'

    # 4. Strict CSP preserved
    m_csp = re.search(r'http-equiv="Content-Security-Policy"\s+content="([^"]+)"', html)
    assert m_csp, 'Missing Content-Security-Policy meta tag'
    csp = m_csp.group(1)
    assert "img-src 'self' data: blob:" in csp, f'CSP img-src altered unexpectedly: {csp}'
    assert 'unsafe-eval' not in csp, 'CSP must not allow unsafe-eval'


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--strict-assets', action='store_true')
    args = ap.parse_args()
    test_sw_parity(strict_disk=args.strict_assets)
    test_hud_and_csp()
    print(f'[PASS] test_pwa_and_hud (strict_assets={args.strict_assets})')
    return 0


if __name__ == '__main__':
    sys.exit(main())
