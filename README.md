# MIRA | Verificação de EPI por câmera

O MIRA (Modelo de Inspeção e Resposta Autônoma) olha uma câmera, detecta pessoas e verifica se estão com **capacete** e **colete**. Na tela aparece **CONFORME** (verde) ou **NÃO CONFORME** (vermelho), com o que está faltando. Cada verificação fica registrada em planilha, e as não conformidades ganham foto.

A verificação roda **localmente no notebook**, sem internet: a internet só é necessária para instalar, para retreinar o modelo e, se configurado, para mandar os eventos ao portal do cliente ([5.1](#51-envio-ao-portal)). Sem internet, os eventos esperam numa fila e sobem quando a conexão volta.

> **Atenção, uso comercial:** o modelo de luvas e óculos (`mira_maos.pt`) foi treinado com o dataset SH17, de licença CC BY-NC-SA 4.0, e **só pode ser usado para fins não comerciais**. A licença AGPL-3.0 deste repositório não muda essa restrição. Detalhes na [seção 10](#10-limitações-e-licenças).

Fontes de vídeo aceitas:

| Fonte | Comando |
|---|---|
| Webcam do notebook ou USB | `python mira_webcam.py` |
| Arquivo de vídeo | `python mira_webcam.py --fonte video.mp4` |
| Câmera de segurança (RTSP) | `python mira_webcam.py --fonte rtsp://...` |
| Drone DJI Neo | `python mira_webcam.py --drone ...` (seção 6) |

---

## Sumário

1. [O que vem no pacote](#1-o-que-vem-no-pacote)
2. [Requisitos](#2-requisitos)
3. [Instalação em outro computador](#3-instalação-em-outro-computador)
4. [Como usar](#4-como-usar)
5. [Registros (planilha e fotos)](#5-registros-planilha-e-fotos)
6. [Drone DJI Neo](#6-drone-dji-neo)
7. [Como o sistema funciona](#7-como-o-sistema-funciona)
8. [Retreinar e adicionar novos EPIs (ex.: bota)](#8-retreinar-e-adicionar-novos-epis-ex-bota)
9. [Solução de problemas](#9-solução-de-problemas)
10. [Limitações e licenças](#10-limitações-e-licenças)

---

## 1. O que vem no pacote

```
mira/
├── MIRA (clique aqui).bat         # abre a janela do MIRA (duplo clique)
├── mira_interface.py              # a janela de abertura (escolhe EPIs e câmera)
├── mira_webcam.py                 # o programa (verificação e vídeo)
├── mira_ppe.pt                    # modelo treinado: capacete, colete e pessoa
├── mira_maos.pt                   # modelo treinado: luvas e óculos (opcional, --modelo-maos)
├── mira_cinturao.pt               # modelo treinado: cinturão (opcional, --modelo-cinturao)
├── modelos_rosto/                 # reconhecimento de pessoas: yunet.onnx e sface.onnx (seção 5.2)
├── requirements.txt               # pacotes Python
├── MIRA_treino_colab.ipynb        # treino do mira_ppe.pt (Google Colab)
├── MIRA_treino_maos_colab.ipynb   # treino do mira_maos.pt (luvas, óculos), opcional
├── MIRA_treino_cinturao_colab.ipynb  # treino do mira_cinturao.pt (cinturão), opcional
├── drone/
│   ├── iniciar_servidor.sh        # liga o servidor de vídeo (drone com controle RC-N3)
│   ├── simular_drone.sh           # simula o drone com um vídeo, para testes
│   └── .gitignore
├── marca/
│   ├── mira-logo.png              # logo da janela de abertura
│   ├── mira.ico                   # ícone da janela e do atalho
│   ├── mira-qrcode.png            # QR code do site, mostrado no vídeo com --qrcode
│   └── mira-simbolo-barra.png     # símbolo na barra de cima do vídeo
├── docs/
│   ├── drone-neo.md               # detalhes do caminho por RTMP (drone com controle)
│   ├── escopo-mvp.md              # escopo e decisões do MVP
│   ├── arquitetura.png            # diagrama
│   └── arquitetura.excalidraw     # fonte editável do diagrama (excalidraw.com)
├── CLAUDE.md                      # instruções para o Claude Code neste projeto
└── LICENSE
```

**Não vêm no pacote** (são gerados ou baixados no seu computador):

| Item | Por quê | Como obter |
|---|---|---|
| `venv/` | ambiente Python, específico de cada máquina | seção 3 |
| `mira_ppe_openvino_model/` | versão otimizada do modelo | criada sozinha na 1ª execução (~1 min) |
| `registros/` | planilha e fotos das verificações | criada sozinha ao usar |
| `drone/mediamtx.exe` | servidor de vídeo, 57 MB | só para drone com controle RC-N3 (seção 6) |

---

## 2. Requisitos

- **Windows 10 ou 11**, 64 bits. Testado no Windows 11.
- **Python 3.12 ou 3.13**, 64 bits. Testado com 3.13.
- ~**3 GB** livres em disco (os pacotes incluem o PyTorch).
- Uma fonte de vídeo: **câmera de segurança (RTSP)**, **drone** (seção 6) ou **webcam**. A webcam do notebook serve para testar e demonstrar.
- Internet só durante a instalação.
- Não precisa de placa de vídeo: o modelo roda no processador via OpenVINO.

Para usar com o **drone DJI Neo**, também:
- celular **Android** e cabo USB;
- programas **scrcpy** e **OBS Studio** (instalação na seção 6).

---

## 3. Instalação em outro computador

Os comandos abaixo são para o **PowerShell** (Iniciar → digite "PowerShell"). Não precisa abrir como administrador.

### 3.1 Extrair o pacote

Extraia o zip numa pasta **sem acentos nem espaços** no caminho, por exemplo `C:\mira`. Daqui em diante o guia usa `C:\mira`.

### 3.2 Instalar o Python (se ainda não tiver)

```
winget install --id Python.Python.3.13 -e --source winget
```

**Feche e abra o PowerShell** e confira com `python --version`. Deve aparecer `Python 3.13.x`.

> Se o `python` abrir a Microsoft Store, veja o problema 3 da seção 9.

### 3.3 Criar o ambiente e instalar os pacotes (uma vez só)

```
cd C:\mira
python -m venv venv
.\venv\Scripts\python.exe -m pip install --upgrade pip
.\venv\Scripts\python.exe -m pip install -r requirements.txt
```

A instalação baixa ~1 GB e leva de 5 a 15 minutos.

### 3.4 Primeiro teste

```
cd C:\mira
.\venv\Scripts\python.exe mira_webcam.py
```

Na **primeira vez**:
- aparece `Exportando modelo para OpenVINO (so na primeira vez)...`, que leva ~1 min;
- depois `Carregando modelo...`, que leva ~10 s;
- abre uma janela em **tela cheia** com a webcam. Aperte **Q** para sair.

Das próximas vezes, abre em ~10 s.

> **Por que `.\venv\Scripts\python.exe` em vez de só `python`?** Assim usa o Python do ambiente, onde os pacotes foram instalados, sem precisar "ativar" nada. Se preferir ativar:
> - PowerShell: `.\venv\Scripts\Activate.ps1` e depois `python mira_webcam.py`. Se der erro de permissão, veja o problema 2 da seção 9.
> - Git Bash: `source venv/Scripts/activate` e depois `python mira_webcam.py`.

---

## 4. Como usar

### 4.1 Pela janela

Dê **dois cliques no `MIRA (clique aqui).bat`**, na pasta do projeto. Abre a janela de abertura:

1. **O que verificar:** marque os EPIs que essa câmera vai cobrar, em qualquer combinação (só cinturão, colete e óculos, os cinco...). Capacete e colete já vêm marcados. Um EPI fica cinza, com "(falta ...)", se o arquivo do modelo dele não estiver na pasta.
2. **Câmera:** escolha uma:
   - **Webcam nº:** 0 é a do notebook; 1, 2... são as USB.
   - **Arquivo de vídeo:** use **Procurar...** para escolher o arquivo.
   - **Câmera de rede:** o endereço `rtsp://usuario:senha@IP:554/...` da câmera.
   - **Drone pelo celular (OBS), câmera nº:** o número da câmera virtual do OBS (seção 6.1).
   - **Drone por RTMP:** o servidor de vídeo precisa estar ligado antes (seção 6.2).
3. **No vídeo:** marque **Mostrar QR code do site** para o vídeo mostrar, no canto de cima à esquerda, o QR code do miraepi.com.br com "Aponte a câmera do celular". Ele aparece só na tela: o vídeo marcado e as fotos saem sem ele. Vem desmarcado. **Mostrar a porcentagem da IA** vem marcada; desmarque para as caixas dos EPIs mostrarem só o nome ("CAPACETE", sem o "87%"). Marque **Câmera de lado (TV em pé)** e o lado para girar quando a câmera estiver montada de lado para uma TV em pé (veja [TV em pé](#tv-em-pé)); não vale para o drone.
4. Clique em **Iniciar**. O vídeo abre em tela cheia, com as teclas de sempre (Q fecha, F sai da tela cheia). Enquanto ele está aberto, a janela mostra o que o MIRA está fazendo. Na primeira vez com um EPI novo, a preparação do modelo leva até 1 min.

Se der algum problema (câmera que não abre, por exemplo), a janela mostra a mensagem de erro. Ela abre uma câmera por vez; para várias ao mesmo tempo, use a linha de comando, um PowerShell por câmera.

**Atalho na área de trabalho:** botão direito no `MIRA (clique aqui).bat` → **Mostrar mais opções** → **Enviar para** → **Área de trabalho (criar atalho)**. Para o atalho ficar com o ícone do MIRA: botão direito no atalho → **Propriedades** → **Alterar ícone...** → **Procurar...** → `marca\mira.ico` → **OK**. O próprio `MIRA (clique aqui).bat` não aceita ícone; só o atalho.

### 4.2 Pela linha de comando

Sempre a partir da pasta do projeto (`cd C:\mira`):

```
.\venv\Scripts\python.exe mira_webcam.py                        # webcam padrão
.\venv\Scripts\python.exe mira_webcam.py --camera 1             # outra webcam (USB)
.\venv\Scripts\python.exe mira_webcam.py --fonte C:\videos\obra.mp4      # arquivo de vídeo
.\venv\Scripts\python.exe mira_webcam.py --fonte rtsp://usuario:senha@IP:554/...   # câmera RTSP
.\venv\Scripts\python.exe mira_webcam.py --fonte rtsp://... --epis capacete,colete,cinturao   # escolhe os EPIs cobrados
.\venv\Scripts\python.exe mira_webcam.py --fonte rtsp://... --epis cinturao   # só cinturão (trabalho em altura)
```

#### Opções

| Opção | Padrão | O que faz |
|---|---|---|
| `--camera N` | `0` | Índice da webcam (0, 1, 2...). |
| `--fonte X` | | Arquivo de vídeo, endereço `rtsp://`, ou número de câmera. |
| `--epis X,Y` | `capacete,colete` | EPIs cobrados, separados por vírgula: `capacete`, `colete`, `luvas`, `oculos`, `cinturao`. Só carrega os modelos necessários. Sem a opção, cobra capacete e colete, mais os EPIs dos `--modelo-maos`/`--modelo-cinturao` passados. |
| `--conf 0.5` | `0.35` | Confiança mínima. Mais alto = menos alarme falso, mas pode deixar passar EPI. |
| `--conf-epi 0.6` | `0.5` | Confiança mínima só de capacete e colete. Mais alto = menos verde falso (camisa branca vista como colete), mas um EPI de verdade mal enquadrado pode virar NÃO CONFORME. |
| `--imgsz 416` | `480` | Tamanho da imagem no modelo. Menor = mais rápido e menos preciso. |
| `--janela 45` | `45` | Quantos quadros precisam concordar antes de mudar o status (45 ≈ 1,5 s). |
| `--qrcode` | desligado | Mostra no canto do vídeo o QR code do site (`marca/mira-qrcode.png`). Só na tela; o vídeo marcado e as fotos saem sem ele. |
| `--sem-porcentagem` | desligado | Tira a porcentagem da IA das caixas dos EPIs ("CAPACETE" em vez de "CAPACETE 87%"), na tela, no vídeo marcado e na foto da tecla S. A verificação não muda. |
| `--girar direita` | desligado | Câmera montada de lado, para TV em pé: gira a imagem 90° para a `direita` (sentido horário) ou para a `esquerda`. Não vale com `--drone`. Veja [TV em pé](#tv-em-pé). |
| `--modelo X.pt` | `mira_ppe.pt` | Arquivo do modelo de capacete, colete e pessoa (carrega sempre). |
| `--modelo-maos X.pt` | | Sem `--epis`: também verifica luvas e óculos. Com `--epis`: só diz qual arquivo usar (padrão `mira_maos.pt`). |
| `--modelo-cinturao X.pt` | | Sem `--epis`: também verifica o cinturão. Com `--epis`: só diz qual arquivo usar (padrão `mira_cinturao.pt`). Use o cinturão só em câmeras que filmam trabalho em altura (seção 8.4). |
| `--drone` | | Modo drone (seção 6). |

### Teclas (na janela do vídeo)

| Tecla | Ação |
|---|---|
| **Q** | Sair |
| **F** | Liga e desliga a tela cheia (abre em tela cheia) |
| **S** | Salva uma foto do momento em `registros/` |
| **A** | Marca a área de verificação (abaixo). Não funciona no modo drone. |

### Área de verificação

Para cobrar EPI só de quem está num lugar da imagem: a parte da obra numa câmera que também pega a rua, ou o quadrado de fita no chão de um estande.

1. Com o vídeo aberto, aperte **A**. Aparece "Clique nos cantos da area".
2. Clique em cada canto do lugar, na ordem, contornando ele. Pode ser quantos cantos quiser: um quadrado no chão visto do alto vira um trapézio na imagem.
3. Aperte **Enter**. O contorno fica desenhado na tela com "AREA DE VERIFICACAO".

Só conta quem tem **os pés** dentro da área. Quem está fora aparece numa caixa cinza fina, "pessoa", sem vermelho, sem registro e sem reconhecimento de rosto, e os EPIs dessa pessoa não são desenhados. Ninguém dentro = **AGUARDANDO**. Marque a área um pouco maior que o lugar, porque quem tem os pés escondidos (atrás de um balcão) é medido pela base da caixa.

A área fica salva no `areas.json` (fora do git), uma por câmera, e volta na próxima vez. **A** e **Enter** sem clicar em nada apaga a área (volta a valer a imagem inteira); **Esc** cancela e mantém a anterior. Durante a marcação as outras teclas não funcionam.

### TV em pé

Para mostrar o MIRA numa TV em pé (num estande, por exemplo), com o vídeo ocupando a TV inteira e a pessoa aparecendo da cabeça aos pés:

1. **Câmera de lado:** monte a webcam deitada de lado (90°), firme e reta.
2. **TV em pé no Windows:** com a TV ligada no HDMI, abra **Configurações** → **Sistema** → **Tela**, clique no número da TV e, em **Orientação da tela**, escolha **Retrato** (se a imagem ficar de cabeça para baixo na TV, **Retrato (invertido)**).
3. **TV como tela principal:** o vídeo abre em tela cheia na tela principal. Na mesma tela de configurações, marque **Tornar esta minha tela principal** na TV, ou escolha **Mostrar apenas em 2** para usar só a TV.
4. **No MIRA:** na janela de abertura, marque **Câmera de lado (TV em pé)** (ou use `--girar` na linha de comando). Se a cabeça das pessoas aparece **à esquerda** com a câmera de lado, escolha **girar para a direita**; se aparece **à direita**, **para a esquerda**. Se a imagem abrir de cabeça para baixo, feche e escolha o outro lado.

Com a imagem em pé, a faixa de baixo fica em duas linhas (o status em cima e o que falta embaixo) e o QR code ocupa 40% da largura. As fotos de NÃO CONFORME saem em pé. A área de verificação da câmera de lado fica salva separada da área da mesma câmera sem girar: depois de girar pela primeira vez, marque a área de novo com **A**. Não vale para o drone.

### O que aparece na tela

| Faixa de baixo | Significado |
|---|---|
| **AGUARDANDO** (cinza) | Nenhuma pessoa na imagem. |
| **VERIFICANDO...** (amarelo) | Alguém apareceu; o MIRA está confirmando (~1,5 s). |
| **CONFORME** (verde) | EPI completo. |
| **NÃO CONFORME** (vermelho) | Falta EPI; a linha de baixo diz qual. |
| **SEM SINAL** (amarelo) | A câmera caiu; o MIRA tenta reconectar sozinho a cada 3 s. |
| **AGUARDANDO DRONE** (cinza) | Modo drone por RTMP esperando a transmissão começar. |

No canto de cima, `FPS | IA` mostra os quadros por segundo da tela e quantos quadros por segundo o modelo analisa.

As caixas mostram cada pessoa (verde = OK, vermelho = falta algo, cinza fina = fora da área de verificação) e cada EPI detectado.

---

## 5. Registros (planilha e fotos)

| Modo | Planilha | Fotos |
|---|---|---|
| Normal (webcam, vídeo, RTSP) | `registros/verificacoes.csv` | `registros/fotos/` |
| Drone (`--drone`) | `registros/drone/verificacoes.csv` | `registros/drone/fotos/` |

- Uma linha é gravada a cada **mudança** de status confirmado: `data_hora, status, faltando, foto, pessoas`. `pessoas` tem os nomes reconhecidos pelo rosto (seção 5.2), separados por `|`; fica vazio sem reconhecimento. Uma planilha de antes dessa coluna ganha a coluna vazia sozinha na próxima abertura.
- Só as linhas **NÃO CONFORME** (`NAO_CONFORME`) têm foto.
- A planilha abre no Excel. Se os acentos aparecerem errados, use Dados → De Texto/CSV → UTF-8.
- **Fotos e vídeos ficam 7 dias.** Ao abrir e a cada 6 horas, o MIRA apaga de `fotos/` e `videos/` (normal e drone) o que tiver mais de 7 dias, para não guardar o rosto das pessoas sem prazo (LGPD) nem encher o disco. Não apaga o que ainda espera subir ao portal, a planilha, as fotos da tecla **S** nem o cadastro de rostos. O portal apaga as dele no mesmo prazo. O que foi apagado não volta: para guardar uma foto como prova, copie antes para outra pasta.

### 5.1 Envio ao portal

Com o arquivo `portal.json` na pasta do MIRA, cada linha gravada na planilha também vai para o portal do cliente (repositório `mira-portal`). Câmeras (webcam, RTSP, drone) vão para a câmera certa do portal. Arquivo de vídeo não é câmera: vai para a seção **Vídeos**, com o momento no vídeo de cada registro. Sem o arquivo, o MIRA só grava a planilha, como antes. A foto do NÃO CONFORME vai só se a empresa ligou as fotos (abaixo); o vídeo da câmera continua só no notebook.

1. No portal, gere a chave de cada câmera e, se for mandar vídeos, a chave de vídeo da empresa (README do `mira-portal`, seção "Ligar o MIRA ao portal").
2. Copie `portal.exemplo.json` para `portal.json` e preencha:
   - `url` e `chave_publica`: os mesmos `NEXT_PUBLIC_SUPABASE_URL` e `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY` do portal. Nunca a chave `service_role`.
   - `cameras`: qual câmera do portal recebe cada fonte do MIRA. O nome da fonte é o número da webcam (`"0"`, `"1"`), `"drone"`, ou o endereço RTSP exatamente como foi digitado. `"padrao"` vale para qualquer câmera que não estiver na lista (nunca para arquivo de vídeo). Fonte sem chave (e sem `padrao`) só grava a planilha.
   - `chave_video`: a chave de vídeo da empresa. Sem ela, arquivo de vídeo só grava a planilha.
   - `enviar_fotos`: `true` manda ao portal a foto de cada NÃO CONFORME das câmeras (não dos arquivos de vídeo). Só ligue se a empresa concordou e se as fotos estiverem ligadas para ela no portal (`empresas.envia_fotos`, README do `mira-portal`): a foto mostra o rosto de quem está na cena (LGPD). Padrão `false`.
3. Abra o MIRA. O terminal (ou a linha de status da janela de abertura) mostra `Portal: enviando os eventos desta fonte (...)` ou, com arquivo de vídeo, `Portal: enviando este video (...) para a secao Videos`.

O `portal.json` tem a chave das câmeras e fica fora do git (`.gitignore`).

Como o envio funciona:
- Cada evento entra numa fila (`registros/fila_portal.jsonl`, ou `registros/drone/` no modo drone) e sai dela quando o portal confirma.
- Sem internet, ou com o portal fora do ar, o MIRA tenta de novo a cada 30 s. Ao fechar, espera até 3 s pelos pendentes; o que sobrar vai na próxima vez que o MIRA abrir. Mandar o mesmo evento duas vezes não duplica nada no portal.
- Se o portal recusar a chave, o envio para até a próxima abertura e os eventos ficam na fila. Corrija o `portal.json` (ou gere a chave de novo no portal) e abra o MIRA outra vez.
- Vídeo de até 1 minuto: o MIRA grava o vídeo com as marcações (caixas e faixa de status) em `registros/videos/` e, se a análise chegar ao fim, manda para o portal, onde aparece o botão **Baixar vídeo**. Fechado com Q no meio, o vídeo marcado fica só no notebook. Ao terminar, o MIRA espera até 60 s o vídeo subir antes de fechar; o que não subir vai na próxima vez.
- Nas câmeras, a hora enviada é a do relógio do notebook. No arquivo de vídeo, cada registro vai com o momento no vídeo (ex.: 00:42), que é quando o MIRA confirmou o status, cerca de 1,5 s depois do começo da cena. O vídeo aparece no portal assim que o MIRA começa a analisar, mesmo que ninguém seja detectado; rodar o mesmo arquivo de novo cria outra análise na lista.
- Foto (com `enviar_fotos`): entra na fila logo depois do evento e sobe reduzida (no máximo 1280 px de largura). Se o portal recusar a foto (empresa sem fotos ligadas), só a foto sai da fila, com um aviso; os registros continuam.
- Sinal das câmeras: enquanto a imagem da câmera está chegando, o MIRA avisa o portal a cada minuto, fora da fila, e a tela **Câmeras** mostra "Online" ou "Sem sinal há X". Câmera caída, rede fora ou MIRA fechado aparecem como "Sem sinal". Arquivo de vídeo não manda sinal.
- O contrato do envio está em [docs/escopo-mvp.md](docs/escopo-mvp.md), seção "Ligação cv → portal".
- Antes de usar esta versão do MIRA com o portal, rode no Supabase até a `0010_sinal.sql` (README do `mira-portal`). Sem a `0008`, o portal recusa o envio e os eventos ficam na fila; sem a `0009` ou a `0010`, o portal recusa só as fotos ou só o sinal, com um aviso, e os registros continuam.

### 5.2 Reconhecimento de pessoas

O MIRA pode dizer **quem** estava sem EPI. O nome aparece na caixa vermelha do vídeo ("Ricardo | falta: capacete"), na coluna `pessoas` da planilha e na coluna **Pessoa** do portal. Só quem está sem EPI é reconhecido; quem está com tudo certo não é identificado.

Cadastro:
1. Crie a pasta `rostos/` na pasta do MIRA e, dentro dela, uma pasta por pessoa com o nome que deve aparecer: `rostos/Ricardo/`.
2. Coloque de 3 a 6 fotos do rosto da pessoa (jpg ou png). Funciona com uma, mas fotos com luz e ângulos diferentes, com e sem óculos, acertam mais. Foto de celular serve, inclusive selfie no espelho.
3. Abra o MIRA. O terminal mostra `Rostos: Ricardo cadastrado com 6 foto(s)` e avisa se alguma foto ficou sem rosto.

Sem a pasta `rostos/` (ou com ela vazia), o MIRA funciona como antes. No modo `--drone` o reconhecimento fica desligado, porque de cima o rosto não aparece.

Como funciona:
- O rosto é procurado só dentro da caixa de quem está sem EPI (no frame inteiro quando a pessoa está tão perto que não há caixa). Os modelos são o YuNet (acha o rosto) e o SFace (compara com as fotos), na pasta `modelos_rosto/`.
- O reconhecimento roda separado da verificação de EPI, porque leva cerca de 0,2 s por rosto. A verificação continua na velocidade de sempre, e o nome na caixa pode aparecer com uma fração de segundo de atraso.
- O nome só vai para a planilha e o portal se a pessoa for reconhecida **3 vezes ou mais** durante a confirmação do NÃO CONFORME. Sem isso, o portal mostra "Não identificada".
- Um registro só sai quando o status ou o EPI faltando mudam. Se uma pessoa sai sem capacete e outra entra também sem capacete, o registro fica com o nome da primeira.
- Rosto pequeno, de lado ou de cima (câmera alta e longe) pode não ser reconhecido.

Privacidade: as fotos e as assinaturas dos rostos ficam só no notebook. A pasta `rostos/` fica fora do git (`.gitignore`). Para o portal vai só o nome. Rosto é dado pessoal sensível pela LGPD: antes de cadastrar funcionários de um cliente, é preciso ter base legal e avisar os funcionários.

---

## 6. Drone DJI Neo

O SDK do Neo é fechado: não dá para pegar o vídeo direto por programação. Há dois caminhos, e **qual usar depende de você ter o controle RC-N3**.

| Situação | Caminho |
|---|---|
| **Neo ligado só no celular** (Wi-Fi, sem controle) | **A: espelhar a tela do celular** (testado e funcionando) |
| **Neo com o controle RC-N3** | **B: live RTMP do DJI Fly** ([docs/drone-neo.md](docs/drone-neo.md)) |

> Sem o controle, o DJI Fly mostra a tela simplificada (Galeria / Controles / Configurações), que **não tem** a opção de transmissão ao vivo. Por isso, sem RC-N3, use o caminho A.

### 6.1 Caminho A: espelhar a tela do celular (Android)

```
DJI Neo ──Wi-Fi──► celular (DJI Fly) ──cabo USB──► scrcpy (espelho) ──► OBS (câmera virtual) ──► MIRA
```

#### Preparação (uma vez só)

**No celular:**
1. Configurações → Sobre o telefone → toque **7 vezes** em "Número de compilação" (no Xiaomi fica em "Informações do software" ou "Versão do MIUI/HyperOS").
2. Configurações → **Opções do desenvolvedor** → ligue **Depuração USB**.

**No notebook** (PowerShell):
```
winget install --id Genymobile.scrcpy -e --source winget
winget install --id OBSProject.OBSStudio -e --source winget
```
Depois **feche e abra o PowerShell**.

**No OBS** (a configuração fica salva):
1. Na primeira abertura, se aparecer o assistente, escolha **"Otimizar apenas para a câmera virtual"**.
2. Clique com o botão direito no espaço vazio da caixa **Fontes** → **Adicionar** → **Captura de janela**. É "Captura de *janela*", não "de tela" nem "de monitor".
3. Em **Janela**, escolha **[scrcpy.exe]: <nome do celular>** → **OK**. O scrcpy precisa estar aberto nessa hora (passo 2 abaixo).
4. Clique na imagem e aperte **Ctrl + F** para preencher o quadro.

#### Uso (toda vez)

1. **Drone → celular:** ligue o Neo e abra o **DJI Fly**. Ele conecta pelo Wi-Fi do drone. Toque em **Controles** para abrir a tela da câmera e depois no ícone **[ ]** para ir à tela cheia.
2. **Celular → notebook:** ligue o cabo USB, desbloqueie o celular e aceite **"Permitir depuração USB"** se aparecer. Num **PowerShell só para isso**, rode:
   ```
   scrcpy --no-audio --no-control
   ```
   Deixe essa janela aberta e **não minimize o espelho**, ou o OBS fica preto.
3. **OBS:** abra e clique **Iniciar câmera virtual** (à direita).
4. **MIRA**, em **outro PowerShell**:
   ```
   cd C:\mira
   .\venv\Scripts\python.exe mira_webcam.py --drone --fonte 1
   ```
   Se aparecer a webcam do notebook, aperte **Q** e tente `--fonte 2` (depois `3`). O número é o da câmera virtual do OBS.
5. **Voe baixo e perto**, com as pessoas de corpo inteiro no quadro. O Neo **não desvia de obstáculos**: mantenha distância do andaime.

**Para encerrar:** Q no MIRA → **Interromper câmera virtual** no OBS → feche o espelho → pouse o drone.

> **Regra de ouro:** um PowerShell por programa. Ctrl+C numa janela fecha o programa daquela janela.

### 6.2 Caminho B: live RTMP (drone com controle RC-N3)

Resumo: o DJI Fly transmite para um servidor local (MediaMTX) no notebook, e o MIRA lê desse servidor.

1. Baixe o `mediamtx_vX.Y.Z_windows_amd64.zip` em [github.com/bluenviron/mediamtx/releases](https://github.com/bluenviron/mediamtx/releases) (testado com a v1.21.2) e extraia dentro de `drone/`.
2. Uma vez, no PowerShell **como administrador**:
   ```
   netsh advfirewall firewall add rule name="MIRA drone RTMP" dir=in action=allow protocol=TCP localport=1935 profile=private
   Set-NetConnectionProfile -InterfaceAlias "Wi-Fi" -NetworkCategory Private
   ```
3. Servidor: `& "C:\Program Files\Git\bin\bash.exe" drone/iniciar_servidor.sh`. Ele mostra o endereço `rtmp://<ip>:1935/neo`. Precisa do [Git for Windows](https://git-scm.com/download/win).
4. MIRA: `.\venv\Scripts\python.exe mira_webcam.py --drone`
5. DJI Fly: tela da câmera → **•••** → Transmissão → RTMP → cole o endereço → iniciar.

Passo a passo completo, as formas de ligar celular e notebook e a solução de problemas desse caminho estão em [docs/drone-neo.md](docs/drone-neo.md).

### 6.3 O que o modo `--drone` muda

- A barra de cima mostra **MIRA | Drone**.
- Os registros vão para `registros/drone/`.
- **Sem pessoa detectada, não há veredito.** Com várias pessoas vistas de cima, juntar EPIs soltos poderia somar o capacete de um com o colete de outro e dar um CONFORME falso.
- Sem `--fonte`, lê `rtsp://127.0.0.1:8554/neo` (caminho B) e espera a transmissão em vez de fechar.

---

## 7. Como o sistema funciona

![Arquitetura do MIRA](docs/arquitetura.png)

Duas partes, ligadas pelo arquivo do modelo (`.pt`):

1. **Treino** (Google Colab, GPU grátis): os notebooks treinam um **YOLO26n** (Ultralytics) e baixam o arquivo `.pt`.
2. **Execução** (`mira_webcam.py`, no notebook):
   - `abrir_fonte()` abre a câmera, o vídeo ou o stream. Webcam usa DirectShow a 848x480 e 30 FPS. Streams de rede usam FFmpeg com timeout de 5 s e uma thread (`LeitorEmThread`) que fica sempre com o quadro mais novo, para o atraso não acumular.
   - `carregar_modelo()` converte o `.pt` para OpenVINO na 1ª vez (~4x mais rápido no processador).
   - `InferenciaEmThread` roda o modelo numa thread separada, para a tela andar na velocidade da câmera.
   - `avaliar_frame()` dá cada EPI a uma pessoa só: entre as que contêm o centro do EPI, a mais alinhada com ele na horizontal. Fora do drone, o capacete precisa estar nos 40% de cima da pessoa e o colete entre 15% e 85% da altura. Depois decide `OK`, `NAO_CONFORME` ou `SEM_PESSOA`.
   - Estabilização: o status só muda quando ≥70% dos últimos `--janela` quadros concordam.
   - `Registro` grava a planilha e as fotos.

### Classes (ids fixos, compartilhados entre notebooks e script)

| Modelo | id no modelo | id no script | Classe |
|---|---|---|---|
| `mira_ppe.pt` | 0 | 0 `CAPACETE` | capacete |
| | 1 | 1 `SEM_CAPACETE` | cabeça sem capacete |
| | 2 | 2 `COLETE` | colete |
| | 3 | 3 `SEM_COLETE` | sem colete |
| | 4 | 4 `PESSOA` | pessoa |
| `mira_maos.pt` | 0 | 5 `LUVAS` | luvas |
| | 1 | 6 `MAOS` | mão sem luva |
| | 2 | 7 `OCULOS` | óculos |
| | 3 | 8 `ROSTO` | rosto |
| `mira_cinturao.pt` | 0 | 9 `CINTURAO` | cinturão |
| | 1 | 10 `SEM_CINTURAO` | sem cinturão |

As classes do `mira_maos.pt` ganham +5 no script (`DESLOCAMENTO_MAOS`) e as do `mira_cinturao.pt` ganham +9 (`DESLOCAMENTO_CINTURAO`), para não colidir com as do primeiro modelo.

Um EPI conta como **faltando** se a classe positiva não aparecer dentro da pessoa **ou** se a negativa aparecer (ex.: `SEM_CAPACETE`).

---

## 8. Retreinar e adicionar novos EPIs (ex.: bota)

### 8.1 Retreinar o modelo atual

1. Abra `MIRA_treino_colab.ipynb` no [Google Colab](https://colab.research.google.com) (Arquivo → Fazer upload de notebook).
2. **Ambiente de execução → Alterar o tipo → GPU T4 → Salvar**.
3. **Ambiente de execução → Executar tudo** (20 a 30 min).
4. O `mira_ppe.pt` é baixado. Coloque-o na pasta do projeto e **apague a pasta `mira_ppe_openvino_model/`**, para ela ser recriada com o modelo novo.

### 8.2 Colete

**Já está pronto.** O `mira_ppe.pt` detecta `colete` e `sem_colete`, e o MIRA já exige colete.

### 8.3 Bota: o que precisa ser feito

O dataset do `mira_ppe.pt` (Construction Site Safety) **não tem bota**. O dataset **SH17**, usado no `MIRA_treino_maos_colab.ipynb`, tem as classes `shoes` (calçado de segurança) e `foot` (pé). Pela ordem das classes usadas no notebook, devem ser os ids **14** e **6**. **Confirme no `data.yaml` do SH17** (lista `names`) antes de treinar, e veja nas fotos se `foot` significa mesmo "pé sem calçado de segurança".

Caminho sugerido, seguindo o padrão do projeto:

**1. Notebook** `MIRA_treino_maos_colab.ipynb`, célula 4:
```python
MAPA  = {9: 0, 11: 1, 8: 2, 3: 3, 14: 4, 6: 5}
NOMES = ["luvas", "maos", "oculos", "rosto", "bota", "pe"]
```
Execute tudo e baixe o novo `mira_maos.pt` (~2 h).

**2. Script** `mira_webcam.py`:
- Linha 35: `LUVAS, MAOS, OCULOS, ROSTO, BOTA, PE = 5, 6, 7, 8, 9, 10`
- `COR_CLASSE` (linha 45): `BOTA: VERDE, PE: VERMELHO`
- `NOME_TELA` (linha 56): `BOTA: "bota", PE: "pe SEM bota"`
- `EPIS` (linha 46): `"bota": (BOTA, PE)`
- `avaliar_frame()` (linha 139), junto das luvas:
  ```python
  if "bota" in exigidos and (BOTA not in tem or PE in tem):
      faltando.add("bota")
  ```
- `mira_interface.py`, lista `EPIS` (linha 20): `("bota", "Bota", "mira_maos.pt", "câmera que vê o corpo inteiro")`, para a bota aparecer na janela.

**3. Rode:** marque **Bota** na janela, ou `.\venv\Scripts\python.exe mira_webcam.py --epis capacete,colete,bota`

**Cuidados:**
- **Enquadramento:** a câmera precisa ver os pés. A pessoa deve aparecer de corpo inteiro; muito perto, os pés saem do quadro e a bota "falta".
- **A pessoa precisa ser detectada:** o MIRA associa o EPI à caixa da pessoa (com 10% de folga), e cada EPI conta para uma pessoa só. Se a pessoa não for detectada, ele trata o quadro inteiro como uma pessoa (fora do modo drone).
- **Licença:** o SH17 é **CC BY-NC-SA 4.0, só uso não comercial**.
- **Por que não juntar tudo num modelo só:** cada dataset não anota as classes do outro. Misturar ensinaria ao modelo que bota (ou capacete) é "fundo".
- **Testar sem câmera:** `--fonte video.mp4` com um vídeo que mostre pessoas com e sem bota.

### 8.4 Cinturão

O cinturão é um **terceiro modelo** (`mira_cinturao.pt`), ligado com `--modelo-cinturao`. Ele é independente do `--modelo-maos`: uma câmera pode cobrar só capacete, colete e cinturão.

**Treinar (uns 30 a 40 min):**

1. Crie uma conta grátis em [roboflow.com](https://roboflow.com) e copie a chave em **Settings → API Keys** (Private API Key).
2. Abra `MIRA_treino_cinturao_colab.ipynb` no [Google Colab](https://colab.research.google.com) (Arquivo → Fazer upload de notebook).
3. **Ambiente de execução → Alterar o tipo → GPU T4 → Salvar**.
4. No Colab, ícone de **chave** (Secrets) na barra da esquerda: crie `ROBOFLOW_API_KEY` com a chave e ligue o acesso do notebook.
5. **Ambiente de execução → Executar tudo**.
6. Na seção 5 do notebook, **olhe os recortes** de `cinturao` e `sem_cinturao` antes de deixar o treino seguir. Se não mostrarem o que o nome diz, pare.
7. O `mira_cinturao.pt` é baixado. Coloque-o na pasta do projeto. Se for um retreino, **apague a pasta `mira_cinturao_openvino_model/`**.

**Rode:** `.\venv\Scripts\python.exe mira_webcam.py --modelo-cinturao mira_cinturao.pt`

**Cuidados:**
- **Só em câmera de trabalho em altura:** o MIRA não sabe se a pessoa está no chão ou no alto. Com a opção ligada, quem está no chão sem cinturão aparece como NÃO CONFORME.
- **Cinturão escondido** (por baixo do colete ou da roupa, ou pessoa de costas) conta como "falta cinturão".
- **Distância:** o dataset tem mais fotos de perto e de meia distância. Antes de ligar numa câmera de longe ou no drone, teste com um vídeo dela (`--fonte`).
- **Velocidade:** cada modelo a mais soma ~25 ms por quadro no processador. Com mais modelos, a confirmação do status demora mais, porque a `--janela` conta quadros analisados.
- **Dataset:** [harness, do DikshasRoom](https://universe.roboflow.com/dikshasroom/harness-iesi6) (Roboflow Universe), CC BY 4.0. As fotos vêm esticadas para 640x640, então a nota do Colab pode ser melhor que o acerto na câmera real.

---

## 9. Solução de problemas

### Instalação e Python

**1. `source : O termo 'source' não é reconhecido...`**
Você está no PowerShell e `source` é comando do Git Bash. Use `.\venv\Scripts\python.exe mira_webcam.py` (sem ativar) ou `.\venv\Scripts\Activate.ps1`.

**2. `Activate.ps1 não pode ser carregado porque a execução de scripts foi desabilitada`**
Rode uma vez:
```
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```
Ou não ative e use `.\venv\Scripts\python.exe` direto.

**3. `python` abre a Microsoft Store ou "não é reconhecido"**
Instale o Python (seção 3.2) e abra um PowerShell novo. Se ainda abrir a Store: Configurações → Aplicativos → Configurações avançadas de aplicativos → **Aliases de execução de aplicativo** → desligue "python.exe" e "python3.exe".

**4. `ModuleNotFoundError: No module named 'ultralytics'` (ou `cv2`)**
O comando usou o Python do sistema, não o do ambiente. Rode com `.\venv\Scripts\python.exe ...` a partir da pasta do projeto. Se o `venv` não existe, faça a seção 3.3.

**5. `pip install` falha ou alguma versão nova quebrou**
Instale as versões testadas:
```
.\venv\Scripts\python.exe -m pip install "ultralytics==8.4.165" "opencv-python==5.0.0.93" "openvino==2026.4.0"
```

**6. `winget` diz "Please specify one of them using the --source option" e não instala**
Acrescente `--source winget` ao comando, por exemplo `winget install --id Gyan.FFmpeg -e --source winget`.

**7. Programa recém-instalado "não é reconhecido" (scrcpy, ffmpeg...)**
O PowerShell aberto antes da instalação não conhece o caminho novo. Feche e abra outro, ou rode:
```
$env:Path = [Environment]::GetEnvironmentVariable('Path','Machine') + ';' + [Environment]::GetEnvironmentVariable('Path','User')
```

### MIRA

**8. Primeira execução demora / "Exportando modelo para OpenVINO"**
Normal na primeira vez (~1 min). Se aparecer `Sem OpenVINO, usando PyTorch (mais lento)`, funciona do mesmo jeito, só mais devagar. Reinstale o `openvino` se quiser a versão rápida.

**9. `Nao consegui abrir a camera/fonte. Tente --camera 1`**
- Tente `--camera 1` ou `--camera 2`.
- Feche programas que estejam usando a câmera (Teams, Zoom, navegador).
- Configurações → Privacidade e segurança → **Câmera** → permita o acesso a "aplicativos da área de trabalho".

**10. Imagem lenta (FPS baixo no canto)**
Ligue o carregador (no modo bateria o processador fica mais lento), feche programas pesados e tente `--imgsz 416` ou `--imgsz 320`.

**11. Muito alarme falso, ou não detecta**
- Muito NÃO CONFORME falso: `--conf 0.5`, ou `--conf-epi 0.4` se o capacete/colete de verdade não estiver sendo aceito.
- Verde onde não tem EPI (ex.: camisa branca vista como colete): `--conf-epi 0.6`.
- Não detecta EPI: `--conf 0.25`.
- Ilumine bem o local. O modelo foi treinado com fotos de obra tiradas de longe e erra mais com a pessoa muito perto da câmera.

**12. Mudei o `--imgsz` e ficou estranho / troquei o `.pt`**
Apague a pasta `mira_ppe_openvino_model/`. Ela é recriada na próxima execução.

**13. Fica em `SEM SINAL` toda hora**
A câmera de rede ou o drone está perdendo conexão. Aproxime os aparelhos ou verifique o cabo e o Wi-Fi. O MIRA reconecta sozinho e recomeça a análise do zero.

### Drone, caminho A (scrcpy + OBS)

**14. scrcpy: `ERROR: Device is unauthorized`**
Desbloqueie o celular e toque em **Permitir** no aviso "Permitir depuração USB?" (marque "Sempre permitir"). Se o aviso não aparecer: tire e coloque o cabo, escolha "Transferência de arquivos" na notificação USB, ou em Opções do desenvolvedor → "Revogar autorizações de depuração USB" e reconecte.

**15. scrcpy: `no devices` / não acha o celular**
Troque o cabo (alguns só carregam) ou a porta USB e confira se a **Depuração USB** está ligada.

**16. scrcpy no Xiaomi: erros `INJECT_EVENTS` ou `stay_on_while_plugged_in`**
São bloqueios do Xiaomi e não impedem o espelho. Rode `scrcpy --no-audio --no-control`, sem `--stay-awake`.

**17. Janela do scrcpy "Não está respondendo"**
Feche pelo X e rode o scrcpy de novo.

**18. OBS mostra tela preta**
- O scrcpy precisa estar aberto e **não minimizado**.
- Clique em **Captura de janela** → **Propriedades** → em **Janela**, escolha de novo **[scrcpy.exe]...**.
- Se continuar preto, troque o "Método de captura" para **Windows 10 (1903 e superior)**.

**19. O MIRA mostra a webcam do notebook em vez do drone**
O índice da câmera virtual está errado. Aperte Q e tente `--fonte 2`, depois `--fonte 3`. A câmera virtual do OBS precisa estar **iniciada antes** de abrir o MIRA.

**20. O MIRA ficou preto no meio do uso**
O espelho caiu ou foi fechado (Ctrl+C na janela errada?). Rode o scrcpy de novo no PowerShell dele.

### Drone, caminho B (RTMP)

**21. Não acho "Transmissão" no DJI Fly**
Sem o controle RC-N3, o DJI Fly do Neo não oferece a live RTMP. Use o caminho A.

**22. O MIRA fica em `AGUARDANDO DRONE` e o terminal enche de `method DESCRIBE failed: 404 Not Found`**
Normal enquanto a transmissão não chega: o MIRA tenta de novo a cada 3 s. Se a live já estiver no ar, veja o problema 25.

**23. Servidor: `listen udp :8000: bind: Normalmente é permitida apenas uma utilização...`**
Já existe um MediaMTX rodando (aberto em outra janela). Use esse ou feche e abra de novo:
```
Stop-Process -Name mediamtx
```

**24. `WSL ... execvpe(/bin/bash) failed`**
O `bash` do PowerShell é o do WSL. Use o do Git: `& "C:\Program Files\Git\bin\bash.exe" drone/iniciar_servidor.sh`, ou abra o **Git Bash**.

**25. O celular não conecta no servidor**
- O celular e o notebook estão na mesma rede?
- A rede está como **Privada**?
- A regra de firewall da porta 1935 foi criada?
- Se alguém clicou em "Cancelar" no aviso do Windows sobre o `mediamtx.exe`, o Windows criou uma regra de bloqueio. Apague-a em "Windows Defender Firewall com Segurança Avançada" → Regras de Entrada.

Detalhes em [docs/drone-neo.md](docs/drone-neo.md).

---

## 10. Limitações e licenças

- O modelo foi treinado com fotos de obra tiradas do chão e de longe. Erra mais de muito perto e vendo de cima (drone).
- Luvas e óculos só são verificados com `--modelo-maos mira_maos.pt`. Esse modelo acerta menos que o de capacete e colete (mAP50-95: luvas 0,32, óculos 0,31).
- O cinturão só é verificado com `--modelo-cinturao mira_cinturao.pt`, e só deve ser ligado em câmeras de trabalho em altura (seção 8.4). mAP50-95 no teste: cinturão 0,50, sem cinturão 0,58 (medido em só 8 caixas). No teste ele achou só 3 de cada 4 cinturões (recall 0,75).
- **YOLO26 / Ultralytics: AGPL-3.0.** Serve para testes e demonstração; uso comercial precisa de licença da Ultralytics.
- **Dataset Construction Site Safety** (Roboflow): CC BY 4.0.
- **Dataset SH17** (Kaggle): **CC BY-NC-SA 4.0, uso não comercial**. A restrição vale também para o `mira_maos.pt` (luvas e óculos), treinado com ele: a AGPL-3.0 do repositório não libera o uso comercial desse modelo.
- **Dataset harness** ([DikshasRoom, Roboflow Universe](https://universe.roboflow.com/dikshasroom/harness-iesi6)): CC BY 4.0. Uso comercial permitido, com crédito ao autor.
- **Modelos de rosto** (`modelos_rosto/`, do [OpenCV Zoo](https://github.com/opencv/opencv_zoo)): YuNet (`yunet.onnx`, MIT) e SFace (`sface.onnx`, Apache 2.0). Uso comercial permitido.
- scrcpy (Apache 2.0), OBS Studio (GPL-2.0) e MediaMTX (MIT) são programas externos, instalados à parte.
