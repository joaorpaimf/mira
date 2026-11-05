# Fase 1 — Reconhecimento facial: dizer no portal quem estava sem EPI

Vale para os dois repositórios (`mira-mvp` e `mira-portal`). A mesma cópia fica em `mira-portal/.claude/plans/reconhecimento-facial.md`.

Contexto verificado em 05/11/2026:
- Teste feito fora do repositório (pasta temporária), com o YuNet (detecta o rosto) e o SFace (assinatura do rosto), que já vêm no OpenCV 5.0 do `venv`. Com 6 fotos do Ricardo, cada foto foi reconhecida comparando com as outras 5 (similaridade 0,76 a 0,84; o limite é 0,363), inclusive um rosto de 91 px. Ao vivo na webcam, funcionou.
- Hoje o evento é do **frame**, não da pessoa: `Verificador.processar()` (`mira_webcam.py:685`) confirma `status` e `faltando` (união de todas as pessoas) e chama `Registro.salvar()` (`mira_webcam.py:290`) só quando um dos dois muda. `avaliar_frame()` devolve `(caixa, ok, faltando)` por pessoa, com `caixa = None` quando a pessoa está perto demais e o frame inteiro conta como uma pessoa (caso da webcam).
- O portal grava `eventos` por `registrar_evento` (`mira-portal/supabase/migrations/0003_envio.sql:14`) e `eventos_video` por `registrar_video` (`0004_videos.sql:52`). Nenhum dos dois tem campo de pessoa.
- Revisão de 05/11/2026, durante a Fase 2: um rosto leva de 160 a 260 ms neste notebook (YuNet de 90 a 170 ms, SFace de 75 a 146 ms; o motor clássico do OpenCV e o OpenVINO não baixam o SFace de ~40 ms). Feito na thread de inferência, derrubaria a IA de EPI de ~40 para ~4 FPS durante o NAO_CONFORME. Por isso o reconhecimento vai para uma thread própria (item 6). E o `mira-portal` já tem uma `0007_relatorios.sql` (não commitada, de outra sessão): a migração deste plano é a `0008`.

## Decisões deste plano (mudar aqui antes de aprovar, se quiser outra coisa)

- **Só o nome vai para o portal.** Fotos e assinaturas dos rostos ficam só no notebook, na pasta `rostos/` (fora do git). O portal recebe o nome como texto, junto com o evento.
- **Cadastro por pasta:** `rostos/<Nome>/` com as fotos da pessoa (jpg/png). O nome da pasta é o nome que aparece no vídeo e no portal. Sem a pasta, ou com ela vazia, o MIRA funciona como hoje.
- **Reconhece só quem está sem EPI:** o rosto é procurado só nos frames com `NAO_CONFORME` e só dentro da caixa das pessoas com EPI faltando (frame inteiro quando `caixa = None`). Frame conforme não gasta nada.
- **Reconhecimento numa thread própria:** a verificação de EPI segue na velocidade de hoje; a thread de rostos pega sempre o recorte mais recente de quem está sem EPI e descarta os que chegaram enquanto ela estava ocupada.
- **Nome confirmado como o status:** o nome vai no evento se foi reconhecido **3 vezes ou mais** durante o tempo da janela de confirmação (o tempo que os últimos 45 frames analisados levaram). Um acerto isolado não basta.
- **Uma lista de nomes por evento** (`pessoas`), porque o evento é do frame e pode ter mais de uma pessoa sem EPI. Pessoa não reconhecida não entra na lista.
- **Desligado no drone:** de cima o rosto não aparece.
- **Modelos versionados** em `modelos_rosto/` (`yunet.onnx`, 0,2 MB, MIT; `sface.onnx`, 39 MB, Apache 2.0), como os `.pt`. Sem dependência nova no `requirements.txt`.
- Limite de similaridade fixo em 0,363 (o recomendado pelo SFace), sem opção de linha de comando.

## Mudanças no `mira-portal`

