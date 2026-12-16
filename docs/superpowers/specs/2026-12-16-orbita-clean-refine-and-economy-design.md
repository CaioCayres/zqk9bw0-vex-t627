# Órbita — Refino Visual Limpo + Rebalanceamento de Economia & Retenção Diária

**Data:** 2026-12-16  
**Base:** `main` (`346f100` — visual limpo original `b52bd5d` + `sw.js` `orbita-v7`)  
**Objetivo:** Manter 100% da leveza, clareza e leitura instantânea do Órbita original (zero poluição visual, zero assets pesados), aplicando um **refino estético elegante em Canvas/CSS**, **rebalanceando toda a economia para os 7 setores**, separando **Energia Tática em partida**, e adicionando o **motor de retenção diária** + ganchos prontos (`AdBridge`) para o futuro app Capacitor.

---

## 1. Refino Visual Limpo (Zero Poluição)

Mantém o projeto em **HTML/Canvas/CSS puro** (~180 KB total, carregamento instantâneo, offline total no `sw.js`):

- **Naves vetoriais detalhadas (zero triângulo simples):**
  - Reescreve `hull()` e `mini()` em Canvas 2D com fuselagem sombreada, asas/aletas reais, cockpit iluminado e turbinas com brilho suave — mantendo a cor sólida da facção para leitura instantânea.
  - **6 classes da Coleção do Jogador** (`std` Flecha, `delta` Delta, `agulha` Agulha, `disco` Disco, `cristal` Cristal, `fenix` Fênix) + **4 classes alienígenas desbloqueáveis** (`kharzul`, `zelari`, `xylar`, `corsario`).
  - **Sets de 3 silhuetas distintas por cor inimiga** (`red_1..3`, `violet_1..3`, `green_1..3`) + **2 silhuetas piratas** (`pirata_1..2`) + **drone sentinela neutro** (`neutral`), sorteados determinísticamente por missão em `gen(L)` (`rollEnemyShips()`).
- **Planetas mais polidos, sem entulhar o mapa:**
  - Mantém os planetas tingidos na cor do dono (leitura imediata no celular), refinando o sombreamento esférico 3D, *rim-light* atmosférico suave, brilho de captura mais limpo e pílula de tropas de maior contraste.
- **Espaço, Combate e HUD minimalistas:**
  - Sem grade tática, sem retratos ocupando espaço da partida, sem medalhões apertando o rodapé.
  - Apenas acabamento mais refinado nos cards/botões, lasers com núcleo branco + aura no `drawClashes()`, e SVG heroico mais caprichado no `#vHome`.

---

## 2. Rebalanceamento da Economia (Calibrado para 7 Setores / 105 Missões)

### A. Energia Tática em Partida (Separa Habilidades da Loja!)
- Barra compacta de **Energia (`0–100`)** integrada discretamente acima/na barra `.abil`.
- Começa com **`25`** em toda partida; recarrega **`+1,6/s`** (tempo de jogo), **`+6`** por planeta neutro conquistado, **`+10`** por planeta inimigo conquistado e **`+1`** a cada 5 naves inimigas abatidas em combate no caminho.
- Custos em Energia (nunca mais drenam moedas permanentes!):
  - **Escudo:** `45` Energia (12s imune, recarga 18s)
  - **Congelar:** `55` Energia (15s congelado, recarga 20s)
  - **Choque:** `65` Energia (-35% tropas, recarga 22s)

### B. Créditos Galácticos (`save.coins`) — Nova Curva de Entrada vs Saída

| Fonte de entrada | Antes (inflado) | Agora (calibrado) |
|---|---|---|
| Captura durante a partida | `+3` neutro / `+6` inimigo (infinito!) | `+1` neutro / `+2` inimigo (**teto de 15 moedas/partida**) + gera Energia Tática |
| Vitória na Campanha | `40 + 60*dv` | `15 + 35*dv` (Setor 1 ≈ `16–22`, Setor 7 ≈ `46–50`) |
| Estrelas (1★/2★/3★) | `25*st` (`75` em 3★) | `8*st` (`24` em 3★) |
| Bônus 1ª vez | `+60` | `+25` |
| Sem perder planetas | `+30` | `+12` (Campanha) / `+10` (outros modos) |
| Chefe de Setor | `150 + 50*sec` | `60 + 25*sec` **+ Cristais (`15 + 5*sec`)** |
| Desafio Diário (1ª vitória) | `120 + 20*seq` | `60 + 12*seq` **+ `8` Cristais** |
| Sobrevivência (por onda) | `4 + 2*(k-1)` | `3 + 1.5*(k-1)` (arredondado) **+ `2` Cristais a cada 5 ondas** |
| **Total estimado no Setor 1 (15 fases + Chefe + ~4 conquistas)** | **~5.500–6.500** *(zerava quase tudo!)* | **~1.300–1.550 Créditos + ~40 Cristais** *(~8–10% da progressão total!)* |

