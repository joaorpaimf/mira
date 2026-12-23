# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Visão geral

MIRA (Modelo de Inspeção e Resposta Autônoma) é um MVP (evoluído da POC `mira-poc`) que verifica EPI (capacete, colete, luvas, óculos e cinturão, escolhidos por câmera) em câmeras de CFTV e no drone e mostra CONFORME/NÃO CONFORME. A webcam fica só para demonstração. Código, comentários, nomes de variáveis e textos da interface estão em português — manter assim. Os comentários do `mira_webcam.py` são escritos sem acento (ASCII); o README e o notebook usam acentos.

## Comandos

Ambiente Windows, Git Bash (`source venv/Scripts/activate`):

```
python mira_webcam.py                      # webcam 0
python mira_webcam.py --camera 1           # outra webcam
python mira_webcam.py --fonte video.mp4    # arquivo ou rtsp://... (CFTV)
python mira_webcam.py --conf 0.5 --imgsz 480 --janela 45 --modelo mira_ppe.pt
python mira_webcam.py --conf-epi 0.6       # confiança mínima só de capacete e colete (padrão 0.5)
python mira_webcam.py --modelo-maos mira_maos.pt   # também luvas e óculos (2º modelo)
python mira_webcam.py --modelo-cinturao mira_cinturao.pt   # também cinturão (3º modelo), só em câmera de trabalho em altura
python mira_webcam.py --epis capacete,colete,cinturao   # escolhe os EPIs cobrados (carrega só os modelos necessários)
python mira_webcam.py --qrcode             # cartão com o QR code do site no canto do vídeo (só na tela)
python mira_webcam.py --sem-porcentagem    # caixas dos EPIs só com o nome, sem a porcentagem da IA
python mira_webcam.py --girar direita      # câmera de lado para TV em pé (direita = horário; ou esquerda); não com --drone
python mira_interface.py                   # janela de abertura (o "MIRA (clique aqui).bat" abre ela com duplo clique)
python mira_webcam.py --drone              # DJI Neo via MediaMTX (bash drone/iniciar_servidor.sh); ver docs/drone-neo.md
```

Na janela do vídeo: `Q` sai, `S` salva foto em `registros/`, `F` alterna tela cheia (abre em tela cheia), `A` marca a área de verificação (cliques nos cantos, Enter conclui ou apaga com menos de 3 cantos, Esc cancela; não no drone). Não há testes, lint nem build. `--fonte video.mp4` é a forma de testar sem câmera.

## Arquitetura

Três partes. O treino e a execução são ligados pelos arquivos de pesos `mira_ppe.pt`, `mira_maos.pt` e `mira_cinturao.pt` (versionados no repo; o `mira_cinturao.pt` entra depois do primeiro treino no Colab):

1. **Treino** — notebooks que rodam no Google Colab (GPU T4), treinam YOLO26n (Ultralytics, 50 épocas, 640px) e baixam o `best.pt`:
   - `MIRA_treino_colab.ipynb` → `mira_ppe.pt`: dataset Construction Site Safety (Roboflow, CC BY 4.0), ids originais remapeados para 5 classes (`MAPA = {0: 0, 2: 1, 7: 2, 4: 3, 5: 4}`).
   - `MIRA_treino_maos_colab.ipynb` → `mira_maos.pt`: dataset SH17 (Kaggle via `kagglehub`, **CC BY-NC-SA 4.0, não comercial**), 4 classes (`MAPA = {9: 0, 11: 1, 8: 2, 3: 3}`), fotos reduzidas para no máximo 1280px antes do treino. É um modelo separado porque cada dataset não anota as classes do outro (misturar ensinaria que elas são fundo).
   - `MIRA_treino_cinturao_colab.ipynb` → `mira_cinturao.pt`: dataset harness do DikshasRoom (Roboflow Universe `dikshasroom/harness-iesi6` versão 1, **CC BY 4.0**, baixado pela API com `ROBOFLOW_API_KEY` dos Secrets do Colab), 2 classes. As classes são mapeadas **pelo nome** (`POR_NOME = {"harness": 0, "Harness": 0, "No_Harness": 1, "no-harness": 1}`), porque o dataset tem nomes repetidos e a ordem no export não é garantida. Usa as divisões de treino/validação/teste do próprio dataset; antes do treino mostra recortes de cada classe para conferência.

