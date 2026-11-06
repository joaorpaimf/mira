# Escopo do MVP — CV do MIRA

Decidido em 03–04/10/2026 e revisto em 09/10/2026 (saíram o totem e a liberação de acesso). Referência para os planos (Fase 1) de cada etapa.

## Contexto

- O MIRA é um serviço de verificação de EPI por assinatura: **cv** (este repositório) + **portal** (em construção, fora daqui) + **bot de WhatsApp** (pronto, ligado só ao portal).
- Meta: construir funcionando, testar em situação real e **gravar** para a apresentação, prevista para ~18/10/2026.
- A cv **verifica se o EPI está sendo usado**; não libera nem bloqueia acesso. "Usado" quer dizer que o EPI aparece na pessoa; a posição (capacete na mão, óculos na testa) não é verificada.
- Dois tipos de câmera:
  - **Perto** (webcam): capacete, colete, luvas e óculos (com `--modelo-maos`).
  - **Longe** (CFTV, ex. Intelbras Mibo): capacete e colete (luvas e óculos ficam pequenos demais de longe).

## Verificação contínua

- Notebook como servidor local, com as câmeras de perto e de longe.
- Sem identificação: eventos anônimos com foto.
- Interface (30/10/2026): **janela de abertura** (`MIRA (clique aqui).bat`) para escolher a câmera e os EPIs; o vídeo abre na janela do MIRA, uma câmera por vez. **Sem mosaico** e sem página web.
- Alerta:
  - Infração confirmada → câmera com **borda vermelha** e **um bipe** no início.
  - Botão **"ciente"**, no monitor local ou no portal; o primeiro clique vale para os dois.
  - Depois do "ciente", se a infração continuar por **5 min**, dispara de novo.
  - Quando a cena **normaliza**, o alerta **fecha sozinho**. Valor assumido, a validar: nenhuma pessoa sem EPI por 10 s seguidos.

## Ligação cv → portal

Contrato (etapa 3, feita em 04/11/2026):
- O portal é Next.js + Supabase (repositório `mira-portal`). A cv chama a função do banco direto pela API do Supabase: `POST <url>/rest/v1/rpc/registrar_evento`, cabeçalho `apikey: <chave publishable>`, corpo JSON `{"chave", "id_local", "data_hora", "status", "faltando", "pessoas"}`.
  - `chave`: chave da **câmera** do portal (não da instalação), gerada no SQL Editor com `nova_chave_camera`. O banco guarda só o sha256. Chave errada → HTTP 403.
  - `id_local`: uuid gerado na cv; o reenvio do mesmo evento não duplica.
  - `data_hora`: ISO 8601 com fuso (hora do notebook). `status`: `OK` ou `NAO_CONFORME`. `faltando`: lista com os nomes do `EPIS`.
  - `pessoas` (05/11/2026, `0008_pessoas.sql`): nomes reconhecidos pelo rosto entre quem estava sem EPI (pasta de `rostos/`), confirmados 3 vezes na janela; lista vazia sem ninguém reconhecido. Só o nome sai do notebook. Sem o campo (fila de antes), o banco grava a lista vazia.
- Arquivo de vídeo não é câmera (04/11/2026): vai para a seção Vídeos do portal. `POST <url>/rest/v1/rpc/registrar_video`, corpo `{"chave", "video": {"id_local", "nome_arquivo", "analisado_em", "epis"}, "evento": {"id_local", "momento_s", "status", "faltando", "pessoas"}}`.
  - `chave`: chave de vídeo da **empresa** (`chave_video` no `portal.json`), gerada com `nova_chave_video`. Nunca cai no `cameras` nem no `"padrao"`.
  - Sem `evento`, só registra o vídeo: o MIRA manda assim ao abrir, para o vídeo aparecer mesmo sem nenhum evento. `video.id_local` é um por análise; `nome_arquivo` vai sem a pasta.
  - `momento_s`: segundos desde o início do vídeo, no quadro em que o status foi confirmado.
  - Vídeo de até 1 minuto analisado até o fim: o vídeo com as marcações sobe para o Storage do Supabase, `POST <url>/storage/v1/object/videos/<video.id_local>/video.mp4` (corpo binário, `Content-Type: video/mp4`, `x-upsert: false`, cabeçalho `apikey`), depois do registro do vídeo. O Storage só aceita o caminho de um vídeo já registrado e uma vez só. O portal mostra o botão "Baixar vídeo".
