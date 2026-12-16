# Órbita — Reformulação Estética (Ópera Espacial Cinematográfica) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Substituir 100% dos visuais procedurais do jogo Órbita por arte cinematográfica gerada no Nano Banana 3 (48 sprites/fundos/retratos em WebP + 3 ícones PWA), adicionar personalidade alienígena com retratos e sets sorteados de naves por facção inimiga, e reformular o HUD para ponte de comando em vidro escuro mantendo o jogo leve e offline no GitHub Pages.

**Architecture:** Um script Python/Pillow (`tools/process_assets.py`) converte as saídas `.jpg` do Nano Banana 3 em WebPs RGBA com recorte alfa limpo e dimensões exatas sob `assets/`, validados por `tools/verify_assets.py`. Em `index.html`, um carregador assíncrono (`IMG`/`imgReady`) alimenta o renderizador Canvas 2D (planetas realistas com anéis holográficos de facção, 18 sprites top-down de naves com sorteio por missão para cada cor inimiga, fundos espaciais com parallax por setor, asteroides e fenômenos) e o novo HUD/menus com retratos ETs, mantendo fallback procedural e compatibilidade total com `localStorage['orbita2']`, backups `ORB1-`, CSP e `sw.js` (`orbita-v6`).

**Tech Stack:** HTML5 Canvas 2D, Vanilla JS/CSS (zero bundler), Python 3 + Pillow 11.3.0 (WebP/PNG), Nano Banana 3 (`image-generator` subagent, sequencial 1 por vez), GitHub Pages PWA Service Worker.

**Spec:** `docs/superpowers/specs/2026-12-16-orbita-aesthetic-overhaul-design.md` (referência visual em `docs/superpowers/specs/reference-mockup.jpg`).

## Global Constraints

- **Zero bundler / HTML puro:** manter o jogo em `index.html` + `assets/*.webp` + `sw.js` + `icon-*.png`, sem frameworks ou build step obrigatório para rodar no GitHub Pages.
- **CSP estrita preservada:** todas as imagens servidas de `'self'` (`./assets/...`), sem scripts ou origens externas novas.
- **Nano Banana 3 sequencial:** gerar **apenas 1 imagem por vez** no `image-generator` para evitar erros HTTP 503 de capacidade.
- **Orientação das naves:** todos os 18 sprites em `assets/ships/*.webp` devem ser top-down apontando exatamente para a **direita (`+X`, `0 rad`)** sobre fundo transparente RGBA.
- **Peso máximo dos assets:** soma total de `assets/` ≤ 4,0 MB (meta: 2,0–3,5 MB).
- **Compatibilidade total:** `localStorage['orbita2']`, backups `ORB1-`, mecânicas, IA, 105 missões, modos e gatilhos do tutorial não podem quebrar.
- **Zero resize acidental no celular:** `#ais` deve ter altura fixa de 1 linha (`height: 28px; flex-wrap: nowrap; overflow-x: auto`) para nunca disparar `ResizeObserver(resize)` em telas de 375×667.
- **Cores e facções:** `COL` mantém os 6 índices (`0..5`); `NAME = ['', 'Você', "Império Khar'zul", 'Conclave Zelari', 'Enxame Xylar', 'Corsários']`, `SHORT_NAME = ['', 'Você', "Khar'zul", 'Zelari', 'Xylar', 'Corsários']`.

## Review Focus

1. **Sprite ainda carregando ou falha de rede no 1º acesso:** `imgReady(k)` deve cair no fallback procedural sem lançar exceção nem desenhar quadros invisíveis, e `renderBelts()` deve ser reexecutado assim que `ast_1..5` terminarem de carregar. *(Coberto em Task 5)*
2. **Halo de cor ou fundo residual nas bordas das naves/planetas:** o pipeline `process_assets.py` deve usar chroma sem colisão com a paleta da nave (`#FF00FF` magenta para ciano/vermelho/verde/laranja/cinza; `#00FF00` verde para violeta) + desaturação/remoção de spill nas bordas, confirmado por inspeção visual de contact sheet e checagem automática de cantos transparentes. *(Coberto em Tasks 1–4)*
3. **Inimigos usando a mesma nave ou falhando no sorteio de `enemyShip` no menu de fundo:** `enemyShip` deve ter defaults válidos antes da primeira chamada a `gen(L)` e sortear determinísticamente via `R()` em cada `gen(L)` para `o = 2, 3, 4, 5` (inclusive quando `cur` é `null` no mapa animado do menu). *(Coberto em Task 5)*
4. **Quebra gramatical ou tutorial enganoso após planetas realistas:** nenhum texto em `LV`, `TUT`, `revolt()`, `brief()` ou `objText()` deve chamar planeta neutro de *"cinza"* ou gerar *"do Corsários"* / *"Elimine o Vermelho"*. *(Coberto em Task 5)*
5. **Descompasso entre `assets/` em disco e `sw.js` `CORE`:** qualquer arquivo em `assets/` ausente de `sw.js` quebra no modo offline; um teste automatizado deve exigir igualdade exata entre `CORE` no `sw.js` e todos os arquivos estáticos do jogo. *(Coberto em Task 6)*