1. **What to change:** `supabase/migrations/0008_pessoas.sql` (novo) - `eventos.pessoas text[] not null default '{}'` e `eventos_video.pessoas text[] not null default '{}'`; recriar `registrar_evento` com o parâmetro novo `pessoas text[] default '{}'` (`drop function` da assinatura antiga e `create` da nova, com os mesmos `revoke`/`grant`); `create or replace` da `registrar_video` lendo `evento -> 'pessoas'` (lista vazia se não vier).
   **Why to change:** sem a coluna o nome não tem onde ficar. O `drop` é necessário porque mudar os parâmetros com `create or replace` criaria uma segunda função com o mesmo nome. O valor padrão vazio mantém aceito o evento de um MIRA ainda sem a mudança e os que estão parados na fila.

2. **What to change:** `app/(portal)/registros/page.tsx:27-33`, `:82` e `:196-210` - `pessoas` no tipo `Evento` e no `select`; coluna nova "Pessoa" na lista de registros, com os nomes separados por vírgula; em `NAO_CONFORME` sem nome, "Não identificada" em Cinza Técnico; em `OK`, vazio.
   **Why to change:** é a tela onde o cliente vê cada registro. É ali que aparece "Ricardo, sem capacete".

3. **What to change:** `app/(portal)/videos/page.tsx:42-46`, `:78` e `:146-158` - a mesma coluna "Pessoa" nos eventos do vídeo.
   **Why to change:** arquivo de vídeo usa o mesmo reconhecimento. Sem a coluna, o nome seria gravado e ninguém veria.

4. **What to change:** `README.md` (seção "Ligar o MIRA ao portal") e `CLAUDE.md` (Arquitetura, item Banco) - rodar a `0008` **antes** de atualizar o MIRA; registrar o campo `pessoas` nas duas funções e nas telas. Só essas partes: as mudanças não commitadas dos Relatórios nesses arquivos ficam como estão.
   **Why to change:** o MIRA novo manda o campo `pessoas`. Se o banco ainda não tiver a função nova, o portal recusa o envio e a fila para.

## Mudanças no `mira-mvp`

5. **What to change:** `mira_webcam.py` (perto de `Registro`, `mira_webcam.py:277`) - classe nova `Rostos`: ao abrir, lê `rostos/<Nome>/*`, acha o maior rosto de cada foto (YuNet), guarda a assinatura (SFace) e avisa no terminal quantas pessoas e fotos foram cadastradas e quais fotos ficaram sem rosto. Método `quem(frame, caixa)`: procura rostos na caixa (ou no frame inteiro) e devolve o nome com maior similaridade acima de 0,363, ou `None`.
   **Why to change:** concentra o reconhecimento num lugar só. O `Verificador` só pergunta "quem é?", sem saber como a resposta é calculada.

6. **What to change:** `mira_webcam.py` - classe nova `RostosEmThread` (ao lado de `InferenciaEmThread`): recebe do `Verificador` o frame e as caixas de quem está sem EPI, guarda só o pedido mais recente e, numa thread, chama `Rostos.quem()` para cada caixa; guarda cada nome reconhecido com a hora e o último resultado (caixa → nome) para o desenho. `Verificador.processar` (`mira_webcam.py:685`) e `__init__` (`:655`): em frame `NAO_CONFORME`, entrega o pedido sem esperar; guarda a hora de cada frame junto do `historico`; ao confirmar `NAO_CONFORME`, pega os nomes reconhecidos 3 vezes ou mais desde a hora do frame mais antigo da janela e passa para `Registro.salvar`. Cada pessoa sem EPI ganha o nome do último resultado da thread para a mesma caixa (a caixa mais sobreposta), para o desenho. `zerar()` limpa também os nomes. Ao fechar, a thread para junto com a inferência.
   **Why to change:** reconhecer leva de 160 a 260 ms por rosto; na mesma thread, a verificação de EPI cairia para ~4 FPS e a confirmação do status levaria de 6 a 10 s. Na thread própria, o EPI segue na velocidade de hoje. O nome continua passando por uma confirmação (3 acertos na janela), para um reconhecimento errado isolado não ir para o portal.

