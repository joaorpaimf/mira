# Fase 1 — Vídeo ao vivo do DJI Neo no MIRA (`--drone`)

Status: aguardando `Fase 1 aprovada`.

Base: `main` @ `8b6a3e0`. Números de linha do `mira_webcam.py` atual (434 linhas).

## Conferido antes do plano

- O repo não tem `venv/`. O venv em uso é o `../mira-poc/venv`: Python 3.13.14, **opencv-python 5.0.0.93 (OpenCV 5.0.0)**, FFmpeg embutido (avformat 61.7.100), ultralytics 8.4.165, openvino 2026.4.0.
- `CAP_FFMPEG` (1900), `CAP_PROP_OPEN_TIMEOUT_MSEC` (53) e `CAP_PROP_READ_TIMEOUT_MSEC` (54) existem. Passados na criação do `VideoCapture`, funcionam: servidor que não responde → abertura desiste em 5,09 s (sem eles, 30,0 s); stream que trava no meio → leitura desiste em 5,08 s (sem eles, 30,07 s). O `cap.get()` dessas duas propriedades devolve -1, então o teste só pode ser feito pelo efeito.
- **`OPENCV_FFMPEG_CAPTURE_OPTIONS` em `os.environ` não tem efeito neste Windows**, nem se for definida antes do `import cv2`. O plugin `cv2/opencv_videoio_ffmpeg500_64.dll` lê a variável pelo `getenv` do `msvcrt.dll`, que tem uma cópia própria do ambiente. Ela funciona se vier do processo pai ou se for gravada com `ctypes.cdll.msvcrt._putenv(...)` antes da abertura. Provado com um servidor RTSP falso que registra o `SETUP`: sem a variável, o cliente tenta TCP → UDP → multicast; com `_putenv("…rtsp_transport;udp")`, só UDP; com `_putenv("…rtsp_transport;tcp|fflags;nobuffer|flags;low_delay")`, só TCP, e as opções extras não quebram a abertura.
- `CAP_PROP_BUFFERSIZE` numa fonte FFmpeg retorna `False`, ou seja, é ignorado. Já é assim hoje para RTSP.
- Porta fechada (MediaMTX desligado): no Windows o `connect` recusado leva 2,03 s e a abertura do FFmpeg consome os 5 s inteiros.
- MediaMTX v1.21.2 (último release, 08/10/2026): o zip `mediamtx_v1.21.2_windows_amd64.zip` traz só `mediamtx.exe`, `mediamtx.yml` e `LICENSE`. Configuração padrão: RTMP `:1935`, RTSP `:8554`, `all_others` aceita qualquer caminho e qualquer IP publica e lê sem senha. **Não é preciso um `mediamtx.yml` próprio.**
- `ffmpeg`, `mediamtx` e `scrcpy` não estão instalados; o `winget` está. A rede Wi-Fi atual está como `Public`.
- `mira_maos.pt` não existe no repo nem na POC, embora o CLAUDE.md diga que está versionado. Por isso `--drone --modelo-maos` não pode ser testado.
- Não achei na máquina nenhum vídeo com pessoas de capacete/colete para os critérios 3 e 4.
- O Neo aparece como compatível com RTMP no DJI Fly em guias de terceiros (Settings → Transmission → Live Streaming Platforms → RTMP).

## Mudanças

### 1. Flag `--drone`

- **What to change:** `mira_webcam.py:365` (argparse) - novo `--drone` (`store_true`), com ajuda "video do DJI Neo via MediaMTX (ver docs/drone-neo.md)". `mira_webcam.py:375` vira `fonte = args.fonte or (FONTE_DRONE if args.drone else args.camera)`, com `FONTE_DRONE = "rtsp://127.0.0.1:8554/neo"` junto das constantes (`:66`). A prioridade fica `--fonte` > padrão do drone > `--camera`.
  **Why to change:** o modo drone liga com uma flag só. Com `--fonte` dá para trocar o caminho (se o DJI Fly publicar em outro nome) ou rodar um vídeo gravado do drone com as regras do drone.