---

### Task 1: Pipeline de Processamento (`tools/process_assets.py`) e Validador (`tools/verify_assets.py`)

**Files:**
- Create: `tools/process_assets.py`
- Create: `tools/verify_assets.py`
- Create: `tools/test_pipeline.py`

**Interfaces:**
- Produces CLI `python3 tools/process_assets.py <mode> <src> <dst> [options]`:
  - `planet <src> <dst> [--size 256] [--feather 2.0]` → localiza o disco não-preto do planeta, recorta em quadrado centrado, aplica máscara circular com borda suavizada (`feather`) e salva RGBA WebP (`quality=90`).
  - `sprite <src> <dst> [--size 128] [--chroma auto|magenta|green|black] [--tol 55] [--rotate 0]` → flood-fill a partir das 4 bordas removendo fundo chroma + defringe/despill de 1–2px nas bordas + recorte pela bounding box com padding 6% + encaixe centralizado preservando proporção em `size×size` (ou `WxH` via `--width`/`--height`) + salva RGBA WebP (`quality=90`).
  - `opaque <src> <dst> --width W --height H [--quality 82]` → center-crop preservando proporção (cover) + salva RGB WebP.
  - `pwa-icon <src> <out_dir>` → gera `icon-512.png`, `icon-192.png`, `icon-180.png` em `<out_dir>`.
  - `contact-sheet <dst.png> <img1> <img2> ... [--cols 6] [--bg #081024]` → monta grade de inspeção visual sobre fundo escuro com rótulos de nome de arquivo.
- Produces CLI `python3 tools/verify_assets.py [--group world|ships|ui|all]`:
  - Verifica presença, dimensões exatas, modo `RGBA` + 4 cantos com alfa ≤ 10 em sprites transparentes, e soma total de `assets/` ≤ 4.0 MB (exits 0 se OK, 1 se falhar).

- [ ] **Step 1: Escrever os testes unitários do pipeline em `tools/test_pipeline.py`**

```python
import subprocess, sys, tempfile
from pathlib import Path
from PIL import Image, ImageDraw

def test_planet_circular_mask():
    with tempfile.TemporaryDirectory() as d:
        src, dst = Path(d)/'p.jpg', Path(d)/'p.webp'
        im = Image.new('RGB', (400, 400), (0, 0, 0))
        ImageDraw.Draw(im).ellipse((60, 60, 340, 340), fill=(40, 140, 220))
        im.save(src, 'JPEG')
        subprocess.run([sys.executable, 'tools/process_assets.py', 'planet', str(src), str(dst)], check=True)
        out = Image.open(dst)
        assert out.size == (256, 256) and out.mode == 'RGBA'
        assert out.getpixel((0, 0))[3] == 0
        assert out.getpixel((128, 128))[3] > 240

def test_sprite_chroma_magenta_and_green():
    with tempfile.TemporaryDirectory() as d:
        for chroma, bg, fg in [('magenta', (255, 0, 255), (60, 190, 255)), ('green', (0, 255, 0), (176, 124, 255))]:
            src, dst = Path(d)/f'{chroma}.jpg', Path(d)/f'{chroma}.webp'
            im = Image.new('RGB', (300, 300), bg)
            ImageDraw.Draw(im).polygon([(240, 150), (70, 90), (100, 150), (70, 210)], fill=fg)
            im.save(src, 'JPEG', quality=95)
            subprocess.run([sys.executable, 'tools/process_assets.py', 'sprite', str(src), str(dst), '--chroma', chroma], check=True)
            out = Image.open(dst)
            assert out.size == (128, 128) and out.mode == 'RGBA'
            assert out.getpixel((0, 0))[3] <= 5
            assert out.getpixel((64, 64))[3] > 230

def test_opaque_and_pwa_icons():
    with tempfile.TemporaryDirectory() as d:
        src, dst = Path(d)/'bg.jpg', Path(d)/'bg.webp'
        Image.new('RGB', (1000, 1600), (10, 20, 45)).save(src, 'JPEG')
        subprocess.run([sys.executable, 'tools/process_assets.py', 'opaque', str(src), str(dst), '--width', '720', '--height', '1280'], check=True)
        assert Image.open(dst).size == (720, 1280)
        subprocess.run([sys.executable, 'tools/process_assets.py', 'pwa-icon', str(src), d], check=True)
        for sz in (180, 192, 512):
            assert Image.open(Path(d)/f'icon-{sz}.png').size == (sz, sz)
```

