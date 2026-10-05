# Fase 1 — Etapa 1: retreino com luvas e óculos

Referência: `docs/escopo-mvp.md` (etapa 1). Fora deste plano: login, gesto "mostre as mãos", prazo de 10 s, página web e modo obra (etapas 2 a 4).

Contexto verificado:
- SH17 está no Kaggle (14,2 GB, imagens de até 8192x5462, rótulos YOLO, divisão em `train_files.txt`/`val_files.txt`). Ids usados: `3 face`, `8 glasses`, `9 gloves`, `11 hands`.
- **Licença do SH17: CC BY-NC-SA 4.0 (não comercial).** Corrige o que eu disse antes (que a licença do Pexels permitia uso comercial: isso vale para as fotos, não para o dataset anotado).
- O dataset atual (Construction Site Safety) não tem mãos, luvas, rosto nem óculos anotados; o SH17 não tem `sem_capacete`/`sem_colete`.

## Mudanças

1. **What to change:** novo arquivo `MIRA_treino_maos_colab.ipynb` - notebook no mesmo estilo do atual. Ele baixa o SH17 com `kagglehub` (se o Kaggle pedir login, usa `KAGGLE_USERNAME`/`KAGGLE_KEY` dos Secrets do Colab) e mantém só 4 classes: `MAPA = {9: 0, 11: 1, 8: 2, 3: 3}` → `NOMES = ["luvas", "maos", "oculos", "rosto"]`. Usa a divisão do próprio SH17 (val serve de teste) e reduz cada imagem para no máximo 1280 px no lado maior (os rótulos YOLO são normalizados, não mudam). Depois treina YOLO26n (50 épocas, 640 px, batch 32), mostra o mAP por classe e fotos de exemplo, e baixa `mira_maos.pt`.
   **Why to change:** é um **segundo modelo** em vez de juntar os dois datasets num só, como estava em `docs/escopo-mvp.md:50`. Num modelo único, cada dataset ensinaria que as classes do outro são "fundo": as mãos sem rótulo das fotos de obra ensinariam a ignorar mãos, e as cabeças sem capacete do SH17, sem rótulo `sem_capacete`, ensinariam a ignorar a falta de capacete. Com dois modelos, o `mira_ppe.pt` atual não muda, e a obra continua com o modelo que já funciona. A redução para 1280 px evita que decodificar imagens de 8K vire o gargalo de cada época no Colab (o treino usa 640 px de qualquer jeito).

2. **What to change:** `mira_webcam.py:28` - novas constantes `LUVAS, MAOS, OCULOS, ROSTO = 5, 6, 7, 8`, com comentário: são as classes 0..3 do `mira_maos.pt` somadas a `5`.
   **Why to change:** uma só lista de detecções com ids sem colisão. `avaliar_frame`, `COR_CLASSE` e `NOME_TELA` continuam funcionando por id.

3. **What to change:** `mira_webcam.py:38-51` - `COR_CLASSE`: `LUVAS`/`OCULOS` verde, `MAOS` vermelho, `ROSTO` cinza. `NOME_TELA`: `"luva"`, `"mao SEM luva"`, `"oculos"`, `"rosto"`.
   **Why to change:** `desenhar_deteccoes` (`:325`) faz `COR_CLASSE[c]` e quebraria (`KeyError`) com as classes novas.

4. **What to change:** `mira_webcam.py:68-100` (`avaliar_frame`) - novo parâmetro `verificar_maos=False`. Quando `True`: `luvas` falta se `LUVAS` não aparece **ou** `MAOS` aparece na pessoa; `oculos` falta se `OCULOS` não aparece na pessoa. `ROSTO` entra em `epis`, então um rosto sozinho já aciona o caso "pessoa muito perto" (`:82-85`). Docstring atualizada (`faltando` passa a incluir `luvas`/`oculos`).
   **Why to change:** mesma regra do contrato atual (positiva ausente ou negativa presente). Óculos não tem classe negativa no SH17, então vale só "ausente". O `escopo-mvp.md:50` dizia "rosto sem óculos": na prática dá no mesmo, porque a avaliação já é feita dentro da caixa da pessoa.

5. **What to change:** `mira_webcam.py:117` - detalhe do LIBERADO passa de `"Capacete e colete OK"` para `"EPI completo"`.
   **Why to change:** com o modelo de mãos ligado, a frase fica errada.

6. **What to change:** `mira_webcam.py:238-251` (`Verificador`) - recebe `modelo_maos` (ou `None`). Em `processar`, quando existir, roda também `modelo_maos.predict` no mesmo frame, soma `5` às classes, junta as detecções e chama `avaliar_frame(..., verificar_maos=True)`.
   **Why to change:** liga o segundo modelo sem mudar nada quando ele não é passado (modo atual e futura obra).