- **What to change:** `mira_webcam.py:5-9` (docstring) - linha de uso `python mira_webcam.py --drone`.
  **Why to change:** manutenção. A ajuda no topo do arquivo lista os modos de uso.

### 2. Abertura de fonte de rede

- **What to change:** `mira_webcam.py:215-216` (`abrir_fonte`, ramo `else`) - arquivo (`os.path.isfile`) continua com `cv2.VideoCapture(fonte)`. Fonte de rede: grava `OPENCV_FFMPEG_CAPTURE_OPTIONS=rtsp_transport;tcp|fflags;nobuffer|flags;low_delay` em `os.environ` e, no Windows, também com `ctypes.cdll.msvcrt._putenv`. Depois abre com `cv2.VideoCapture(fonte, cv2.CAP_FFMPEG, [cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, 5000, cv2.CAP_PROP_READ_TIMEOUT_MSEC, 5000])`. `import ctypes` vai em `:13-19`, com um comentário (ASCII) explicando o caso do `msvcrt`.
  **Why to change:** bug. Sem o limite, a rede caída prende o `read()` por 30 s, com a tela congelada no último status (inclusive LIBERADO) e o `Q` sem resposta. Só `os.environ` não chega ao FFmpeg (ver "Conferido"). `tcp` evita perda de pacote por UDP, que borra a imagem. `nobuffer` descarta os pacotes lidos na análise inicial, que fariam a exibição começar atrasada. `low_delay` é uma flag do decodificador que o OpenCV pode ignorar; a medição do critério 6 vai mostrar se ajuda. Webcam (índice) e arquivo não passam por esse ramo, e cada execução abre uma fonte só, então a variável não alcança arquivo.

### 3. Reconexão automática (`reconexao-automatica.md`, itens 1–4, linhas atualizadas)

O item 1 daquele plano é o item 2 deste plano.

- **What to change:** `mira_webcam.py:133-146` (`desenhar_painel`) - dois status novos: `SEM_SINAL` (AMARELO, "SEM SINAL", "Reconectando a camera...") e `AGUARDANDO_DRONE` (CINZA, "AGUARDANDO DRONE", "Inicie a transmissao RTMP no DJI Fly").
  **Why to change:** o operador precisa ver que não há vídeo. Sem isso, a tela mostra o último status (até LIBERADO) ou "AGUARDANDO", que parecem funcionamento normal.
- **What to change:** `mira_webcam.py:255-266` (`Verificador`) - novo método `zerar()`: `historico.clear()`, `status_confirmado = "SEM_PESSOA"`, `faltando_confirmado = set()`. `mira_webcam.py:306-329` (`InferenciaEmThread`) - novo `zerar()`: dentro do `lock`, descarta o frame pendente e volta para `resultado = ([], [], "SEM_PESSOA", set())` e `fps = 0`; depois chama `verificador.zerar()`. O `main` chama o `zerar()` logo após conectar, antes de enviar o 1º frame novo. Nesse momento a thread está parada há pelo menos 3 s e a inferência leva ~20 ms, então não há nenhuma inferência antiga em andamento.
  **Why to change:** segurança. Sem zerar, o painel herda o LIBERADO de antes da queda e o aplica a quem chegou durante a queda (critério 4).
- **What to change:** `mira_webcam.py:376-379` (abertura na partida) - se a fonte não abrir: sem `--drone`, imprime o erro e sai, como hoje; com `--drone`, segue para a espera `AGUARDANDO_DRONE`.
  **Why to change:** no dia do voo o MIRA é ligado antes de o piloto iniciar a live. Sair obrigaria a reabrir o programa e esperar de novo os ~10 s de carga do modelo. Fora do drone, endereço errado continua aparecendo na hora.