2. **Execução** — `mira_webcam.py`, script único:
   - `abrir_fonte()`: OpenCV; no Windows usa `CAP_DSHOW` para webcam (abre mais rápido), 848x480 (16:9, preenche a tela cheia) a 30 FPS. Não voltar para 1280x720: no DirectShow essa resolução só sai em YUY2 a 10 FPS (MJPG é ignorado).
   - `carregar_modelo()`: se `--modelo` é `.pt`, exporta uma vez para `<nome>_openvino_model/` (fora do git) e usa essa pasta; reexporta se o `imgsz` do `metadata.yaml` for diferente de `--imgsz`. No CPU o OpenVINO faz a inferência em ~20 ms, contra ~95 ms do PyTorch. `aquecer()` roda a 1ª inferência (que compila o modelo e leva ~10 s) antes de abrir a câmera.
   - Webcam/RTSP: `InferenciaEmThread` roda o `Verificador` numa thread, sempre no frame mais recente. O loop principal lê, desenha o último resultado e exibe na velocidade da câmera. Arquivo de vídeo (`os.path.isfile`) roda sequencial, frame a frame. O painel mostra `FPS | IA`.
   - `Verificador.processar()`: `modelo.predict()` → lista de `(classe, conf, caixa_xyxy)`; descarta as classes dos EPIs fora de `exigidos` (ficam `PESSOA` e `ROSTO`), para não desenhar nem avaliar o que não é cobrado, e `CAPACETE`/`COLETE` abaixo de `--conf-epi` (0,5; o `predict` continua com `--conf` 0,35, para não perder pessoa nem as classes negativas); depois avaliação e estabilização abaixo.
   - `avaliar_frame()`: só verifica os EPIs em `exigidos` (nomes de `EPIS`). Cada EPI vai para **uma pessoa só** (`dono_do_epi()`): entre as que contêm o centro dele (folga de 10%, `dentro()`), a de menor distância horizontal ao centro dividida pela largura; empate fica com a caixa menor. Fora do drone, capacete/sem_capacete e colete/sem_colete também precisam estar na faixa de altura (`FAIXA_ALTURA`: capacete nos 40% de cima, colete entre 15% e 85%); no drone (vista de cima) não há faixa. É o que evita o EPI de uma pessoa dar verde à vizinha em multidão. Se nenhuma `pessoa` for detectada mas houver EPIs, trata o frame inteiro como uma pessoa (caso da câmera de perto, com a pessoa muito próxima). Retorna `OK`, `NAO_CONFORME` ou `SEM_PESSOA`.
   - Área de verificação (07/11/2026, pensada para o estande e para CFTV que pega rua): `Verificador.area` (pontos em fração da imagem, ou None) vira polígono em pixels e vai como `area` para `avaliar_frame`. Só conta a pessoa com os pés (meio da base da caixa, `pes_na_area()`) dentro; quem está fora volta com `ok = None` (caixa cinza "pessoa", sem registro nem rosto: o código usa `ok is False`, não `not ok`). Os EPIs continuam divididos entre **todas** as pessoas, para o de quem está fora não ir para quem está dentro, e os que não são de ninguém na área voltam em `ocultar` e não são desenhados. Com área, o "frame inteiro como uma pessoa" fica desligado e ninguém dentro = `SEM_PESSOA`. O `main` marca com a tecla A e o mouse (`ENCAIXE` guarda a escala e as faixas do `encaixar_na_tela` para levar o clique ao quadro) e troca por `trocar_area()`, que zera o histórico no próximo `processar` (na thread de inferência, para não mexer no `deque` no meio de uma inferência). Salva em `areas.json` (`{fonte: [[x, y], ...]}`, fora do git, pode ter RTSP com senha). Sem área no drone.
   - TV em pé (10/11/2026, plano `tv-em-pe.md`, para o estande): com `--girar direita|esquerda` (`GIRO`, `cv2.rotate`) o `main` gira o quadro logo depois do `cap.read()`, antes de tudo, então o modelo, as fotos (inclusive as do portal), a tecla S, o vídeo marcado e o clique da área já usam o quadro em pé; o Windows põe a TV em Retrato. Não vale com `--drone` (`ap.error`). Quadro em pé (altura maior que a largura, girado ou não): `desenhar_painel` faz a barra de baixo com 64 px e duas linhas (`barra_de_baixo`), com a letra do detalhe diminuindo até 0,45 para caber, e encosta o FPS na direita; o QR code mede 25% da largura. `aguardar_fonte(em_pe=True)` faz a tela de espera em pé, e `abrir_gravador(girado=True)` troca largura e altura (com o tamanho errado o `VideoWriter` descarta os quadros sem avisar). A área da câmera girada fica no `areas.json` como `"<fonte> girada para a <lado>"`, separada da mesma câmera sem girar.
   - Estabilização: `deque` com os últimos `--janela` frames; o status confirmado só muda quando o histórico está cheio e ≥70% dos frames concordam. A janela conta frames *inferidos*; o padrão 45 ≈ 1,5 s a 30 FPS. O painel mostra `VERIFICANDO` enquanto há detecção mas nada confirmado.
   - `Registro`: a cada mudança de status confirmado (exceto `SEM_PESSOA`) grava linha em `registros/verificacoes.csv` (`data_hora, status, faltando, foto, pessoas`; CSV com o cabeçalho antigo de 4 colunas é reescrito com `pessoas` vazio ao abrir) e, se `NAO_CONFORME`, salva foto em `registros/fotos/`. Depois entrega o mesmo evento ao `EnvioPortal`, se houver.
   - `limpar_arquivos_antigos()` (06/11/2026, LGPD e disco): thread `_limpeza_periodica`, iniciada no `main` com ou sem portal, roda ao abrir e a cada `LIMPEZA_S` (6 h) e apaga de `registros/{fotos,videos}` e `registros/drone/{fotos,videos}` os arquivos com mais de `DIAS_GUARDAR` (7) dias pela data de modificação. Pula os `caminho` que ainda estão no `fila_portal.jsonl` da pasta (envio pendente). Não toca em `verificacoes.csv`, nas fotos da tecla S (direto em `registros/`) nem em `rostos/`. O portal apaga as dele no mesmo prazo (`mira-portal`, `/api/limpeza`).
   - Reconhecimento facial (05/11/2026): `carregar_rostos()` lê `rostos/<Nome>/*` (fora do git; `ler_imagem()` usa `imdecode` porque o `imread` não abre caminho com acento no Windows), acha o maior rosto de cada foto com o YuNet e guarda a assinatura do SFace (`modelos_rosto/yunet.onnx` e `sface.onnx`, OpenCV Zoo, versionados; `cv2.FaceDetectorYN`/`FaceRecognizerSF`, sem dependência nova). Sem ninguém cadastrado, ou com `--drone`, fica `None` e nada muda. `Rostos.quem(frame, caixa)` devolve o nome mais parecido acima de `LIMIAR_ROSTO` (0,363) ou `None`. Leva de 160 a 260 ms por rosto no CPU, por isso roda em `RostosEmThread` (só o pedido mais recente; frame copiado porque o loop principal desenha por cima). `Verificador.processar` manda à thread só as caixas de quem está sem EPI e só em frame `NAO_CONFORME`, sem esperar; cada pessoa vira `(caixa, ok, faltando, nome)`, com o nome do último resultado da thread para a caixa mais sobreposta (IoU ≥ 0,3, resultado de até 1 s). Ao confirmar `NAO_CONFORME`, o evento leva os nomes vistos `MIN_VEZES_NOME` (3) vezes desde a hora do frame mais antigo da janela (`Verificador.horas`). O nome vai na caixa da pessoa e, sem caixa (frame inteiro), na faixa de baixo. Só o nome sai do notebook.
   - `EnvioPortal` (só com `portal.json`, lido por `carregar_portal()`): manda cada evento ao portal (`mira-portal`, Supabase) numa thread, com `urllib` (sem dependência nova). Fila em `<pasta>/fila_portal.jsonl`, com quatro tipos de item (`camera`, `video`, `arquivo_video` e `foto`). `camera` (item antigo sem `tipo` também): vai para `registrar_evento`; guarda a **fonte** (`"0"`, `"drone"` ou o RTSP), não a chave, e a chave sai do `cameras` do `portal.json` na hora do envio (com `"padrao"` de reserva). `video`: arquivo de vídeo **não é câmera** (decisão do usuário, 04/11/2026) e nunca usa `cameras` nem `"padrao"`; vai para `registrar_video` com a `chave_video`, primeiro registrando o vídeo (nome do arquivo sem a pasta, hora de início, EPIs) e depois cada evento com `momento_s`, que o `main` põe em `Registro.momento` a partir de `CAP_PROP_POS_MSEC` antes de cada `processar`. `arquivo_video`: vídeo de até `LIMITE_VIDEO_S` (60 s) com `chave_video` é gravado com as marcações por `abrir_gravador()` em `<pasta>/videos/<id_local>.mp4` (`avc1` = H.264, que toca no navegador; `mp4v` de reserva) e, só se o arquivo chegar ao fim (Q no meio não envia), sobe para o Storage do Supabase (`POST /storage/v1/object/videos/<id_local>/video.mp4`, `x-upsert: false`; "Duplicate" conta como enviado). Fica atrás do registro do vídeo na fila, porque a política do Storage só aceita caminho de vídeo já registrado. Com vídeo na fila, `finalizar()` espera até 60 s. Rede/5xx → tenta de novo a cada 30 s; 4xx → para até a próxima abertura, sem apagar a fila. `foto` (06/11/2026, só câmera, só com `"enviar_fotos": true` no `portal.json`): a foto do NÃO CONFORME (`Registro.salvar` passa o caminho a `enfileirar`) entra logo atrás do evento e sobe reduzida por `_ler_foto` (largura máxima `FOTO_LARGURA` 1280, JPEG 80) para `POST /storage/v1/object/fotos/<id_local do evento>.jpg`; "Duplicate" conta como enviado, e 4xx tira **só a foto** da fila (avisa uma vez), sem parar o resto, porque é o que acontece com empresa sem `envia_fotos` no portal. Sinal de vida (06/11/2026): para fonte de câmera, a thread `_sinais` chama `registrar_sinal` a cada `SINAL_S` (60 s), **fora da fila**, só se o `main` marcou quadro (`envio.ultimo_quadro`) nos últimos `QUADRO_RECENTE_S` (10 s); rede ignorada, 4xx para só os sinais. `id_local` (uuid) evita duplicar no reenvio. Contrato em `docs/escopo-mvp.md`.