- [ ] **Step 2: Rodar os testes para confirmar que falham antes da implementação**

Run: `python3 -c "import tools.test_pipeline as t; t.test_planet_circular_mask()"`  
Expected: FAIL (`FileNotFoundError` / `CalledProcessError` pois `tools/process_assets.py` ainda não existe).

- [ ] **Step 3: Implementar `tools/process_assets.py` e `tools/verify_assets.py`**

Implementar os 5 subcomandos de `tools/process_assets.py` usando exclusivamente `PIL` (`Image`, `ImageDraw`, `ImageFilter`, `ImageOps`) e `collections.deque` (BFS flood-fill das bordas com tolerância de distância de cor + remoção de halo/despill nas bordas semi-transparentes + antialiasing LANCZOS). Implementar `tools/verify_assets.py` com o manifesto completo dos 48 WebPs + 3 PNGs agrupados em `world` (19), `ships` (18) e `ui` (11 + 3 PNGs).

- [ ] **Step 4: Rodar os testes unitários para verificar que passam**

Run: `python3 -c "import tools.test_pipeline as t; t.test_planet_circular_mask(); t.test_sprite_chroma_magenta_and_green(); t.test_opaque_and_pwa_icons(); print('ALL PASS')"`  
Expected: `ALL PASS`

- [ ] **Step 5: Commit**

```bash
git add tools/process_assets.py tools/verify_assets.py tools/test_pipeline.py
git commit -m "chore: add Pillow asset processing pipeline and verifier"
```

---

### Task 2: Gerar e Processar Planetas, Fundos Espaciais, Asteroides e Fenômenos (19 WebPs)

**Files:**
- Create: `assets/planets/{gas,rocha,oceano,lava,gelo,tempestade,deserto,core}.webp` (8 arquivos, 256×256 RGBA)
- Create: `assets/bg/{space_1,space_2,space_3}.webp` (3 arquivos, 720×1280 RGB)
- Create: `assets/hazards/ast_{1,2,3,4,5}.webp` (5 arquivos, 128×128 RGBA)
- Create: `assets/hazards/{blackhole,nebula_zone}.webp` (2 arquivos, 256×256 RGBA)
- Create: `assets/hazards/comet.webp` (1 arquivo, 256×96 RGBA)

**Interfaces:**
- Consumes: `tools/process_assets.py`, `tools/verify_assets.py`, `docs/superpowers/specs/reference-mockup.jpg`.
- Produces: os 19 arquivos WebP validados pelo grupo `world`.

- [ ] **Step 1: Gerar os 8 planetas sequencialmente (1 por vez no Nano Banana 3) e processar em `assets/planets/`**

Prompt padrão de consistência (estilo Opção 1 — Ópera Espacial Cinematográfica, iluminação top-left, planeta isolado perfeitamente centrado sobre fundo preto sólido `#000000` sem estrelas nem texto, ocupando ~80% do quadro quadrado):
1. `oceano.webp`, `lava.webp`, `gas.webp`, `gelo.webp`, `rocha.webp`, `tempestade.webp`, `deserto.webp`, `core.webp` (esfera de Dyson dourada ancestral com energia interna radiante).
Processar cada saída com `python3 tools/process_assets.py planet <raw.jpg> assets/planets/<name>.webp --size 256`.

- [ ] **Step 2: Gerar os 3 fundos espaciais (`space_1`, `space_2`, `space_3`) sequencialmente e processar em `assets/bg/`**

