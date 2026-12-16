# Órbita — Reformulação Estética (Ópera Espacial Cinematográfica)

**Data:** 2026-12-16  
**Repositório:** `CaioCayres/zqk9bw0-vex-t627`  
**Direção visual aprovada:** Opção 1 — Ópera Espacial Cinematográfica (referência visual versionada em `docs/superpowers/specs/reference-mockup.jpg`, gerada no Nano Banana 3)  
**Abordagem aprovada:** Abordagem A — Pacote Completo de Sprites em WebP + Identidade Alienígena Total

---

## 1. Intenção e Porquê

O visual atual do Órbita é 100% procedural (círculos pintados por algoritmo, naves representadas por triângulos simples, polígonos cinza para asteroides e um HUD plano com SVG mínimo). Isso faz o jogo parecer genérico e sem personalidade — especialmente porque todos os impérios inimigos usam a mesma silhueta triangular e se chamam apenas "Vermelho", "Violeta" e "Verde".

O objetivo desta reformulação é dar ao Órbita uma **identidade visual cinematográfica, tecnológica e imersiva** — no nível de um jogo de estratégia espacial de estúdio para celular — substituindo todas as formas primitivas por arte gerada no **Nano Banana 3**, introduzindo **raças alienígenas (ETs) com naves exclusivas e retratos de comandantes**, e elevando o HUD para um console de ponte de comando em vidro escuro holográfico.

---

## 2. Objetivos, Não-Objetivos e Anti-Objetivos

### Objetivos
- **Zero naves triangulares:** todas as 6 classes colecionáveis do jogador e todas as frotas inimigas/piratas passam a usar sprites top-down detalhados com fuselagem metálica, asas, cockpits e motores de plasma.
- **Planetas realistas com leitura instantânea de dono:** superfícies ilustradas realistas (oceano com luzes de cidade, lava, gasoso com anéis, gelo, rocha, tempestade, deserto e Núcleo megaestrutura dourada) preservando sua textura natural; a posse da facção é comunicada por anéis orbitais holográficos luminosos, aura atmosférica e placa de tropas colorida (fiel ao mockup aprovado).
- **Personalidade alienígena (ETs):** cada facção inimiga ganha identidade de raça alienígena, nave própria e retrato holográfico de comandante nos briefings, alertas táticos, HUD e encontros de chefe.
- **Espaço e obstáculos ricos:** 3 fundos espaciais cinematográficos (variando por setor da campanha, com leve parallax na câmera), asteroides minerais texturizados nos cinturões, buraco negro, nebulosa e cometa ilustrados.
- **HUD e menus imersivos:** visual de ponte de comando em vidro escuro translúcido, medalhões ilustrados para Escudo / Choque / Congelar e Moeda, arte heroica épica na tela inicial e novos ícones do PWA (`icon-180.png`, `icon-192.png`, `icon-512.png`).
- **Leveza e funcionamento offline:** pacote total em WebP otimizado (~2–3,5 MB), pré-carregado de forma limpa e cacheado no `sw.js` para continuar funcionando 100% offline no celular.

### Não-Objetivos
- Não alterar regras de jogo, balanceamento, IA, progressão das 105 missões, modos (Campanha, Desafio Diário, Sobrevivência, Escaramuça), sistema de áudio/vibração nem o fluxo/gatilhos do tutorial. *(Exceção explícita: textos de campanha, sobrevivência e tutorial que citam cores chapadas de planetas ou nomes antigos das facções serão atualizados para refletir os anéis de facção e os novos nomes alienígenas — ver Seção 5.)*
- Não migrar para bundler (Vite/Webpack) ou framework (React/PixiJS) — manter o repositório simples em HTML/CSS/JS puro + pasta `assets/` pronto para GitHub Pages.
- Não quebrar progresso salvo existente (`localStorage['orbita2']` e códigos de backup `ORB1-`).

### Anti-Objetivos (o que faria a reformulação falhar mesmo funcionando)
- Tingir planetas inteiros de vermelho/azul chapado, destruindo o realismo das texturas.
- Fundo espacial brilhante ou poluído demais que dificulte enxergar frotas pequenas ou ler números de tropas no celular.
- Sprites com borda quadrada visível, halo branco/verde de recorte malfeito ou serrilhado.
- Travamento ou tela preta enquanto imagens carregam; o jogo deve abrir imediatamente e exibir fallbacks limpos caso algum asset ainda esteja decodificando.
- Regressão em telas pequenas de celular (ex.: iPhone SE 375×667) com HUD cortando o mapa ou botões menores que 44px de área de toque.