3. **Janela de abertura** — `mira_interface.py` (Tkinter, aberto pelo `MIRA (clique aqui).bat` com `pythonw`): caixas para os EPIs e opções de câmera (webcam, vídeo, RTSP, drone pelo OBS, drone por RTMP) e, em "No vídeo", a caixa do QR code (`--qrcode`; `colar_qrcode()` cola `marca/mira-qrcode.png` numa cópia do quadro depois do `gravador.write`, então o vídeo marcado e as fotos saem sem ele), a caixa "Mostrar a porcentagem da IA" (marcada ao abrir; desmarcada manda `--sem-porcentagem`, e `desenhar_deteccoes(porcentagem=False)` escreve só o `NOME_TELA`, sem mudar a avaliação; a foto do NÃO CONFORME já é do quadro sem desenho) e a caixa "Câmera de lado (TV em pé)" com o lado para girar (`--girar`; com o drone escolhido, avisa e não inicia). O **Iniciar** roda `mira_webcam.py --epis ...` como outro processo, e o vídeo continua na janela do OpenCV. A janela mostra a última linha da saída como status e, se o código de saída não for 0, as últimas linhas num aviso; por isso falhas no `main` saem com código diferente de 0. Uma câmera por vez. A lista `EPIS` da janela repete os nomes do `EPIS` do script, para não importar o `mira_webcam.py` (lento) só para abrir.

