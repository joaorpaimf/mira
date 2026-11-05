# Fase 1 — Seção "Vídeos" no portal

Vale para os dois repositórios. A mesma cópia fica em `mira-mvp/.claude/plans/secao-videos.md`.

Decidido com o usuário em 04/11/2026:
- Vídeo não é câmera. Os vídeos analisados pelo MIRA aparecem numa seção própria do portal, **Vídeos**.
- A seção mostra uma **lista** (nome do arquivo, quando foi analisado, EPIs cobrados, registros, NÃO CONFORME e conformidade) e, clicando num vídeo, o **detalhe** com os eventos e o **momento no vídeo** (ex.: 00:42).
- Os vídeos **não entram** em Visão geral, Registros nem Câmeras.
- A chave de vídeo é por empresa (a empresa do usuário no portal é a **MIRA**).

Contexto verificado:
- Hoje o arquivo de vídeo é a fonte `"video"` do `cameras` do `portal.json` (`mira_webcam.py:741`), e cairia no `"padrao"` se ele existisse. As telas do portal leem só `eventos` e `cameras`.
- Arquivo de vídeo roda quadro a quadro na thread principal (`mira_webcam.py:773`), então a posição no vídeo (`CAP_PROP_POS_MSEC`) é conhecida quando o status muda.

## Mudanças no `mira-portal`

1. **What to change:** `supabase/migrations/0004_videos.sql` (novo) - tabelas `videos` (`id`, `empresa_id`, `id_local` único, `nome_arquivo`, `analisado_em`, `epis`) e `eventos_video` (`id`, `video_id`, `id_local` único, `momento_s`, `status`, `faltando`, com as mesmas checagens de `eventos`); RLS só de leitura pela `minha_empresa()`; coluna `empresas.chave_video_hash`; função `registrar_video(chave, video, evento)` (`security definer`, só `anon`): acha a empresa pelo sha256 da chave, cria o vídeo se ainda não existe (pelo `id_local`, recusando se ele for de outra empresa) e, se vier evento, grava com `on conflict (id_local) do nothing`; função `nova_chave_video(empresa_id)` (só SQL Editor), igual à `nova_chave_camera`; função `resumo_videos()` (`security invoker`) com registros e NÃO CONFORME por vídeo.
   **Why to change:** vídeo fica em tabelas próprias, então as telas atuais e as somas da Visão geral não mudam e não podem misturar vídeo com câmera. Uma chamada só cria o vídeo e grava o evento, e o reenvio da fila não duplica nem um nem outro. A soma no banco segue o padrão da `0002` (sem esbarrar no limite de 1.000 linhas).

2. **What to change:** `app/(portal)/videos/page.tsx` (novo) - cabeçalho "Vídeos"; cartão com a tabela de vídeos (mais recentes primeiro, até 100; nome do arquivo como link para `?video=<id>`); com `?video=<id>`, um cartão "Eventos do vídeo" com Momento (`mm:ss`), Status (`Selo`) e Faltando, em ordem de momento. Tudo dentro de `<Suspense>`, com as peças do `comum.tsx`.
   **Why to change:** é a tela pedida. O filtro pela URL segue o padrão da tela Registros.

3. **What to change:** `app/(portal)/menu-lateral.tsx:7-11` - novo item "Vídeos" (ícone `Film` do `lucide-react`) depois de Câmeras.
   **Why to change:** é o caminho até a tela nova.

4. **What to change:** `app/(portal)/comum.tsx` - função `momentoNoVideo(segundos)` → `mm:ss` (ou `h:mm:ss` acima de uma hora).
   **Why to change:** o formato do momento fica junto dos outros formatos de data e hora.

5. **What to change:** `README.md` (seção 1: rodar a `0004`; seção 5: gerar a chave de vídeo com `nova_chave_video` e colocá-la no `portal.json`) e `CLAUDE.md` (Arquitetura: tela Vídeos, tabelas `videos`/`eventos_video`, `registrar_video`, e que vídeo nunca entra nas somas de câmera).
   **Why to change:** a ligação depende de passos à mão no Supabase, e uma sessão futura precisa saber que a separação é de propósito.

## Mudanças no `mira-mvp`

