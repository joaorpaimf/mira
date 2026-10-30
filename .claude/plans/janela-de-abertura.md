# Fase 1 — Janela de abertura e escolha dos EPIs (`--epis`)

Contexto verificado em 30/10/2026:
- Hoje o MIRA só abre pela linha de comando. Capacete e colete são verificados sempre. Luvas e óculos entram juntos, com `--modelo-maos`, e o cinturão entra com `--modelo-cinturao`. Não há como pedir "só cinturão" nem "colete e óculos".
- Decidido com o usuário: uma janela do Windows (Tkinter), não uma página web. O mosaico sai do escopo.
- O Tkinter já vem no Python do venv (Python 3.14.7, Tk 9.0), então o `requirements.txt` não muda.
- Este plano parte das mudanças do cinturão, que ainda não estão em commit.

## Mudanças

1. **What to change:** `mira_webcam.py:41` - novo dicionário `EPIS`, que liga o nome de cada EPI às classes dele: `capacete` (CAPACETE, SEM_CAPACETE), `colete` (COLETE, SEM_COLETE), `luvas` (LUVAS, MAOS), `oculos` (OCULOS) e `cinturao` (CINTURAO, SEM_CINTURAO).
   **Why to change:** concentra num lugar só a relação entre o nome usado em `--epis` e na janela e as classes dos modelos. A validação (item 4) e o filtro (item 3) usam esse dicionário.

2. **What to change:** `mira_webcam.py:96-142` (`avaliar_frame`) - `verificar_maos` e `verificar_cinturao` dão lugar a `exigidos`, o conjunto de EPIs cobrados (padrão `{"capacete", "colete"}`). Cada regra só roda se o EPI estiver no conjunto, inclusive capacete e colete. As regras não mudam, e a docstring é atualizada. O parâmetro não se chama `epis` porque a função já usa esse nome para a lista de detecções (`:110`).
   **Why to change:** é o que permite "só cinturão" ou "colete e óculos". Hoje capacete e colete são sempre cobrados, e luvas e óculos só podem ser ligados juntos.

3. **What to change:** `mira_webcam.py:335-372` (`Verificador`) - o construtor passa a receber `exigidos`, em vez de deduzir pelos modelos carregados. Em `processar`, antes de avaliar e de devolver a lista para desenhar, são descartadas as detecções de EPIs não exigidos. `PESSOA` e `ROSTO` sempre ficam.
   **Why to change:** com só o cinturão escolhido, o `mira_ppe.pt` continua rodando, porque é ele que acha a pessoa, e continua achando capacetes e coletes. Sem o filtro, a tela mostraria "SEM capacete" em vermelho com o painel em CONFORME. Além disso, um capacete solto no quadro acionaria o caso "pessoa muito perto".

4. **What to change:** `mira_webcam.py:506-538` (`main`) - novo argumento `--epis`, uma lista separada por vírgula com os nomes do item 1.
   - Sem `--epis`, tudo fica como hoje: capacete e colete; luvas e óculos se vier `--modelo-maos`; cinturão se vier `--modelo-cinturao`.
   - Com `--epis`, o `mira_ppe.pt` carrega sempre. O modelo de mãos só carrega se a lista tiver `luvas` ou `oculos`, e o de cinturão só se tiver `cinturao`. `--modelo-maos` e `--modelo-cinturao` passam a indicar só o arquivo (padrão `mira_maos.pt` e `mira_cinturao.pt`).
   - O programa sai com mensagem de erro (`ap.error`) se a lista estiver vazia, tiver um nome desconhecido ou se faltar o arquivo de algum modelo necessário.
   - `:531-533`: "Nao consegui abrir a camera/fonte" passa a sair com código 1 (`sys.exit`) em vez de 0.
   - A docstring do topo (`:1-15`) ganha o exemplo `--epis cinturao`.

   **Why to change:** a janela só monta um comando, então a escolha dos EPIs precisa existir no próprio programa. Com o padrão igual ao de hoje, os comandos atuais, o README e a demo continuam funcionando. O código de saída é como a janela fica sabendo que algo deu errado.