| Destino de saída (Sinks) | Antes | Agora |
|---|---|---|
| **Pesquisas (6 atributos)** | 3 níveis (`100 / 220 / 400` = **4.320 total**) | **5 níveis** (`150 / 350 / 700 / 1.300 / 2.200` = **28.200 total**) |
| Efeito por nível (Nv 1→5) | `+12% / +10% / -8% / +8 / +15% / +10%` | `+9% prod / +7% vel / -5% dano / +6 reserva / +11% cap / +7% alc` *(Nv5 forte e equilibrado)* |
| **Reembolsar pesquisas** | 100% grátis | **80% de reembolso** (com confirmação), dando peso às escolhas |
| **Naves (6 base)** | `0 / 150 / 250 / 300 / 400 / 600` (1.700) | `0 / 350 / 650 / 950 / 1.400 / 2.200` (**5.550 Créditos**) |
| **Skins de Planeta (5)** | `200 / 300 / 350 / 450 / 600` (1.900) | `450 / 750 / 1.100 / 1.500 / 2.100` (**5.900 Créditos**) |
| **Total em Créditos (loja completa)** | **7.920** | **39.650 Créditos** *(progressão saudável ao longo dos 7 setores)* |

### C. Cristais Estelares (`save.gems` — Moeda Rara / Pronta para IAP)
- Ganhos jogando: Chefes de Setor (`15–45💎`), Conquistas (`5–50💎`), Baú das Missões Diárias (`+10💎`), Desafio Diário (`+8💎`), Login 7 dias (`+5 a +30💎`), Sobrevivência (a cada 5 ondas `+2💎`).
- Onde gastar:
  - **4 Naves Alienígenas de Prestígio na Coleção:** `Khar'zul (45💎)`, `Zelari (60💎)`, `Xylar (75💎)`, `Corsário (90💎)`.
  - **Protetor de Sequência (`15💎`):** protege automaticamente 1 dia perdido no Desafio Diário.

### D. Migração Limpa de Saves Antigos (`ecoV: 3`)
- Mantém 100% de missões liberadas, estrelas, recordes, skins compradas, conquistas, sequência diária e níveis de pesquisa (limitados a `0..5`).
- Se `save.ecoV !== 3`: re-escala o saldo antigo inflado (`save.coins = Math.round(save.coins * 0.25)`), credita **`25` Cristais** de boas-vindas e marca `ecoV = 3`. Em Ajustes, inclui opção **"Resetar economia/progresso"** (com confirmação) para testar do zero quando quiser.

---

## 3. Motor de Retenção Diária + Onboarding Ágil + `AdBridge`

1. **Onboarding rápido (<45s de ação):**
   - Missão 1 (`tut: 0`) reduzida de 8 pausas longas para **4 passos ágeis** (enviar → conquistar → expandir → derrotar o inimigo).
   - Missões 2 e 3 (`tut: 1, 2`) condensadas em dicas curtas e diretas (sem travar demais o ritmo), mantendo "Refazer tutorial" em Ajustes.
2. **3 Missões Diárias + Baú Orbital (`#vDailyM` / botão na Home com badge):**
   - Geradas deterministicamente por data (`dayKey()`), progredindo automaticamente em qualquer modo: ex. *Conquistar 12 planetas*, *Abater 30 naves em combate*, *Usar 3 habilidades*, *Evoluir 4 planetas*, *Vencer 1 partida*.
   - Cada missão paga `45–75` Créditos; concluir as 3 libera o **Baú Orbital (`+120` Créditos + `+10` Cristais)**.
3. **Calendário de Login (7 dias):**
   - Resgate 1× por dia com progresso salvo (`save.login`): Dias 1–6 dão Créditos/Cristais crescentes; Dia 7 dá **`+250` Créditos + `+30` Cristais + 1 Protetor de Sequência** (e reinicia o ciclo!).
4. **Protetor de Sequência no Desafio Diário:**
   - Se o jogador perdeu exatamente 1 dia e possui `save.shields > 0`, consome 1 protetor automaticamente e preserva sua sequência com aviso!
5. **Camada `AdBridge` (pronta para Capacitor + AdMob):**
   - Interface limpa `const AdBridge = { ready(), showRewarded(placement, onReward) }` que detecta plugins nativos (`window.OrbitaAds` / `Capacitor.Plugins.AdMob`).
   - Ganchos prontos para **2× Recompensa** na tela de Vitória/Sobrevivência e **Protetor de Sequência** — ficam ocultos no web puro (zero botão quebrado!) e ativam automaticamente assim que empacotar no Capacitor.

---

## 4. Critérios de Verificação
- Sintaxe e testes reais no JavaScriptCore (`jsc`): simulação da economia do Setor 1 confirmando ganho entre `1.100` e `1.700` Créditos (nunca comprando toda a loja!), testes de Energia Tática (`0..100`), migração `ecoV: 3` + backup `ORB1-`, 5 níveis de pesquisa, `rollEnemyShips()`, Missões Diárias, Login 7 dias e Protetor de Sequência.
- Checagem de zero assets pesados em `assets/` e `sw.js` (`orbita-v7`) limpo e atômico.
- Revisão final independente no branch antes de fazer merge e publicar.
