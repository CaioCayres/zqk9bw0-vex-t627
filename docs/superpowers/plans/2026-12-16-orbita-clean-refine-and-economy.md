# Órbita — Refino Visual Limpo, Rebalanceamento de Economia e Retenção Diária Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans (Native inline execution selected) task-by-task with TDD and fresh whole-branch review at the end.

**Goal:** Refinar o visual limpo do Órbita em Canvas 2D (naves vetoriais detalhadas com 3 silhuetas sorteadas por cor inimiga, planetas com iluminação 3D/rim-light e lasers nítidos), rebalancear toda a economia para 7 setores (Créditos + Cristais + 5 níveis de pesquisa + migração `ecoV: 3`), separar Energia Tática em partida para habilidades e implementar o loop de retenção diária (Missões Diárias, Login 7 dias, Protetor de Sequência, onboarding ágil e `AdBridge`).

**Architecture:** Tudo continua auto-contido em `index.html` (~2.150 linhas) + `sw.js` (`orbita-v7`, zero imagens externas pesadas). A suíte `tools/test_orbita.py` executa testes reais em Apple JavaScriptCore (`jsc`) cobrindo sintaxe, simulação econômica do Setor 1, Energia Tática, `rollEnemyShips()`, migração `ecoV: 3` + backup `ORB1-`, Missões Diárias, Login 7 dias, Protetor de Sequência, `AdBridge`, CSP e `sw.js`.

**Tech Stack:** HTML5 Canvas 2D, Vanilla JS/CSS, PWA Service Worker (`sw.js`), Python 3 + Apple JavaScriptCore (`jsc`) test harness.

**Spec:** `docs/superpowers/specs/2026-12-16-orbita-clean-refine-and-economy-design.md`

## Global Constraints
- **Zero poluição visual / zero assets pesados:** nenhuma pasta `assets/`, nenhum retrato no mapa, nenhuma grade tática no fundo; planetas mantêm tingimento sólido na cor da facção (`COL`).
- **Compatibilidade total:** `localStorage['orbita2']` e backups `ORB1-` continuam funcionando; migração `ecoV: 3` preserva fases, estrelas, skins, conquistas, recordes, sequência e pesquisas (0..5), re-escalando moedas antigas (`×0.25`) + `+25` Cristais.
- **CSP estrita e `sw.js` atômico (`orbita-v7`):** sem origens externas novas, sem `unsafe-eval`.

## Review Focus
1. **Economia do Setor 1:** soma total de 15 fases + Chefe + capturas + primeiras conquistas deve ficar entre `1.100` e `1.750` Créditos (nunca comprando a loja de `39.650`!).
2. **Energia Tática isolada da loja:** ativar `Escudo`/`Congelar`/`Choque` nunca reduz `save.coins`, exige `energy >= cost`, respeita `0..100` e inicia em `25` a cada partida.
3. **Migração idempotente `ecoV: 3`:** rodar `migrateEconomy` duas vezes nunca re-escala as moedas duas vezes nem dobra os `+25` Cristais; backup `ORB1-` antigo migra com segurança.
4. **Sorteio determinístico `rollEnemyShips()` + zero triângulos:** cada cor inimiga (`2, 3, 4`) possui 3 silhuetas vetoriais distintas, piratas (`5`) possuem 2, neutro (`0`) usa drone sentinela, e todas as 10 naves jogáveis (`6` Créditos + `4` Cristais) renderizam no tabuleiro e na Coleção.
5. **Loop diário sem exploração de resgate duplo:** Missões Diárias, Baú Orbital e Login 7 dias marcam `claimed` por data/ciclo e impedem resgate repetido no mesmo dia; Protetor de Sequência consome exatamente 1 unidade ao salvar 1 dia perdido.

---

### Task 1: Rebalanceamento da Economia, Cristais, Pesquisas Nv 1–5 e Migração `ecoV: 3`
- **Files:** `tools/test_orbita.py` (criar testes RED primeiro), `index.html`
- **Verify:** `python3 tools/test_orbita.py --group economy`
- **Commit:** `feat: rebalance economy for 7 sectors, add star crystals, 5-level research and ecoV3 migration`

### Task 2: Energia Tática (`0–100`) em Partida + Refino Visual Limpo (Naves Vetoriais + Sets Inimigos + Planetas 3D + Lasers)
- **Files:** `tools/test_orbita.py` (testes RED de energia + sets de naves), `index.html`
- **Verify:** `python3 tools/test_orbita.py --group energy,visual`
- **Commit:** `feat: add in-match tactical energy and clean vector visual refinement`

### Task 3: Retenção Diária (3 Missões Diárias + Baú, Login 7 Dias, Protetor de Sequência, Tutorial Ágil, `AdBridge` e Reset)
- **Files:** `tools/test_orbita.py` (testes RED de retenção + `AdBridge` + PWA/CSP), `index.html`, `sw.js`
- **Verify:** `python3 tools/test_orbita.py --group all`
- **Commit:** `feat: add daily missions, 7-day login calendar, streak shield, fast tutorial and AdBridge`

### Task 4: Verificação Ponta a Ponta + Revisão Independente de Todo o Branch (`pro`) + Fix Pass
- **Files:** `tools/test_orbita.py`, `index.html`, `sw.js`
- **Verify:** `python3 tools/test_orbita.py --group all` + HTTP 200 check + fresh whole-branch review