5. **What to change:** `mira_interface.py` (novo) - janela Tkinter com:
   - **O que verificar:** uma caixa de marcar para cada EPI (Capacete, Colete, Luvas, Óculos, Cinturão), com capacete e colete já marcados. Ao lado, lembretes curtos: luvas e óculos são para câmera de perto; cinturão, só para câmera de trabalho em altura. Se o arquivo do modelo não estiver na pasta, a caixa fica desligada e mostra "(falta mira_xxx.pt)".
   - **Câmera:** escolha de uma entre cinco opções: Webcam (número); Arquivo de vídeo (com botão "Procurar..."); Câmera de rede (endereço `rtsp://`); Drone pelo celular/OBS (número da câmera virtual, seção 6.1); Drone por RTMP (seção 6.2).
   - **Iniciar:** confere se há pelo menos um EPI marcado e se a câmera escolhida está preenchida. Depois roda `mira_webcam.py` com `--epis` e a fonte, como outro processo (`subprocess`, com o mesmo Python da janela).
   - **Com o MIRA aberto:** o botão fica desligado e uma linha de status mostra a última mensagem do programa ("Exportando modelo...", "Carregando modelo...", "MIRA rodando..."). No rodapé aparecem as teclas: Q fecha, F tela cheia, S foto.
   - **Quando o MIRA fecha:** o botão volta. Se o programa saiu com erro, uma caixa de aviso mostra as últimas linhas da mensagem.
   - Fechar a janela com o MIRA aberto pergunta se é para fechar o MIRA também.
   - `--conf`, `--imgsz` e `--janela` ficam fora da janela e usam o padrão.

   **Why to change:** é a interface pedida. Rodar o MIRA como outro processo evita juntar a janela do Tkinter e a do OpenCV no mesmo programa, já que as duas querem controlar a tela. Também aproveita sem mudança a tela cheia, a reconexão e o drone. É uma câmera por vez porque cada MIRA carrega os seus modelos e divide o processador.

6. **What to change:** `MIRA.bat` (novo) - entra na pasta do arquivo e abre `venv\Scripts\pythonw.exe mira_interface.py`, sem janela preta. Antes, se faltar o `venv` ou o Tkinter, escreve o que fazer e espera uma tecla.
   **Why to change:** permite abrir com duplo clique, sem PowerShell. O `pythonw` não mostra erro nenhum: sem essa checagem, num computador sem `venv` ou sem Tkinter o duplo clique não faria nada, sem explicação.

7. **What to change:** `README.md`:
   - árvore do pacote (`:35-58`), com `MIRA.bat` e `mira_interface.py`;
   - seção 4 dividida em 4.1 "Pela janela (MIRA.bat)", que também ensina a criar o atalho na área de trabalho, e 4.2 "Pela linha de comando", com o conteúdo de hoje;
   - tabela de opções (`:146-158`), com `--epis` e o novo papel de `--modelo-maos` e `--modelo-cinturao`;
   - seção 8.3 (`:347-352`): saem `verificar_maos` e a sugestão de `--itens`. A bota passa a ser mais um nome em `EPIS` e em `exigidos`, e mais uma caixa na janela.

   **Why to change:** o README é o manual de quem instala e usa o MIRA. A seção 8.3 cita um parâmetro que vai deixar de existir.

8. **What to change:** `CLAUDE.md`:
   - Comandos: `MIRA.bat`, `python mira_interface.py` e `--epis`;
   - Arquitetura: novo item para a janela de abertura, `avaliar_frame` com `exigidos` e o filtro em `processar`;
   - Contrato de classes (`:55`): o que é verificado depende de `--epis`, e um EPI novo precisa entrar em `EPIS` e na janela.

   **Why to change:** sem isso, o próximo EPI (a bota, por exemplo) pode entrar só no modelo e nunca aparecer para ser escolhido.

9. **What to change:** `docs/escopo-mvp.md`:
   - `:18`: "página web com o mosaico das câmeras" passa a ser a janela de abertura, sem mosaico (decidido em 30/10/2026);
   - `:43`: a etapa 2 perde o "mosaico";
   - `:34`: os EPIs de cada câmera são escolhidos na janela ou com `--epis`.

   **Why to change:** o escopo é a referência dos próximos planos, e hoje ainda manda fazer uma página web com mosaico.

10. **What to change:** `docs/arquitetura.excalidraw` - textos `z2l` (a execução começa pela janela), `cli_t` (janela de abertura e `--epis`) e `e2t` (passo novo "escolhe a câmera e os EPIs"; o passo 3 deixa de dizer "os dois equipamentos"). Depois, reexportar o `docs/arquitetura.png` (fundo branco, export em dark mode).
    **Why to change:** o diagrama mostra a CLI e o passo a passo, e os dois mudam.

## Riscos

