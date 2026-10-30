# Fase 1 — Cinturão de segurança (`--modelo-cinturao`)

Contexto verificado em 23/10/2026:
- Dataset: [DikshasRoom / harness](https://universe.roboflow.com/dikshasroom/harness-iesi6), licença CC BY 4.0. Versão 1, de 14/02/2025: 3.906 fotos (treino 2.927, validação 590, teste 389). Não tem aumento artificial. As fotos foram esticadas para 640x640.
- As 8 classes: `helmet`, `face`, `person`, `harness`, `Harness`, `machine`, `No_Harness`, `no-harness`. Cinturão e falta de cinturão vêm duplicados, cada um com dois nomes, provavelmente porque o dataset junta dois conjuntos de fotos.
- O download é pela API do Roboflow e exige uma chave grátis. O [soob/safety](https://universe.roboflow.com/soob/safety-66dq1) (5.405 fotos, as mesmas classes mais `Safety_hook`) não tem versão gerada. Para usá-lo seria preciso fazer fork e gerar uma versão na conta do usuário, então fica fora deste plano.
- Entendi "um comando só para ele" como uma opção própria, `--modelo-cinturao`, que não depende de `--modelo-maos` e pode ser combinada com ela.
- O cinturão vira um terceiro modelo separado, pelo mesmo motivo do `mira_maos.pt`: um dataset não anota as classes do outro.

## Mudanças

1. **What to change:** `MIRA_treino_cinturao_colab.ipynb` (novo) - mesma estrutura do `MIRA_treino_maos_colab.ipynb`: confere a GPU e instala `ultralytics` e `roboflow`. Baixa a versão 1 de `dikshasroom/harness-iesi6` em formato YOLO, com a chave `ROBOFLOW_API_KEY` dos Secrets do Colab; a célula de texto ensina a criar a conta e a chave. Remapeia as classes **pelo nome**: `{"harness": 0, "Harness": 0, "No_Harness": 1, "no-harness": 1}`, com `NOMES = ["cinturao", "sem_cinturao"]`. As outras classes são descartadas. Se faltar algum dos 4 nomes no `data.yaml`, para com erro.
   **Why to change:** a ordem das 8 classes no arquivo baixado só é conhecida depois do download, e mapear por nome evita trocar uma classe pela outra. As duplicadas precisam virar uma só, senão o modelo aprende duas classes para a mesma coisa.

2. **What to change:** `MIRA_treino_cinturao_colab.ipynb` - célula antes do treino que conta as caixas de `cinturao` e `sem_cinturao` em cada divisão e mostra 8 recortes de cada.
   **Why to change:** não sabemos o que a caixa de `No_Harness` cobre (a pessoa inteira? só o tronco?), nem se `harness` e `Harness` foram marcados do mesmo jeito. Se `sem_cinturao` tiver poucas caixas, ou caixas ruins, o usuário para antes do treino.

3. **What to change:** `MIRA_treino_cinturao_colab.ipynb` - treino YOLO26n com 50 épocas, 640px e batch 32, como nos outros notebooks. Avalia na divisão de teste (389 fotos), mostra a previsão em 4 fotos, baixa o `mira_cinturao.pt` e termina com o comando `--modelo-cinturao mira_cinturao.pt`.
   **Why to change:** segue o padrão dos outros notebooks. Este dataset tem divisão de teste própria; o SH17 não tinha.

4. **What to change:** `mira_webcam.py:30-35` - `DESLOCAMENTO_CINTURAO = 9` e `CINTURAO, SEM_CINTURAO = 9, 10`. `:45-66`: `COR_CLASSE` com `CINTURAO` verde e `SEM_CINTURAO` vermelho; `NOME_TELA` com `"cinturao"` e `"SEM cinturao"`.
   **Why to change:** os ids 0..8 já estão ocupados pelos dois modelos atuais. Sem as entradas novas, `desenhar_deteccoes` (`:480`) quebra com `KeyError`.

5. **What to change:** `mira_webcam.py:86-128` (`avaliar_frame`) - novo parâmetro `verificar_cinturao=False`. Quando ligado, falta `"cinturao"` se `CINTURAO` não aparece na pessoa **ou** se `SEM_CINTURAO` aparece. Docstring atualizada.
   **Why to change:** segue a regra do contrato de classes (positiva ausente ou negativa presente) e fica separado de `verificar_maos`.

6. **What to change:** `mira_webcam.py:321-371` (`Verificador`) - o construtor recebe `modelo_cinturao=None`. `processar` soma as detecções desse modelo com `DESLOCAMENTO_CINTURAO` e passa `verificar_cinturao=self.modelo_cinturao is not None` para `avaliar_frame`.
   **Why to change:** mesmo padrão do `modelo_maos`.

7. **What to change:** `mira_webcam.py:488-515` (`main`) - novo argumento `--modelo-cinturao` (padrão `None`). Quando vier, o modelo é carregado com `carregar_modelo` e passado ao `Verificador`. Docstring do topo (`:3` e `:5-10`) com o exemplo.
   **Why to change:** é o comando pedido. Sem a opção, o programa funciona exatamente como hoje.

8. **What to change:** `mira_cinturao.pt` - entra em commit separado, depois que o usuário rodar o Colab.
   **Why to change:** o código das mudanças 4 a 7 roda sem ele, mas a opção nova precisa do arquivo.

9. **What to change:** `CLAUDE.md` - Comandos (`--modelo-cinturao`); Arquitetura item 1 (notebook novo, dataset, licença, mapa por nome); Contrato de classes (ids 9 e 10, `DESLOCAMENTO_CINTURAO`, regra do cinturão).
   **Why to change:** sem isso, um retreino futuro quebra o contrato de classes sem dar erro.

10. **What to change:** `README.md`:
    - árvore do pacote (`:36-42`), exemplos de uso (`:136-141`), tabela de opções (`:145-155`) e tabela de classes (`:291-305`);
    - nova seção 8.4 "Cinturão", explicando como treinar;
    - Limitações e licenças (`:470-476`): dataset CC BY 4.0 com atribuição, e o mAP do cinturão, preenchido depois do treino.

    **Why to change:** é o manual de quem instala e usa o MIRA.

11. **What to change:** `docs/escopo-mvp.md` (Decisões técnicas) - cinturão como terceiro modelo (`mira_cinturao.pt`), ligado por `--modelo-cinturao`.
    **Why to change:** o escopo é a referência dos próximos planos.

12. **What to change:** `docs/arquitetura.excalidraw` - textos `z1l`, `ds_t`, `flt_t`, `mdl_t`, `cli_t`, `lim` e `e1t`. Depois, reexportar o `docs/arquitetura.png` (fundo branco, export em dark mode).
    **Why to change:** o diagrama lista os notebooks, os datasets, as classes, os modelos, a CLI e as licenças, e todos mudam.

## Riscos

- **Fotos esticadas:** o dataset foi esticado para 640x640, mas o MIRA manda a imagem sem distorcer. Isso pode baixar o acerto na câmera real, e a nota do Colab não mostra esse efeito, porque a validação também está esticada.
- **Qualidade dos rótulos desconhecida:** há classes duplicadas e não sabemos o que `No_Harness` marca. A mudança 2 mostra isso antes de treinar.
- **Distância:** não sabemos se o modelo funciona no CFTV de longe e no drone visto de cima. Antes de ligar numa câmera, testar com um vídeo dela (`--fonte`).
- **Quem não está em altura não precisa de cinturão:** o MIRA não sabe se a pessoa está em altura. Com a opção ligada, quem estiver no chão sem cinturão aparece como NÃO CONFORME. Por isso a opção só deve ser usada em câmeras que filmam trabalho em altura.
- **Cinturão escondido:** se o colete, a roupa ou a posição (de costas) cobrir o cinturão, o MIRA dá "falta cinturão".
- **Velocidade:** o terceiro modelo soma ~20 ms por quadro no CPU. O `IA` do painel cai, e os 45 quadros da janela demoram mais para fechar (cerca de 3 s em vez de 1,5 s, se o `IA` ficar perto de 15). A imagem na tela continua a 30 FPS.
- **Plano da bota** (`.claude/plans/botas.md`, não aprovado): usa os mesmos ids 9 e 10 e troca o `verificar_maos` de `avaliar_frame` por `epis`. Se for aprovado depois, a bota passa para 11 e 12, e o `--epis` precisa incluir o cinturão.
- **Licença:** o dataset é CC BY 4.0 e permite uso comercial com atribuição. O YOLO26 continua AGPL-3.0.
- **Roboflow:** o usuário precisa de uma conta grátis e da chave nos Secrets do Colab.

## What all this shit means

Hoje o MIRA tem dois "olhos treinados". Um vê capacete e colete, o outro vê luvas e óculos. Nenhum dos dois sabe o que é cinturão.

O plano é treinar um terceiro olho, só para o cinturão, com um pacote de quase 4 mil fotos de trabalhadores em que alguém já marcou quem está com cinturão e quem está sem. Esse treino é feito na nuvem do Google, de graça, como os outros. Para baixar as fotos é preciso criar uma conta grátis no site que guarda o pacote (Roboflow) e colar uma senha de acesso no Colab. O passo a passo vai no próprio notebook.

O pacote é meio bagunçado: "com cinturão" aparece com dois nomes diferentes, e "sem cinturão" também. A receita junta os nomes iguais e, antes de começar o treino, mostra alguns exemplos de cada um. Se os exemplos estiverem ruins, paramos ali, antes de gastar tempo.

No programa entra uma chave nova, só para o cinturão: `--modelo-cinturao`. Ela é separada da chave de luvas e óculos. Uma câmera pode cobrar só capacete, colete e cinturão. Quem não usar a chave vê o MIRA funcionar exatamente como hoje. Na tela, o cinturão aparece em verde e a falta dele em vermelho, como já acontece com a luva.

Pontos de atenção:
- **Cinturão só é exigido em altura:** o MIRA não sabe se a pessoa está no chão ou no andaime. Com a chave ligada, quem está no chão sem cinturão é marcado como NÃO CONFORME. Use a chave só nas câmeras que filmam trabalho em altura.
- **De longe e de cima, não sabemos:** a maioria das fotos do pacote é de perto ou de meia distância. Antes de ligar numa câmera de segurança ou no drone, vale testar com um vídeo daquela câmera.
- **Cinturão escondido** atrás do colete, da roupa ou com a pessoa de costas vira alerta de "falta cinturão".
- **Mais um olho deixa a análise um pouco mais lenta:** o vídeo continua liso, mas a confirmação do status pode levar cerca de 3 segundos em vez de 1,5.
- **Licença boa:** diferente das fotos de luvas e óculos, este pacote pode ser usado comercialmente, desde que se dê o crédito ao autor.
