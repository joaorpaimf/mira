# MIRA com o drone DJI Neo

O MIRA verifica capacete e colete no vídeo ao vivo do DJI Neo. Tudo roda no notebook: sem servidor alugado e sem internet obrigatória.

## Como funciona

```
DJI Neo ──► celular (app DJI Fly) ──RTMP──► MediaMTX no notebook ──RTSP──► MIRA (--drone)
```

- O SDK do Neo é fechado. O vídeo sai pela live RTMP do próprio DJI Fly.
- O MediaMTX recebe em `rtmp://<IP_DO_NOTEBOOK>:1935/neo` e entrega em `rtsp://127.0.0.1:8554/neo`, que é a fonte padrão do `--drone`.
- O modo drone muda quatro coisas:
  - a barra de cima mostra `MIRA | Drone`;
  - os registros vão para `registros/drone/`;
  - sem pessoa detectada não há veredito (EPIs soltos na imagem não contam, para não misturar o capacete de um com o colete de outro);
  - se a live ainda não começou, a tela mostra `AGUARDANDO DRONE`; se cair, mostra `SEM SINAL` e reconecta sozinho, começando a análise do zero.
- Recomendado: só capacete e colete. `--modelo-maos` funciona junto com `--drone`, mas luvas e óculos ficam pequenos demais vistos de longe (ver [escopo-mvp.md](escopo-mvp.md), seção Obra).

## 1. Instalar (uma vez)

