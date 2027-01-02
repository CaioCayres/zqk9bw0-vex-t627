#!/usr/bin/env python3
"""Comprehensive JavaScriptCore & static verification suite for Órbita."""
import argparse
import json
import re
import subprocess
import sys
import shutil
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
JSC = Path('/System/Library/Frameworks/JavaScriptCore.framework/Versions/A/Helpers/jsc')


def extract_main_script(html: str) -> str:
    scripts = re.findall(r'<script>([\s\S]*?)</script>', html)
    assert scripts, 'No inline <script> found in index.html'
    return max(scripts, key=len)


def run_jsc(code: str) -> str:
    engine = str(JSC) if JSC.exists() else shutil.which("node")
    assert engine, "Install Node.js or JavaScriptCore to run the tests"
    if not JSC.exists():
        code = "const print = console.log, read = p => require('fs').readFileSync(p,'utf8');\n" + code
    with tempfile.NamedTemporaryFile('w', suffix='.js', delete=False) as tf:
        tf.write(code)
        p = Path(tf.name)
    try:
        res = subprocess.run([engine, str(p)], capture_output=True, text=True)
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
if (totalRes !== 51300 || totalShipCoins || totalPlanetCoins) {{
  throw new Error('Expected 51300 research only, got ' + (totalRes + totalShipCoins + totalPlanetCoins));
}}

// 2. 4 prestige alien ships priced in gems
const gemShips = SHIPS.filter(s => s.gem && s.d.startsWith("Prestígio"));
if (gemShips.length !== 4) throw new Error('Expected 4 gem prestige ships, got ' + gemShips.length);
if (gemShips.map(s=>s.k).join(',') !== 'kharzul,zelari,xylar,corsario') {{
  throw new Error('Unexpected gem ships: ' + gemShips.map(s=>s.k));
}}

