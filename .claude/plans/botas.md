# Fase 1 — Bota de segurança

Referências: `README.md` seção 8.3 (caminho sugerido para bota) e `docs/escopo-mvp.md` ("Um programa só, com cada câmera configurada com os EPIs que verifica").

Contexto verificado:
- O dataset do `mira_ppe.pt` (Construction Site Safety) não tem bota. O SH17, já usado no `MIRA_treino_maos_colab.ipynb`, tem `shoes` e `foot`.
- Ids no SH17: `shoes` = 14, `foot` = 6. Foram deduzidos da ordem das classes que já usamos (3 face, 8 glasses, 9 gloves, 11 hands) e **ainda não foram conferidos no dataset**. A mudança 2 confere antes de treinar.
- Hoje `verificar_maos` liga luvas **e** óculos juntos. Não há como pedir "capacete, colete e bota" sem exigir também luvas e óculos.

## Mudanças

1. **What to change:** `MIRA_treino_maos_colab.ipynb` célula 8 - `MAPA = {9: 0, 11: 1, 8: 2, 3: 3, 14: 4, 6: 5}` e `NOMES = [..., "bota", "pe"]`. Atualizar a tabela da célula 7 e o título e a introdução da célula 0 (também bota).
   **Why to change:** o SH17 anota mãos, rosto e pés nas mesmas fotos. Por isso as classes novas entram no `mira_maos.pt` sem o problema de "classe vira fundo" que impediu juntar os dois datasets. Os ids 0..3 não mudam, então o contrato atual continua igual.

2. **What to change:** `MIRA_treino_maos_colab.ipynb` - nova célula entre a 8 (filtra) e a 10 (treina). Ela procura um `.yaml` com `names` no SH17 e, se achar, para com erro se `names[14] != "shoes"` ou `names[6] != "foot"`. Depois conta as caixas de `bota` e `pe` no treino e mostra 8 recortes de cada.
   **Why to change:** os ids foram deduzidos e não conferidos. Também não sabemos o que o SH17 chama de `foot`: pé descalço, ou pé com calçado que não é de segurança. Se `pe` tiver poucas caixas, ou se `bota` incluir tênis comum, o treino de ~2 h é desperdiçado. Os recortes deixam o usuário decidir antes de treinar.

3. **What to change:** `MIRA_treino_maos_colab.ipynb` célula 15 - texto final com o comando `--epis capacete,colete,bota`.
   **Why to change:** a instrução de uso precisa mostrar a opção nova (mudança 7).

4. **What to change:** `mira_webcam.py:35` - `LUVAS, MAOS, OCULOS, ROSTO, BOTA, PE = 5, 6, 7, 8, 9, 10`. `:45-66`: `COR_CLASSE` com `BOTA` verde e `PE` vermelho; `NOME_TELA` com `"bota"` e `"pe SEM bota"`.
   **Why to change:** são os ids 4 e 5 do modelo somados ao `DESLOCAMENTO_MAOS`. Sem as entradas novas, `desenhar_deteccoes` (`:480`) quebra com `KeyError`.

5. **What to change:** `mira_webcam.py:86-128` (`avaliar_frame`) - trocar `verificar_maos=False` por `epis`, o conjunto de EPIs exigidos (padrão `{"capacete", "colete"}`). Cada verificação só roda se o EPI estiver no conjunto. A bota falta se `BOTA` não aparece **ou** se `PE` aparece na pessoa. Docstring atualizada.
   **Why to change:** segue a regra do contrato (positiva ausente ou negativa presente) e separa a bota de luvas e óculos.

6. **What to change:** `mira_webcam.py:324-354` (`Verificador`) - o construtor recebe `epis` e repassa para `avaliar_frame`, no lugar de `self.modelo_maos is not None`.
   **Why to change:** a decisão de quais EPIs exigir sai de "o modelo de mãos foi carregado?" e vai para a configuração.

7. **What to change:** `mira_webcam.py:488-515` (`main`) - novo argumento `--epis`, lista separada por vírgula (`capacete,colete,luvas,oculos,bota`). Sem ele, o padrão é o comportamento de hoje: `capacete,colete`, mais `luvas,oculos` com `--modelo-maos`. O programa sai com mensagem de erro se aparecer um nome desconhecido, ou se `luvas`/`oculos`/`bota` vier sem `--modelo-maos`. Docstring do topo (`:5-10`) com o exemplo.
   **Why to change:** dá para ligar a bota só nas câmeras que veem o corpo inteiro, sem forçar luvas e óculos (que o escopo deixa só para a câmera de perto). O padrão igual ao de hoje não quebra os comandos atuais nem a demo com webcam.

8. **What to change:** `mira_maos.pt` - substituir pelo modelo retreinado, em commit separado, depois que o usuário rodar o Colab (como no `d01e093`).
   **Why to change:** o código das mudanças 4 a 7 funciona com o `mira_maos.pt` atual, mas esse modelo nunca detecta bota. Com `--epis ...,bota` daria sempre "falta bota" até o modelo novo chegar.

