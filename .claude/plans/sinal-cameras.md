# Status das câmeras: online ou sem sinal (MIRA + Portal)

Mesmo plano em `mira-mvp/.claude/plans/sinal-cameras.md`.

Hoje o Portal não sabe se uma câmera parou. Câmera parada parece obra sem infração. Objetivo: o MIRA avisar a cada minuto que a câmera está mandando imagem, e o Portal mostrar "Online" ou "Sem sinal há X".

## Portal

- **What to change:** `supabase/migrations/0010_sinal.sql` (nova) - coluna `cameras.ultimo_sinal timestamptz`; função `registrar_sinal(chave text)` (`security definer`, `execute` só para `anon`) que acha a câmera pelo sha256 da chave, como a `registrar_evento`, recusa chave errada com o mesmo erro e grava `ultimo_sinal = now()`.
- **Why to change:** mesma porta de entrada e a mesma chave da câmera, sem política de escrita nova. A hora é a do banco, não a do notebook (item 11 dos riscos: relógio errado).

- **What to change:** `app/(portal)/cameras/page.tsx:45` e a tabela (`:75`) - buscar `ultimo_sinal` e mostrar a coluna "Sinal": selo "Online" (último sinal até 3 min atrás), selo "Sem sinal" com "há 25 min" / "há 2 h" / "desde 05/11" embaixo, ou "Nunca conectou".
- **Why to change:** a tela de Câmeras já é uma linha por câmera. A atualização automática de 30 s mantém o status em dia com a tela aberta.

- **What to change:** `README.md` e `CLAUDE.md` - a `0010` e o status.
- **Why to change:** as migrações rodam à mão.

## MIRA

- **What to change:** `mira_webcam.py`, `EnvioPortal` (`:516`) - para fonte de câmera (webcam, RTSP, drone; **não** arquivo de vídeo), uma thread manda `registrar_sinal` a cada 60 s, **fora da fila** (sinal velho não serve para nada). Só manda se chegou imagem da câmera nos últimos 10 s (`main` marca a hora do último quadro lido). Falha de rede é ignorada em silêncio; recusa 4xx avisa uma vez e para só os sinais.
- **Why to change:** se o programa está aberto mas a câmera de segurança caiu, o Portal mostra "Sem sinal", que é o caso que importa. Fora da fila, o sinal não atrasa nem trava os registros.

- **What to change:** `README.md`, `CLAUDE.md`, `docs/escopo-mvp.md` (contrato) e `docs/arquitetura.excalidraw` (o `.png` você reexporta).
- **Why to change:** documentação e diagrama acompanham a mudança.

## Riscos

- O "Sem sinal" mostra que a imagem parou, não o motivo (câmera, rede, notebook desligado ou MIRA fechado). Isso fica para o gestor investigar.
- Notebook sem internet: os registros esperam na fila, mas o Portal mostra "Sem sinal" até a conexão voltar, mesmo com a câmera funcionando.
- Uma chamada por câmera por minuto ao Supabase: com 10 câmeras, umas 14 mil por dia, dentro do plano gratuito.
- Antes de rodar o MIRA novo, a `0010` precisa estar no Supabase; senão o sinal é recusado (só ele, os registros continuam).

## What all this shit means

Hoje, se uma câmera para de funcionar, o Portal fica em silêncio, e silêncio parece "ninguém sem EPI". O gestor só descobre que a câmera estava parada muito depois.

Com a mudança, o MIRA manda um "estou vendo" ao Portal a cada minuto, mas só enquanto a imagem da câmera está chegando de verdade. Na tela de Câmeras aparece "Online" ou "Sem sinal há 25 min". É como o rádio do vigia: se ele para de responder, você sabe que tem algo errado, mesmo sem saber o quê.

O aviso diz que a imagem parou, mas não por quê: pode ser a câmera, a internet ou o notebook desligado. Se a internet da obra cair, a câmera aparece "Sem sinal" no Portal até voltar, mesmo funcionando, e os registros desse tempo chegam depois.