7. **What to change:** `mira_webcam.py:818-826` (`desenhar_deteccoes`) - na caixa vermelha da pessoa, o nome antes da falta ("Ricardo | falta: capacete"). Com `caixa = None`, o nome vai na barra de baixo, depois do detalhe.
   **Why to change:** quem está olhando o vídeo vê na hora a mesma informação que vai para o portal, e dá para conferir se o reconhecimento acertou.

8. **What to change:** `mira_webcam.py:277-302` (`Registro`) - coluna nova `pessoas` no fim do `verificacoes.csv` (nomes separados por `|`, como `faltando`). Se o CSV já existir com o cabeçalho antigo, reescreve o arquivo acrescentando a coluna vazia nas linhas antigas.
   **Why to change:** o CSV é o registro principal e o portal segue os campos dele. Sem reescrever, o arquivo ficaria com linhas de 4 e de 5 colunas misturadas.

9. **What to change:** `mira_webcam.py:385-397` (`EnvioPortal.enfileirar`) e `:452-455` (montagem do corpo) - o item da fila leva `pessoas` (em câmera e em vídeo); no envio, item antigo da fila sem `pessoas` vai sem o campo.
   **Why to change:** é o caminho do nome até o portal. Os itens que já estavam na fila antes da mudança não podem travar o envio.

10. **What to change:** `mira_webcam.py:887-891` (`main`) - cria `Rostos` se a pasta `rostos/` tiver alguém e não for `--drone`, e passa para o `Verificador`.
    **Why to change:** liga o reconhecimento sem opção nova: quem não cadastrou ninguém não percebe diferença.

11. **What to change:** `modelos_rosto/yunet.onnx` e `modelos_rosto/sface.onnx` (novos) e `.gitignore` (`rostos/`).
    **Why to change:** os modelos precisam ir junto com o pacote, como os `.pt`. As fotos das pessoas são dado pessoal e não podem ir para o GitHub.

12. **What to change:** `README.md` (seção nova "Reconhecimento de pessoas", depois da 5.1; linha `:220` com a coluna nova; seção 10 com as licenças do YuNet e do SFace), `CLAUDE.md` (Arquitetura: `Rostos`, o histórico de nomes, `rostos/` fora do git), `docs/escopo-mvp.md:28-32` (campo `pessoas` nos dois contratos) e `docs/riscos.md` (LGPD, abaixo).
    **Why to change:** o cadastro é um passo manual (criar a pasta e pôr as fotos) e precisa estar escrito. O contrato com o portal muda.

13. **What to change:** `docs/arquitetura.excalidraw` - caixa "Rostos (rostos/, YuNet + SFace)" ligada ao Verificador, e "pessoas" no texto da seta para o portal.
    **Why to change:** o diagrama acompanha as mudanças do projeto.

## Fora deste plano

- Tela no portal para cadastrar pessoas ou subir fotos (o cadastro é pela pasta no notebook).
- Nome na Visão geral, na tela Câmeras ou nas somas da `0002` (ex.: "quem mais ficou sem EPI").
- Saber qual EPI falta em cada pessoa no portal: o evento continua com a falta do frame inteiro.
- Reconhecimento no drone.
- Foto do momento no portal.

## Riscos

