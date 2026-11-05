# Fase 1 — Conectar o MIRA ao portal (etapa 3: envio com fila local)

Vale para os dois repositórios (`mira-mvp` e `mira-portal`). A mesma cópia fica em `mira-portal/.claude/plans/envio-portal.md`.

Contexto verificado em 04/11/2026:
- O `mira-mvp` só grava em arquivo: `Registro.salvar()` (`mira_webcam.py:236`) escreve uma linha em `registros/verificacoes.csv` a cada mudança de status confirmado (`mira_webcam.py:407`), exceto `SEM_PESSOA`. Não há código de rede, e o `requirements.txt` não tem biblioteca HTTP.
- O portal lê do Supabase (projeto já criado, URL no `.env.local`). A tabela `eventos` tem os mesmos campos do CSV, sem a foto. A RLS só permite leitura, e o portal não usa a chave `service_role`.
- O `docs/escopo-mvp.md` pede envio por HTTPS com JSON, autenticado por chave, e uma fila local que reenvia quando a internet volta.

## Decisões deste plano (mudar aqui antes de aprovar, se quiser outra coisa)

- **Sem servidor novo.** O MIRA chama uma função do próprio banco (`registrar_evento`) pela API do Supabase, com a chave pública (publishable). A função só aceita o evento se vier com a **chave da câmera**. Assim a `service_role` continua fora de tudo, e o portal (Next.js) não muda.
- **Uma chave por câmera** do portal (não por instalação). A chave diz de qual câmera, e portanto de qual empresa, é o evento. O banco guarda só o hash da chave.
- **O que é enviado:** os mesmos eventos do CSV, ou seja, cada mudança para OK ou NAO_CONFORME, com data e hora, status e EPIs faltando. Início e fim de alerta ficam para quando o alerta existir.
- **Sem foto** nesta etapa (o portal ainda não mostra fotos). A foto continua salva no notebook.
- **Configuração num arquivo local** `portal.json` (fora do git), que diz para qual câmera do portal vai cada fonte do MIRA. Sem esse arquivo, o MIRA funciona como hoje, só gravando no CSV.

## Mudanças no `mira-portal`

1. **What to change:** `supabase/migrations/0003_envio.sql` (novo) - adicionar `cameras.chave_hash text unique` e `eventos.id_local uuid unique`; criar a função `registrar_evento(chave, id_local, data_hora, status, faltando)` (`security definer`, `search_path = ''`, `execute` liberado só para `anon`), que acha a câmera pelo `sha256` da chave, recusa chave errada com erro e grava o evento com `on conflict (id_local) do nothing`; criar `nova_chave_camera(camera_id)` (sem `execute` para `anon`/`authenticated`, só roda no SQL Editor), que gera uma chave aleatória, grava o hash e devolve a chave uma única vez.
   **Why to change:** o banco hoje não aceita escrita nenhuma. A função abre uma porta estreita: grava só evento, só na câmera dona da chave, e as checagens de status e EPI das tabelas continuam valendo. O `id_local` impede evento duplicado quando a fila reenvia algo que já tinha chegado. Guardar só o hash faz um vazamento do banco não entregar as chaves.

2. **What to change:** `README.md` - nova seção "Ligar o MIRA ao portal": rodar a `0003`, gerar a chave de uma câmera com `select public.nova_chave_camera('<id>')` e onde colocar a chave no `mira-mvp`; tirar a frase "ainda não envia os registros"; trocar "Fotos do NÃO CONFORME não vão para o portal nesta versão" por uma frase que siga valendo.
   **Why to change:** a ligação depende de passos feitos à mão no Supabase. Sem o roteiro, ninguém consegue repetir a ligação numa instalação nova.

3. **What to change:** `CLAUDE.md` (seção Arquitetura, item Banco) - registrar a escrita pela `registrar_evento`, a chave por câmera com hash e o `id_local`.
   **Why to change:** o arquivo hoje diz "RLS só de leitura". Isso continua certo para as tabelas, mas deixa de ser o quadro todo, e uma sessão futura poderia "consertar" a função achando que ela é um furo.

## Mudanças no `mira-mvp`

4. **What to change:** `mira_webcam.py` - nova classe `EnvioPortal` (ao lado de `Registro`, `mira_webcam.py:225`): lê o `portal.json`; cada evento ganha um `id_local` (uuid) e a hora com fuso (`datetime.now().astimezone()`), entra no fim de `registros/fila_portal.jsonl` e acorda uma thread que manda os pendentes para `<url>/rest/v1/rpc/registrar_evento` com `urllib` (biblioteca padrão, sem dependência nova), timeout de 10 s. Se der certo, o evento sai da fila. Se falhar por rede ou 5xx, tenta de novo a cada 30 s. Se o portal recusar a chave (4xx), para de tentar, avisa no terminal e mantém os eventos na fila. Ao abrir, a fila que sobrou da última vez é enviada primeiro.
   **Why to change:** é o envio com fila local que o escopo pede. A fila em arquivo sobrevive a queda de internet e a fechar o programa. A thread separada faz o vídeo não travar enquanto espera a rede.