6. **What to change:** `mira_webcam.py:283` (`EnvioPortal`) - modo vídeo: recebe o nome do arquivo e os EPIs cobrados; ao abrir, põe na fila o registro do vídeo (com um `id_local` do vídeo e a hora de início); cada evento vai com o momento no vídeo; o envio usa `registrar_video` com a `chave_video` do `portal.json`. Os itens da fila ganham `tipo` (`camera` ou `video`); item antigo sem `tipo` conta como câmera.
   **Why to change:** o vídeo aparece no portal mesmo sem nenhum evento (ninguém na imagem), e a mesma fila serve para os dois tipos, com o mesmo comportamento sem internet.

7. **What to change:** `mira_webcam.py:252` (`Registro.salvar`) e `main()` (`mira_webcam.py:739-743` e o loop em `:773`) - no arquivo de vídeo, antes de cada `processar`, guardar a posição do quadro (`CAP_PROP_POS_MSEC`) no `Registro`, que a repassa no evento; arquivo de vídeo nunca usa o `cameras` (nem o `"padrao"`): sem `chave_video`, só grava o CSV.
   **Why to change:** é o que dá o "00:42" do detalhe. E garante a decisão de que vídeo não cai em câmera, mesmo com `"padrao"` configurado.

8. **What to change:** `portal.exemplo.json` (trocar `"video"` dentro de `cameras` por `"chave_video"` no nível de cima), `README.md` (seção 5.1), `CLAUDE.md` (item `EnvioPortal`) e `docs/escopo-mvp.md` (contrato: `registrar_video` e seus campos).
   **Why to change:** a documentação hoje manda pôr o vídeo como câmera, que é o contrário do decidido.

9. **What to change:** `docs/arquitetura.excalidraw` - na caixa "Site do cliente", acrescentar "Vídeos"; no quadro do passo 7, dizer que vídeo vai para a seção Vídeos.
   **Why to change:** o diagrama acompanha as mudanças.

## Fora deste plano

- Foto dos NÃO CONFORME do vídeo e o próprio vídeo no portal (só os eventos sobem).
- Apagar vídeo pelo portal.
- Duração do vídeo e "análise concluída / interrompida".
- Tirar o `"padrao"` do `portal.json` (continua valendo para webcam e RTSP).

## Riscos

- **Momento atrasado:** o status só é confirmado depois de 45 quadros (~1,5 s), então o momento mostrado é o da confirmação, um pouco depois de a cena começar.
- **Mesmo vídeo duas vezes:** rodar o mesmo arquivo de novo cria outra linha na lista (é outra análise), com o mesmo nome de arquivo e outra hora.
- **Nome do arquivo:** sobe só o nome (`obra.mp4`), não a pasta, para não expor o caminho do notebook.
- **Passos manuais:** a `0004` e a chave de vídeo rodam no SQL Editor, pelas suas mãos.
- **Diagrama:** o PNG precisa ser exportado de novo.

## What all this shit means

Hoje o portal só sabe o que é "câmera". A mudança cria uma gaveta nova, **Vídeos**, separada de tudo o que já existe. Quando você roda um vídeo no MIRA, ele aparece nessa gaveta com o nome do arquivo e a hora em que foi analisado. Clicando nele, você vê a linha do tempo: "aos 0:42, alguém sem capacete; aos 1:10, voltou a ficar tudo certo".

Os vídeos não se misturam com as câmeras. Os números da Visão geral, a lista de Registros e a tela Câmeras continuam mostrando só o que as câmeras de verdade viram, então um vídeo de teste não estraga a conformidade do dia.

Para o portal saber de qual empresa é o vídeo, a empresa ganha uma **senha de vídeos**, separada das senhas das câmeras. Ela fica no mesmo arquivo de configuração do MIRA. Sem essa senha, o vídeo continua sendo anotado só no notebook, como hoje. E mesmo que alguém configure a opção "qualquer outra câmera", o vídeo nunca vai parar numa câmera.

Três detalhes:
- O momento mostrado é o de quando o MIRA **teve certeza**, cerca de um segundo e meio depois de a cena começar, porque ele espera um pouco para não piscar.
- Rodar o mesmo vídeo duas vezes gera duas análises na lista.
- O vídeo e as fotos continuam no notebook: para o portal só vai a linha do tempo.

Como da outra vez, você vai rodar um comando no Supabase e gerar a senha de vídeos. Depois, eu rodo um vídeo e confiro se ele aparece na seção nova.