### Contrato de classes

Os ids das classes são fixos e compartilhados entre cada notebook (`NOMES`) e o script:
- `mira_ppe.pt`: `CAPACETE, SEM_CAPACETE, COLETE, SEM_COLETE, PESSOA = 0..4`.
- `mira_maos.pt` (`luvas, maos, oculos, rosto` = 0..3 no notebook): no script viram `LUVAS, MAOS, OCULOS, ROSTO = 5..8`, porque `Verificador.detectar` soma `DESLOCAMENTO_MAOS = 5` às classes desse modelo.
- `mira_cinturao.pt` (`cinturao, sem_cinturao` = 0..1 no notebook): no script viram `CINTURAO, SEM_CINTURAO = 9..10` (`DESLOCAMENTO_CINTURAO = 9`).

Mudar classes no treino exige atualizar as constantes, `COR_CLASSE`, `NOME_TELA` e `EPIS` em `mira_webcam.py`. Um EPI novo também precisa entrar na lista `EPIS` do `mira_interface.py`, senão não aparece para ser escolhido.

Um EPI conta como faltando se a classe positiva não aparecer **ou** se a negativa (`sem_capacete`/`sem_colete`/`maos`/`sem_cinturao`) aparecer dentro da pessoa. Óculos não tem classe negativa: falta se `oculos` não aparecer. Os EPIs cobrados vêm de `--epis` (`capacete,colete,luvas,oculos,cinturao`, em qualquer combinação). Cada modelo extra só carrega se algum EPI dele for cobrado; o `mira_ppe.pt` carrega sempre, porque é ele que acha a pessoa. Sem `--epis` vale o comportamento antigo: capacete e colete, mais luvas e óculos com `--modelo-maos` e cinturão com `--modelo-cinturao`. Cada modelo a mais soma ~25 ms por frame no CPU. `rosto` não é desenhado e serve para o caso "pessoa muito perto" (conta como EPI em `avaliar_frame`).

