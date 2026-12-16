#!/usr/bin/env python3
"""Comprehensive JavaScriptCore & static verification suite for Órbita."""
import argparse
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
JSC = Path('/System/Library/Frameworks/JavaScriptCore.framework/Versions/A/Helpers/jsc')


def extract_main_script(html: str) -> str:
    scripts = re.findall(r'<script>([\s\S]*?)</script>', html)
    assert scripts, 'No inline <script> found in index.html'
    return max(scripts, key=len)


def run_jsc(code: str) -> str:
    assert JSC.exists(), f'JavaScriptCore missing at {JSC}'
    with tempfile.NamedTemporaryFile('w', suffix='.js', delete=False) as tf:
        tf.write(code)
        p = Path(tf.name)
    try:
        res = subprocess.run([str(JSC), str(p)], capture_output=True, text=True)
        if res.returncode != 0:
            raise AssertionError(f'JSC failed (rc={res.returncode}):\nSTDOUT:\n{res.stdout}\nSTDERR:\n{res.stderr}')
        return res.stdout
    finally:
        p.unlink(missing_ok=True)


def check_syntax(js: str) -> None:
    with tempfile.NamedTemporaryFile('w', suffix='.js', delete=False) as tf:
        tf.write(js)
        p = Path(tf.name)
    try:
        out = run_jsc(f"const s = read({str(p)!r}); new Function(s); print('SYNTAX_OK');")
        assert 'SYNTAX_OK' in out
    finally:
        p.unlink(missing_ok=True)


def test_economy(html: str, js: str) -> None:
    check_syntax(js)
    m_cost = re.search(r'const COST=\[[^\]]+\];', js)
    assert m_cost, 'Missing COST array'
    m_clean = re.search(r'function cleanSave\(d\)\{[\s\S]*?\n  return o\}', js)
    assert m_clean, 'Missing cleanSave(d)'
    m_mig = re.search(r'function migrateEconomy\(s\)\{[\s\S]*?\n\}', js)
    assert m_mig, 'Missing migrateEconomy(s)'
    m_ships = re.search(r'const SHIPS=\[[\s\S]*?\];', js)
    m_pskins = re.search(r'const PSKINS=\[[\s\S]*?\];', js)
    assert m_ships and m_pskins, 'Missing SHIPS or PSKINS'
    m_rew = re.search(r'function campWinRewards\([\s\S]*?\n\}', js)
    assert m_rew, 'Missing campWinRewards() helper'

    code = f"""
{m_cost.group(0)}
const paid=l=>COST.slice(0,l).reduce((a,b)=>a+b,0);
{m_clean.group(0)}
{m_mig.group(0)}
{m_ships.group(0)}
{m_pskins.group(0)}
{m_rew.group(0)}

// 1. 10-level research curve totaling 51,300 across 6 stats
if (COST.length !== 10) throw new Error('COST must have 10 levels, got ' + COST.length);
if (paid(10) !== 8550) throw new Error('paid(10) expected 8550, got ' + paid(10));
const totalRes = paid(10) * 6;
const totalShipCoins = SHIPS.reduce((a,s)=>a+(s.gem?0:s.p), 0);
const totalPlanetCoins = PSKINS.reduce((a,s)=>a+(s.gem?0:s.p), 0);
if (totalRes + totalShipCoins + totalPlanetCoins !== 62750) {{
  throw new Error('Expected 62750 total Credit sink, got ' + (totalRes + totalShipCoins + totalPlanetCoins));
}}

// 2. 4 prestige alien ships priced in gems
const gemShips = SHIPS.filter(s => s.gem);
if (gemShips.length !== 4) throw new Error('Expected 4 gem prestige ships, got ' + gemShips.length);
if (gemShips.map(s=>s.k).join(',') !== 'kharzul,zelari,xylar,corsario') {{
  throw new Error('Unexpected gem ships: ' + gemShips.map(s=>s.k));
}}

// 3. Sector 1 earnings simulation (15 missions 3-star + 1st time + no-loss + 15 cap coins + Boss)
let s1Coins = 0, s1Gems = 0;
for (let i = 0; i < 15; i++) {{
  const dv = +(0.03 + i * 0.97 / 104).toFixed(3);
  const r = campWinRewards({{dv, sec: 0, boss: i === 14 ? {{n:'Colosso'}} : null, lost: false}}, 3, 0);
  s1Coins += r.rows.reduce((a,x)=>a+x[1], 0) + 15; // max 15 capture coins/match
  s1Gems += r.gems;
}}
if (s1Coins < 1100 || s1Coins > 1700) {{
  throw new Error('Sector 1 total coins out of calibrated range [1100..1700]: ' + s1Coins);
}}
if (s1Gems < 15) throw new Error('Sector 1 boss must award >= 15 gems, got ' + s1Gems);

// 3b. Boss replay (old > 0) MUST NOT farm infinite gems or boss bounty
const bossReplay = campWinRewards({{dv: 0.16, sec: 0, boss: {{n:'Colosso'}}, lost: false}}, 3, 3);
if (bossReplay.gems !== 0) throw new Error('Boss replay must award 0 gems, got ' + bossReplay.gems);
if (bossReplay.rows.some(r => String(r[0]).startsWith('Chefe:'))) {{
  throw new Error('Boss replay must not repeat full boss bounty');
}}

// 4. cleanSave supports 10-level research, gems, shields, ecoV
const c = cleanSave({{coins: 5000, gems: 30, shields: 2, ecoV: 3, up: {{prod: 10, spd: 7, def: 15}}}});
if (c.up.prod !== 10 || c.up.def !== 10 || c.gems !== 30 || c.shields !== 2 || c.ecoV !== 3) {{
  throw new Error('cleanSave failed new economy fields: ' + JSON.stringify(c));
}}

// 5. Idempotent ecoV: 3 migration from legacy inflated save
const oldSave = {{coins: 6000, unl: 15, stars: [3,3,3], up: {{prod: 3}}}};
migrateEconomy(oldSave);
if (oldSave.ecoV !== 3 || oldSave.coins !== 1500 || oldSave.gems !== 25) {{
  throw new Error('First migration wrong: ' + JSON.stringify(oldSave));
}}
migrateEconomy(oldSave);
if (oldSave.coins !== 1500 || oldSave.gems !== 25) {{
  throw new Error('Migration is NOT idempotent: ' + JSON.stringify(oldSave));
}}

// 6. Verify 80% refund constant in research reset
print('ECONOMY_OK coins_s1=' + s1Coins + ' gems_s1=' + s1Gems);
"""
    out = run_jsc(code)
    assert 'ECONOMY_OK' in out
    assert 'Math.round(' in js and '*.8' in js, 'Research reset must refund 80% of spent Credits'
    assert 'CAP_COIN_MAX=15' in js.replace(' ', ''), 'Must cap mid-match capture coins at 15'


