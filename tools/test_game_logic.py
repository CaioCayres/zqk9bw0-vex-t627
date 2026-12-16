#!/usr/bin/env python3
"""Invariants and JavaScriptCore runtime tests for Órbita's script in index.html."""
import argparse
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
JSC = Path('/System/Library/Frameworks/JavaScriptCore.framework/Versions/A/Helpers/jsc')
sys.path.insert(0, str(ROOT / 'tools'))
import verify_assets  # noqa: E402


def extract_main_script(html: str) -> str:
    scripts = re.findall(r'<script>([\s\S]*?)</script>', html)
    assert scripts, 'No inline <script> blocks found in index.html'
    return max(scripts, key=len)


def test_js_syntax(js: str) -> None:
    assert JSC.exists(), f'JavaScriptCore binary not found at {JSC}'
    with tempfile.NamedTemporaryFile('w', suffix='.js', delete=False) as tf:
        tf.write(js)
        tmp_path = Path(tf.name)
    try:
        res = subprocess.run([str(JSC), '-c', str(tmp_path)], capture_output=True, text=True)
        # Note: jsc -c checks syntax? Verify flags; if -c isn't check-only, parse via new Function
        if res.returncode != 0:
            # Fallback: compile-only check using Function constructor
            chk = (
                f"const src = read({str(tmp_path)!r});\n"
                "try { new Function(src); print('SYNTAX_OK'); } "
                "catch (e) { print('SYNTAX_ERR: ' + e); quit(1); }\n"
            )
            res2 = subprocess.run([str(JSC), '-e', chk], capture_output=True, text=True)
            assert res2.returncode == 0 and 'SYNTAX_OK' in res2.stdout, (
                f'JS syntax check failed:\n{res2.stdout}\n{res2.stderr}'
            )
    finally:
        tmp_path.unlink(missing_ok=True)


def test_asset_references(html: str, strict_disk: bool) -> None:
    refs = sorted(set(re.findall(r'assets/[a-z0-9_/-]+\.webp', html)))
    assert len(refs) >= 48, f'Expected >= 48 asset webp references in index.html, got {len(refs)}'
    manifest_paths = {
        rel for grp in verify_assets.MANIFEST.values() for rel, _, _ in grp if rel.startswith('assets/')
    }
    unknown = sorted(set(refs) - manifest_paths)
    assert not unknown, f'Unknown asset paths referenced in index.html: {unknown}'
    missing_from_code = sorted(manifest_paths - set(refs))
    assert not missing_from_code, f'Manifest assets never referenced in index.html: {missing_from_code}'
    if strict_disk:
        missing_disk = [r for r in refs if not (ROOT / r).exists()]
        assert not missing_disk, f'Referenced assets missing on disk: {missing_disk}'


def test_factions_ships_and_copy(js: str) -> None:
    required_symbols = [
        'SHORT_NAME',
        'PORTRAIT',
        'BOSS_PORTRAIT',
        'ENEMY_SHIPS',
        'enemyShip',
        'ASSET_PATHS',
        'imgReady',
        'FACTION_VOICE',
        'rollEnemyShips',
    ]
    for sym in required_symbols:
        assert sym in js, f'Missing required symbol in index.html script: {sym}'

    forbidden_legacy = [
        'planetas azuis',
        'os cinzas são neutros',
        'planeta vermelho',
        'Elimine o Vermelho',
        'O Violeta pode ficar',
        'Elimine o Violeta',
        'Vermelho e Violeta fizeram',
        'Caça ao Verde',
        'O Verde se esconde',
        'O Violeta se fechou',
        'do Corsários',
    ]
    for phrase in forbidden_legacy:
        assert phrase not in js, f'Legacy copy still present: {phrase!r}'

    # home() must reset hud._ais so restarting the same mission re-populates #ais
    m_home = re.search(r'function home\(\)\{[\s\S]*?show\(\'vHome\'\)\}', js)
    assert m_home, 'Could not locate home() function'
    assert "hud._ais=''" in m_home.group(0).replace(' ', ''), (
        "home() must clear hud._ais='' when clearing $('ais').innerHTML"
    )