## Observações

- `portal.json` (chave das câmeras do portal) fica fora do git; o formato está em `portal.exemplo.json`. Sem ele o MIRA só grava o CSV. `areas.json` (área de verificação por fonte) também fica fora do git.
- `rostos/` (fotos das pessoas cadastradas) fica fora do git: é dado pessoal sensível (LGPD, `docs/riscos.md` item 4). Os eventos levam `pessoas` para o portal, que exige a `0008_pessoas.sql` do `mira-portal` rodada antes; sem ela o portal recusa e a fila para.
- `marca/`: arquivos derivados do `MIRA-contexto-de-design.zip` da marca (o zip não fica no repo); como cada um foi gerado está em `marca/CLAUDE.md`. A janela de abertura usa a paleta da marca (tema ttk `clam`, porque o nativo ignora a cor dos botões). A barra de cima do vídeo usa o Azul Profundo, igual ao fundo do símbolo, para o quadrado dele sumir. As cores de status (verde, vermelho, amarelo, cinza) ficam fora da paleta de propósito, porque são alertas no vídeo.
- `docs/arquitetura.excalidraw` é o diagrama de arquitetura (fonte editável, abrir em excalidraw.com); `docs/arquitetura.png` é o export exibido no README — reexportar ao alterar o diagrama.
- Limitações conhecidas: modelo treinado com fotos de obra tiradas de longe, erra mais de perto; YOLO26/Ultralytics é AGPL-3.0 (uso comercial exige licença).

# Development Workflow (mandatory)

Any task that changes behavior follows the phases below, in order. Never merge
phases. Never start Fase 2 without my explicit approval of Fase 1. Never assume
approval on my behalf.

The approval string is literal. Only this advances to Fase 2:
- `Fase 1 aprovada`
Anything else from me ("ok", "pode ir", "isso") is NOT approval.

## Fase 1 — Plan
Output the change plan using the Review Output Format. No implementation code.
Write the plan to `.claude/plans/<slug>.md` (create the folder if it does not exist).
STOP and wait for `Fase 1 aprovada`.

## Fase 2 — Implementation
- Write the code described in the approved plan, with the smallest correct change.
- Do not add files, routes, fields, props or behavior that the approved plan does not cover.
- If the plan turns out to be wrong or incomplete during implementation, STOP and
  report it in the Review Output Format before continuing.

## Fase 3 — Report
Using the Review Output Format, list only: what you left out of the approved plan,
any bug found during implementation, and risks or gaps that matter.
Do not suggest new ideas or improvements outside the plan's scope, and make it
clear that nothing beyond the plan was done.

# Review Output Format
Applies to Fases 1 and 3 and to any code review.
Does NOT apply to implementation files, which are written in full.

1. **Only List Necessary Changes**: no compliments, no positive reinforcement, no
   summary of what went well. Only what must change.
2. **Strict Output Format**: for every finding:
   - **What to change:** [file path and line number] - short description of the fix.
   - **Why to change:** technical justification (bug, performance, security,
     maintainability).
3. **Keep it concise**: no long code blocks or full refactorings unless strictly
   necessary to explain the "Why"
4. **What all this shit means**: after all findings, end with a section titled
   `## What all this shit means` that explains every "What to change" and "Why to
   change" above in plain, non-technical language, as if talking to someone
   who does not program. Rule 3 does not apply to this section: it may be
   longer, use analogies and describe the practical effect for whoever uses
   the MIRA (e.g. the gate operator). No jargon, file names or line numbers.