**MediaMTX.** Baixe o `mediamtx_vX.Y.Z_windows_amd64.zip` em [github.com/bluenviron/mediamtx/releases](https://github.com/bluenviron/mediamtx/releases) (testado com a v1.21.2). Extraia o `mediamtx.exe`, o `mediamtx.yml` e o `LICENSE` dentro da pasta `drone/` do repositório. Use a configuração padrão que vem no zip, sem alterar nada. Esses arquivos não vão para o git.

**ffmpeg** (só para o simulador):

```
winget install --id Gyan.FFmpeg -e --source winget
```

Depois feche e abra o terminal, para o `ffmpeg` entrar no PATH.

## 2. Liberar o notebook na rede (uma vez por rede)

O celular precisa conseguir abrir uma conexão no notebook, na porta 1935.

1. **Rede como "Privada".** Redes de roteador de celular costumam entrar como "Pública", e nelas o Windows bloqueia conexões de entrada. Para mudar: Configurações → Rede e Internet → Wi-Fi → propriedades da rede → Tipo de perfil de rede → **Privada**. Também dá pelo PowerShell como administrador:
   ```
   Set-NetConnectionProfile -InterfaceAlias "Wi-Fi" -NetworkCategory Private
   ```
2. **Porta 1935.** No PowerShell ou Prompt como administrador:
   ```
   netsh advfirewall firewall add rule name="MIRA drone RTMP" dir=in action=allow protocol=TCP localport=1935 profile=private
   ```
3. **Aviso do Windows.** Na primeira vez que o MediaMTX abre, o Windows pergunta se permite o acesso. Marque **Redes privadas** e clique em **Permitir**. Se clicar em "Cancelar", o Windows cria regras que *bloqueiam* o `mediamtx.exe`, e elas valem mais que a liberação da porta. Para desfazer: "Windows Defender Firewall com Segurança Avançada" → Regras de Entrada → apague as regras `mediamtx` que têm o ícone de bloqueio.

## 3. Ligar celular e notebook (escolha uma forma)

**A — Controle RC-N3 + roteador do celular (recomendado).** O Neo conversa com o controle RC-N3, e o celular fica preso ao controle pelo cabo. Assim o Wi-Fi do celular fica livre: ative o roteador (hotspot) do celular e conecte o notebook nessa rede. O notebook ganha um IP dessa rede, que o `iniciar_servidor.sh` mostra.

**B — Só o celular, com ancoragem USB.** O Neo conecta no celular por Wi-Fi, e o celular liga no notebook pelo cabo USB com "Ancoragem USB" (Android) ou "Acesso Pessoal" (iPhone). **Não é garantido** que o celular entregue a live ao notebook por esse caminho. Teste antes (seção 4).

**C — Sem RTMP (Android).** Espelhe a tela do celular no notebook com o [scrcpy](https://github.com/Genymobile/scrcpy). Capture a janela do scrcpy no OBS, recortando a interface do DJI Fly para sobrar só o vídeo, e ligue a **Câmera Virtual** do OBS. Depois rode:

```
python mira_webcam.py --drone --fonte N
```

`N` é o índice da câmera virtual (0, 1, 2...). Use `--drone` para manter as regras do modo drone. Nessa forma não precisa de MediaMTX nem de firewall.

## 4. Testar a rede antes do voo

1. Terminal 1:
   ```
   bash drone/iniciar_servidor.sh
   ```
   O script mostra os endereços `rtmp://<ip>:1935/neo`. Use o da rede em que o celular está.
2. Terminal 2:
   ```
   python mira_webcam.py --drone
   ```
   A tela fica em `AGUARDANDO DRONE`.
3. No celular, instale o **Larix Broadcaster**, crie uma conexão com a URL `rtmp://<ip>:1935/neo` e transmita a câmera do celular.
4. Em poucos segundos a câmera do celular aparece no MIRA. Se aparecer, a rede e o firewall estão certos. Se não aparecer, veja "Problemas comuns".

Sem celular, o simulador publica um vídeo em loop no lugar do drone:

```
bash drone/simular_drone.sh video.mp4
```

## 5. Configurar o DJI Fly (uma vez)

Com o Neo conectado, vá em **Configurações → Transmissão → Live Streaming Platforms → RTMP** e cole `rtmp://<ip>:1935/neo`.

Se a live estiver no ar e o MIRA continuar em `AGUARDANDO DRONE`, olhe o terminal do MediaMTX: ele mostra em que caminho a live chegou (`is publishing to path '...'`). Se não for `neo`, rode:

```
python mira_webcam.py --drone --fonte rtsp://127.0.0.1:8554/<caminho>
```

## 6. Ordem de uso no dia

1. `bash drone/iniciar_servidor.sh` (terminal 1).
2. `python mira_webcam.py --drone` (terminal 2): a tela fica em `AGUARDANDO DRONE`.
3. Decolar o Neo.
4. Iniciar a live no DJI Fly. O vídeo aparece no MIRA em alguns segundos.

Se a live cair, o MIRA mostra `SEM SINAL` e volta sozinho quando a live voltar. Teclas: `Q` sai, `F` alterna a tela cheia, `S` salva uma foto em `registros/drone/`.

## O que esperar

- **Atraso:** de 1 a 3 s entre o que o drone vê e a tela do MIRA. Pode passar disso com sinal fraco; nesse caso, baixe a resolução ou o bitrate da live no DJI Fly.
- **Detecção vista de cima:** o modelo foi treinado com fotos de obra tiradas do chão. Voe baixo e perto, com as pessoas de corpo inteiro no quadro. Pessoa que o modelo não reconhece fica sem veredito.
- **Segurança de voo:** o Neo **não tem desvio de obstáculos**. Voe com margem do andaime.

## Problemas comuns

| Sintoma | O que conferir |
|---|---|
| MIRA fica em `AGUARDANDO DRONE` | Servidor ligado? Live iniciada no DJI Fly? Caminho diferente de `neo` (seção 5)? |
| DJI Fly ou Larix não conectam | IP de outra rede, rede como "Pública", porta 1935 fechada ou regra de bloqueio do `mediamtx` (seção 2). |
| Vídeo trava ou o atraso cresce | Baixe a resolução ou o bitrate da live no DJI Fly. |
| `SEM SINAL` com frequência | Sinal fraco entre drone, celular e notebook. Aproxime os aparelhos. |
