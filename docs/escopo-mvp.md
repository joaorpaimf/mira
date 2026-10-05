# Escopo do MVP — CV do MIRA

Decidido em 03–04/10/2026. Referência para os planos (Fase 1) de cada etapa.

## Contexto

- O MIRA é um serviço de verificação de EPI por assinatura: **cv** (este repositório) + **portal** (em construção, fora daqui) + **bot de WhatsApp** (pronto, ligado só ao portal).
- Meta: construir funcionando, testar em situação real e **gravar** para a apresentação, prevista para ~18/10/2026.
- A cv roda em dois cenários: **totem** (início do turno) e **obra** (câmeras CFTV).

## Totem (etapa prioritária)

- Local dedicado (cabine ou parede livre), para só uma pessoa aparecer no quadro.
- Câmera: webcam USB externa no totem; a embutida do notebook serve para desenvolver.
- Interface: **página web local** em tela cheia, com visual caprichado.
- Fluxo:
  1. O colaborador escolhe o nome numa lista com busca e informa a data de nascimento.
  2. A tela pede **"mostre as mãos"**.
  3. A cv verifica **capacete, colete, luvas e óculos**.
  4. Libera assim que confirmar. Se não confirmar em **10 s**, registra **BLOQUEADO** com os itens faltantes.
- Toda tentativa é registrada com horário, resultado, itens faltantes e **foto** (a foto também serve de prova contra fraude no login).
- Verifica de novo a cada login, sem trava de "já verificado hoje" (permite demonstrar com várias pessoas).
- Lista de colaboradores: vem do portal. Até o portal existir, vem de um arquivo local no mesmo formato, que também fica como cópia para funcionar sem internet.
- O portal mostra quem passou, quem foi bloqueado, quem não foi e o horário de cada check.

## Obra

- Notebook como servidor local, **2 câmeras** (Intelbras Mibo e/ou câmera do local).
- EPIs verificados: **capacete e colete** (luvas e óculos ficam pequenos demais de longe).
- Sem identificação: só operários na área, eventos anônimos com foto.
- Interface: **página web** com o mosaico das câmeras.
- Alerta:
  - Infração confirmada → câmera com **borda vermelha** e **um bipe** no início.
  - Botão **"ciente"**, no monitor local ou no portal; o primeiro clique vale para os dois.
  - Depois do "ciente", se a infração continuar por **5 min**, dispara de novo.
  - Quando a cena **normaliza**, o alerta **fecha sozinho**. Valor assumido, a validar: nenhuma pessoa sem EPI por 10 s seguidos.

## Ligação cv → portal

- O formato fica a critério da cv, porque o portal ainda não tem tecnologia definida: envio HTTPS com JSON e foto, autenticado por chave por instalação. O contrato será documentado na etapa 3.
- Eventos: check do totem; início e fim de alerta da obra.
- Leitura: lista de colaboradores.
- Sem internet: fila local, reenvia quando voltar.
- Até o portal existir: eventos gravados em arquivo local.

## Decisões técnicas

- **Um programa só, com dois modos** (`totem` e `obra`), que compartilham o detector, a avaliação, o registro e o envio.
- Detector: **YOLO26 (Ultralytics) por enquanto**.
- Luvas e óculos: **segundo modelo** (`mira_maos.pt`) treinado só com o **SH17**; o modelo atual de capacete e colete não muda. Não se juntam os datasets porque cada um não anota as classes do outro. Luva conta como faltando se não aparece luva ou se aparece mão sem luva; óculos, se não aparecem óculos na pessoa.
- O retreino roda no Google Colab, executado pelo usuário; o resultado volta como `mira_ppe.pt`.

## Etapas (cada uma com sua Fase 1)

1. Retreino com luvas e óculos.
2. Página do totem, com login e fluxo de verificação.
3. Envio ao portal com fila local.
4. Obra: mosaico, alerta e "ciente".

Se o prazo apertar, sai primeiro o envio ao portal (fica só o arquivo local). O retreino e a obra não saem.

## Fora do escopo agora

- Bot de WhatsApp.
- Troca do detector por alternativa de licença permissiva e o documento comparando licenças (YOLO26 é AGPL-3.0; o SH17 é CC BY-NC-SA 4.0, não comercial). Fica para depois da apresentação.
- Identificação de operários na obra.
