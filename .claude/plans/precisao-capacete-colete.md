# Fase 1 — Menos verde falso em capacete e colete (multidão, camisa branca)

Contexto (05/11/2026): com muita gente na câmera, principalmente de camisa branca, o MIRA marca capacete/colete onde não tem. Trabalho na worktree `../mira-mvp-precisao` (branch `precisao-capacete-colete`, saída do `ricardo`), para não mexer na pasta que está em uso na exposição. Merge no `ricardo` só quando o usuário avisar que a exposição terminou. Ponto 3 (retreino com imagens da câmera) fica fora.

Hoje (`mira_webcam.py`):
- `--conf` 0,35 vale para todas as classes (`Verificador.detectar`, `:632`).
- `avaliar_frame` (`:143-144`) dá um EPI a **toda** pessoa cuja caixa contém o centro dele (com 10% de folga). Com pessoas sobrepostas, o mesmo colete/capacete vale para duas ou mais pessoas, e a parte de cima ou de baixo da caixa não importa.

## Mudanças

1. **What to change:** `mira_webcam.py` (`main`, `:793`) - novo argumento `--conf-epi` (padrão `0.5`): confiança mínima só para as classes positivas `CAPACETE` e `COLETE`. O `--conf` (0,35) continua para as outras classes (pessoa, `SEM_*`, mãos, cinturão). Passar o valor ao `Verificador`.
   **Why to change:** o verde falso vem do capacete/colete detectado com pouca certeza. Subir só essas duas classes corta o falso positivo sem deixar de achar pessoas nem as classes negativas (que já levam ao vermelho).

2. **What to change:** `mira_webcam.py` (`Verificador.__init__` e `processar`, `:608-643`) - guardar `conf_epi` e, depois do filtro de `self.classes`, descartar `CAPACETE`/`COLETE` com confiança abaixo dele. Não muda o `predict` (continua com `--conf`).
   **Why to change:** um único `predict` por modelo, sem custo de tempo; o filtro é só uma lista.

3. **What to change:** `mira_webcam.py` (`avaliar_frame`, `:141-158`) - cada EPI (positivo ou negativo, de qualquer modelo) vai para **uma pessoa só**: entre as pessoas que o contêm (`dentro()`, como hoje), a de menor distância horizontal entre o centro do EPI e o centro da pessoa, dividida pela largura da pessoa; empate fica com a caixa menor. A pessoa só avalia os EPIs que ficaram com ela.
   **Why to change:** é o que faz o colete de um "emprestar" verde ao vizinho em multidão.

4. **What to change:** `mira_webcam.py` (`avaliar_frame`) - fora do drone (`frame_inteiro=True`), faixa de altura dentro da caixa da pessoa: centro de `CAPACETE`/`SEM_CAPACETE` nos 40% de cima; centro de `COLETE`/`SEM_COLETE` entre 15% e 85% da altura. Fora da faixa, o EPI não conta para aquela pessoa (pode contar para outra). No drone (visto de cima) não há faixa. Os outros EPIs (luvas, óculos, cinturão) não têm faixa. Docstring atualizada.
   **Why to change:** um capacete na altura da cintura de alguém é de outra pessoa (atrás dela), e um colete na altura da cabeça também. No drone a vista de cima põe o capacete no meio da caixa, por isso a faixa não vale lá.

5. **What to change:** `CLAUDE.md` (Comandos `:17` e `avaliar_frame` `:41`), `README.md` (tabela de opções `:179`, `:339`, `:407`, dicas `:486-487`) - `--conf-epi`, uma pessoa por EPI e as faixas de altura.
   **Why to change:** manual de uso e contexto dos próximos planos.

6. **What to change:** `docs/arquitetura.excalidraw` - textos "conf 0.35, imgsz 480" (vira "conf 0.35 (capacete/colete 0.5), imgsz 480"), "avaliar_frame() associa EPI a cada pessoa" (vira "cada EPI a uma pessoa só") e a lista da CLI (`--conf-epi`). Reexportar `docs/arquitetura.png` (fundo branco, export em dark mode).
   **Why to change:** o diagrama mostra esses valores e a regra.

## Como vou conferir

- Script de teste no scratchpad (fora do repo) chamando `avaliar_frame` com caixas montadas à mão: duas pessoas sobrepostas com um colete só (só uma fica OK), capacete na cintura (não conta), drone sem faixa, pessoa sozinha (igual a hoje).
- Rodar o MIRA da worktree com `--fonte` num vídeo, se houver um, para ver que abre e desenha sem erro. Não abro webcam nem mexo na pasta `mira-mvp` durante a exposição.

## Riscos

- **Colete/capacete de verdade com certeza entre 0,35 e 0,5:** passa a dar NÃO CONFORME (erro para o lado seguro). O valor 0,5 é um chute inicial; o certo é ajustar com um vídeo da câmera. Ajustável por `--conf-epi` sem mexer no código, mas a janela de abertura não tem campo para isso.
- **Faixas de altura em ângulos estranhos:** pessoa agachada, inclinada ou caixa cortada pela borda da imagem pode deixar o capacete fora dos 40% de cima. Câmera de CFTV muito de cima (quase drone) pode precisar das faixas desligadas, e hoje só o modo drone desliga.
- **Pessoa não detectada:** se o modelo não acha a pessoa de trás, o EPI dela pode ficar com a da frente (se cair na faixa certa). A mudança reduz, mas não elimina.
- **Camisa branca continua sendo vista como colete com certeza alta** em alguns casos: isso só o retreino (ponto 3) resolve.
- **Sem testes no repo:** a conferência é manual e por script avulso.

## What all this shit means

- **Mais exigência para dar verde (1 e 2):** hoje o MIRA aceita um capacete ou colete quando tem só 35% de certeza. É como um porteiro que libera quem "parece" estar de colete. Passa a exigir 50% só para capacete e colete. Gente de camisa branca, que às vezes "parece" colete, deixa de ganhar verde. O lado ruim: um colete de verdade mal enquadrado pode virar vermelho. Errar para o vermelho é mais seguro do que errar para o verde, e o número pode ser ajustado depois.
- **Um colete para uma pessoa só (3):** hoje, se duas pessoas estão uma na frente da outra, o colete de uma conta para as duas. É como emprestar o crachá: os dois passam. Agora cada colete ou capacete fica só com a pessoa mais alinhada com ele.
- **Capacete na cabeça, colete no tronco (4):** um capacete na altura da cintura de alguém é, na verdade, de quem está atrás. O MIRA passa a olhar só a parte de cima da pessoa para capacete e o meio para colete. No drone, que filma de cima, essa regra fica desligada, porque lá a cabeça aparece no meio da pessoa.
- **Manual e diagrama (5 e 6):** o manual e o desenho do sistema passam a contar essas regras novas e a opção de ajuste.
- **Exposição:** tudo é feito numa cópia separada da pasta. O MIRA que está rodando agora não muda. Só junto as mudanças na pasta principal quando você avisar que a exposição acabou.
