# Fase 1 — Baixar pelo portal o vídeo analisado (até 1 minuto)

Vale para os dois repositórios. A mesma cópia fica em `mira-mvp/.claude/plans/baixar-video.md`.

Pedido (04/11/2026): "adicionar uma opção de baixar vídeo se ele for menor ou igual a um minuto".

Contexto verificado:
- Hoje o MIRA não grava vídeo nenhum (só `cv2.imwrite` da foto do NÃO CONFORME e da tecla S). O vídeo com as marcações só existe na tela.
- O OpenCV do `venv` grava MP4 em H.264 com o código `avc1` (testado em 04/11/2026: o `ffprobe` mostra `h264`, perfil Constrained Baseline). É o formato que o navegador e o player do Windows tocam. O `mp4v` também funciona, mas o navegador não toca.
- O portal guarda tudo no banco do Supabase. Arquivo não cabe bem no banco; o lugar certo é o Storage do Supabase (no plano gratuito: 1 GB no total e até 50 MB por arquivo).

## Decisões deste plano (mudar aqui antes de aprovar, se quiser outra coisa)

- **Qual vídeo:** o vídeo **com as marcações do MIRA** (caixas e faixa de CONFORME/NÃO CONFORME), do jeito que aparece na tela. Não é o arquivo original.
- **Onde baixar:** no portal, na seção **Vídeos**, um botão **"Baixar vídeo"** no detalhe do vídeo.
- **Quando sobe:** só vídeo de **até 60 s** (pela duração do arquivo) e **analisado até o fim**. Se o MIRA for fechado no meio, só os registros sobem, como hoje.
- **Cópia local:** o vídeo marcado também fica no notebook, em `registros/videos/`.

## Mudanças no `mira-portal`

1. **What to change:** `supabase/migrations/0005_arquivo_video.sql` (novo) - criar o bucket privado `videos` (limite de 50 MB, só `video/mp4`); função `video_aceita_arquivo(caminho)` (`security definer`, só `anon`), que diz se o caminho é `<id_local de um vídeo existente>/video.mp4`; política de **insert** no `storage.objects` para `anon` só quando essa função aceita (sem update nem delete, então o arquivo não pode ser trocado depois); política de **select** para `authenticated` só nos arquivos de vídeos da própria empresa; `resumo_videos` passa a devolver `tem_arquivo`.
   **Why to change:** o arquivo entra pelo mesmo caminho do resto: só quem tem o `id_local` do vídeo (um uuid aleatório que só o MIRA conhece, criado por `registrar_video` com a chave de vídeo) consegue subir, e só uma vez. A leitura segue a mesma separação por empresa das tabelas.

2. **What to change:** `app/(portal)/videos/page.tsx:88` (cartão do detalhe) - quando `tem_arquivo`, gerar no servidor um link assinado de 10 min (`createSignedUrl` com `download` = nome do arquivo) e mostrar o botão "Baixar vídeo"; sem arquivo, uma linha dizendo que só vídeos de até 1 minuto analisados até o fim ficam disponíveis.
   **Why to change:** é a opção pedida. O link assinado faz o download sem deixar o bucket público, e só é gerado para quem já passou pela RLS.

3. **What to change:** `README.md` (seção 1: rodar a `0005`; seção Vídeos: quando o botão aparece, limite de 1 minuto e espaço do plano gratuito) e `CLAUDE.md` (Storage, políticas, `tem_arquivo`).
   **Why to change:** passos manuais e uma regra de segurança que uma sessão futura não pode afrouxar.

## Mudanças no `mira-mvp`

4. **What to change:** `mira_webcam.py` (`main`, perto de `:778` e do loop em `:804-830`) - no arquivo de vídeo com `chave_video` e duração de até 60 s (`CAP_PROP_FRAME_COUNT` / `CAP_PROP_FPS`), abrir um `cv2.VideoWriter` (`avc1`; se não abrir, `mp4v`) em `registros/videos/<id_local>.mp4`, com o FPS e o tamanho do original, e gravar cada quadro depois do `desenhar_painel` (`:824`). No fim do arquivo (`:804`), fechar e mandar o envio do arquivo para a fila. Com Q no meio, fechar sem enviar.
   **Why to change:** é o vídeo com as marcações, quadro a quadro, com a mesma duração do original.