// 3. Sector 1 earnings simulation (15 missions 3-star + 1st time + no-loss + 15 cap coins + Boss)
let s1Coins = 0, s1Gems = 0;
for (let i = 0; i < 15; i++) {{
  const dv = i === 0 ? 0.12 : i === 1 ? 0.18 : i === 2 ? 0.24 : +(0.28 + (i - 3) * 0.72 / 101).toFixed(3);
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

// 3c. Final boss (Emperor) awards extra Coroa do Imperador bonus on first clear, 0 on replay
const empFirst = campWinRewards({{dv: 1.0, sec: 6, boss: {{n:'Imperador', r:'emperor'}}, lost: false}}, 3, 0);
if (empFirst.gems !== 70 || !empFirst.rows.some(r => r[0] === 'Coroa do Imperador' && r[1] === 150)) {{
  throw new Error('Emperor first clear bonus wrong: ' + JSON.stringify(empFirst));
}}
const empReplay = campWinRewards({{dv: 1.0, sec: 6, boss: {{n:'Imperador', r:'emperor'}}, lost: false}}, 3, 3);
if (empReplay.gems !== 0) throw new Error('Emperor replay must award 0 gems');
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

    # Automatic quality: drops only when frames stay slow, goes back up when dropping does not help
    m_q = re.search(r'const NIV=[\s\S]*?function vigia\([\s\S]*?store\(\)\}', js)
    assert m_q, 'Could not extract NIV + vigia'
    code = "let DPR=2,VW=0,devicePixelRatio=2,save={gfx:0};const store=()=>{},ceu=()=>{},C={};" + m_q.group(0) + '''
const roda=(ms,seg)=>{for(let s=0;s<seg*1000;s+=ms)vigia(ms);return nv};
const novo=()=>{Object.assign(med,{t:0,n:0,mal:0,ini:0,fim:0});nivel(3)};
const ok=(c,m)=>{if(!c)throw new Error(m)};
ok(roda(16.7,30)===3,'60 FPS must keep high quality');
ok(roda(40,1.5)===3&&roda(16.7,6)===3,'a short hiccup must not lower quality');
novo();ok(roda(60,5.5)===2&&roda(45,5.5)===1&&roda(36,5.5)===0,'a slow phone must step down');
novo();ok(roda(33.3,26)===3&&save.gq===4,'a 30 FPS cap must go back to high');
novo();save.gfx=2;nivel(2);ok(roda(60,20)===2,'a manual choice must be kept');
print('QUALITY_OK');
'''
    assert 'QUALITY_OK' in run_jsc(code)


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
    assert "V='orbita-v45'" in sw or 'V="orbita-v35"' in sw, "sw.js must be orbita-v35"
    assert 'Melhore seus combatentes' in html, 'Pesquisa tile subtitle must read Melhore seus combatentes'
    assert 'id="vChest"' in html and 'class="chest-lid"' in html and 'openChestAnim' in js, (
        'Missing stellar/galactic animated chest modal (#vChest, .chest-lid, openChestAnim)'
    )
    # Verify redesigned menu structure: Jogar -> Modos de Jogo, Conquistas w/ trophy inside Missões, Ajustes consolidated
    m_home = re.search(r'<div class="ov" id="vHome">([\s\S]*?)</div></div>\s*<div class="ov" id="vPlay"', html)
    assert m_home, 'vHome must be followed by vPlay (Modos de Jogo)'
    assert 'id="hPlay"' in m_home.group(1), 'vHome must have primary Jogar button (#hPlay)'
    for removed in ['id="hCamp"', 'id="hDaily"', 'id="hSurv"', 'id="hSk"', 'id="hAch"', 'id="hTut"']:
        assert removed not in m_home.group(1), f'{removed} should not be directly on vHome anymore'
    m_play = re.search(r'<div class="ov" id="vPlay"[\s\S]*?</div></div>\s*<div class="ov" id="vLevels"', html)
    assert m_play, 'Missing vPlay screen'
    for mode_id in ['id="hCamp"', 'id="hDaily"', 'id="hSurv"', 'id="hSk"']:
        assert mode_id in m_play.group(0), f'{mode_id} must live inside vPlay'
    m_miss = re.search(r'<div class="ov" id="vMissions"[\s\S]*?</div></div>\s*<div class="ov" id="vLogin"', html)
    assert m_miss and 'data-mt="ach"' in m_miss.group(0) and '#i-trophy' in m_miss.group(0), (
        'vMissions must include Conquistas tab with trophy icon (#i-trophy)'
    )
    m_set = re.search(r'<div class="ov" id="vSet"[\s\S]*?</div></div>\s*<div class="ov" id="vRec"', html)
    assert m_set and '<h2>Ajustes</h2>' in m_set.group(0) and 'id="optDefF"' in m_set.group(0) and 'id="setTut"' in m_set.group(0) and 'id="setReset"' in m_set.group(0), (
        'vSet must be titled Ajustes and consolidate audio, speed, control defaults, tutorial, backup, and reset'
    )
    assert 'c.addAll(CORE)' in sw, 'sw.js install must be atomic c.addAll(CORE)'
    m_csp = re.search(r'http-equiv="Content-Security-Policy"\s+content="([^"]+)"', html)
    assert m_csp and 'unsafe-eval' not in m_csp.group(1), 'Strict CSP must be preserved'
    # Verify mission 1 tutorial has <= 4 steps
    m_tut = re.search(r'const TUT=\[([\s\S]*?)\n\];', js)
    assert m_tut, 'Missing TUT block'
    out = run_jsc(f"const homeP=()=>{{}},enemyP=()=>{{}}; const TUT=[{m_tut.group(1)}]; if (TUT[0].length > 4) throw new Error('TUT[0] too long: '+TUT[0].length); print('TUT_OK len=' + TUT[0].length);")
    assert 'TUT_OK' in out


def test_difficulty(html: str, js: str) -> None:
    check_syntax(js)
    m_d = re.search(r'const D=\(\)=>\{[\s\S]*?\};', js)
    assert m_d, 'Missing D() difficulty function'
    code = f"""
let cur = {{ dv: 0.30 }};
const dvOf = () => cur.dv;
{m_d.group(0)}

// 1. Sector 1 (dv ~ 0.28..0.36) active yet fair: int in [1.9..2.4], mul in [1.02..1.18]
const d1 = D();
if (d1.int > 2.4 || d1.int < 1.8) throw new Error('Sector 1 AI pacing out of balanced range: int=' + d1.int);
if (d1.mul < 1.02 || d1.mul > 1.2) throw new Error('Sector 1 AI mul out of balanced range: mul=' + d1.mul);

// 2. Insano (dv = 1.0) challenging & winnable: int in [0.65..0.85], mul in [1.38..1.55]
cur.dv = 1.0;
const dIns = D();
if (dIns.int > 0.85 || dIns.int < 0.65) throw new Error('Insano AI pacing out of balanced range: int=' + dIns.int);
if (dIns.mul < 1.38 || dIns.mul > 1.55) throw new Error('Insano AI mul out of balanced range: mul=' + dIns.mul);
print('DIFFICULTY_OK s1=' + JSON.stringify(d1) + ' ins=' + JSON.stringify(dIns));
"""
    assert 'DIFFICULTY_OK' in run_jsc(code)
    # Verify balanced enemy stat scaling exists on speed, armor, capacity, reach
    assert '1+.18*dvOf()' in js.replace(' ', ''), 'AI ship speed must scale smoothly with dvOf()'
    assert '1-.1*dvOf()' in js.replace(' ', ''), 'AI planet armor must scale smoothly with dvOf()'
    assert '1+.22*dvOf()' in js.replace(' ', ''), 'AI planet capacity must scale smoothly with dvOf()'
    assert '1+.1*dvOf()' in js.replace(' ', ''), 'AI planet reach must scale smoothly with dvOf()'
    # Verify Sector 1 dv floor raised (not 0.03 + i*0.97)
    assert 'L.dv=+(.03+i*.97' not in js.replace(' ', ''), 'Legacy ultra-weak Sector 1 dv curve still present'
    # Verify logistics pushes multiple rear planets instead of early return on first planet
    m_log = re.search(r'function logistics\(o,W\)\{[\s\S]*?\n\}', js)
    assert m_log and 'moved++' in m_log.group(0), 'logistics() must support moving multiple rear planets per tick'
    # Runtime JSC smoke test for enemy scaling + spareOf + logistics
    m_cap = re.search(r'const capAs=[^\n]+;', js)
    m_reach = re.search(r'const reachBase=[^\n]+\nconst reach=[^\n]+;', js)
    m_arm = re.search(r'const armorAs=[^\n]+;', js)
    m_spd = re.search(r'const speedOf=[^\n]+;', js)
    m_sp = re.search(r'function spareOf\(o,s,W\)\{[\s\S]*?\}', js)
    m_sling = re.search(r'const SLING=[^\n]+;', js)
    m_trav = re.search(r'const travelT=[^\n]+;', js)
    m_path = re.search(r'function aiPath\(s,d,o\)\{[\s\S]*?\n  return best\}', js)
    m_loss = re.search(r'(?:const|function) lossOf[^\n]+', js)
    assert all([m_cap, m_reach, m_arm, m_spd, m_sp, m_sling, m_trav, m_path, m_loss]), 'Missing scaling/AI helpers'
    smoke = f"""
const S = 800, SPEED = 0.085;
const up = {{ prod: 0, spd: 0, def: 0, start: 0, cap: 0, nav: 0 }};
let cur = {{ dv: 1.0, ally: false }};
const dvOf = () => cur.dv;
const bossIs = () => false;
const px = p => p.x * S, py = p => p.y * S;
const dist = (a, b) => Math.hypot(px(a) - px(b), py(a) - py(b));
const inReach = (s, d) => dist(s, d) <= reach(s);
const blocked = () => false;
const nebFrac = () => 0;
const hostileTo = (o, q) => q.o > 0 && q.o < 5 && q.o !== o;
const simulate = p => ({{ o: p.o, t: p.t, fall: null }});
const pressure = (o, p) => p.front ? 20 : 0;
let sent = [];
const send = (s, d, n) => {{ if (n > 0) {{ s.t -= n; sent.push([s.id, d.id, n]); }} }};
{m_cap.group(0)}
{m_reach.group(0)}
{m_arm.group(0)}
{m_spd.group(0)}
{m_sp.group(0)}
{m_sling.group(0)}
{m_loss.group(0)}
{m_trav.group(0)}
{m_path.group(0)}
{m_log.group(0)}

const p = {{ id: 'a', x: 0.1, y: 0.1, r: 0.05, o: 2, k: 'n', t: 60, lv: 0 }};
if (capAs(p, 2) <= capAs(p, 0)) throw new Error('AI cap should scale above neutral');
if (armorAs(p, 2) >= armorAs(p, 0)) throw new Error('AI armor should reduce incoming damage');
if (speedOf(p, 2) <= speedOf(p, 0)) throw new Error('AI ship speed should scale above base');
if (reach(p) <= reach({{ ...p, o: 0 }})) throw new Error('AI reach should scale above base');

// Higher difficulty must keep LESS idle reserve (more aggressive) than low difficulty
cur.dv = 0.2;
const spLow = spareOf(2, {{ ...p, front: true }}, {{ res: 0.5 }});
cur.dv = 1.0;
const spHigh = spareOf(2, {{ ...p, front: true }}, {{ res: 0.5 }});
if (spHigh <= spLow) throw new Error('spareOf still timid on high difficulty: low=' + spLow + ' high=' + spHigh);

// Logistics at Insano should reinforce from multiple rear planets in one tick
var planets = [
  {{ id: 'front', x: 0.5, y: 0.5, r: 0.05, o: 2, k: 'n', t: 20, lv: 0, front: true }},
  {{ id: 'rear1', x: 0.35, y: 0.5, r: 0.05, o: 2, k: 'n', t: 70, lv: 0, front: false }},
  {{ id: 'rear2', x: 0.65, y: 0.5, r: 0.05, o: 2, k: 'n', t: 70, lv: 0, front: false }},
  {{ id: 'rear3', x: 0.5, y: 0.35, r: 0.05, o: 2, k: 'n', t: 70, lv: 0, front: false }},
  {{ id: 'foe', x: 0.5, y: 0.7, r: 0.05, o: 1, k: 'n', t: 40, lv: 0 }},
];
const ok = logistics(2, {{ res: 0.5 }});
if (!ok || sent.length < 3) throw new Error('Insano logistics expected >=3 rear moves, got ' + JSON.stringify(sent));
print('DIFFICULTY_RUNTIME_OK moves=' + sent.length);
"""
    assert 'DIFFICULTY_RUNTIME_OK' in run_jsc(smoke)

    # Final Boss (Emperor) + all 7 Sector Bosses handcrafted arenas & runtime mechanics
    m_emp = re.search(r'function emperorStep\(dt\)\{[\s\S]*?\n\}', js)
    m_boss = re.search(r'function bossStep\(dt\)\{[\s\S]*?\n\}', js)
    m_blv = re.search(r'const BOSS_LV=\{[\s\S]*?\n\};', js)
    assert m_emp and m_boss and m_blv, 'Missing emperorStep, bossStep, or BOSS_LV'
    for bname in ['Forja do Colosso', 'Bastião de Aegis', 'Colmeia Carmesim', 'Véu Espectral', 'Fenda Sanguínea', 'Ninho da Hidra', 'Trono do Imperador']:
        assert bname in m_blv.group(0), f'Missing handcrafted boss arena: {bname}'
    all_boss_code = f"""
let cur = {{ boss: {{ r: 'colosso' }} }};
const bossIs = r => !!(cur && cur.boss && cur.boss.r === r);
let fx = [], spawned = [], banners = [];
const px = p => p.x * 800, py = p => p.y * 800, rad = p => p.r * 800;
const dist = (a, b) => Math.hypot(px(a) - px(b), py(a) - py(b));
const inReach = () => true, blocked = () => false;
const pressure = (o, p) => p.pr || 0;
const capAs = () => 100;
const banner = t => banners.push(t);
const sfx = () => {{}};
const buzz = () => {{}};
const burst = () => {{}};
const bossFleet = (s, d, n) => spawned.push([cur.boss.r, d.id, n]);
var planets = [
  {{ id: 'p1', x: 0.2, y: 0.8, r: 0.05, o: 1, t: 30, pr: 5 }},
  {{ id: 'cap', x: 0.8, y: 0.2, r: 0.08, o: 2, t: 40, shMax: 45, sh: 10, pr: 20, frozenT: 0 }},
  {{ id: 'sat', x: 0.7, y: 0.3, r: 0.04, o: 2, t: 25, shMax: 20, sh: 5, pr: 1, frozenT: 0 }},
  {{ id: 'neu', x: 0.5, y: 0.5, r: 0.04, o: 0, t: 8, pr: 0 }},
];
var world = {{ bossSt: {{ t: 0.1, charge: 0, frenzy: 0, eclipse: 0 }} }};
{m_boss.group(0)}

// 1. Colosso charges & fires Salva Titânica
bossStep(0.2);
if (world.bossSt.charge <= 0) throw new Error('Colosso did not start charge');
bossStep(2.6);
if (!spawned.some(x => x[0] === 'colosso' && x[2] === 12)) throw new Error('Colosso Salva failed');

// 2. Aegis Pulso Égide grants emergency shield + shield boost
cur.boss = {{ r: 'shield' }}; world.bossSt = {{ t: 0.1, charge: 0, frenzy: 0, eclipse: 0 }};
bossStep(0.2);
if (!(planets[1].shieldT >= 6) || planets[1].sh < 20) throw new Error('Aegis Pulso Égide failed');

// 3. Enxameador Frenesi boosts troops & sets frenzy timer
cur.boss = {{ r: 'fast' }}; world.bossSt = {{ t: 0.1, charge: 0, frenzy: 0, eclipse: 0 }};
const tFast0 = planets[1].t;
bossStep(0.2);
if (world.bossSt.frenzy <= 0 || planets[1].t !== tFast0 + 4) throw new Error('Enxameador Frenesi failed');

// 4. Fantasma Salto Espectral teleports 40% from safe planet to threatened planet
cur.boss = {{ r: 'ghost' }}; world.bossSt = {{ t: 0.1, charge: 0, frenzy: 0, eclipse: 0 }};
const sat0 = planets[2].t, cap0 = planets[1].t;
bossStep(0.2);
if (planets[2].t >= sat0 || planets[1].t <= cap0) throw new Error('Fantasma Salto Espectral failed');

// 5. Vampiro Eclipse Sanguíneo activates 6s double drain
cur.boss = {{ r: 'vampire' }}; world.bossSt = {{ t: 0.1, charge: 0, frenzy: 0, eclipse: 0 }};
bossStep(0.2);
if (world.bossSt.eclipse < 5) throw new Error('Vampiro Eclipse failed');

// 6. Hidra Brotamento de Cabeças spawns 2x14 fleets when <=2 planets and NOT frozen
cur.boss = {{ r: 'hydra' }}; world.bossSt = {{ t: 0.1, charge: 0, frenzy: 0, eclipse: 0 }};
bossStep(0.2);
if (spawned.filter(x => x[0] === 'hydra' && x[2] === 14).length !== 2) throw new Error('Hidra sprout failed: ' + JSON.stringify(spawned));

print('ALL_6_BOSSES_OK');
"""
    assert 'ALL_6_BOSSES_OK' in run_jsc(all_boss_code)
    emp_code = f"""
let cur = {{ boss: {{ n: 'Imperador', r: 'emperor' }} }};
const bossIs = r => !!(cur && cur.boss && cur.boss.r === r);
let el = 10, fx = [];
const px = p => p.x * 800, py = p => p.y * 800, rad = p => p.r * 800;
const dist = (a, b) => Math.hypot(px(a) - px(b), py(a) - py(b));
const reach = () => 300;
const banners = [];
const banner = t => banners.push(t);
const sfx = () => {{}};
const buzz = () => {{}};
const burst = () => {{}};
var planets = [
  {{ x: 0.2, y: 0.8, r: 0.058, o: 1, t: 60, shieldT: 0 }},
  {{ x: 0.8, y: 0.2, r: 0.082, o: 2, t: 85, shMax: 60, sh: 30, shieldT: 0 }},
  {{ x: 0.7, y: 0.3, r: 0.04, o: 2, t: 25, shMax: 24, sh: 10, shieldT: 0 }},
  {{ x: 0.6, y: 0.25, r: 0.04, o: 2, t: 25, shMax: 24, sh: 10, shieldT: 0 }},
];
var world = {{ emp: {{ phase: 1, decreeT: 26, warn: null, damage: 0, losses: 0, nextPhase: 15 }} }};
{m_emp.group(0)}

// Ordinary launches must not trip either phase.
planets[1].t = 40;
el=16;
emperorStep(0.5);
if(world.emp.phase !== 1) throw new Error('AI expansion triggered a phase');
world.emp.damage=45;
emperorStep(0.5);
if (world.emp.phase !== 2) throw new Error('Expected Phase 2, got ' + world.emp.phase);
if (planets[1].sh !== 60 || planets[1].t < 55) throw new Error('Phase 2 surge/shield refill failed');

// Trigger Decreto Orbital warning, then shield planet -> must block with 0 damage
world.emp.decreeT = 0.1;
emperorStep(0.2);
if (!world.emp.warn || world.emp.warn.p !== planets[0]) throw new Error('Decreto Orbital failed to target player');
planets[0].shieldT = 10;
const tBeforeShield = planets[0].t;
emperorStep(3.6);
if (planets[0].t !== tBeforeShield) throw new Error('Shield failed to block Decreto Orbital');

// Trigger Decreto Orbital without shield -> must deal 20% damage
planets[0].shieldT = 0;
world.emp.decreeT = 0.1;
emperorStep(0.2);
const tBeforeHit = planets[0].t;
emperorStep(3.6);
if (planets[0].t >= tBeforeHit) throw new Error('Unshielded Decreto Orbital dealt no damage');

// Phase 3 follows two more territorial losses and a minimum interval.
planets[1].t = 20;
world.emp.losses = 2;
emperorStep(0.2);
if(world.emp.phase !== 2) throw new Error('Phase 3 triggered too early');
el=36;
emperorStep(0.2);
if (world.emp.phase !== 3) throw new Error('Expected Phase 3, got ' + world.emp.phase);
if (planets[1].shieldT < 4 || planets[1].t < 50) throw new Error('Phase 3 Royal Guard failed');
print('EMPEROR_BOSS_OK banners=' + banners.length);
"""
    assert 'EMPEROR_BOSS_OK' in run_jsc(emp_code)


def test_language(html: str, js: str) -> None:
    """Every sentence shown by the game needs an English and a Spanish line with the same placeholders."""
    m_en = re.search(r'const EN=\{[\s\S]*?\n\};', js)
    assert m_en, 'Missing EN dictionary'
    m_es = re.search(r'const ES=\{[\s\S]*?\n\};', js)
    assert m_es, 'Missing ES dictionary'
    lit = r"'((?:[^'\\\n]|\\.)*)'"
    code = js.replace(m_en.group(0), '').replace(m_es.group(0), '')
    used = set()
    for call in (r'\$t\(', r'\bsay\(', r'\bbanner\(', r'\btxt:', r'\blabel='):
        used.update(re.findall(call + lit, code))
    # Both sides of a ternary and the text fields of the data tables.
    for args in re.findall(r'(?:\$t|\bsay|\bbanner)\(([^;\n]*)', code):
        used.update(re.findall(r'[?:]' + lit, args))
    used.update(re.findall(r'[{,](?:n|d|t|m|x|up|dn|wait|txt|tip):' + lit, code))
    used.update(re.findall(lit, re.search(r'const goalTexts=[^\n]+', code).group(0)))
    # Boss briefings use the boss description, never the level text; daily names are internal.
    used = {u for u in used if re.search(r'[A-Za-zÀ-ÿ]{2}', u) and '<' not in u and u[0] != '#' and not re.fullmatch(r'[a-z]{1,8}', u)}
    used -= {'Imperador supremo', 'A aliança final: três impérios contra você. Conquiste a galáxia.',
             'O fim do primeiro setor. Use tudo o que aprendeu.', 'Desafio de ', 'Guarda do Núcleo'}
    body = re.sub(r'<(script|style|svg)[\s\S]*?</\1>', '<x>', html[html.index('<body>'):])
    body = re.sub(r'<span class="set-opt" id="optLang"[\s\S]*?</span>', '', body)
    body = re.sub(r'<button data-lang=[^>]*>[^<]*</button>', '', body)
    texts = [t.strip() for t in re.findall(r'>([^<>]+)<', body)]
    texts += re.findall(r'(?:aria-label|placeholder)="([^"]+)"', body)
    used.update(t for t in texts if re.search(r'[A-Za-zÀ-ÿ]{2}', t)
                and t not in ('Órbita', 'ÓRBITA', 'rbita', 'Language · Idioma'))
    out = run_jsc(m_en.group(0) + m_es.group(0) + f"""
const used={json.dumps(sorted(used), ensure_ascii=False)}.map(s=>s.replace(/\\\\'/g,"'"));
const ph=s=>(s.match(/\\{{\\d\\}}/g)||[]).sort().join();
const miss=used.filter(s=>!EN[s]);
if(miss.length)throw new Error('Sem inglês: '+miss.join(' | '));
for(const[n,D]of[['EN',EN],['ES',ES]])for(const k in D)if(ph(k)!==ph(D[k]))throw new Error('Marcadores diferentes em '+n+': '+k);
const a=Object.keys(EN),b=Object.keys(ES),dif=a.filter(k=>!ES[k]).concat(b.filter(k=>!EN[k]));
if(dif.length)throw new Error('Só em um dos idiomas: '+dif.join(' | '));
print('LANGUAGE_OK '+used.length);
""")
    assert 'LANGUAGE_OK' in out
    assert "['en','es','pt'].includes(d.lang)" in js, 'cleanSave must validate the language'


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--group', default='all')
    args = ap.parse_args()
    html = (ROOT / 'index.html').read_text(encoding='utf-8')
    js = extract_main_script(html)
    groups = ['economy', 'energy', 'visual', 'retention', 'difficulty', 'pwa', 'language'] if args.group == 'all' else args.group.split(',')
    mapping = {
        'economy': test_economy,
        'energy': test_energy,
        'visual': test_visual,
        'retention': test_retention,
        'difficulty': test_difficulty,
        'pwa': test_pwa,
        'language': test_language,
    }
    for g in groups:
        mapping[g](html, js)
        print(f'[PASS] group={g}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