---

## 3. Restrições Técnicas

- **Hospedagem e PWA:** GitHub Pages estático + Service Worker (`sw.js`). A política CSP em `index.html` já permite `img-src 'self' data: blob:` — todas as imagens serão servidas localmente de `./assets/...`.
- **Geração no Nano Banana 3:** as imagens são geradas via `image-generator` (`gemini-nano-banana-3`), **sequencialmente (1 por vez)** para evitar erros HTTP 503 de capacidade.
- **Transparência (RGBA WebP):** o gerador salva arquivos `.jpg` opacos; portanto, todos os sprites transparentes (planetas, naves, asteroides, efeitos, medalhões) serão gerados sobre fundo sólido uniforme e pós-processados em Python com **Pillow (`PIL 11.3.0`, com suporte nativo a WebP)** para recorte limpo de canal alfa, remoção de halo nas bordas (defringing), redimensionamento para dimensões exatas e compressão WebP.
- **Orientação dos sprites de nave:** todas as naves devem apontar para a **direita (`+X`, ângulo `0 rad`)** no arquivo final, alinhando diretamente com `ctx.rotate(ang)` já usado em `ship()`, `mini()`, `fleetDraw()` e `drawPreviews()`.
- **Performance mobile 60 fps:** sprites pré-escalados em dimensões apropriadas (128px para naves/asteroides/ícones, 256px para planetas/fenômenos, 720×1280 para fundos), mantendo cache em offscreen canvas para cinturões (`beltC`) e sem operações pesadas por frame.

---

## 4. Abordagens Consideradas

| Abordagem | Resumo | Trocas | Decisão |
|---|---|---|---|
| **A — Pacote Completo em WebP + Identidade Alienígena Total** | ~33 assets individuais em `assets/*.webp` (10 naves, 8 planetas, 3 fundos por setor, 6 asteroides/hazards, retratos ETs, ícones HUD, hero banner + ícones PWA) + HUD vidro escuro + `sw.js` atualizado. | Maior volume de geração e recorte, ~2–3,5 MB total, porém zero bundler e qualidade homogênea em todas as telas (Campanha, Coleção, Chefes, Menus). | **Escolhida pelo usuário** |
| **B — Reformulação Enxuta (só Tabuleiro + HUD)** | ~15 assets cobrindo 1 fundo, 5 planetas, 4 naves, 4 asteroides e HUD sem retratos de ETs nem skins da Coleção. | Mais rápida e leve (~1 MB), mas deixa Coleção e personalidade alienígena incompletas. | Descartada |
| **C — Pacote Completo em Spritesheet (Atlas)** | Mesma arte da A empacotada em 1–2 atlas grandes + JSON de coordenadas. | Ganho mínimo no GitHub Pages (HTTP/2 + Service Worker), mas introduz pipeline de build/manutenção desnecessário. | Descartada |

---

## 5. Identidade das Facções Alienígenas *(decisão do autor — confirmar na revisão)*

Mantém exatamente os mesmos índices (`0..5`) e cores de facção (`COL`) do código atual para zero impacto em mecânicas, IA e saves, adicionando identidade de raça e retratos:

| Índice | Cor (`COL`) | Nome atual | Nova identidade (proposta) | Estética das naves | Retrato (`assets/portraits/`) |
|---|---|---|---|---|---|
| `1` | `#3ec6ff` (Ciano) | Você | **Você · Vanguarda** | 6 classes colecionáveis em titânio + plasma ciano | `et_player.webp` (comandante orbital de visor luminoso) |
| `2` | `#ff5470` (Vermelho) | Vermelho | **Khar'zul** | Caças blindados obsidiana/carmesim, turbinas duplas vermelhas | `et_red.webp` (guerreiro alienígena cibernético carmesim — alinhado ao mockup) |
| `3` | `#b07cff` (Violeta) | Violeta | **Zelari** | Cruzadores psíquicos cristalinos com asas de energia violeta | `et_violet.webp` (entidade ET psíquica translúcida/cristalina) |
| `4` | `#9be15d` (Verde) | Verde | **Xylar** | Naves biomecânicas com carapaça verde e núcleos bioluminescentes | `et_green.webp` (comandante ET insetoide/biotech esmeralda) |
| `5` | `#ff9f43` (Laranja) | Piratas | **Corsários** | Sucateiros assimétricos com propulsores âmbar expostos | `et_pirate.webp` (capitão mercenário alienígena com visor âmbar) |
| Chefe | `#ffc940` / `#ff5470` | 7 Chefes de setor | Mantém os 7 nomes atuais (*Colosso Carmesim*, *Aegis*, etc.) | Usa `enemy_red.webp` + aura/coroa imperial na capital | `et_boss.webp` (lorde supremo alienígena dourado/carmesim) |