- **What to change:** `mira_webcam.py:392-395` (loop do `main`) e nova função `aguardar_fonte()` logo após `abrir_fonte` (`:219`) - se `cap.read()` falhar e a fonte não for arquivo (`inferencia` não é `None`), o programa não sai: faz `cap.release()`, imprime `[hh:mm:ss] Sem sinal, reconectando...` e chama `aguardar_fonte()` com `SEM_SINAL`. A partida do drone usa a mesma função, com `AGUARDANDO_DRONE`. `aguardar_fonte()`:
  - mostra um frame preto 848x480 com o painel (e o título do item 6);
  - trata `Q` (sai do programa) e `F` (tela cheia) com `waitKey(100)`;
  - a cada 3 s tenta `abrir_fonte(fonte)` e ler 1 frame;
  - ao conseguir, imprime `[hh:mm:ss] Camera reconectada` (na partida do drone, `Drone conectado`), chama `inferencia.zerar()` e devolve o `cap`.

  Arquivo de vídeo mantém o `break` no fim do arquivo. O encerramento (`:427-430`) passa a aceitar `cap` vazio, para o caso de sair com `Q` durante a espera.
  **Why to change:** disponibilidade. Hoje qualquer falha de leitura (sinal do drone caiu, Wi-Fi oscilou) fecha o programa.

### 4. Desligar o "frame inteiro como uma pessoa" no drone

- **What to change:** `mira_webcam.py:81` e `:93-99` (`avaliar_frame`) - novo parâmetro `frame_inteiro=True`. Com `False` e nenhuma `PESSOA` detectada, retorna `"SEM_PESSOA", set(), []` mesmo havendo EPIs. `Verificador.__init__` (`:258`) recebe `frame_inteiro=True` e repassa em `:279`. O `main` (`:381`) passa `frame_inteiro=not args.drone`.
  **Why to change:** segurança. A vista aérea tem várias pessoas. Juntar os EPIs soltos do frame todo como se fossem de uma pessoa só pode somar o capacete de um e o colete de outro e dar um LIBERADO falso. O padrão mantém o comportamento atual no totem.

### 5. Registros separados

- **What to change:** `mira_webcam.py:258` e `:263` (`Verificador`) - novo parâmetro `pasta="registros"`, repassado para `Registro(pasta)` (o `Registro` já aceita `pasta`, `:180`). O `main` (`:381`) passa `os.path.join("registros", "drone")` com `--drone`. A foto da tecla `S` (`:420`) já usa `verificador.registro.pasta` e vai para a mesma pasta.
  **Why to change:** as ocorrências do drone não se misturam com as do totem (critério 5). O formato do CSV fica igual, e `registros/` já está no `.gitignore`.

### 6. Identificação na tela

- **What to change:** `mira_webcam.py:133` e `:150` (`desenhar_painel`) - novo parâmetro `titulo="MIRA | Verificacao de EPI"`. Com `--drone`, o `main` (`:408`) e a espera passam `"MIRA | Drone"`.
  **Why to change:** mostrar o modo na tela, para o operador e para a gravação. O resto do painel fica igual.

### 7. Pasta `drone/`

- **What to change:** `drone/iniciar_servidor.sh` (novo):
  - entra na pasta do script;
  - se não houver `mediamtx.exe`, diz onde baixar (aponta `docs/drone-neo.md`) e sai com erro;
  - lista os IPv4 com `powershell.exe -NoProfile Get-NetIPAddress` (sem `127.*` e `169.254.*`) e imprime `rtmp://<ip>:1935/neo  (<interface>)`;
  - roda `./mediamtx.exe` em primeiro plano, com o `mediamtx.yml` padrão do zip (Ctrl+C para).

  **Why to change:** o `ipconfig` sai em português e com acento quebrado no Git Bash (visto aqui: "Endere�o IPv4"). O `Get-NetIPAddress` não depende do idioma.
- **What to change:** `drone/simular_drone.sh <video.mp4>` (novo) - confere o argumento, o arquivo e o `ffmpeg` no PATH, e roda `ffmpeg -re -stream_loop -1 -i "$1" -an -c:v libx264 -preset veryfast -tune zerolatency -pix_fmt yuv420p -g 30 -f flv rtmp://127.0.0.1:1935/neo`.
  **Why to change:** testar sem o drone. Recodifica para H.264 porque o .mp4 pode estar em outro codec e o FLV exige H.264. Com `-g 30` (um quadro-chave por segundo), a imagem aparece rápido ao conectar e reconectar. Vai sem áudio porque o MIRA não usa.