Prompt 9:16 vertical, espaço profundo cinematográfico **escuro e limpo** (sem planetas grandes nem naves, para não competir com o tabuleiro):
1. `space_1.webp` (nebulosa ciano-índigo sutil — Setores 1–2 / Home)
2. `space_2.webp` (nebulosa carmesim-violeta profunda — Setores 3–4 / Chefes)
3. `space_3.webp` (abismo obsidiana-dourado galáctico — Setores 5–7 / Sobrevivência / Diário)
Processar com `python3 tools/process_assets.py opaque <raw.jpg> assets/bg/<name>.webp --width 720 --height 1280 --quality 80`.

- [ ] **Step 3: Gerar os 5 asteroides e 3 fenômenos sequencialmente e processar em `assets/hazards/`**

- `ast_1..5`: rochas espaciais texturizadas variadas (algumas com veios minerais dourados/alaranjados) isoladas sobre fundo sólido `#FF00FF` magenta → `sprite --size 128 --chroma magenta`.
- `blackhole.webp` (disco de acreção dourado-violeta + núcleo negro sobre `#000000`, máscara radial luminosa/alpha), `nebula_zone.webp` (nuvem cósmica ciano-esmeralda isolada sobre `#000000`, alpha por luminância suave), `comet.webp` (cometa gelado apontando para direita `+X` com cauda longa sobre `#000000`, 256×96, alpha por luminância).

- [ ] **Step 4: Inspeção visual por contact sheet + validação automática**

Run:
```bash
python3 tools/process_assets.py contact-sheet /tmp/orbita_world_sheet.png assets/planets/*.webp assets/hazards/*.webp --cols 6
python3 tools/verify_assets.py --group world
```
Inspecionar `/tmp/orbita_world_sheet.png` e `assets/bg/space_*.webp` via `read_file`. Regerar qualquer imagem com artefato, corte ou borda ruim.  
Expected: `verify_assets.py --group world` retorna exit 0 e inspeção visual aprovada.

- [ ] **Step 5: Commit**

```bash
git add assets/planets assets/bg assets/hazards
git commit -m "art: add Nano Banana 3 planets, space backdrops, asteroids and hazards"
```

---

### Task 3: Gerar e Processar Todos os 18 Sprites de Naves (6 Jogador + 9 Sets Inimigos + 2 Piratas + 1 Neutra)