def test_energy(html: str, js: str) -> None:
    check_syntax(js)
    assert 'ENERGY_MAX=100' in js.replace(' ', ''), 'Missing ENERGY_MAX=100'
    assert 'ENERGY_START=25' in js.replace(' ', ''), 'Missing ENERGY_START=25'
    m_abil = re.search(r'const ABIL=\{[\s\S]*?\};', js)
    assert m_abil, 'Missing ABIL definition'
    code = f"""
{m_abil.group(0)}
if (ABIL.shield.c !== 45 || ABIL.freeze.c !== 55 || ABIL.shock.c !== 65) {{
  throw new Error('Unexpected ABIL energy costs: ' + JSON.stringify(ABIL));
}}
print('ENERGY_COSTS_OK');
"""
    assert 'ENERGY_COSTS_OK' in run_jsc(code)
    # Ensure useAbil spends energy, NOT save.coins
    m_use = re.search(r'function useAbil\([\s\S]*?\n  achCheck\(\)', js)
    assert m_use, 'Could not locate useAbil()'
    assert 'save.coins-=' not in m_use.group(0).replace(' ', ''), 'useAbil must NOT deduct save.coins!'
    assert 'energy=' in m_use.group(0).replace(' ', '') or 'energy-=' in m_use.group(0).replace(' ', ''), (
        'useAbil must deduct tactical energy'
    )
    assert 'id="engBar"' in html and 'id="engVal"' in html, 'Missing compact tactical energy bar in HUD'


