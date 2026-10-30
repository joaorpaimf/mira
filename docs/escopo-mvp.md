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

- O formato fica a critério da cv, porque o portal ainda não tem tecnologia definida: envio HTTPS com JSON e foto, autenticado por chave por instalação. O contrato será documentado na etapa 3.
- Eventos: início e fim de alerta.
- Sem internet: fila local, reenvia quando voltar.
- Até o portal existir: eventos gravados em arquivo local.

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