5. **What to change:** `mira_webcam.py:275` (`EnvioPortal`) - novo tipo de item na fila, `arquivo_video` (caminho local + `id_local` do vídeo), enviado com `POST <url>/storage/v1/object/videos/<id_local>/video.mp4` (corpo binário, `Content-Type: video/mp4`). Resposta "já existe" conta como enviado. Fica atrás do registro do vídeo na fila, que é o que o Storage precisa para aceitar.
   **Why to change:** o arquivo ganha o mesmo comportamento sem internet do resto (tenta de novo a cada 30 s e na próxima abertura) e não duplica.

6. **What to change:** `README.md` (seção 5.1), `CLAUDE.md` (`EnvioPortal` e a gravação) e `docs/escopo-mvp.md` (contrato: o envio do arquivo).
   **Why to change:** documentar o arquivo novo em `registros/videos/` e o contrato com o Storage.

7. **What to change:** `docs/arquitetura.excalidraw` - acrescentar "vídeo de até 1 min" na seta do envio e "baixar vídeo" na caixa do site.
   **Why to change:** o diagrama acompanha as mudanças.

## Fora deste plano

- Vídeo de mais de 1 minuto, mesmo cortado.
- Assistir o vídeo dentro do portal (só baixar).
- Apagar o vídeo pelo portal, ou apagar sozinho depois de um tempo.
- Subir o vídeo original, sem as marcações.

## Riscos

- **Espaço:** o plano gratuito tem 1 GB de Storage. Um vídeo de 1 minuto em 848x480 dá alguns MB, então cabem algumas centenas. Não há limpeza automática.
- **Codec em outro computador:** o H.264 saiu neste notebook. Em outro, se o `avc1` não abrir, o MIRA grava em `mp4v`: baixa e toca no player do Windows ou no VLC, mas talvez não no navegador.
- **Arquivo grande na fila:** sem internet, o vídeo fica no notebook e sobe depois, junto com o resto. Uma recusa do Storage (4xx) para a fila inteira, como já acontece com os registros.
- **Quem tem o `id_local`:** usuários do portal da própria empresa conseguem ler o `id_local` dos vídeos dela e, em tese, subir um arquivo num vídeo que ainda não tem arquivo. Não afeta outras empresas e não troca arquivo que já existe.
- **Passos manuais:** a `0005` roda no SQL Editor, pelas suas mãos.

## What all this shit means

Hoje o MIRA mostra o vídeo com os quadradinhos e o aviso de CONFORME/NÃO CONFORME, mas não guarda nada disso: quando a janela fecha, some. A mudança faz o MIRA **gravar esse vídeo marcado** enquanto analisa, mas só quando o vídeo original tem **até 1 minuto**. Se ele chegar ao fim, o vídeo marcado vai para o portal junto com a linha do tempo, e uma cópia fica no notebook.

No portal, ao abrir um vídeo na seção Vídeos, aparece um botão **"Baixar vídeo"**. Ele baixa o arquivo pronto para mostrar a alguém ou colocar numa apresentação. Vídeos maiores que 1 minuto, ou que foram interrompidos no meio, continuam aparecendo só com a linha do tempo.

O vídeo fica guardado num "cofre" do Supabase que não é público. Só quem está logado na empresa dona do vídeo consegue baixar, e o link de download vale por 10 minutos (depois, é só recarregar a página). Do lado do MIRA, só ele consegue colocar o vídeo no cofre, uma vez só, e o arquivo não pode ser trocado depois.

Pontos de atenção:
- **Espaço.** O plano gratuito do Supabase tem 1 GB, o que dá umas centenas de vídeos de 1 minuto. Não apago nada sozinho.
- **Outro computador.** Neste notebook o vídeo sai no formato que qualquer navegador abre. Em outro computador pode sair num formato que abre no player do Windows ou no VLC, mas talvez não no navegador.
- **Sem internet.** O vídeo espera no notebook e sobe quando a conexão voltar, como os registros.
