# Fase 1 — Ícone com o símbolo azul em fundo branco

Contexto verificado em 30/10/2026:
- Hoje o `marca/mira.ico` é o símbolo branco num quadrado Azul Profundo. O usuário pediu o símbolo azul com fundo branco.
- Fonte: `mira-simbolo-azul.png` do `MIRA-contexto-de-design.zip` (1254x1254, sem transparência). O fundo dele não é branco puro: é `#F2F3F7`, um cinza-azulado bem claro.
- O mesmo arquivo `.ico` é usado no canto da janela, na barra de tarefas e no atalho (se trocado à mão). Nenhum código muda, porque o `mira_interface.py` já carrega `marca/mira.ico`.
- O símbolo da barra do vídeo (`mira-simbolo-barra.png`, branco sobre azul) **não muda**: ele fica sobre a barra azul, onde o fundo dele some.

## Mudanças

1. **What to change:** `marca/mira.ico` - gerar de novo a partir do `mira-simbolo-azul.png`. O fundo `#F2F3F7` vira branco puro `#FFFFFF`, e as bordas suaves do traço são mantidas: cada pixel é recalculado pela distância entre a cor dele e a do fundo, e a cor do traço não muda. O recorte é o mesmo de hoje (quadrado com ~10% de margem em volta do desenho), nos tamanhos 16, 24, 32, 48, 64, 128 e 256.
   **Why to change:** é o pedido. O fundo original, levemente cinza, apareceria como um quadrado "sujo" ao lado de outros ícones brancos. Trocar só os pixels exatamente iguais ao fundo deixaria um contorno cinza em volta do traço.

2. **What to change:** `CLAUDE.md` (Observações, linha da `marca/`) - o `mira.ico` passa a ser descrito como "símbolo azul sobre fundo branco (o fundo `#F2F3F7` do original trocado por `#FFFFFF`)". Junto vai o motivo: aparecer em barra de tarefas clara e escura.
   **Why to change:** é a receita para gerar o arquivo de novo. Sem ela, alguém volta para o símbolo branco sobre azul achando que é o certo.

## Riscos

- **Atalho já criado:** se o ícone do atalho já tiver sido trocado, o Windows pode continuar mostrando o antigo por um tempo (cache de ícones). Para resolver, escolha o `marca\mira.ico` de novo nas Propriedades do atalho ou reinicie o computador.
- **16 px:** no tamanho menor, os traços finos do capacete ficam com 1 pixel ou menos e o desenho fica claro e apagado. Isso já acontecia com o símbolo branco, mas o traço escuro sobre fundo branco costuma ficar um pouco mais legível.
- **Guia da marca:** o guia diz "nunca colocar a logo dentro de uma caixa branca". Fica a exceção para o ícone de programa, pedida pelo usuário, porque o quadrado de fundo garante que o símbolo apareça em qualquer cor de barra.

## What all this shit means

O ícone do MIRA (o que aparece no canto da janela, na barra de tarefas e no atalho) troca de cor: em vez de capacete branco num quadrado azul, vira capacete azul num quadrado branco.

O arquivo original da marca tem um fundo quase branco, levemente acinzentado. Ele vai ser trocado por branco de verdade, com cuidado para o contorno do desenho continuar liso, sem ficar "serrilhado" nem com uma borda cinza em volta.

O símbolo pequeno na faixa azul de cima do vídeo continua branco, porque ali o fundo azul combina com ele.

Pontos de atenção:
- **Se você já trocou o ícone do atalho na área de trabalho,** o Windows pode continuar mostrando o antigo por um tempo. Se acontecer, escolha o ícone de novo nas Propriedades do atalho, ou reinicie o computador.
- **No tamanho bem pequeno** (o da barra de título), o capacete fica simplificado. Isso não tem como evitar com um desenho tão detalhado.