**Gramática e atualização de textos no jogo *(decisão de implementação)*:**
- Para manter a gramática 100% natural em português nos templates dinâmicos (`brief()`, `objText()`, `revolt()`, `think()`, `vPause`), usar `NAME = ['', 'Você', "Império Khar'zul", 'Conclave Zelari', 'Enxame Xylar', 'Corsários']` com nomes curtos para tags/HUD (`SHORT_NAME = ['', 'Você', "Khar'zul", 'Zelari', 'Xylar', 'Corsários']`), ajustando preposições onde necessário (ex.: *"dos Corsários"* vs *"do Império Khar'zul"*).
- Atualizar os textos fixos em `LV` (missões que mencionam *"Vermelho"*, *"Violeta"*, *"Verde"*) e nos passos do `TUT` (missões 1–3) que hoje ensinam posse pela cor sólida do planeta (*"planetas azuis"*, *"os cinzas são neutros"*, *"planeta vermelho"*). Como os novos planetas mantêm superfícies realistas (um planeta oceânico neutro é azul; um de lava neutro é vermelho), o texto do tutorial passa a ensinar a leitura pelos **anéis luminosos de facção** (*"anel ciano/azul = seu"*, *"anel prateado = neutro"*, *"anel vermelho = Império Khar'zul"*), sem alterar nenhum passo, destaque ou gatilho do tutorial.

**Onde os retratos aparecem (sem poluir o mapa no celular):**
1. **Briefing de missão (`#vBrief`) e tela de Chefe:** card com retrato dos comandantes inimigos daquela missão (e retrato do Chefe em destaque nas missões finais de setor).
2. **Barra de postura no HUD (`#ais`):** mini-avatar circular (20×20px) de cada raça viva ao lado da postura atual (ex.: `[avatar] Khar'zul · Agressivo`).
3. **Transmissão holográfica (toast no topo do canvas):** quando um inimigo muda de postura, usa escudo de emergência ou entra um chefe/onda pirata, aparece uma pequena faixa estilo *comm-window* (como no mockup 1) com o retrato do ET e a mensagem, sumindo suavemente em 3–4 s.
4. **Menu inicial (`#vHome`):** mini-retrato do comandante jogador ao lado de `Comandante · <Título>`.

---

## 6. Inventário Completo de Assets (48 WebPs + 3 PNGs PWA)

### 6.1 Planetas (`assets/planets/` — 8 arquivos, 256×256 RGBA WebP)
Recortados com máscara circular suave (feathered alpha edge de ~2px) a partir de renders isolados em fundo preto puro, mantendo iluminação direcional consistente (luz vinda do canto superior esquerdo):
- `gas.webp` — gigante gasoso com faixas atmosféricas e anéis sutis internos
- `rocha.webp` — planeta rochoso repleto de crateras metálicas e sulcos
- `oceano.webp` — mundo oceânico com continentes, nuvens e luzes sutis noturnas
- `lava.webp` — planeta vulcânico escuro com rios incandescentes de magma
- `gelo.webp` — mundo glacial cristalino com rachaduras azuladas e calotas
- `tempestade.webp` — planeta atmosférico azul-violeta com megaciclone elétrico
- `deserto.webp` — planeta árido dourado-ocre com cânions e tempestades de areia
- `core.webp` — **O Núcleo**: megaestrutura cósmica dourada (esfera de Dyson/artefato ancestral)

**Renderização de posse e estruturas sobre os planetas (`planetDraw`):**
- O sprite do planeta é desenhado em cores naturais (sem tingimento sólido).
- **Posse da facção:** anel orbital holográfico duplo + halo atmosférico externo na cor `COL[p.o]` + leve vinheta/brilho de borda (`globalCompositeOperation = 'screen'` sutil no contorno). Planetas neutros usam anel prateado discreto (`#7d8699`).
- **Estruturas especiais:**
  - `fab` (Fábrica): anel segmentado metálico-dourado de estaleiro orbital girando ao redor do planeta (como no planeta `18` do mockup 1).
  - `forte` (Fortaleza): domo translúcido de grade hexagonal brilhante envolvendo o planeta (como no planeta `56` do mockup 1).
  - `rele` (Relé): anel orbital inclinado de portal de dobra com pulsos de luz giratórios.
  - `core` (Núcleo): usa `core.webp` + anéis dourados pulsantes.