9. **What to change:** `CLAUDE.md` (Comandos, Arquitetura item 1, Contrato de classes `:46-52`) - `--epis`, notebook com 6 classes e o `MAPA` novo, ids `BOTA, PE = 9, 10`, regra da bota.
   **Why to change:** sem isso, um retreino futuro quebra o contrato de classes sem dar erro.

10. **What to change:** `README.md` - tabela de opções (`:145-155`) com `--epis`; tabela de classes (`:291-305`) com bota e pé; seção 8.3 deixa de ser "o que precisa ser feito" e passa a dizer como usar; Limitações (`:470-476`) com o mAP da bota (preenchido depois do treino).
    **Why to change:** a seção 8.3 descreve um caminho diferente do implementado (ela liga a bota junto com `verificar_maos`).

11. **What to change:** `docs/escopo-mvp.md` (Contexto e Decisões técnicas) - bota no `mira_maos.pt`, só em câmera que vê o corpo inteiro, e EPIs por câmera via `--epis`.
    **Why to change:** o escopo é a referência dos próximos planos.

12. **What to change:** `docs/arquitetura.excalidraw` (textos do dataset, do filtro de classes, da CLI, das limitações e do "Em palavras simples") e reexport do `docs/arquitetura.png` (fundo branco, export em dark mode).
    **Why to change:** o diagrama lista as classes e as opções da CLI, que mudam.

## Riscos

- **O que o SH17 chama de `shoes`:** pode ser qualquer calçado, não só bota de segurança. Nesse caso o MIRA verifica "está calçado", e tênis passa como bota. A mudança 2 mostra isso antes do treino. Se for o caso, o caminho é anotar fotos próprias, que fica fora deste plano.
- **CFTV e drone:** de longe os pés ficam pequenos e escondidos atrás de material, máquina ou outra pessoa. Visto de cima pelo drone, quase não aparecem. Uma pessoa com os pés fora da imagem conta como "falta bota", ou seja, alerta falso. Antes de ligar a bota numa câmera, vale testar com um vídeo dela (`--fonte`).
- **Webcam de perto:** os pés saem do quadro. Por isso a bota fica fora do padrão de `--epis`.
- **Luvas e óculos podem mudar:** o retreino é do modelo inteiro, então o mAP de luvas (0,32) e óculos (0,31) pode subir ou cair. Comparar antes de trocar o `mira_maos.pt`.
- **Colab:** ~2 h, e a sessão gratuita pode cair no meio.
- **Licença:** continua CC BY-NC-SA 4.0 (não comercial), igual ao `mira_maos.pt` de hoje.

## What all this shit means

Hoje o MIRA tem dois "olhos treinados". O primeiro vê capacete e colete. O segundo vê mãos (com e sem luva) e rosto (com e sem óculos). Nenhum dos dois sabe o que é bota.

O pacote de fotos que ensinou o segundo olho também tem os pés marcados, com e sem calçado. Por isso o plano é treinar esse olho de novo, agora olhando também para os pés. O primeiro olho não muda.

Antes de gastar as 2 horas do treino, a receita mostra alguns exemplos do que o pacote chama de "calçado" e de "pé". Isso importa: se no pacote "calçado" for qualquer sapato, inclusive tênis, o MIRA vai aprender que estar calçado basta, e não que precisa ser bota de segurança. Se for esse o caso, paramos ali e conversamos.

No programa entra uma escolha nova: dizer, câmera por câmera, quais EPIs ela cobra. Hoje é tudo ou nada. Ou cobra capacete e colete, ou cobra também luvas e óculos. Com a mudança, uma câmera de CFTV que vê as pessoas de corpo inteiro pode cobrar capacete, colete e bota, sem cobrar luva e óculos, que de longe nem aparecem. Quem não mexer nessa escolha vê o MIRA funcionar exatamente como hoje.

Pé sem bota aparece marcado em vermelho, e bota em verde, como já acontece com mão sem luva.

Pontos de atenção:
- **Pés escondidos viram alerta:** se alguém está atrás de uma pilha de material e o MIRA não vê os pés, ele vai dizer que falta bota. Por isso a bota só deve ser ligada em câmeras que enxergam as pessoas inteiras, depois de um teste com um vídeo daquela câmera.
- **Drone:** de cima quase não se vê o pé. A bota provavelmente não funciona bem lá.
- **Webcam da demonstração:** de perto os pés saem da imagem, então a demonstração continua sem cobrar bota.
- **Luvas e óculos podem melhorar ou piorar um pouco** com o novo treino. Comparamos os números antes de trocar o arquivo.
- **Licença:** as fotos continuam sendo só para uso não comercial, como já são hoje.
