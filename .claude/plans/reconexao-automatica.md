# Fase 1 — Reconexão automática da câmera

Status: salvo para o futuro, ainda não aprovado.

Escopo: webcam e câmera de rede (RTSP/HTTP). Arquivo de vídeo continua encerrando no fim do arquivo.

1. **What to change:** `mira_webcam.py:195-196` (`abrir_fonte`) - para fonte que não é índice de webcam nem arquivo, abrir com `cv2.CAP_FFMPEG` e os parâmetros `CAP_PROP_OPEN_TIMEOUT_MSEC=5000` e `CAP_PROP_READ_TIMEOUT_MSEC=5000` (suportados no OpenCV 5.0.0 instalado no venv).
   **Why to change:** bug. Quando a rede cai, o `cap.read()` do FFmpeg pode ficar travado ~30 s em vez de retornar `False`. Nesse tempo a tela fica congelada no último frame (inclusive com LIBERADO) e o `Q` não responde. Com o limite, a queda é detectada em até 5 s.

2. **What to change:** `mira_webcam.py:364-366` (loop do `main`) - quando `cap.read()` falhar e a fonte não for arquivo (`inferencia` não é `None`): não sair do loop. Liberar o `cap`, imprimir `[hh:mm:ss] Sem sinal, reconectando...` e tentar `abrir_fonte(fonte)` a cada 3 s até abrir e ler um frame. Entre as tentativas, exibir um frame preto 848x480 com o painel `SEM_SINAL` e continuar tratando as teclas (`Q` sai, `F` alterna tela cheia). Ao reconectar, imprimir `[hh:mm:ss] Camera reconectada` e seguir o loop normal. Para arquivo de vídeo, manter o `break`.
   **Why to change:** bug de disponibilidade. Hoje qualquer falha de leitura (Wi-Fi oscilando, câmera reiniciando, cabo USB mexido) fecha o programa, e a portaria fica sem verificação até alguém abrir de novo.

3. **What to change:** `mira_webcam.py:113-126` (`desenhar_painel`) - novo status `SEM_SINAL`: cor `AMARELO`, texto `SEM SINAL`, detalhe `Reconectando a camera...`.
   **Why to change:** o operador precisa ver que a câmera caiu. Sem isso, a tela mostraria o último status válido ou "AGUARDANDO", que dão a entender que o sistema está funcionando.

4. **What to change:** `mira_webcam.py:235-245` (`Verificador`) e `mira_webcam.py:273-298` (`InferenciaEmThread`) - método para zerar o estado: `historico` vazio, `status_confirmado = "SEM_PESSOA"`, `faltando_confirmado = set()` e `resultado` da thread de volta ao padrão (`([], [], "SEM_PESSOA", set())`, fps 0). Chamar logo após a reconexão, antes do primeiro frame novo, quando nenhuma inferência antiga ainda está em andamento.
   **Why to change:** segurança. Sem zerar, depois da reconexão o painel continua com o status de antes da queda (ex.: LIBERADO) até a janela de 45 frames se renovar, e essa decisão velha seria aplicada a quem está na frente da câmera agora.

5. **What to change:** `CLAUDE.md` (seção Arquitetura, item Webcam/RTSP) e `README.md:29` (Opções) - uma linha cada: a leitura de webcam/RTSP reconecta sozinha a cada 3 s e mostra `SEM SINAL` enquanto isso.
   **Why to change:** manutenção. A documentação hoje descreve o loop sem reconexão.

Riscos que ficam:
- Durante cada tentativa de abrir a câmera (até 5 s), a janela não responde a teclas, porque a abertura bloqueia o loop principal.
- Se a mesma pessoa estiver na frente da câmera antes e depois da queda, ela é registrada de novo no `verificacoes.csv` (o estado foi zerado).
- A abertura inicial (`mira_webcam.py:347-350`) não muda: se a câmera não abrir na partida, o programa continua saindo com erro, para que endereço ou senha errados apareçam na hora.
- Quedas e reconexões aparecem só no terminal, não no `verificacoes.csv`.

Os números de linha são do commit `0138a14`; conferir antes de implementar.

## What all this shit means

Hoje, se a câmera perde a conexão por um instante (o Wi-Fi oscila, falta luz na câmera, alguém esbarra no cabo), o MIRA simplesmente fecha. A portaria fica sem verificação até alguém perceber e abrir o programa de novo. O plano faz o programa se comportar como uma TV que perde o sinal: ele mostra um aviso e fica tentando de novo sozinho.

Item por item:

1. **Não ficar esperando para sempre.** Quando a internet cai, o programa às vezes fica "pendurado" esperando a imagem por meio minuto, com a última cena congelada na tela. Se essa cena era um LIBERADO, o operador pode achar que está tudo certo. A mudança define um limite: se em 5 segundos não chegar imagem, o programa entende que caiu.

2. **Tentar de novo em vez de fechar.** Quando perceber a queda, o programa tenta reconectar a cada 3 segundos, até conseguir. O operador não precisa fazer nada. A tecla Q continua fechando o programa normalmente. Vídeo gravado continua como está: ao acabar, fecha.

3. **Aviso na tela.** Enquanto a câmera estiver fora, a faixa de baixo fica amarela com "SEM SINAL — Reconectando a câmera...". Assim o operador sabe que o sistema não está verificando ninguém naquele momento.

4. **Começar do zero quando voltar.** O MIRA decide olhando o último segundo e meio de imagens. Se ele guardasse o que viu antes da queda, poderia mostrar LIBERADO para uma pessoa que chegou durante a queda e ainda nem foi analisada. Por isso, quando a câmera volta, ele esquece tudo o que viu antes e analisa de novo.

5. **Atualizar as instruções.** As instruções do projeto passam a dizer que o programa se reconecta sozinho.

O que continua igual ou tem pequenos efeitos colaterais:
- A cada tentativa de reconexão, a tela pode ficar alguns segundos sem responder às teclas.
- Se a mesma pessoa estava na frente da câmera antes e depois da queda, ela aparece duas vezes na planilha de registros.
- Se a câmera já estiver fora do ar quando o programa é aberto, ele continua fechando com erro, para você perceber na hora se o endereço ou a senha estão errados.
- As quedas aparecem só na janela de texto do terminal, não na planilha de registros.