- Foto do NÃO CONFORME (06/11/2026, `0009_fotos.sql`): só de câmera e só com `"enviar_fotos": true` no `portal.json`. `POST <url>/storage/v1/object/fotos/<evento.id_local>.jpg` (corpo JPEG, no máximo 1280 px de largura, `Content-Type: image/jpeg`, `x-upsert: false`, cabeçalho `apikey`), depois do evento. O Storage só aceita a foto de um evento NÃO CONFORME já registrado, de empresa com `empresas.envia_fotos = true`, e uma vez só. Recusa 4xx tira só a foto da fila.
- Sinal das câmeras (06/11/2026, `0010_sinal.sql`): `POST <url>/rest/v1/rpc/registrar_sinal`, corpo `{"chave"}` (chave da câmera), a cada 60 s, fora da fila, só se chegou quadro da câmera nos últimos 10 s. Grava `cameras.ultimo_sinal` com a hora do banco. Falha de rede é ignorada; recusa 4xx para só os sinais. Arquivo de vídeo não manda.
- Prazo dos arquivos (06/11/2026): foto e arquivo de vídeo ficam 7 dias, no portal (`0012_limpeza.sql` + `/api/limpeza`, Vercel Cron diária) e no notebook (`limpar_arquivos_antigos`). Os registros (eventos, vídeos, eventos do vídeo) ficam sem prazo.
- Eventos: por enquanto os mesmos do CSV (cada mudança de status confirmado). Início e fim de alerta entram com a etapa 2.
- Sem internet: fila local (`registros/fila_portal.jsonl`), reenvia a cada 30 s e na próxima abertura.
- Sem `portal.json`: só o arquivo local, como antes.

## Decisões técnicas

- **Um programa só**, com cada câmera configurada com os EPIs que verifica (marcados na janela de abertura ou passados com `--epis`); o detector, a avaliação, o registro e o envio são compartilhados.
- Detector: **YOLO26 (Ultralytics) por enquanto**.
- Luvas e óculos: **segundo modelo** (`mira_maos.pt`) treinado só com o **SH17**; o modelo atual de capacete e colete não muda. Não se juntam os datasets porque cada um não anota as classes do outro. Luva conta como faltando se não aparece luva ou se aparece mão sem luva; óculos, se não aparecem óculos na pessoa.
- Cinturão (23/10/2026): **terceiro modelo** (`mira_cinturao.pt`), treinado com o dataset harness do DikshasRoom (Roboflow Universe, CC BY 4.0) e ligado por `--modelo-cinturao`, independente de `--modelo-maos`. Falta se não aparece cinturão ou se aparece "sem cinturão" na pessoa. Só para câmeras que filmam trabalho em altura: o MIRA não sabe se a pessoa está no alto.
- O retreino roda no Google Colab, executado pelo usuário; o resultado volta como `mira_ppe.pt` (capacete e colete), `mira_maos.pt` (luvas e óculos) ou `mira_cinturao.pt` (cinturão).

## Etapas (cada uma com sua Fase 1)

1. Retreino com luvas e óculos (em andamento).
2. Verificação contínua: alerta e "ciente".
3. Envio ao portal com fila local.

Se o prazo apertar, sai primeiro o envio ao portal (fica só o arquivo local). O retreino e a verificação contínua não saem.

## Fora do escopo agora

- Bot de WhatsApp.
- Liberação de acesso (totem com login, LIBERADO/BLOQUEADO).
- Verificação da posição do EPI (capacete na mão, óculos na testa, colete aberto).
- Drone.
- Troca do detector por alternativa de licença permissiva e o documento comparando licenças (YOLO26 é AGPL-3.0; o SH17 é CC BY-NC-SA 4.0, não comercial). Fica para depois da apresentação.
- Identificação de operários.