def test_visual(html: str, js: str) -> None:
    check_syntax(js)
    # No heavy bitmap assets folder or cluttered grid/portraits
    assert not (ROOT / 'assets').exists(), 'Clean refinement must NOT reintroduce assets/ folder'
    assert 'ENEMY_SHIPS' in js and 'rollEnemyShips' in js, 'Missing enemy ship sets & rollEnemyShips'
    m_en = re.search(r'const ENEMY_SHIPS=\{[\s\S]*?\};[\s\S]*?function rollEnemyShips\([\s\S]*?\n\}', js)
    assert m_en, 'Could not extract ENEMY_SHIPS + rollEnemyShips'
    code = f"""
let save = {{ eq: {{ ship: 'std' }} }};
let R = Math.random;
function seedR(s){{let a=s>>>0;R=()=>{{a=a+0x6D2B79F5|0;let t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}}}}
{m_en.group(0)}
if (ENEMY_SHIPS[2].length !== 3 || ENEMY_SHIPS[3].length !== 3 || ENEMY_SHIPS[4].length !== 3 || ENEMY_SHIPS[5].length !== 2) {{
  throw new Error('Enemy ship sets must be 3/3/3/2');
}}
if (styleOf(0) !== 'neutral') throw new Error('Neutral planets must use neutral drone silhouette');
seedR(1000); rollEnemyShips(); const a = JSON.stringify(enemyShip);
seedR(1000); rollEnemyShips(); const b = JSON.stringify(enemyShip);
if (a !== b) throw new Error('rollEnemyShips not deterministic');
const s2 = new Set();
for (let i=0;i<40;i++){{ seedR(1000+i*7919); rollEnemyShips(); s2.add(enemyShip[2]); }}
if (s2.size < 3) throw new Error('rollEnemyShips did not cover all 3 red silhouettes');
print('VISUAL_SHIPS_OK');
"""
    assert 'VISUAL_SHIPS_OK' in run_jsc(code)
    for hull_id in ['red_1', 'red_2', 'red_3', 'violet_1', 'violet_2', 'violet_3', 'green_1', 'green_2', 'green_3', 'pirata_1', 'pirata_2', 'neutral', 'kharzul', 'zelari', 'xylar', 'corsario']:
        assert f"'{hull_id}'" in js, f'Missing refined vector hull case for {hull_id}'
    # violet_3 must not use the self-intersecting overlapping arc(-s*.05,...,-2.2,2.2) + arc(s*.3,...,1.9,-1.9,true)
    m_v3 = re.search(r"case 'violet_3':([\s\S]*?)break;", js)
    assert m_v3, 'Missing violet_3 case'
    assert 'arc(s*.3,0,s*.56,1.9,-1.9,true)' not in m_v3.group(1).replace(' ', ''), (
        'violet_3 still has self-intersecting crescent arc geometry'
    )