7. **What to change:** `mira_webcam.py:323-324` (`desenhar_deteccoes`) - não desenhar `ROSTO`, assim como já não desenha `PESSOA`.
   **Why to change:** o rosto é só referência. Uma caixa cinza no rosto polui a tela do totem.

8. **What to change:** `mira_webcam.py:334-352` (`main`) - novo argumento `--modelo-maos` (padrão `None`), carregado com `carregar_modelo` (exporta para `mira_maos_openvino_model/` igual ao atual) e passado ao `Verificador`. Docstring (`:3`, `:5-8`) com o exemplo `--modelo-maos mira_maos.pt`.
   **Why to change:** liga luvas e óculos só quando pedido. A obra (só capacete e colete) roda sem a segunda inferência.

9. **What to change:** `.gitignore:3` - trocar `mira_ppe_openvino_model/` por `*_openvino_model/`.
   **Why to change:** a pasta exportada do segundo modelo entraria no git.

10. **What to change:** `CLAUDE.md` (Comandos, Arquitetura item 1 e "Contrato de classes" `:40-44`) - documentar o segundo notebook, o `mira_maos.pt` (versionado como o `mira_ppe.pt`), o `--modelo-maos`, os ids `5..8` com o deslocamento e a regra de luvas/óculos.
    **Why to change:** o contrato de classes passa a ter dois modelos. Sem isso, um retreino futuro quebra o script sem dar erro.

11. **What to change:** `README.md` (Opções, "Retreinar o modelo" e Limitações `:40-44`) - comando com `--modelo-maos`, o segundo notebook e a linha "SH17: CC BY-NC-SA 4.0, uso não comercial".
    **Why to change:** documentar como rodar e deixar visível a restrição de licença nova.

12. **What to change:** `docs/escopo-mvp.md:50` e seção "Fora do escopo agora" - trocar "juntando o dataset" por "segundo modelo treinado só com SH17" e acrescentar a licença NC do SH17 ao assunto de licenças adiado.
    **Why to change:** manter o escopo igual ao que foi decidido aqui.

## Riscos

- **Licença:** SH17 é não comercial. Ok para a apresentação; antes de vender, precisa de outro dataset ou de fotos próprias. Junta-se ao assunto de licenças adiado.
- **Kaggle:** pode exigir uma conta gratuita no Kaggle e uma chave de API para baixar.
- **Tempo no Colab:** ~2 h (download de 14 GB, redução das imagens, treino). A sessão gratuita pode cair no meio.
- **Acerto:** no artigo do SH17, o YOLOv8n tem mAP50 geral de 58%. Luvas e óculos podem acertar pouco. Só se sabe depois do treino, com a câmera na frente.
- **Velocidade:** duas inferências por frame. O "IA" do painel cai mais ou menos pela metade (~25), e a janela de 45 frames passa de ~1,5 s para ~1,8 s para confirmar.

## What all this shit means

Hoje o MIRA tem um "olho treinado" que só reconhece capacete, colete e pessoa. Para ver luvas e óculos, precisamos de fotos de gente com e sem luvas e óculos, com essas partes marcadas à mão. Existe um pacote pronto com 8 mil fotos assim, o SH17.

Em vez de misturar esse pacote com as fotos antigas num olho só, a proposta é treinar um **segundo olho**, especializado em mãos e rosto. O motivo: as fotos antigas não marcam mãos, e as novas não marcam "cabeça sem capacete". Misturando, cada pacote "desensinaria" o que o outro ensina, como estudar com duas apostilas em que cada uma pulou um capítulo diferente e diz que ele não existe. Com dois olhos separados, o que já funciona (capacete e colete) não piora, e a câmera da obra continua usando só o primeiro.

O treino roda no Google Colab, que é um computador emprestado do Google. Eu deixo a receita pronta, e você aperta "executar tudo" e espera umas 2 horas. No final sai um arquivo novo, que vai para a pasta do MIRA.

No programa, quando esse arquivo novo for ligado, o MIRA passa a exigir também luva nas mãos e óculos no rosto para liberar. Mão sem luva aparece marcada em vermelho. Sem ele ligado, tudo funciona exatamente como hoje.

Pontos de atenção:
- **Licença:** o pacote de fotos novo só pode ser usado sem fins comerciais. Para a apresentação, tudo bem. Para vender, vai ser preciso trocar por outras fotos, de preferência tiradas por vocês.
- **Conta no Kaggle:** pode ser necessário criar uma conta gratuita no site onde o pacote está.
- **Acerto incerto:** luvas e óculos são pequenos, e não dá para garantir a qualidade antes de testar.
- **Um pouco mais lento:** com dois olhos olhando cada imagem, o MIRA demora um pouco mais para decidir. Passa de cerca de 1,5 para cerca de 1,8 segundo, o que ninguém deve notar no totem.

Tela de login, aviso de "mostre as mãos" e limite de 10 segundos ficam para a próxima etapa.
