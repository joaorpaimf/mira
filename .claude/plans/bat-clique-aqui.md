# Fase 1 — Renomear o MIRA.bat para "MIRA (clique aqui).bat"

Contexto verificado em 30/10/2026:
- O `.bat` não pode ter ícone próprio que vá junto no `git clone`. Por isso, o nome do arquivo passa a indicar qual deles abrir.
- O conteúdo do `.bat` não depende do próprio nome: ele usa `cd /d "%~dp0"`, que é só a pasta. Espaço e parênteses no nome não mudam nada no duplo clique.
- O nome `MIRA.bat` aparece em `README.md` (linhas 37, 142, 144 e 157), `CLAUDE.md` (24 e 48), `docs/escopo-mvp.md` (18), `mira_interface.py` (docstring, linha 6) e `docs/arquitetura.excalidraw` (dois textos). Os planos antigos em `.claude/plans/` também citam o nome, mas ficam como estão, porque são histórico.

## Mudanças

1. **What to change:** `MIRA.bat` - renomear para `MIRA (clique aqui).bat` com `git mv`, sem mudar o conteúdo.
   **Why to change:** é o pedido. Quem clonar o projeto vê pelo nome qual arquivo abrir, já que o ícone não pode ser trocado.

2. **What to change:** `README.md:37,142,144,157` - trocar o nome na árvore de pastas, no título da 4.1 (que vira só "Pela janela", para não ficar com parênteses dentro de parênteses) e nas instruções de duplo clique e de atalho.
   **Why to change:** o README é o manual de quem instala. Com o nome antigo, a pessoa procuraria um arquivo que não existe mais.

3. **What to change:** `CLAUDE.md:24,48`, `docs/escopo-mvp.md:18` e `mira_interface.py:6` - trocar `MIRA.bat` pelo nome novo.
   **Why to change:** são as outras referências ao arquivo. Se ficarem, documentação e código passam a citar um arquivo inexistente.

4. **What to change:** `docs/arquitetura.excalidraw` (título da caixa "2. Execução" e primeira linha do quadro da janela) - o título vira "2. Execução - PC local: MIRA (clique aqui).bat + mira_webcam.py, loop por frame", e a linha vira "MIRA (clique aqui).bat: escolhe EPIs + câmera". As larguras dos textos são recalculadas.
   **Why to change:** o diagrama segue as mudanças do projeto. As frases foram reescritas para o nome mais longo continuar dentro do quadro, que hoje já está quase cheio, e para evitar parênteses dentro de parênteses.

## Riscos

- **PNG do diagrama:** o `docs/arquitetura.png` que você acabou de exportar (ainda não commitado) fica desatualizado de novo. É preciso exportar outra vez depois da mudança.
- **Atalhos antigos:** um atalho que aponte para o `MIRA.bat` para de funcionar depois do `git pull` e precisa ser refeito. Hoje não existe nenhum nesta máquina.
- **Terminal:** por causa do espaço e dos parênteses, o nome precisa ir entre aspas na linha de comando (por exemplo, `cmd /c "MIRA (clique aqui).bat"`). O duplo clique não muda.

## What all this shit means

Como não dá para colocar o ícone do MIRA no arquivo que abre o programa, o nome dele passa a dizer o que fazer: **"MIRA (clique aqui)"**. Quem baixar o projeto abre a pasta e vê na hora em qual arquivo clicar. O funcionamento continua igual: dois cliques e a janela do MIRA abre.

Também troco o nome em todos os lugares que falam desse arquivo: o manual de instalação, as anotações do projeto, o documento de escopo e o desenho da arquitetura. No desenho, reescrevo duas frases para o nome mais comprido caber nos quadros.

Pontos de atenção:
- **O desenho vai precisar ser exportado de novo.** A imagem que você acabou de exportar passa a mostrar o nome antigo. Depois da mudança, eu abro o Excalidraw de novo para você exportar.
- **Atalhos antigos param de funcionar.** Quem tiver um atalho para o arquivo com o nome antigo precisa criar outro. Neste computador não tem nenhum.
- **Para quem usa o terminal,** o nome novo precisa ir entre aspas. Para quem usa o duplo clique, nada muda.
