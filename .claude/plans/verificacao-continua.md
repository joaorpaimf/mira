# Fase 1 — Verificação contínua (sem liberação de acesso) e painel menor

Decidido em 09/10/2026: sai o drone e sai o totem com liberação de acesso. As câmeras passam a só verificar se o EPI está sendo usado. "Usado" quer dizer que o EPI aparece na pessoa; a posição dele (capacete na mão, óculos na testa) não entra. Há dois tipos de câmera: **perto** (webcam: capacete, colete, luvas e óculos, com `--modelo-maos`) e **longe** (CFTV: capacete e colete). Os eventos são anônimos, só com foto.

Fora deste plano: mosaico, alerta, "ciente" e envio ao portal (são as etapas seguintes, cada uma com sua Fase 1).

## Mudanças

1. **What to change:** `mira_webcam.py:135-140` (`desenhar_painel`) - `"LIBERADO"` vira `"CONFORME"` e `"BLOQUEADO"` vira `"NAO CONFORME"`.
   **Why to change:** o MIRA não libera nem barra mais ninguém, só confere o uso. Fica sem acento porque a fonte do OpenCV não desenha acento.

2. **What to change:** `mira_webcam.py:156-161` (`desenhar_painel`) - a barra de status de baixo passa de 70 px para 40 px, a mesma altura da barra de cima. Status e detalhe ficam numa linha só (`CONFORME  EPI completo`, `NAO CONFORME  Falta: capacete`). O status passa da escala 1.1 (espessura 3) para 0.8 (espessura 2), e o detalhe fica com 0.6, como hoje.
   **Why to change:** pedido do usuário. Numa câmera de observação o painel grande cobre a parte de baixo da imagem, que é onde ficam as pessoas.

3. **What to change:** `mira_webcam.py:141-146` (`desenhar_painel`) - os textos de detalhe passam de `"Fique parado de frente para a camera"` para `"Analisando a imagem"` (VERIFICANDO) e de `"Posicione-se em frente a camera"` para `"Nenhuma pessoa na imagem"` (AGUARDANDO).
   **Why to change:** as frases antigas dão ordem para quem está na frente da câmera, como num totem. Numa câmera de obra não há ninguém para obedecer.

4. **What to change:** `mira_webcam.py:93-95` (`avaliar_frame`) - no comentário, `"Na portaria a pessoa costuma ficar muito perto"` vira `"Na camera de perto (webcam) a pessoa pode ficar tao perto"`. A lógica não muda.
   **Why to change:** a portaria deixou de existir. O caso "pessoa muito perto" continua valendo para a webcam.

5. **What to change:** `README.md:3` e `CLAUDE.md:7` - `"mostra LIBERADO ou BLOQUEADO"` vira `"mostra CONFORME ou NÃO CONFORME"`. `CLAUDE.md:39`: `"na portaria"` vira `"na câmera de perto"`.
   **Why to change:** a documentação tem que bater com o que aparece na tela.

6. **What to change:** `docs/escopo-mvp.md` - reescrever:
   - **Contexto:** a cv só verifica o uso de EPI, com câmeras de perto e de longe; não libera acesso.
   - **Seção "Totem":** sai inteira.
   - **Seção "Obra":** vira "Verificação contínua", válida para os dois tipos de câmera. Cada câmera verifica os seus EPIs (perto: os 4; longe: capacete e colete). Mosaico, alerta e "ciente" ficam como estavam.
   - **Ligação cv → portal:** sai o "check do totem" e sai a "lista de colaboradores". Os eventos passam a ser só o início e o fim de alerta.
   - **Decisões técnicas:** "dois modos (totem e obra)" vira "cada câmera configurada com os EPIs que verifica".
   - **Etapas:** 1 retreino (em andamento); 2 verificação contínua (mosaico, alerta, "ciente"); 3 envio ao portal (continua sendo o primeiro a sair se o prazo apertar).
   - **Fora do escopo:** entram liberação de acesso/totem, verificação da posição do EPI e drone.

   **Why to change:** é a referência oficial das próximas Fases 1. Se ficar desatualizado, os próximos planos partem do escopo antigo.

7. **What to change:** `docs/arquitetura.excalidraw:1388-1389` e `:2530-2531` (`LIBERADO / BLOQUEADO`), `:1636-1637` (`foto se BLOQUEADO`) e `:2345-2346` (texto "EM PALAVRAS SIMPLES": "quem chega na entrada", "LIBERADO/BLOQUEADO", "quem foi barrado") - trocar pelos termos novos. Depois, reexportar `docs/arquitetura.png`.
   **Why to change:** o diagrama aparece no README e ainda descreve uma catraca.

## Riscos

- **PNG do diagrama:** reexportar o `docs/arquitetura.png` exige abrir o `.excalidraw` no excalidraw.com e exportar à mão. Eu edito o `.excalidraw`; a exportação do PNG fica com você. Sem ela, o README continua mostrando o diagrama antigo.
- **Webcam no mosaico (decisão a confirmar):** no item 6 eu assumi que a webcam de perto também entra no mosaico, com alerta e "ciente", como as câmeras de obra. Se a webcam de perto tiver outro uso, o escopo precisa dizer qual.
- **Diagrama já desatualizado em outros pontos** ("15 imagens", não mostra o segundo modelo). Este plano não mexe nisso, só no que fala de liberar e barrar.

## What all this shit means

O MIRA deixa de ser uma "catraca" e vira um "fiscal". Ele não diz mais "pode entrar" ou "não pode". Ele diz se a pessoa está com o equipamento (**CONFORME**) ou se falta algo (**NÃO CONFORME**, e o quê).

A faixa colorida na parte de baixo da tela fica mais ou menos com metade da altura. As letras ficam menores, e o resultado e o motivo aparecem na mesma linha. Assim a faixa tapa menos a imagem, o que importa porque numa câmera de obra as pessoas costumam aparecer justamente embaixo.

As mensagens "fique parado de frente para a câmera" e "posicione-se" saem. Elas faziam sentido quando alguém parava na frente do totem. Numa câmera no alto de uma obra, ninguém vai ler e obedecer. No lugar entram mensagens que só descrevem o que está acontecendo: "analisando a imagem" e "nenhuma pessoa na imagem".

O resto é atualizar os papéis: o manual do projeto, o documento que define o que vamos construir e o desenho que explica o sistema. Hoje todos ainda falam em entrada, catraca e "barrado". O documento de escopo é o mais importante, porque é dele que saem os próximos planos.

Dois pontos dependem de você:
- **O desenho:** depois que eu corrigir o texto dele, você precisa abrir o desenho no site do Excalidraw e salvar a imagem de novo. Eu não consigo gerar essa imagem daqui.
- **A webcam de perto:** eu supus que ela também vai aparecer na tela de monitoramento junto com as câmeras da obra, apitando quando alguém estiver sem EPI. Se a ideia for outra, me diga.