- **Placa de tropas:** pílula/hexágono translúcido escuro com borda luminosa na cor da facção posicionado na base do planeta (ou centralizado em planetas muito pequenos para nunca colidir com vizinhos), garantindo leitura perfeita em qualquer zoom.
- **Skins da Coleção (`neon`, `ouro`, `holo`, `aurora`, `solar`):** continuam funcionando como efeitos holográficos/energéticos animados sobre o novo planeta ilustrado (e no preview da Coleção).

### 6.2 Naves (`assets/ships/` — 18 arquivos, 128×128 RGBA WebP, apontando para `+X`)
Geradas isoladas em visão estritamente **top-down (ortogonal de cima)** sobre fundo chroma sólido para recorte nítido sem halo, mantendo a silhueta inconfundível mesmo reduzidas a 14–22px em órbita ou em frota:
- **Jogador (Coleção — titânio + detalhes de plasma ciano `#3ec6ff` — 6 naves):**
  1. `std.webp` (*Flecha*) — caça interceptador ágil de asas enflechadas e turbinas gêmeas
  2. `delta.webp` (*Delta*) — caça pesado de asa larga triangular-chanfrada com canhões frontais
  3. `agulha.webp` (*Agulha*) — interceptador longilíneo supersônico com estabilizadores traseiros
  4. `disco.webp` (*Disco*) — cruzador discoide high-tech com cúpula luminosa e anel propulsor
  5. `cristal.webp` (*Cristal*) — nave prismática facetada de núcleo fotônico brilhante
  6. `fenix.webp` (*Fênix*) — caça de elite com asas curvadas tipo ave solar e propulsores duplos
