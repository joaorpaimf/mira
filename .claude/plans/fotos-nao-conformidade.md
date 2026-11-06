# Foto da não conformidade no Portal (MIRA + Portal)

Mesmo plano em `mira-mvp/.claude/plans/fotos-nao-conformidade.md`.

Hoje o MIRA salva a foto de cada NÃO CONFORME só no notebook (`registros/fotos/`). O Portal recebe o registro sem a foto. Objetivo: a foto ir para o Portal, como prova em auditoria, **só para a empresa que ligar a opção** (LGPD: a foto mostra o rosto das pessoas).

## Portal

- **What to change:** `supabase/migrations/0009_fotos.sql` (nova) - coluna `empresas.envia_fotos boolean not null default false`; bucket privado `fotos` (só `image/jpeg`, 2 MB), caminho `<id_local do evento>.jpg`; função `evento_aceita_foto(caminho)` (`security definer`, `execute` só para `anon`) que só aceita se existir um evento NÃO CONFORME com esse `id_local` numa empresa com `envia_fotos = true`; política de **insert** para `anon` com essa função; política de **select** para `authenticated` só nas fotos de eventos das câmeras da própria empresa. Sem política de update nem de delete.
- **Why to change:** mesmo desenho do arquivo de vídeo (`0005`): o MIRA não tem login, então a regra fica no banco. A foto não pode ser trocada nem apagada pelo MIRA, e cada empresa só lê as suas. A empresa que não ligou a opção não recebe foto, mesmo que o MIRA mande.

- **What to change:** `app/(portal)/registros/page.tsx:82` - depois de buscar os eventos, gerar numa chamada só (`createSignedUrls`, 10 min) os links das fotos dos NÃO CONFORME da lista; na tabela (`:195`), coluna "Foto" com o link "Ver foto" (abre em outra aba) quando o link existir, e nada quando não houver foto.
- **Why to change:** uma chamada para a lista inteira, sem coluna nova no banco: foto que não existe simplesmente não ganha link. O link vence em 10 minutos e é refeito na atualização automática de 30 s.

- **What to change:** `README.md` - como rodar a `0009` e como ligar a opção de uma empresa (`update empresas set envia_fotos = true where ...`, no SQL Editor).
- **Why to change:** as migrações rodam à mão.

## MIRA

- **What to change:** `mira_webcam.py`, `Registro.salvar` (`:304`) e `EnvioPortal.enfileirar` (`:574`) - num NÃO CONFORME de câmera (não de arquivo de vídeo), depois do evento, entra na fila um item `{"tipo": "foto", "id_local": <do evento>, "caminho": <jpg>}`, só se o `portal.json` tiver `"enviar_fotos": true`. A foto sobe reduzida (no máximo 1280 px de largura, JPEG 80), lida e reduzida na hora do envio.
- **Why to change:** a fila já garante a ordem (o evento chega antes da foto, como o banco exige) e o reenvio sem internet. Reduzir mantém cada foto em uns 100 a 200 KB.

- **What to change:** `mira_webcam.py`, `EnvioPortal._enviar_pendentes` (`:622`) - envio do item `foto` para `/storage/v1/object/fotos/<id_local>.jpg` (`x-upsert: false`). "Duplicate" conta como enviado. **Recusa 4xx da foto tira só a foto da fila**, com aviso, sem parar o envio. Foto apagada do notebook sai da fila com aviso.
- **Why to change:** se a empresa não ligou a opção no Portal, a recusa da foto não pode travar os registros que vêm atrás.

- **What to change:** `portal.exemplo.json`, `README.md`, `CLAUDE.md` e `docs/escopo-mvp.md` (contrato) - a opção `enviar_fotos` e o envio da foto. `docs/arquitetura.excalidraw` - a seta da foto até o Portal (o `.png` você reexporta).
- **Why to change:** documentação e diagrama acompanham a mudança.

## Riscos

- LGPD: a foto mostra o rosto de quem está na cena, inclusive quem está conforme. Por isso fica desligada por padrão e é ligada por empresa (item 4 do `docs/riscos.md`). Não há prazo de apagar as fotos; fica para outro plano.
- Espaço: o plano gratuito do Supabase tem 1 GB de Storage. A 150 KB por foto, cabem umas 6 a 7 mil fotos somando todas as empresas (item 9 dos riscos).
- Evento antigo, que já estava no Portal antes, fica sem foto.

## What all this shit means

Hoje, quando o MIRA pega alguém sem EPI, ele tira uma foto, mas ela fica guardada só no computador da obra. No Portal, o gestor vê o registro escrito, sem a imagem. Numa auditoria, o registro escrito vale menos que a foto.

Com a mudança, a foto vai junto para o Portal, e na tela de Registros aparece "Ver foto" ao lado de cada não conformidade. Só quem é da empresa consegue abrir, e o link vale por poucos minutos, como o de baixar vídeo.

Como a foto mostra o rosto das pessoas, isso vem desligado e vocês ligam por empresa, quando o cliente concordar. Se uma empresa não ligou e o MIRA mandar a foto mesmo assim, o Portal recusa só a foto, e o resto continua chegando normal. Sem internet, a foto espera na fila e sobe quando a conexão voltar, como os registros.

Dois cuidados: o espaço gratuito do Supabase aguenta alguns milhares de fotos, e ainda não existe regra para apagar fotos antigas.