- **LGPD:** foto e assinatura de rosto são dado pessoal sensível (biometria, art. 5º, II e art. 11). Para a demo com o Ricardo não há problema. Para funcionário de cliente, precisa de base legal (consentimento ou a obrigação de fiscalizar EPI da NR-6), aviso aos funcionários e regra de quanto tempo os nomes ficam no portal. Vai para o `docs/riscos.md`.
- **Evento só na mudança:** se o Ricardo sai sem capacete e outra pessoa entra também sem capacete, o status e a falta não mudam e não sai evento novo. O portal fica só com o nome do primeiro.
- **Nome errado:** duas pessoas parecidas, foto ruim no cadastro ou rosto muito pequeno podem dar o nome errado. As 3 confirmações reduzem o risco, mas não zeram. O vídeo mostra só o nome, sem o número de similaridade.
- **CFTV alto ou distante:** rosto pequeno, de cima ou de lado não é reconhecido; o evento vai como "Não identificada". Na demo de webcam funciona bem.
- **FPS da IA:** a thread de rostos divide o processador com a de EPI. Enquanto alguém está sem EPI, a IA de EPI pode ficar um pouco mais lenta (não medido). Frame conforme não muda.
- **Nome atrasado no vídeo:** o nome na caixa vermelha aparece com até ~0,3 s de atraso e pode ficar alguns frames na caixa errada quando duas pessoas sem EPI se cruzam.
- **Arquivo de vídeo:** roda frame a frame mais rápido que o reconhecimento; menos rostos são analisados por segundo de vídeo, e um nome visto por pouco tempo pode não chegar a 3 acertos.
- **Ordem da atualização:** a `0008` tem que rodar no Supabase (pelas suas mãos, no SQL Editor) antes do MIRA novo enviar. Se não, o portal recusa e a fila para até a próxima abertura. Nada se perde.
- **Tamanho do repositório:** +39 MB do `sface.onnx`.
- **Diagrama:** o `docs/arquitetura.png` precisa ser exportado de novo por você depois da mudança.

## What all this shit means

Hoje o MIRA sabe dizer "tem alguém sem capacete", mas não sabe quem. A mudança faz ele reconhecer o rosto da pessoa e mandar para o portal "Ricardo, sem capacete".

Para o MIRA conhecer alguém, você cria no notebook uma pasta com o nome da pessoa e coloca umas fotos do rosto dela, como as 6 que usamos no teste. O nome da pasta é o nome que vai aparecer. Ninguém cadastrado? O MIRA funciona exatamente como hoje.

O MIRA só tenta reconhecer quando vê alguém **sem EPI**, e só olha o rosto dessa pessoa. Quem está tudo certo não é identificado. Para não acusar a pessoa errada por causa de um quadro borrado, o nome só vai para o portal se o MIRA reconhecer a pessoa pelo menos 3 vezes durante o tempo que ele leva para confirmar o NÃO CONFORME, o mesmo cuidado que ele já tem para decidir se está CONFORME ou não.

Reconhecer um rosto é lento (cerca de um quinto de segundo neste notebook). Por isso quem faz isso é um "funcionário separado": o MIRA continua verificando EPI na velocidade de sempre e entrega a imagem de quem está sem EPI para esse segundo trabalhador, que identifica no ritmo dele. Os dois dividem o mesmo processador, então a verificação pode ficar um pouco mais lenta enquanto alguém está sem EPI, mas nada parecido com travar. O nome na caixa do vídeo pode aparecer com uma fração de segundo de atraso.

No vídeo, a caixa vermelha passa a mostrar o nome ("Ricardo | falta: capacete"), então dá para ver na hora se ele acertou. No portal, a lista de registros ganha a coluna "Pessoa". Se o MIRA viu alguém sem EPI mas não reconheceu, aparece "Não identificada".

As fotos e o "mapa do rosto" de cada pessoa ficam só no notebook e nunca vão para a internet nem para o GitHub. Para o portal vai só o nome escrito.

Cuidados:
- **Lei de proteção de dados:** rosto é dado sensível. Para a demonstração com você, tudo bem. Com funcionário de cliente, é preciso autorização ou justificativa legal, e os funcionários precisam saber. Isso entra na lista de riscos.
- **Câmera de segurança alta e longe:** o rosto fica pequeno e o MIRA pode não reconhecer. Na webcam funciona bem. No drone fica desligado, porque de cima não dá para ver o rosto.
- **Duas pessoas seguidas sem o mesmo EPI:** o MIRA só registra quando algo muda. Se uma sai e outra entra com a mesma falta, o portal fica só com o nome da primeira.
- **Antes de atualizar o MIRA**, você precisa rodar um comando no site do Supabase, que eu deixo pronto. Se a ordem for trocada, os registros ficam guardados no notebook e sobem quando o comando for rodado.