- **Sets de naves por facção inimiga (sorteio aleatório por missão em `gen(L)` — cada cor tem seu set exclusivo de 3 naves + 2 piratas!):**
  - **Império Khar'zul (Vermelho `#ff5470` — 3 naves):**
    7. `red_1.webp` (*Vipera Khar'zul*) — caça angular obsidiana/carmesim de ataque rápido, asas em flecha invertida
    8. `red_2.webp` (*Destróier Khar'zul*) — cruzador blindado pesado de casco duplo com núcleos vermelhos
    9. `red_3.webp` (*Garra Carmesim*) — interceptador de asas serrilhadas duplas e turbinas flamejantes
  - **Conclave Zelari (Violeta `#b07cff` — 3 naves):**
    10. `violet_1.webp` (*Sonda Zelari*) — nave psíquica de asas arqueadas cristalinas e núcleo violeta
    11. `violet_2.webp` (*Tridente Psíquico*) — cruzador geométrico de três pontas com anel de energia etérea
    12. `violet_3.webp` (*Espectro Astral*) — nave em formato de crescente/lâmina orbital com cristal central flutuante
  - **Enxame Xylar (Verde `#9be15d` — 3 naves):**
    13. `green_1.webp` (*Vespa Xylar*) — caça biomecânico quitinoso esbelto com pinças frontais e jato verde-ácido
    14. `green_2.webp` (*Escaravelho Biotech*) — nave blindada orgânica larga com veios bioluminescentes esmeralda
    15. `green_3.webp` (*Louva-a-Deus Xylar*) — nave predadora de asas membranosas tecno-orgânicas
  - **Corsários (Laranja `#ff9f43` — 2 naves):**
    16. `pirata_1.webp` (*Saqueador*) — gunship assimétrica sucateira com placas gastas e turbinas âmbar
    17. `pirata_2.webp` (*Corsário Pesado*) — cargueiro armado modificado com reatores duplos alaranjados
  - **Guarnição Neutra (`o === 0` — 1 nave):**
    18. `neutral.webp` — drone sentinela autônomo compacto cinza-prateado com luz branca discreta, usado em `orbit()` ao redor de planetas neutros.

**Sorteio por missão e personalidade das facções:**
- Em `gen(L)`, o jogo sorteia aleatoriamente (usando o gerador `R()` da partida, variando a cada missão e escaramuça) qual nave do set cada facção inimiga (`enemyShip[2]`, `enemyShip[3]`, `enemyShip[4]`, `enemyShip[5]`) vai pilotar naquela missão.
- Cada raça também mantém sua personalidade própria refletida em suas falas de transmissão holográfica (além da postura estratégica dinâmica `agg/exp/def/opo/bal` que já existe na IA): Khar'zul marcial/ameaçador, Zelari calculista/enigmático, Xylar voraz/coletivo e Corsários oportunistas/sarcásticos.

**Renderização das naves (`ship`, `mini`, `fleetDraw`, `drawPreviews`):**
- Propulsor animado atrás da nave + rastro de plasma colorido por facção (`COL[f.o]`).
- Em `orbit()` (naves girando ao redor do planeta), usa o mesmo sprite reduzido com transparência traseira para dar profundidade 3D orbital.
- Em `drawClashes()`, aprimorar os disparos entre frotas com feixes de laser finos, faíscas e clarão de impacto (como no centro do mockup 1).

### 6.3 Espaço, Asteroides e Fenômenos (`assets/bg/` e `assets/hazards/`)
- **Fundos espaciais (`assets/bg/` — 3 arquivos, 720×1280 WebP qualidade ~82, ~80–110 KB cada):**
  - `space_1.webp` — nebulosa cinematográfica ciano-índigo profunda (Setores 1–2, Home, Escaramuça padrão)
  - `space_2.webp` — nebulosa carmesim-violeta profunda (Setores 3–4 e mapas de chefe)
  - `space_3.webp` — abismo estelar dourado-obsidiana (Setores 5–7, Sobrevivência e Desafio Diário)
  - Renderizados com `object-fit: cover` proporcional no Canvas, escurecimento suave (vinheta + micro-grade tática translúcida como no mockup 1) e **leve parallax** (`~10%` do deslocamento de `cam.ox`/`cam.oy`) + estrelas cintilantes procedurais por cima.
- **Asteroides (`assets/hazards/` — 5 arquivos, 128×128 RGBA WebP):**
  - `ast_1.webp` a `ast_5.webp` — rochas espaciais variadas de alta definição (crateras, luz lateral, algumas com veios minerais dourados/alaranjados).
  - Estampados com rotação, escala e profundidade variadas ao longo dos cinturões dentro de `renderBelts()` no canvas offscreen `beltC`, acompanhados de névoa de poeira espacial suave.
- **Fenômenos de mapa vivo (`assets/hazards/` — 3 arquivos, RGBA WebP):**
  - `blackhole.webp` (256×256) — disco de acreção flamejante laranja-violeta com horizonte de eventos negro, girando lentamente em `drawWorldBack()`.
  - `nebula_zone.webp` (256×256) — nuvem cósmica volumétrica translúcida usada nas zonas de lentidão (`world.nebs`), rotacionando lentamente + anel tracejado de limite.
  - `comet.webp` (256×96) — núcleo gelado brilhante com cauda luminosa orientado na direção do movimento do cometa.

### 6.4 Interface, Ícones e PWA (`assets/ui/`, `assets/portraits/` e raiz)
- **Retratos (`assets/portraits/` — 6 arquivos, 192×192 WebP ~15–25 KB cada):**
  `et_player.webp`, `et_red.webp`, `et_violet.webp`, `et_green.webp`, `et_pirate.webp`, `et_boss.webp`.
- **Arte principal do menu (`assets/ui/hero_banner.webp`, 720×360 WebP):**
  Cena cinematográfica de batalha orbital (planetas luminosos, esquadrão de naves da Vanguarda enfrentando cruzadores Khar'zul) substituindo o `<svg class="hero">` simples na tela inicial `#vHome`.
- **Ícones do HUD (`assets/ui/` — 4 arquivos, 128×128 RGBA WebP):**
  - `ic_shield.webp` — medalhão circular translúcido de escudo de energia ciano (como no mockup 1)
  - `ic_shock.webp` — medalhão de descarga elétrica / raio azul-branco
  - `ic_freeze.webp` — medalhão de floco criogênico brilhante
  - `ic_coin.webp` — núcleo/moeda de energia dourada sci-fi
- **Ícones do PWA (raiz do repositório):**
  - `icon-512.png`, `icon-192.png`, `icon-180.png` — gerados a partir de um novo emblema cinematográfico do Órbita (planeta luminoso com anéis orbitais e nave interceptadora) para combinar com a nova estética ao instalar no iPhone/Android.

---

## 7. Reformulação do HUD e Menus (`index.html`)

Mantendo todos os IDs DOM existentes (para preservar 100% dos bindings de eventos, tutorial `#tutPtr`/`tut-hi` e acessibilidade):
- **Estética de ponte de comando (fiel ao mockup 1):**
  - Painéis em vidro escuro translúcido (`rgba(7, 14, 30, 0.82)` + `backdrop-filter: blur(8px)`), bordas chanfradas finas metálicas (`rgba(86, 204, 255, 0.45)`), micro-reflexos superiores e brilhos neon calibrados.
  - **Barra superior (`header` + `.dom`):** botão de pausa, objetivo da missão, relógio central em destaque metálico, saldo com `ic_coin.webp` e barra de Domínio segmentada com brilho interno.
  - **Faixa de inimigos (`#ais`) *(decisão de implementação)*:** altura fixa de **uma única linha** (`height: 28px; flex-wrap: nowrap; overflow-x: auto; scrollbar-width: none`) exibindo tags compactas `[avatar 18px] Nome · Postura` (sem quebra de linha). Isso garante que `#ais` nunca mude de altura no meio da partida e nunca dispare `ResizeObserver(resize)` em telas estreitas como 375×667.
  - **Palco (`#c`):** moldura holográfica de mira sutil nos cantos e micro-grade tática super discreta no fundo.
  - **Barra inferior (`.abil` + `footer`):** medalhões circulares ilustrados (`ic_shield`, `ic_shock`, `ic_freeze`) com custo e indicador visual de recarga/ativo, combinados com botões táteis limpos de `Uma vez / Contínuo` e `50% / 100%` (respeitando área mínima de 44×44px e `env(safe-area-inset-bottom)`).
  - **Cards de menus (`.card`):** visual de console holográfico atualizado; tela inicial com `hero_banner.webp`, retrato do comandante e hierarquia mais limpa; briefings com retratos dos inimigos/chefes; Coleção exibindo os sprites reais das naves e planetas animados.

---

## 8. Carregamento de Assets e Cache Offline (`sw.js`)

- **Loader assíncrono não-bloqueante em `index.html`:**
  - Objeto `IMG` carrega todas as imagens de `assets/` na inicialização usando `new Image()` (`decoding = 'async'`).
  - Sempre que um planeta/nave/fundo/asteroide for desenhado, se `img && img.complete && img.naturalWidth > 0`, usa o sprite; caso contrário, cai silenciosamente no fallback procedural leve já existente (e quando os asteroides terminam de carregar, chama `renderBelts()` automaticamente para atualizar o cache do cinturão!).
- **Service Worker (`sw.js`):**
  - Atualiza `const V = 'orbita-v6'`.
  - Lista todos os arquivos de `assets/` em `CORE` (ou pré-cacheia todo o pacote na instalação) para que o jogo abra instantaneamente e 100% offline no iPhone/Android sem imagens quebradas.

---

## 9. Verificação e Critérios de Aceite

1. **Inspeção visual de cada sprite recortado:** nenhum sprite em `assets/` pode ter fundo residual, halo de cor estranho ou cortes na nave/planeta.
2. **Peso total dos assets:** soma de `assets/` abaixo de ~4 MB (meta: 2–3,5 MB).
3. **Teste real em navegador (mobile viewport 390×844 e pequeno 375×667):**
   - Tela inicial, Campanha, Briefing (com retratos de ETs), Tutorial (missões 1–3 com highlights apontando certo), Escaramuça, Sobrevivência, Desafio Diário, Coleção (todas as 6 naves e 6 skins de planeta renderizando no preview), Chefe de setor (coroa + retrato + transmissão) e Pausar/Ajustes/Backup.
   - Zero erros de console, zero 404 de assets, nenhuma violação de CSP.
4. **Compatibilidade de save:** código de backup `ORB1-` antigo e `localStorage['orbita2']` continuam carregando normalmente sem perder moedas, estrelas, pesquisas, skins ou conquistas.

---

## 10. O que Fica a Cargo do Implementador

- Calibração exata do script Python/Pillow de remoção de fundo (chroma-key / flood-fill / desaturação de borda / suavização alfa) conforme a saída real de cada lote do Nano Banana 3.
- Ajuste fino das escalas visuais no Canvas (tamanho relativo de naves em frota vs órbita, deslocamento vertical da placa de tropas dos planetas, opacidade da grade tática e intensidade do parallax).
- Micro-ajustes de CSS responsivo para diferentes proporções de tela e `prefers-reduced-motion`.
