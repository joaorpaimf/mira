# Apagar fotos e vídeos com mais de 7 dias (Portal e MIRA)

Pedido do usuário (06/11/2026): sugestão 5, "de semana em semana". Hoje as fotos das não conformidades e os vídeos marcados ficam para sempre, no Supabase (Storage, 1 GB no plano gratuito) e no notebook. Isso pesa na LGPD (rosto de quem estava na cena) e no espaço.

O plano mexe em dois repositórios: `mira-portal` e `mira-mvp`. O mesmo plano está nos dois.

## Decisões que este plano pede

1. **Prazo:** li "de semana em semana" como **guardar 7 dias**. A limpeza roda **todo dia de madrugada** e apaga o que passou de 7 dias, então nada fica mais de 8 dias. Se a ideia era outra (ex.: guardar 30 dias e limpar uma vez por semana), é trocar o número antes de aprovar.
2. **Chave de administrador do Supabase (`service_role`):** hoje ela só pode ser usada na tela Usuários. Apagar arquivo do Storage exige a API dele com essa chave (o Supabase não deixa apagar arquivo por SQL). O plano usa a chave em **mais um lugar**: a rota de limpeza, que só a Vercel chama (com uma senha própria, `CRON_SECRET`). Não fica exposta na tela nem no navegador.

## O que fica e o que sai

- **Sai:** a foto de cada NÃO CONFORME (bucket `fotos`) e o arquivo do vídeo marcado (bucket `videos`), no Supabase e no notebook.
- **Fica:** todos os registros (data, hora, câmera, status, EPI, pessoa), os vídeos analisados e os eventos deles, os resumos e os relatórios. Os números, a planilha e o PDF não mudam.
- **Fica:** o cadastro de rostos (`rostos/`), as fotos tiradas à mão com a tecla **S** e a planilha `verificacoes.csv` do notebook.

## Mudanças no Portal (`mira-portal`)

- **What to change:** `supabase/migrations/0012_limpeza.sql` (nova) - função `arquivos_antigos(p_bucket text, p_antes timestamptz, p_limite int)` que lista os caminhos dos arquivos do bucket criados antes da data (lê `storage.objects`), `security definer`, `execute` **só** para `service_role` (nem `anon` nem `authenticated`). Só aceita os buckets `fotos` e `videos` (nunca `logos`).
- **Why to change:** o Storage não lista arquivo por data em subpastas (vídeo fica em `<id>/video.mp4`); a função entrega a lista certa para a rota apagar.

- **What to change:** `app/api/limpeza/route.ts` (nova) - `GET` que só roda com o cabeçalho `Authorization: Bearer <CRON_SECRET>` (a Vercel manda sozinha); sem ele, 401. Para `fotos` e depois `videos`: pede à `arquivos_antigos` até 1.000 caminhos com mais de 7 dias e apaga com `storage.remove` em lotes de 100; repete até não sobrar ou até 50 lotes por execução (o resto vai no dia seguinte). Devolve quantos apagou de cada bucket e loga.
- **Why to change:** quem apaga é o servidor, uma vez por dia, sem ninguém precisar lembrar.

- **What to change:** `vercel.json` (novo) - `crons: [{ "path": "/api/limpeza", "schedule": "0 6 * * *" }]` (6h UTC, 3h de Brasília; no plano Hobby a Vercel roda em algum momento dessa hora).
- **Why to change:** agenda da limpeza diária.

- **What to change:** `proxy.ts` - o `matcher` deixa `/api/limpeza` de fora (hoje toda rota sem login é mandada para `/login`, e a Vercel não tem login).
- **Why to change:** sem isso a chamada da Vercel nunca chega à rota. A proteção da rota passa a ser a `CRON_SECRET`.

- **What to change:** `lib/supabase/admin.ts` e `CLAUDE.md` - o comentário e a regra "a `service_role` só na tela Usuários" passam a dizer "só na tela Usuários e na rota de limpeza".
- **Why to change:** a regra continua escrita e fechada, com os dois únicos usos.

- **What to change:** `app/(portal)/registros/page.tsx` e `videos/page.tsx` - texto curto embaixo das tabelas: "Fotos ficam 7 dias no Portal." / "O arquivo do vídeo fica 7 dias no Portal." Nada mais muda: depois de apagado, o "Ver foto" e o "Baixar vídeo" já somem sozinhos (a tela só mostra o link quando o arquivo existe).
- **Why to change:** o cliente sabe por que uma não conformidade antiga não tem foto.

- **What to change:** `README.md` - seção nova "Fotos e vídeos ficam 7 dias": o que sai e o que fica, rodar a `0012`, criar a `CRON_SECRET` na Vercel (Production, sensível; qualquer texto aleatório longo) e como ver se rodou (Vercel → Cron Jobs / Logs).
- **Why to change:** passos que só você pode fazer.

## Mudanças no MIRA (`mira-mvp`)

- **What to change:** `mira_webcam.py` - função `limpar_arquivos_antigos(pasta)`, chamada ao abrir o MIRA e depois a cada 6 horas (numa thread própria, leve, que roda com ou sem Portal ligado): apaga de `registros/fotos/`, `registros/videos/`, `registros/drone/fotos/` e `registros/drone/videos/` os arquivos com mais de 7 dias (`DIAS_GUARDAR = 7`, pela data de modificação). **Não apaga** arquivo que ainda está na fila do Portal (`fila_portal.jsonl`), para não perder um envio que estava esperando internet. Escreve no terminal quantos apagou, só quando apagou algum.
- **Why to change:** o notebook guarda as mesmas fotos e vídeos, com o mesmo problema de LGPD e de espaço.

- **What to change:** `README.md`, `CLAUDE.md` e `docs/escopo-mvp.md` - prazo de 7 dias e o que fica.
- **Why to change:** documentação.

## Riscos

- O que for apagado não volta. Foto de uma não conformidade de 10 dias atrás deixa de existir; se um cliente precisar guardar como prova, ele baixa antes dos 7 dias.
- A chave de administrador passa a ser usada em um segundo lugar (a rota de limpeza). Se a `CRON_SECRET` vazar, o máximo que alguém faz é rodar a limpeza antes da hora (só apaga o que já passou de 7 dias).
- No plano Hobby da Vercel a hora exata varia dentro da hora marcada; se a Vercel pular um dia, o dia seguinte apaga tudo.
- Notebook com a data errada no relógio pode apagar antes ou depois do prazo.
- Sem a `0012` ou sem a `CRON_SECRET`, a limpeza do Portal não roda (avisa no log da Vercel); a do notebook roda do mesmo jeito.

## What all this shit means

Hoje as fotos e os vídeos ficam guardados para sempre, no Portal e no notebook. Isso enche o espaço grátis do Supabase e guarda o rosto das pessoas sem prazo, o que é ruim para a LGPD.

Com a mudança, tudo o que tiver mais de 7 dias é apagado sozinho: no Portal, toda madrugada, por um agendamento da Vercel; no notebook, quando o MIRA abre e a cada 6 horas. Some só a foto e o arquivo do vídeo. Os registros, os números, a planilha e o relatório em PDF continuam com tudo, para sempre. Nas telas, o "Ver foto" e o "Baixar vídeo" simplesmente não aparecem mais nos registros antigos, e uma frase avisa que eles ficam 7 dias.

Duas coisas para você decidir: se 7 dias é o prazo certo, e se tudo bem usar a chave de administrador do Supabase também nessa limpeza (ela fica só no servidor, e a rota só roda com uma senha que a Vercel manda). Depois de aprovado, você roda um SQL no Supabase e cria uma variável na Vercel.
