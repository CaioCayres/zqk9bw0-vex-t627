# Órbita

Jogo de conquista de planetas para celular. Arraste dos seus planetas para conquistar os vizinhos.

Para instalar no iPhone: abra o endereço do GitHub Pages no Safari, toque em Compartilhar e depois em "Adicionar à Tela de Início".

## Campanha e modos de jogo

- A primeira visita oferece treinamento direto e acesso aos demais modos. As dicas ficam fora do mapa e podem ser recolhidas.
- Os sete setores têm 15 missões cada. Vencer um chefe libera uma pintura no Hangar, inclusive para quem já tinha a vitória salva. Concluir a missão 105 abre a campanha avançada com estrelas e recordes separados.
- As pesquisas usam moedas e os visuais usam cristais. A primeira vitória de cada missão após o primeiro setor rende um bônus crescente. A campanha avançada acrescenta 45 moedas na primeira vitória de cada missão.
- A Escaramuça permite repetir o mesmo mapa. Na Sobrevivência, a seta indica a borda de onde virá a próxima onda.
- O Desafio Diário e a Liga Semanal usam mapas padronizados, velocidade média e pesquisas desativadas. A Liga recomeça na segunda-feira, conforme o calendário local. Aos sábados e domingos há uma operação extra de defesa do Núcleo.
- Para comparar tempos na Liga, vença a partida semanal, escolha um apelido e copie o resultado. Um amigo pode colá-lo no ranking local da mesma semana. O jogo guarda os 20 melhores tempos de amigos por apelido. Os códigos não passam por verificação online e não rendem prêmios ao importador.
- O progresso continua salvo no navegador. Em Ajustes, use **Copiar meu backup** para transferir os dados ou guardar uma cópia. O código da Liga compartilha apenas apelido, semana e tempo. Guarde o backup completo em local privado.

## Idiomas

O jogo abre em inglês. Na primeira tela ou em **Settings → Language · Idioma** dá para trocar para espanhol (América Latina) ou português do Brasil na hora; a escolha fica salva no aparelho e vai junto no backup.

No código, o português é o texto-fonte: `$t('frase')` procura a versão no dicionário do idioma (`EN` ou `ES`), no início do script. Toda frase nova que aparece na tela precisa de uma linha em cada um deles; o grupo `language` de `tools/test_orbita.py` acusa as que faltarem.

## Verificação

Na raiz do repositório, execute os testes de regras com Node.js ou JavaScriptCore e os testes de navegador com Playwright para Python e Chromium.

```sh
python3 tools/test_orbita.py
python3 tools/test_browser.py
```

O teste de navegador injeta cenários apenas na página em memória. Ele cobre as duas campanhas, telas em retrato e paisagem, duelos, rotas, metas, chefes, modos e dados de progresso. Para conferir a atualização offline, abra o site conectado, aguarde a instalação do service worker e recarregue sem rede.

## Metas, melhorias e maestria

- **Metas da campanha:** cada missão vale até 3★: vencer, vencer rápido (70% do `par`; em missões de sobreviver, terminar com 40% dos planetas) e um desafio próprio (`CHAL`, `chalOf`). As metas somam entre tentativas (`save.goals`, bits 1, 2 e 4) e saves antigos mantêm as estrelas.
- **Sobrevivência:** a cada 3 ondas o jogador escolhe 1 de 3 melhorias (`PERKS`), válidas só na partida. `PERK_W` deixa as ondas 3% maiores por melhoria.
- **Maestria:** itens com `q()` em `TRAILS` e `PSKINS` só podem ser comprados com cristais depois de cumprir o feito.
- **Visual:** a partida é desenhada com volume e brilho (`skin()` faz a textura de cada planeta, `resize()` pinta nebulosas, galáxia e estrelas). Menus e painel são limpos, com as mesmas cores (`COL` no script, variáveis `--me`, `--no` etc. no CSS). Cada dono tem um símbolo em `FACTION`.
- **Estilingue:** ao arrastar por planetas seus, `sling()` escolhe o caminho mais rápido, `curveOf()` monta a curva e `slingStep()` aplica o impulso (`SLING`: 1,6× e 2×). A IA usa `aiPath()`, com um planeta de impulso, a partir de `dvOf()` 0,45. Rotas contínuas são sempre diretas.
- **Comandantes:** `CMDS` define vantagem, custo e a missão que libera cada um. Os multiplicadores ficam em `cm` e entram em `mul`, `capAs`, `armorAs`, `speedOf` e `send`, então a IA inimiga também os considera. Desafio Diário, Liga e tutorial usam `CM0` (sem comandante).