- **Base sem commit:** as mudanças do cinturão (código, documentação e `mira_cinturao.pt`) ainda não estão em commit, e este plano mexe nos mesmos arquivos. Vale fazer os commits do cinturão antes da Fase 2. Senão os dois trabalhos ficam misturados no histórico.
- **PNG do diagrama:** o export pendente do cinturão ainda não foi feito (`docs/arquitetura.png` é de 15/10). Dá para fazer um export só, no fim deste plano.
- **Mosaico:** assumi que ele sai de vez, inclusive do monitor local. Se o monitor local ainda for ter mosaico, o item 9 muda.
- **Uma câmera por vez:** a janela não abre duas câmeras ao mesmo tempo. Para isso, continua sendo pelo PowerShell.
- **A tela cheia cobre a janela de abertura:** para voltar a ela, aperte Q (fecha o MIRA) ou F (sai da tela cheia).
- **Mensagens do programa:** com o `pythonw` não há janela preta. O que o MIRA escreve a cada verificação só aparece na linha de status, e o registro completo continua na planilha.
- **A planilha não diz quais EPIs foram cobrados:** se escolhas diferentes forem usadas no mesmo dia, uma linha CONFORME de "só cinturão" fica igual a uma de "capacete e colete".
- **Sem `--epis`, nada muda,** nem o que aparece na tela: o filtro do item 3 deixa passar as mesmas classes de hoje.
- **Plano da bota** (`.claude/plans/botas.md`, não aprovado): os itens 5 a 7 dele (`epis` e `--epis`) ficam cobertos por este plano. Se ele for retomado, precisa ser reescrito: a bota vira mais um nome em `EPIS`, com os ids 11 e 12.

## What all this shit means

Hoje, para usar o MIRA, alguém precisa abrir uma tela preta e digitar um comando. E as escolhas são poucas: capacete e colete são cobrados sempre, luvas e óculos só podem ser ligados juntos, e o cinturão é um extra.

Com a mudança, entra no Windows um ícone do MIRA. Com dois cliques abre uma janela que tem:
- uma lista com os cinco equipamentos (capacete, colete, luvas, óculos e cinturão), para marcar quais aquela câmera vai cobrar, em qualquer combinação: só cinturão, colete e óculos, os cinco;
- a escolha da câmera: webcam, um vídeo gravado, câmera de segurança da rede ou drone;
- um botão **Iniciar**.

Depois disso o vídeo abre como hoje, com as mesmas teclas.

Alguns detalhes que evitam confusão:
- **Só aparece na tela o que foi escolhido.** Se a câmera cobra só o cinturão, o MIRA não desenha capacete nem "sem capacete". Seria estranho ver um aviso vermelho de capacete com a faixa de baixo dizendo CONFORME.
- **Equipamento sem "olho" fica apagado.** Se faltar na pasta o arquivo que reconhece um equipamento, a opção dele fica cinza, com o motivo escrito ao lado.
- **Abrir pela primeira vez demora.** A janela mostra o que o MIRA está fazendo ("preparando o modelo", "carregando"), para ninguém achar que travou.
- **Se der erro** (câmera que não abre, por exemplo), a janela mostra uma mensagem em vez de simplesmente não abrir nada.
- **Quem prefere digitar comandos** continua digitando, e os comandos de hoje funcionam igual. Também passa a dar para escolher os equipamentos por comando.

O manual, o documento de escopo e o desenho da arquitetura são atualizados junto. O documento de escopo ainda manda fazer uma página na internet com várias câmeras lado a lado, ideia que saiu.

Pontos de atenção:
- **Primeiro, salvar o trabalho do cinturão no GitHub.** Os dois trabalhos mexem nos mesmos arquivos. Se o cinturão não for salvo antes, as duas coisas ficam embaralhadas no histórico.
- **Uma câmera por vez** pela janela. Para várias câmeras ao mesmo tempo, continua sendo pelo comando.
- **O vídeo abre em tela cheia e cobre a janela.** Para voltar, Q fecha o vídeo e F sai da tela cheia.
- **A planilha de registros não anota o que estava sendo cobrado.** Se num dia a câmera cobrar só cinturão e no outro capacete e colete, as linhas de "CONFORME" ficam iguais.
- **O desenho da arquitetura** vai precisar ser exportado de novo por você no site do Excalidraw. Dá para juntar com o export que ficou pendente do cinturão.
- **Mosaico:** entendi que ele sai de vez, inclusive da tela do computador local. Se não for isso, me avise.