- **What to change:** `drone/.gitignore` (novo) - `/mediamtx.exe`, `/mediamtx.yml`, `/LICENSE`, `/mediamtx_*.zip`.
  **Why to change:** são exatamente os arquivos do zip, e o binário tem 57 MB. Com a barra no início, o `LICENSE` da raiz do repo não é afetado.

### 8. Documentação

- **What to change:** `docs/drone-neo.md` (novo, com acentos), com estas seções:
  1. Como funciona: DJI Fly → RTMP → MediaMTX → RTSP → MIRA.
  2. Recomendação de só capacete e colete: `--modelo-maos` funciona, mas luvas e óculos ficam pequenos demais de longe (`docs/escopo-mvp.md`, Obra).
  3. Instalação: MediaMTX (release, extrair em `drone/`) e ffmpeg (`winget install Gyan.FFmpeg`, só para o simulador).
  4. Firewall: regra de entrada TCP 1935 (`netsh advfirewall ... profile=private`, como administrador) e rede como "Privada" (Configurações ou `Set-NetConnectionProfile`). Aviso: na 1ª execução o Windows pergunta se libera o `mediamtx.exe`; é preciso marcar "Redes privadas". Clicar em "Cancelar" cria uma regra de bloqueio, que vence a liberação da porta; a seção ensina a apagar essa regra.
  5. As três formas de ligar celular e notebook:
     - A: RC-N3 + roteador do celular com o notebook conectado nele (recomendado);
     - B: só celular, ancoragem USB (não garantido, testar antes);
     - C: Android + scrcpy + OBS Câmera Virtual, sem RTMP, com `python mira_webcam.py --drone --fonte N` (ver decisão 2) e recortando a interface do app no OBS.
  6. Teste da rede com o Larix Broadcaster publicando em `rtmp://<ip>:1935/neo` antes de usar o drone.
  7. Onde colar a URL no DJI Fly. Se o MIRA ficar em `AGUARDANDO DRONE` com a live no ar, ver no terminal do MediaMTX o caminho que chegou e usar `--drone --fonte rtsp://127.0.0.1:8554/<caminho>`.
  8. Ordem de uso no dia: servidor → MIRA `--drone` → decolar → iniciar a live.
  9. Latência esperada de 1 a 3 s.
  10. O Neo não tem desvio de obstáculos: voar com margem do andaime.

  **Why to change:** o caminho tem várias peças fora do código (app, rede, firewall), e cada uma pode falhar no dia.
- **What to change:** `README.md` (depois de "Opções", `:35`) - seção curta "Drone (DJI Neo)" com `python mira_webcam.py --drone`, o link para `docs/drone-neo.md` e a pasta `registros/drone/`.
  **Why to change:** ponto de entrada para quem abre o repo.
- **What to change:** `CLAUDE.md:17-18` (bloco Comandos) - linha `python mira_webcam.py --drone   # DJI Neo via MediaMTX; ver docs/drone-neo.md`.
  **Why to change:** manter os comandos documentados iguais ao script.

## Decisões para você antes de aprovar

1. **Webcam também reconecta.** O plano de reconexão cobre webcam e rede, mas o pedido diz "não altere o comportamento atual de webcam". Com a câmera funcionando nada muda. A diferença está na queda: antes o programa fechava, agora mostra SEM SINAL e tenta de novo. **Recomendo manter**, porque o totem também ganha com isso. A alternativa é reconectar só fonte de rede.
2. **Forma C com `--drone --fonte N` em vez de `--camera N`.** Com `--camera N`, sem `--drone`, a forma C perde o item 4 e volta o risco de LIBERADO falso com várias pessoas. `--fonte N` com número já abre webcam. **Recomendo `--drone --fonte N`.**
3. **CLAUDE.md, seção Arquitetura.** O item 5 do plano de reconexão ficou fora a pedido, então essa seção vai continuar sem citar reconexão, `frame_inteiro` e `registros/drone/`, e sessões futuras vão ler uma descrição errada. **Recomendo acrescentar uma linha para cada um.** Sem aprovação explícita, não entra.
4. **Vídeo de teste.** Preciso que você indique um .mp4 com pessoas de capacete/colete. Sem ele, os critérios 3 e 4 rodam com um vídeo qualquer, e "detecções funcionam" fica como não verificado.

