# Correções após a Fase 2 de `drone-neo.md`

Status: executado sem passar pela Fase 1, a pedido explícito do usuário ("corrija antes das fases"), só para as três correções abaixo. Elas são os achados do relatório da Fase 3 de `drone-neo.md`.

1. **What to change:** `mira_webcam.py`, `abrir_fonte` (ramo de rede) e nova classe `LeitorEmThread` - a fonte de rede passa a ser lida numa thread que guarda só o quadro mais recente. `read()`, `isOpened()` e `release()` mantêm o mesmo contrato do `cv2.VideoCapture`, então o `main` e o `aguardar_fonte` não mudam. Webcam e arquivo não passam por esse ramo.
   **Why to change:** bug de latência. Com o loop principal abaixo do FPS do stream, o atraso cresceu de 3,9 s para 35,5 s em menos de um minuto. O MediaMTX descartou quadros ("reader is too slow"), a imagem corrompeu e houve um `SEM SINAL` falso.
2. **What to change:** `drone/.gitignore` - acrescentar `/auto.crt` e `/auto.key`.
   **Why to change:** segurança. O MediaMTX v1.21.2 gera um certificado e uma chave privada em `drone/` toda vez que inicia.
3. **What to change:** `docs/drone-neo.md:27` e `drone/simular_drone.sh:11` - trocar por `winget install --id Gyan.FFmpeg -e --source winget`.
   **Why to change:** sem `--source`, o winget achou o pacote em duas fontes e saiu com código 0 sem instalar nada.

## What all this shit means

1. **Sempre a imagem mais nova.** Hoje, quando o notebook fica ocupado, o MIRA atende as imagens do drone em fila e vai ficando atrasado: chegou a mostrar o que aconteceu meio minuto antes. Com a correção, um ajudante separado só recebe as imagens e deixa na mesa apenas a mais recente; o MIRA sempre pega essa e as velhas vão para o lixo. Se o notebook ficar lento, a tela fica menos fluida, mas não atrasada.
2. **Esconder a chave secreta.** O programa da central de vídeo cria uma chave secreta na pasta do drone. A correção marca essa chave para nunca ir para o repositório.
3. **Comando de instalação que funciona.** O manual passa a dizer de qual "loja" baixar o programa de vídeo; sem isso, a instalação terminava sem instalar nada e sem avisar.