def test_runtime_invariants_in_jsc(js: str) -> None:
    # Extract cleanSave, ENEMY_SHIPS, SHORT_NAME, NAME, styleOf, rollEnemyShips via controlled eval harness
    m_clean = re.search(r'function cleanSave\(d\)\{[\s\S]*?\n  return o\}', js)
    assert m_clean, 'Could not locate cleanSave(d) function'
    m_factions = re.search(r'const NAME=\[[\s\S]*?function rollEnemyShips\([\s\S]*?\n\}', js)
    assert m_factions, 'Could not locate faction/ENEMY_SHIPS/rollEnemyShips block'

    harness = f"""
{m_clean.group(0)}
let save = {{ eq: {{ ship: 'delta' }} }};
let R = Math.random;
function seedR(s){{let a=s>>>0;R=()=>{{a=a+0x6D2B79F5|0;let t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}}}}
{m_factions.group(0)}

// 1. Validate ENEMY_SHIPS sizes
if (ENEMY_SHIPS[2].length !== 3) throw new Error('ENEMY_SHIPS[2] must have 3 ships');
if (ENEMY_SHIPS[3].length !== 3) throw new Error('ENEMY_SHIPS[3] must have 3 ships');
if (ENEMY_SHIPS[4].length !== 3) throw new Error('ENEMY_SHIPS[4] must have 3 ships');
if (ENEMY_SHIPS[5].length !== 2) throw new Error('ENEMY_SHIPS[5] must have 2 ships');

// 2. Validate default enemyShip before first roll
if (!ENEMY_SHIPS[2].includes(enemyShip[2])) throw new Error('Invalid default enemyShip[2]');
if (styleOf(0) !== 'neutral') throw new Error('styleOf(0) must be neutral, got ' + styleOf(0));
if (styleOf(1) !== 'delta') throw new Error('styleOf(1) must return equipped player ship');

// 3. Validate seeded rollEnemyShips determinism AND variation across seeds
seedR(1000); rollEnemyShips();
const snapA = JSON.stringify(enemyShip);
seedR(1000); rollEnemyShips();
const snapB = JSON.stringify(enemyShip);
if (snapA !== snapB) throw new Error('rollEnemyShips not deterministic for same seed');
const seen2 = new Set();
for (let s = 1; s <= 40; s++) {{ seedR(1000 + s * 7919); rollEnemyShips(); seen2.add(enemyShip[2]); }}
if (seen2.size < 3) throw new Error('rollEnemyShips did not cover all 3 red ships across 40 seeds: ' + [...seen2]);

// 4. Validate legacy cleanSave compatibility (orbita2 / ORB1-)
const legacy = {{
  coins: 1450, unl: 22, stars: [3, 2, 3], ts: 0.45, tsv: 2,
  up: {{ prod: 2, spd: 1, def: 1, start: 0, cap: 1, nav: 0 }},
  owned: {{ ship: ['std', 'delta'], planet: ['none', 'ouro'] }},
  eq: {{ ship: 'delta', planet: 'ouro', title: 'first' }},
  ach: ['first', 'win10'],
  best: {{ '0': 84 }},
  daily: {{ best: {{ '2026-12-15': 120 }}, streak: 2, last: '2026-12-15' }},
  surv: {{ wave: 7, time: 310 }},
  stats: {{ wins: 12, caps: 88, bosses: [0], abil: {{ shock: 4 }}, maxWave: 7 }}
}};
const cleaned = cleanSave(legacy);
if (cleaned.coins !== 1450 || cleaned.eq.ship !== 'delta' || cleaned.surv.wave !== 7 || cleaned.daily.streak !== 2) {{
  throw new Error('cleanSave broke legacy save fields');
}}
print('JSC_RUNTIME_OK');
"""
    res = subprocess.run([str(JSC), '-e', harness], capture_output=True, text=True)
    assert res.returncode == 0 and 'JSC_RUNTIME_OK' in res.stdout, (
        f'JSC runtime tests failed:\n{res.stdout}\n{res.stderr}'
    )


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--strict-assets', action='store_true')
    args = ap.parse_args()
    html = (ROOT / 'index.html').read_text(encoding='utf-8')
    js = extract_main_script(html)
    test_js_syntax(js)
    test_asset_references(html, strict_disk=args.strict_assets)
    test_factions_ships_and_copy(js)
    test_runtime_invariants_in_jsc(js)
    print(f'[PASS] test_game_logic (strict_assets={args.strict_assets})')
    return 0


if __name__ == '__main__':
    sys.exit(main())