def test_retention(html: str, js: str) -> None:
    check_syntax(js)
    # 1. Fast onboarding: Mission 1 tutorial has <= 4 steps (down from 8)
    m_tut = re.search(r'const TUT=\[([\s\S]*?)\];', js)
    assert m_tut, 'Missing TUT array'
    # 2. Daily missions, 7-day login, Streak Shield, AdBridge
    for sym in ['dailyMissionsFor', 'claimDailyMission', 'claimDailyChest', 'loginStatus', 'claimLoginDay', 'applyDailyStreak', 'AdBridge', 'resetProgress']:
        assert sym in js, f'Missing retention/monetization symbol: {sym}'
    for dom_id in ['vMissions', 'vLogin', 'hMiss', 'hLogin', 'hGems', 'gemHud', 'b2x', 'setReset']:
        assert f'id="{dom_id}"' in html, f'Missing DOM element id="{dom_id}"'

    # Ensure clashStep batches mission tracking (never calls trackMission on raw fractional k per frame)
    m_clash = re.search(r'function clashStep\(dt\)\{[\s\S]*?\n  if\(clashes\.length', js)
    assert m_clash, 'Missing clashStep()'
    assert "trackMission('clash',k)" not in m_clash.group(0).replace(' ', ''), (
        'clashStep must not call trackMission(clash, k) synchronously on every animation frame'
    )
    # Ensure endFree resets/hides #b2x so stale AdBridge reward button never shows
    m_ef = re.search(r'function endFree\(win\)\{[\s\S]*?achCheck\(\)\}', js)
    assert m_ef, 'Missing endFree()'
    assert "$('b2x').hidden=true" in m_ef.group(0).replace(' ', ''), (
        'endFree() must hide #b2x to prevent stale 2x reward button'
    )

    # Run real JSC tests on Daily Missions, Login 7-day idempotency, and Streak Shield!
    m_ret = re.search(r'/\* ===== retenção: missões diárias, login 7 dias, protetor e AdBridge ===== \*/([\s\S]*?)/\* ===== fim retenção ===== \*/', js)
    assert m_ret, 'Missing retention logic block markers'
    code = f"""
function hashStr(s){{let h=2166136261;for(const ch of s){{h^=ch.charCodeAt(0);h=Math.imul(h,16777619)}}return h>>>0}}
const dayKey=(d=new Date())=>d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0');
let save = {{ coins: 100, gems: 10, shields: 1, daily: {{ best: {{}}, streak: 4, last: '2026-12-14' }}, missions: {{}}, login: {{ day: 0, last: '' }} }};
const store = () => {{}};
const hud = () => {{}};
const achCheck = () => {{}};
const sfx = () => {{}};
const buzz = () => {{}};
{m_ret.group(1)}

// A. Daily missions deterministic 3 per day & no double claim
const ms = dailyMissionsFor('2026-12-16');
if (ms.length !== 3) throw new Error('Expected 3 daily missions, got ' + ms.length);
trackMission(ms[0].k, ms[0].goal, '2026-12-16');
const c0 = save.coins;
if (!claimDailyMission(0, '2026-12-16')) throw new Error('First mission claim should succeed');
if (save.coins <= c0) throw new Error('Claim should add coins');
const c1 = save.coins;
if (claimDailyMission(0, '2026-12-16')) throw new Error('Double claim MUST be blocked');
if (save.coins !== c1) throw new Error('Double claim altered coins');

// Complete remaining 2 & claim chest once
trackMission(ms[1].k, ms[1].goal, '2026-12-16'); claimDailyMission(1, '2026-12-16');
trackMission(ms[2].k, ms[2].goal, '2026-12-16'); claimDailyMission(2, '2026-12-16');
const g0 = save.gems;
if (!claimDailyChest('2026-12-16')) throw new Error('Chest claim should succeed when all 3 done');
if (save.gems !== g0 + 10) throw new Error('Chest must award +10 gems');
if (claimDailyChest('2026-12-16')) throw new Error('Chest double claim MUST be blocked');

// B. 7-day login no double claim same day & cycles after Day 7
if (!claimLoginDay('2026-12-16')) throw new Error('Day 1 login claim should succeed');
if (claimLoginDay('2026-12-16')) throw new Error('Same-day login double claim MUST be blocked');
save.login = {{ day: 6, last: '2026-12-15' }};
const sh0 = save.shields;
if (!claimLoginDay('2026-12-16')) throw new Error('Day 7 claim should succeed');
if (save.shields !== sh0 + 1) throw new Error('Day 7 must award +1 streak shield');
if (save.login.day !== 7) throw new Error('Expected login.day === 7 after Day 7 claim');
if (!claimLoginDay('2026-12-17')) throw new Error('Next cycle Day 1 should succeed');
if (save.login.day !== 1) throw new Error('Login calendar must wrap to day 1 after day 7');

// C. Streak Shield saves a 1-day gap (last=2026-12-14, today=2026-12-16 -> missed Dec 15)
save.daily = {{ best: {{}}, streak: 4, last: '2026-12-14' }};
save.shields = 1;
const protectedRes = applyDailyStreak('2026-12-16');
if (!protectedRes.shielded || save.daily.streak !== 5 || save.shields !== 0) {{
  throw new Error('Streak shield failed: ' + JSON.stringify({{protectedRes, daily: save.daily, shields: save.shields}}));
}}

// D. AdBridge safe default on web
if (AdBridge.available() !== false) throw new Error('AdBridge.available() must be false when no native SDK');
print('RETENTION_OK');
"""
    assert 'RETENTION_OK' in run_jsc(code)


def test_pwa(html: str, js: str) -> None:
    sw = (ROOT / 'sw.js').read_text(encoding='utf-8')
    assert "V='orbita-v8'" in sw or 'V="orbita-v8"' in sw, "sw.js must be orbita-v8"
    assert 'c.addAll(CORE)' in sw, 'sw.js install must be atomic c.addAll(CORE)'
    m_csp = re.search(r'http-equiv="Content-Security-Policy"\s+content="([^"]+)"', html)
    assert m_csp and 'unsafe-eval' not in m_csp.group(1), 'Strict CSP must be preserved'
    # Verify mission 1 tutorial has <= 4 steps
    m_tut = re.search(r'const TUT=\[([\s\S]*?)\n\];', js)
    assert m_tut, 'Missing TUT block'
    out = run_jsc(f"const homeP=()=>{{}},enemyP=()=>{{}}; const TUT=[{m_tut.group(1)}]; if (TUT[0].length > 4) throw new Error('TUT[0] too long: '+TUT[0].length); print('TUT_OK len=' + TUT[0].length);")
    assert 'TUT_OK' in out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--group', default='all')
    args = ap.parse_args()
    html = (ROOT / 'index.html').read_text(encoding='utf-8')
    js = extract_main_script(html)
    groups = ['economy', 'energy', 'visual', 'retention', 'pwa'] if args.group == 'all' else args.group.split(',')
    mapping = {
        'economy': test_economy,
        'energy': test_energy,
        'visual': test_visual,
        'retention': test_retention,
        'pwa': test_pwa,
    }
    for g in groups:
        mapping[g](html, js)
        print(f'[PASS] group={g}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