## Como a Fase 2 vai testar os critérios

- Python do `../mira-poc/venv` (OpenCV 5.0.0), sem criar um venv no repo.
- Instalação na Fase 2, coberta por esta aprovação: ffmpeg por `winget install Gyan.FFmpeg` e MediaMTX v1.21.2 extraído em `drone/` (ignorado pelo git).
- Tela conferida por capturas (PowerShell) que eu leio; teclas `Q`/`F` enviadas com `WScript.Shell.SendKeys`.
- Critério 6: publicar com o ffmpeg um `testsrc2` com o relógio do sistema escrito no vídeo e comparar com a hora de cada captura de tela (resolução ~0,25 s). Isso mede só servidor + MIRA no próprio notebook; o atraso do celular e do Wi-Fi só dá para medir com o drone.
- Ficam sem teste na Fase 2: DJI Neo/DJI Fly reais, firewall e rede local (o simulador usa 127.0.0.1, que o firewall não bloqueia), formas A/B/C, Larix e `--modelo-maos` (arquivo ausente).

## Riscos que ficam

- **Janela travada durante as tentativas:** a abertura bloqueia a tela. Com o servidor ligado e sem live, espera-se uma recusa rápida do MediaMTX (404), a confirmar na Fase 2. Com o servidor desligado, cada tentativa leva 5 s (medido) e a janela não responde nesse tempo; o `Q` deve ser atendido quando a tentativa acaba (fica na fila de mensagens do Windows), também a confirmar. Abrir em outra thread resolveria, mas a webcam DirectShow criada fora da thread principal é arriscada.
- **Live travada sem desconectar:** o MediaMTX só derruba quem publica depois de 10 s (`readTimeout` padrão). Até lá as tentativas abrem e esperam os 5 s.
- **CFTV fora do drone:** o `rtsp_transport;tcp` também vale para `--fonte rtsp://`. Uma câmera que só aceite UDP deixa de abrir (hoje o OpenCV tenta TCP e depois UDP).
- **Dependência do `msvcrt`:** o `_putenv` depende de o plugin FFmpeg ser compilado com `msvcrt`, como no 5.0.0.93. Se um wheel futuro mudar isso, as opções param de valer sem aviso; os timeouts não são afetados.
- **Registro duplicado:** a mesma pessoa antes e depois de uma queda é registrada duas vezes. Quedas aparecem só no terminal, não no CSV.
- **Caminho errado com `--drone`:** um arquivo inexistente em `--fonte` vira "fonte de rede" e o programa fica em `AGUARDANDO DRONE` (o terminal mostra as tentativas).
- **Detecção de cima:** o modelo foi treinado com fotos de obra tiradas do chão. De cima e alto, as pessoas ficam pequenas e o modelo erra mais, ainda mais com `--imgsz 480` sobre 720p/1080p. Retreino está fora do escopo; a documentação recomenda voar baixo e perto.
- **Painel menor:** em 720p/1080p o painel, desenhado em pixels do frame, fica proporcionalmente menor na tela cheia que com a webcam 848x480.
- **Vídeo aberto na rede:** a configuração padrão do MediaMTX também entrega o vídeo sem senha (RTSP 8554, HLS 8888, WebRTC 8889, SRT 8890) a quem estiver na mesma rede, se o Windows liberar o `mediamtx.exe`. Na forma A essa rede é o roteador do celular do operador. Um `mediamtx.yml` próprio fecharia isso, mas não é indispensável.
- **Latência:** um guia cita 2 a 5 s como típico para live de drone DJI ([Global Drone HQ](https://globaldronehq.com/blogs/guides/how-to-live-stream-from-a-dji-drone)). O documento vai dizer "1 a 3 s, podendo passar disso com sinal fraco". Se o loop do MIRA for mais lento que o FPS do stream, o atraso acumula; o critério 6 mede isso.
- **Diagrama:** `docs/arquitetura.png` não mostra o drone.

## What all this shit means

Hoje o MIRA olha uma webcam ou um vídeo gravado. A ideia é ele também olhar o que o drone filma, ao vivo, sem internet e sem servidor alugado: tudo no notebook.

**Como a imagem chega.** O drone manda a imagem para o celular do piloto, no aplicativo oficial (DJI Fly). Esse aplicativo tem uma opção de "transmitir ao vivo" para um endereço. Em vez de mandar para o YouTube, ele vai mandar para um programa gratuito no notebook, que funciona como uma central de vídeo: recebe do celular e repassa para o MIRA.

**Um botão "modo drone".** Basta ligar o MIRA com uma opção a mais e ele já sabe de onde puxar a imagem. Sem essa opção, nada muda para quem usa o totem ou a webcam.

**Não ficar pendurado.** Quando o sinal some, o MIRA hoje pode ficar até 30 segundos parado, mostrando a última cena congelada. Se essa cena era um LIBERADO, alguém pode achar que está tudo certo. Agora, em 5 segundos sem imagem ele entende que caiu. Descobri um detalhe do Windows que fazia uma das configurações de "imagem rápida" ser ignorada em silêncio. O plano grava a configuração do jeito que o Windows de fato lê.

**Tela de espera em vez de fechar.** No modo drone, se o MIRA abrir antes de o piloto começar a transmitir, ele não fecha. A tela mostra "AGUARDANDO DRONE — Inicie a transmissão no DJI Fly" e fica tentando sozinho a cada 3 segundos. Se a imagem cair no meio do voo, a faixa fica amarela com "SEM SINAL" e ele também tenta sozinho. Quando a imagem volta, ele esquece o que tinha visto antes e analisa do zero, para não dar um LIBERADO "herdado" para quem chegou durante a queda.

**Não misturar pessoas.** No totem, quando a pessoa fica tão perto que a câmera não reconhece o corpo inteiro, o MIRA considera a imagem toda como uma pessoa só. Do alto, com várias pessoas na cena, isso seria perigoso: ele poderia juntar o capacete de um com o colete de outro e liberar alguém incompleto. No modo drone essa regra fica desligada. Sem uma pessoa reconhecida, não há veredito.

**Registros em gaveta separada.** As fotos e a planilha do drone vão para uma pasta própria, sem misturar com as do totem.

**Nome na tela.** A faixa de cima mostra "MIRA | Drone", para ninguém confundir o modo, inclusive na gravação da apresentação.

**Dois atalhos prontos.** Um liga a central de vídeo e já mostra o endereço exato que o piloto tem que colar no aplicativo. O outro finge ser o drone, mandando um vídeo gravado em repetição, para testar tudo sem voar.

**Manual passo a passo.** Inclui o que baixar, como liberar o notebook para receber o vídeo (o Windows costuma bloquear redes de celular), as três formas de ligar celular e notebook, um teste com um app gratuito antes de usar o drone, a ordem certa no dia (central → MIRA → decolar → transmitir), o atraso esperado de 1 a 3 segundos e um alerta: o Neo não desvia sozinho de obstáculos, então é preciso voar com folga do andaime.

**O que preciso que você decida:**
1. Se a webcam do totem também deve se reconectar sozinha quando cair. Recomendo que sim: hoje ela fecha o programa.
2. Se na forma "espelhar a tela do celular" o manual usa o modo drone. Recomendo que sim, para manter a proteção contra misturar pessoas.
3. Se atualizo a parte das instruções do projeto que descreve como o programa funciona por dentro, para ela não ficar desatualizada.
4. Um vídeo com pessoas de capacete e colete, para provar que a detecção funciona pelo caminho do drone.

**Limites que continuam:**
- Enquanto o MIRA tenta reconectar, a tela pode ficar alguns segundos sem responder.
- A mesma pessoa pode aparecer duas vezes na planilha se o sinal cair no meio.
- O MIRA aprendeu com fotos tiradas do chão e erra mais olhando de cima: o drone precisa voar baixo e perto.
- Qualquer pessoa conectada na mesma rede do celular poderia, em tese, assistir ao vídeo.
- O atraso real com o drone só dá para medir voando.