**Files:**
- Create: `assets/ships/{std,delta,agulha,disco,cristal,fenix}.webp` (6 jogador, 128×128 RGBA)
- Create: `assets/ships/{red_1,red_2,red_3}.webp` (3 Império Khar'zul, 128×128 RGBA)
- Create: `assets/ships/{violet_1,violet_2,violet_3}.webp` (3 Conclave Zelari, 128×128 RGBA)
- Create: `assets/ships/{green_1,green_2,green_3}.webp` (3 Enxame Xylar, 128×128 RGBA)
- Create: `assets/ships/{pirata_1,pirata_2}.webp` (2 Corsários, 128×128 RGBA)
- Create: `assets/ships/neutral.webp` (1 drone sentinela neutro, 128×128 RGBA)

**Interfaces:**
- Consumes: `tools/process_assets.py`, `tools/verify_assets.py`.
- Produces: 18 sprites WebP 128×128 RGBA apontando para `+X` validados pelo grupo `ships`.

- [ ] **Step 1: Gerar sequencialmente (1 por vez) as 6 naves da Coleção do Jogador (`std`, `delta`, `agulha`, `disco`, `cristal`, `fenix`)**

Prompt estrito: visão 100% ortogonal de cima (top-down game sprite), **nariz apontando estritamente para a DIREITA (→)**, fuselagem metálica de titânio detalhada com painéis, cockpit e detalhes em plasma ciano `#3ec6ff`, **NÃO pode ser triângulo simples**, isolada no centro sobre fundo plano sólido `#FF00FF` magenta puro sem sombra projetada nem texto.
Processar cada uma com `python3 tools/process_assets.py sprite <raw.jpg> assets/ships/<k>.webp --size 128 --chroma magenta` (aplicando `--rotate` se algum render sair apontando para cima).

- [ ] **Step 2: Gerar sequencialmente os 3 sets alienígenas (9 naves: `red_1..3`, `violet_1..3`, `green_1..3`)**

- **Império Khar'zul (`red_1`, `red_2`, `red_3`)** sobre `#FF00FF` magenta: 3 silhuetas bem distintas em armadura obsidiana + energia carmesim `#ff5470` (caça ágil de asas invertidas, destróier pesado de casco duplo, interceptador de garras duplas).
- **Conclave Zelari (`violet_1`, `violet_2`, `violet_3`)** sobre `#00FF00` verde puro (evita colisão com o roxo/magenta!): 3 silhuetas psíquicas cristalinas `#b07cff` (sonda de asas arqueadas, cruzador tridente com anel de energia, espectro crescente com cristal flutuante).
- **Enxame Xylar (`green_1`, `green_2`, `green_3`)** sobre `#FF00FF` magenta: 3 silhuetas biomecânicas quitinosas com bioluminescência `#9be15d` (vespa rápida com pinças, escaravelho blindado largo, predador de asas membranosas).

- [ ] **Step 3: Gerar sequencialmente as 2 naves Corsários (`pirata_1`, `pirata_2`) e o drone neutro (`neutral`)**

Todas sobre `#FF00FF` magenta, apontando para a direita (`+X`):
- `pirata_1` (gunship sucateira assimétrica com propulsores âmbar `#ff9f43`), `pirata_2` (corsário pesado blindado com reatores duplos âmbar), `neutral` (drone sentinela autônomo cinza-prateado compacto com luz branca discreta).

- [ ] **Step 4: Inspeção visual obrigatória de todas as 18 naves (orientação `+X` e recorte alfa) + validação automática**

Run:
```bash
python3 tools/process_assets.py contact-sheet /tmp/orbita_ships_sheet.png assets/ships/*.webp --cols 6
python3 tools/verify_assets.py --group ships
```
Inspecionar `/tmp/orbita_ships_sheet.png` via `read_file`: confirmar que **todas as 18 naves apontam para a direita (`+X`)**, nenhuma parece triângulo simples e nenhuma tem borda magenta/verde residual. Corrigir `--rotate` ou regerar qualquer nave fora do padrão.  
Expected: `verify_assets.py --group ships` retorna exit 0 e inspeção visual 100% aprovada.

- [ ] **Step 5: Commit**

```bash
git add assets/ships
git commit -m "art: add 18 Nano Banana 3 top-down starship sprites for player and alien sets"
```

---

### Task 4: Gerar e Processar Retratos de ETs, Ícones do HUD, Arte Heroica e Ícones PWA (11 WebPs + 3 PNGs)

**Files:**
- Create: `assets/portraits/{et_player,et_red,et_violet,et_green,et_pirate,et_boss}.webp` (6 arquivos, 192×192 RGB)
- Create: `assets/ui/hero_banner.webp` (1 arquivo, 720×360 RGB)
- Create: `assets/ui/{ic_shield,ic_shock,ic_freeze,ic_coin}.webp` (4 arquivos, 128×128 RGBA)
- Modify: `icon-180.png`, `icon-192.png`, `icon-512.png`

**Interfaces:**
- Consumes: `tools/process_assets.py`, `tools/verify_assets.py`.
- Produces: todos os 48 WebPs em `assets/` + 3 PNGs PWA validados globalmente (`verify_assets.py --group all`).

- [ ] **Step 1: Gerar sequencialmente os 6 retratos de comandantes ETs/Chefe em `assets/portraits/`**

Estilo busto cinematográfico sci-fi (fiel ao *Khar'zul* do `reference-mockup.jpg`), fundo escuro de cabine holográfica com rim-light na cor da facção, enquadramento centrado no rosto:
1. `et_player.webp` (comandante orbital com capacete/visor holográfico ciano `#3ec6ff`)
2. `et_red.webp` (senhor da guerra Khar'zul cibernético carmesim `#ff5470`)
3. `et_violet.webp` (arconte psíquico Zelari etéreo cristalino `#b07cff`)
4. `et_green.webp` (rainha/comandante biomecânico Xylar esmeralda `#9be15d`)
5. `et_pirate.webp` (capitão alienígena Corsário com visor tático âmbar `#ff9f43`)
6. `et_boss.webp` (lorde supremo galáctico coroado em ouro/carmesim `#ffc940` / `#ff5470`)
Processar cada um com `opaque --width 192 --height 192 --quality 85`.

- [ ] **Step 2: Gerar sequencialmente `hero_banner.webp`, os 4 ícones do HUD e o novo emblema PWA**

- `assets/ui/hero_banner.webp`: cena widescreen 2:1 épica de batalha orbital (planetas luminosos com anéis, esquadrão de caças ciano vs cruzadores carmesim, sem texto) → `opaque --width 720 --height 360 --quality 84`.
- `ic_shield.webp`, `ic_shock.webp`, `ic_freeze.webp`, `ic_coin.webp`: medalhões circulares luminosos metálicos high-tech (fiel à barra inferior e moeda do mockup 1) isolados sobre fundo `#000000` → `planet --size 128 --feather 1.5` (recorte circular perfeito de medalhão!).
- Emblema quadrado épico do Órbita (planeta luminoso com anel orbital ciano e interceptador espacial em fundo cósmico escuro, sem texto) → `pwa-icon` gerando `icon-512.png`, `icon-192.png`, `icon-180.png` na raiz.

- [ ] **Step 3: Inspeção visual + validação total de todos os 48 WebPs + 3 PNGs**

Run:
```bash
python3 tools/process_assets.py contact-sheet /tmp/orbita_ui_sheet.png assets/portraits/*.webp assets/ui/ic_*.webp icon-192.png --cols 6
python3 tools/verify_assets.py --group all
```
Inspecionar `/tmp/orbita_ui_sheet.png` e `assets/ui/hero_banner.webp` via `read_file`.  
Expected: `verify_assets.py --group all` retorna exit 0 com peso total de `assets/` ≤ 4.0 MB.

- [ ] **Step 4: Commit**

```bash
git add assets/portraits assets/ui icon-180.png icon-192.png icon-512.png
git commit -m "art: add alien commander portraits, HUD medallions, hero banner and PWA icons"
```

---

### Task 5: Integrar Carregador de Assets, Identidade Alienígena, Sorteio de Naves por Missão e Renderização Canvas 2D em `index.html`

**Files:**
- Modify: `index.html` (seção `<script>`: facções, loader `IMG`, `gen()`, `LV`/`TUT` copy, `resize()`, `renderBelts()`, `drawWorldBack()`, `drawComets()`, `planetDraw()`, `ship()`, `mini()`, `fleetDraw()`, `drawClashes()`, `draw()`, `drawPreviews()`)
- Create: `tools/test_game_logic.py` (verificação estática + execução de checagens JS via `node` se disponível ou parser Python)

**Interfaces:**
- Consumes: todos os 48 arquivos WebP em `assets/{planets,ships,bg,hazards,portraits,ui}/`.
- Produces em `index.html`:
  - `SHORT_NAME = ['', 'Você', "Khar'zul", 'Zelari', 'Xylar', 'Corsários']`
  - `PORTRAIT = ['', 'assets/portraits/et_player.webp', 'assets/portraits/et_red.webp', 'assets/portraits/et_violet.webp', 'assets/portraits/et_green.webp', 'assets/portraits/et_pirate.webp']` + `BOSS_PORTRAIT = 'assets/portraits/et_boss.webp'`
  - `ENEMY_SHIPS = {2:['red_1','red_2','red_3'], 3:['violet_1','violet_2','violet_3'], 4:['green_1','green_2','green_3'], 5:['pirata_1','pirata_2']}`
  - `enemyShip = {2:'red_1', 3:'violet_1', 4:'green_1', 5:'pirata_1'}` sorteado em `gen(L)` usando `R()` (garantindo variação aleatória entre missões/escaramuças e reprodutibilidade por seed).
  - `IMG` + `imgReady(key)` carregando todos os assets com fallback procedural seguro e `onload` re-chamando `renderBelts()` ao carregar asteroides.
  - `styleOf(o)` retornando `o===0 ? 'neutral' : o===1 ? save.eq.ship : (enemyShip[o] || 'red_1')`.
  - `FACTION_VOICE` adicionando falas curtas com personalidade por raça nas transmissões holográficas (`toasts` / `think` / `aiShield` / `pirateRaid` / `boss`).

- [ ] **Step 1: Escrever teste de invariantes de script/copy/assets em `tools/test_game_logic.py`**

Validar no `<script>` extraído de `index.html`:
1. Sintaxe JS válida (via `node --check` se `node` existir, ou checagem de integridade).
2. Todos os caminhos `assets/...webp` referenciados no `index.html` existem em disco.
3. `ENEMY_SHIPS` contém exatamente 3 naves para cores `2, 3, 4` e 2 para `5`, e `styleOf(0)` resolve para `'neutral'`.
4. Copy do tutorial e campanha atualizada: zero ocorrências de `"planetas azuis"`, `"os cinzas são neutros"`, `"planeta vermelho"`, `"Elimine o Vermelho"`, `"do Corsários"`.
5. `cleanSave` preserva 100% das chaves legadas de `orbita2` / `ORB1-`.

- [ ] **Step 2: Rodar o teste para confirmar que falha no `index.html` atual**

Run: `python3 tools/test_game_logic.py`  
Expected: FAIL (assets, `ENEMY_SHIPS` e copy alienígena ainda não integrados).

- [ ] **Step 3: Implementar loader `IMG`, facções alienígenas, sorteio de sets de naves e atualização de copy em `index.html`**

- Adicionar manifesto `ASSET_PATHS`, mapa `IMG`, helper `imgReady(k)` e pré-carregamento assíncrono disparando `renderBelts()` quando qualquer `ast_*` terminar de carregar.
- Atualizar `NAME`, adicionar `SHORT_NAME`, `PORTRAIT`, `BOSS_PORTRAIT`, `ENEMY_SHIPS`, `enemyShip` (sorteado em `gen(L)`), `styleOf(o)`, `FACTION_VOICE`, e corrigir textos de `LV`, `TUT`, `revolt()`, `brief()`, `think()`, `objText()` para gramática natural e leitura por anéis luminosos de facção.

- [ ] **Step 4: Implementar o novo renderizador Canvas 2D cinematográfico em `index.html`**

- **Fundo espacial (`draw`):** escolher `space_1`/`space_2`/`space_3` conforme setor (`cur.sec`) / modo (chefe → `space_2`, sobrevivência/diário → `space_3`), desenhar com cover-fit + parallax suave (`cam.ox * .1`, `cam.oy * .1`) + vinheta escura para contraste + micro-grade tática discreta (`rgba(62,198,255,0.045)`) + estrelas cintilantes procedurais.
- **Asteroides (`renderBelts`) e Fenômenos (`drawWorldBack`, `drawComets`):** estampar `ast_1..5` com rotação/escala variadas + brilho de poeira mineral; desenhar `blackhole.webp` girando no núcleo gravitacional, `nebula_zone.webp` nas nuvens de lentidão e `comet.webp` orientado pela velocidade.
- **Planetas (`planetDraw`):** desenhar `IMG['pl_' + (p.k==='core'?'core':p.skin)]` em cores naturais (fallback para `skin(p)`), adicionar anel orbital holográfico duplo + aura luminosa em `COL[p.o]`, estaleiro orbital metálico-dourado (`fab`), domo hexagonal translúcido (`forte`), anel inclinado de portal (`rele`), placa de tropas de alto contraste na cor da facção e manter overlays das skins da Coleção (`planetSkin`).
- **Naves e Combate (`ship`, `mini`, `fleetDraw`, `drawClashes`, `drawPreviews`):** desenhar sprite real `IMG['sh_' + st]` rotacionado (com fallback para `hull`), brilho de propulsor de plasma e rastro na cor da facção, lasers mais nítidos nos confrontos (`drawClashes`), e previews da Coleção usando os novos sprites reais de nave e planeta.
- **Transmissões holográficas no Canvas (`draw`):** quando `toasts` contém `o >= 2`, desenhar mini-janela estilo *comm-window* (fiel ao mockup 1) com o retrato `IMG['pt_' + o]` (ou `pt_boss` em fase de chefe), moldura na cor da facção e texto da mensagem.

- [ ] **Step 5: Rodar `tools/test_game_logic.py` para verificar que passa**

Run: `python3 tools/test_game_logic.py`  
Expected: PASS

- [ ] **Step 6: Commit**

```bash
git add index.html tools/test_game_logic.py
git commit -m "feat: integrate WebP sprites, alien factions, random enemy ship sets and cinematic canvas renderer"
```

---

### Task 6: Reformular HUD, Menus e Briefings + Atualizar `sw.js` (`orbita-v6`) + Verificação Ponta a Ponta

**Files:**
- Modify: `index.html` (CSS `<style>`, HTML da HUD/menus, `hud()`, `home()`, `brief()`, `abilUI()`)
- Modify: `sw.js` (versão `orbita-v6` + lista completa de `CORE`)
- Create: `tools/test_pwa_and_hud.py`

**Interfaces:**
- Consumes: `assets/ui/{hero_banner,ic_shield,ic_shock,ic_freeze,ic_coin}.webp`, `assets/portraits/*.webp`, e variáveis `PORTRAIT`/`BOSS_PORTRAIT`/`SHORT_NAME` de Task 5.
- Produces: HUD de ponte de comando completo (fiel ao `reference-mockup.jpg`), `#ais` com altura fixa `28px` sem wrap, `sw.js` cacheando 100% dos assets offline.

- [ ] **Step 1: Escrever teste de paridade do `sw.js` e invariantes de HUD/CSP em `tools/test_pwa_and_hud.py`**

Validar:
1. `sw.js` define `V = 'orbita-v6'` e `CORE` contém exatamente todos os arquivos de `assets/**/*.webp`, `index.html`, `manifest.webmanifest`, `icon-180.png`, `icon-192.png`, `icon-512.png`.
2. `#ais` tem `flex-wrap:nowrap` e altura fixa (`height:28px` ou `26px`) no CSS para impedir disparo de `ResizeObserver` em 375px.
3. Todos os IDs críticos do tutorial e eventos (`#bPause`, `#obj`, `#clock`, `#coinHud`, `#bar`, `#domPct`, `#ais`, `#c`, `#bFit`, `#tutBox`, `#abil`, `#ab-shield`, `#ab-shock`, `#ab-freeze`, `#segF`, `#segR`, `#bClear`, `#vHome`..`#vPause`) continuam intactos no HTML.
4. CSP de `index.html` permanece intacta (sem `unsafe-eval`, sem domínios novos não autorizados).

- [ ] **Step 2: Rodar o teste para confirmar que falha antes da atualização**

Run: `python3 tools/test_pwa_and_hud.py`  
Expected: FAIL (`orbita-v5` em `sw.js`, `#ais` com `flex-wrap:wrap`).

- [ ] **Step 3: Reformular CSS e HTML do HUD, Menus e Briefings em `index.html`**

- **HUD ponte de comando (estilo `reference-mockup.jpg`):**
  - Painéis em vidro escuro translúcido (`rgba(7, 14, 30, .84)` + `backdrop-filter: blur(8px)`), bordas chanfradas metálicas luminosas e destaques sutis.
  - Barra superior compacta com relógio em destaque, moeda com `<img src="assets/ui/ic_coin.webp">`, barra de domínio segmentada com brilho interno.
  - `#ais` em altura fixa de 1 linha (`height: 28px; flex-wrap: nowrap; overflow-x: auto; scrollbar-width: none`) exibindo tags com mini-avatar circular (`18×18px`) do comandante ET + `SHORT_NAME` + postura (ou chefe).
  - Barra de habilidades `.abil` com os medalhões circulares ilustrados (`ic_shield.webp`, `ic_shock.webp`, `ic_freeze.webp`), custo em moeda e efeito visual nítido de recarga/ativo, mantendo área de toque ≥ 44px.
  - Controles inferiores (`Uma vez / Contínuo`, `50% / 100%`, `Parar rotas`) redesenhados no estilo vidro/aço do mockup.
- **Tela inicial (`#vHome`) e Briefings (`#vBrief`):**
  - Substituir `<svg class="hero">` por `<img class="hero-img" src="assets/ui/hero_banner.webp" alt="Órbita">` com moldura chanfrada luminosa + mini-avatar `et_player.webp` no título do comandante.
  - Em `brief(i)`, renderizar os retratos dos comandantes alienígenas (e do chefe `et_boss.webp` nas missões finais de setor) ao lado de suas posturas iniciais!

- [ ] **Step 4: Atualizar `sw.js` para `orbita-v6` com todos os 48 WebPs em `CORE`**

Atualizar `const V = 'orbita-v6'` e incluir todos os arquivos de `assets/` em `CORE` para suporte 100% offline.

- [ ] **Step 5: Rodar todos os testes automatizados + subir servidor local e verificar execução real**

Run:
```bash
python3 tools/verify_assets.py --group all
python3 tools/test_game_logic.py
python3 tools/test_pwa_and_hud.py
```
Subir `python3 -m http.server 8765` brevemente e verificar com `curl`/script que `index.html`, `sw.js` e todos os 48 assets retornam `HTTP 200`, testar `cleanSave` com backup `ORB1-` legado via `node` (se disponível), e checar o layout mobile.  
Expected: todos os scripts retornam PASS, 0 erros 404, peso total ≤ 4 MB.

- [ ] **Step 6: Commit final (e remover scripts/arquivos temporários de `/tmp` se necessário)**

```bash
git add index.html sw.js tools/test_pwa_and_hud.py docs/superpowers/
git commit -m "feat: overhaul HUD, menus and PWA offline cache to cinematic space opera theme"
```