5. **What to change:** `mira_webcam.py:236` (`Registro.salvar`) e `main()` (`mira_webcam.py:585` e `:646`) - o `Registro` recebe o `EnvioPortal` (ou nada) e, depois de gravar a linha no CSV, entrega o mesmo evento a ele; no `main`, criar o `EnvioPortal` com o identificador da fonte (índice da webcam como `"0"`, `"video"` para qualquer arquivo, `"drone"`, ou o endereço RTSP como foi digitado) e, ao fechar, dar até 3 s para os pendentes saírem.
   **Why to change:** o CSV continua sendo o registro principal e não muda. O portal recebe exatamente o que o CSV recebe. Os 3 s no fim evitam deixar para a próxima vez o último evento, que é o que a pessoa acabou de ver na tela.

6. **What to change:** `portal.exemplo.json` (novo) e `.gitignore` - o exemplo tem `url`, `chave_publica` e `cameras` (`{"0": "<chave>", "video": "<chave>", "drone": "<chave>", "padrao": "<chave>"}`, onde `padrao` vale para fonte não listada); o `.gitignore` ganha `portal.json`.
   **Why to change:** a chave da câmera é segredo da instalação e não pode ir para o GitHub. O exemplo mostra o formato sem expor nada.

7. **What to change:** `README.md` (nova seção "Envio ao portal", ligada à seção 5 de registros), `CLAUDE.md` (Arquitetura: `EnvioPortal`; Observações: `portal.json` fora do git) e `docs/escopo-mvp.md` (seção "Ligação cv → portal": trocar "o contrato será documentado na etapa 3" pelo contrato: endpoint, campos, chave por câmera, `id_local`, fila; e "Até o portal existir" pelo comportamento sem `portal.json`).
   **Why to change:** o escopo prometia documentar o contrato nesta etapa. README e CLAUDE.md precisam dizer onde a configuração mora e o que acontece sem ela.

8. **What to change:** `docs/arquitetura.excalidraw` - acrescentar uma caixa "Portal (Supabase + site)" com uma seta saindo do Registro ("eventos via HTTPS, fila local em registros/fila_portal.jsonl").
   **Why to change:** o diagrama acompanha as mudanças do projeto, e essa é a primeira ligação do MIRA com fora do notebook.

## Fora deste plano

- Foto do NÃO CONFORME no portal (precisa do Storage do Supabase e de tela nova no portal).
- Alerta, "ciente" e eventos de início e fim de alerta (etapa 2).
- Atualização sozinha da tela do portal: o evento aparece ao recarregar a página.
- Tela no portal para gerar ou trocar a chave de câmera (continua pelo SQL Editor).
- Campo na janela de abertura para a chave (a configuração fica no `portal.json`).

## Riscos

- **Passos manuais no Supabase:** a `0003` e a geração da chave rodam no SQL Editor, pelas suas mãos. Eu não tenho acesso de escrita ao banco. O teste de ponta a ponta só acontece depois disso.
- **Hora do notebook:** o evento vai com a hora do notebook. Relógio errado coloca o evento no dia errado do portal.
- **Vídeo gravado:** rodando um arquivo de vídeo, os eventos chegam com a hora em que o MIRA analisou, não a hora da gravação.
- **Chave vazada:** quem tiver a chave de uma câmera consegue mandar eventos falsos para aquela câmera (só para ela). A saída é gerar uma chave nova com `nova_chave_camera`, que invalida a antiga.
- **Supabase pausado:** no plano gratuito o projeto pausa depois de 7 dias sem uso. Os eventos ficam na fila e sobem quando o projeto voltar.
- **Diagrama:** o `docs/arquitetura.png` precisa ser exportado de novo por você depois da mudança.

## What all this shit means

Hoje o MIRA anota tudo num caderno que fica no notebook, e o portal mostra um caderno de mentirinha, preenchido com exemplos. A mudança faz o MIRA, toda vez que anota alguma coisa no caderno dele, mandar uma cópia para o portal pela internet. O cliente abre o site e vê o que a câmera dele viu.

Como o portal sabe que o aviso é verdadeiro? Cada câmera cadastrada no portal ganha uma **senha própria**, que fica num arquivo no notebook do MIRA. O portal só aceita o aviso se vier com a senha certa, e essa senha só serve para aquela câmera. Ninguém consegue, com ela, ler os dados de ninguém nem escrever em outra câmera. O portal guarda a senha embaralhada, então nem quem olhar o banco descobre qual é.

E se a internet cair? O MIRA guarda os avisos numa **pilha de "a enviar"** no próprio notebook e tenta de novo a cada 30 segundos. Quando a conexão volta, a pilha esvazia sozinha. Se o programa for fechado com aviso na pilha, ele manda na próxima vez que abrir. Cada aviso tem um número único, então mandar duas vezes não cria registro repetido.

Se ninguém configurar a senha, o MIRA continua funcionando exatamente como hoje, só anotando no caderno local.

Nesta primeira versão, as **fotos** de quem estava sem EPI continuam só no notebook, e o site **não se atualiza sozinho**: é preciso recarregar a página para ver o evento novo.

Para funcionar, você vai precisar fazer duas coisas no site do Supabase: colar e rodar um comando que eu deixo pronto, e gerar a senha de cada câmera. Eu escrevo o passo a passo. Depois disso, eu testo rodando um vídeo no MIRA e conferindo se o evento aparece no portal.

Atenção a dois detalhes: o horário que aparece no portal é o do relógio do notebook, então ele precisa estar certo. E quando você roda um vídeo gravado, o horário é o do momento em que o MIRA analisou o vídeo, não o da gravação.
