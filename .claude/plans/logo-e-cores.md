# Fase 1 — Logo, ícone e cores da marca

Contexto verificado em 30/10/2026:
- Fonte: `Downloads/MIRA-contexto-de-design.zip`, com 5 logos, a paleta e o guia de design.
- Os arquivos da marca:
  - `mira-logo-azul-sem-fundo.png` (1240x703) é o único com transparência de verdade.
  - Os símbolos e a logo branca não têm transparência. O fundo do `mira-simbolo-branco.png` é exatamente o Azul Profundo `#021849`.
- A barra de cima do vídeo usa `AZUL_MARINHO` = `#0A1E50`, quase o Azul Profundo.
- O Pillow já vem no venv (12.3.0, dependência do Ultralytics). O `requirements.txt` não muda.
- O usuário deixou a decisão do ícone e das cores comigo ("se assim achar melhor").
- **As cores de status não mudam** (verde, vermelho, amarelo e cinza nas caixas e na faixa de baixo). O guia pede "cinza para não conforme" e "nada de amarelo", mas ele vale para peças de divulgação. Na operação, o vermelho de NÃO CONFORME e o amarelo de VERIFICANDO são alertas e precisam se destacar no vídeo.
- O diagrama de arquitetura não mostra cores nem logo, então não muda.

## Mudanças

1. **What to change:** `marca/` (nova pasta) - três arquivos gerados uma vez a partir do zip, por um script fora do repositório:
   - `marca/mira-logo.png`: a logo azul sem fundo, recortada no desenho e reduzida para 280 px de largura, com fundo transparente;
   - `marca/mira.ico`: o símbolo branco sobre Azul Profundo, recortado num quadrado com ~10% de margem, nos tamanhos 16, 24, 32, 48, 64, 128 e 256;
   - `marca/mira-simbolo-barra.png`: o mesmo símbolo em 28x28, para a barra do vídeo.

   **Why to change:** o Tkinter só reduz imagem por fator inteiro, e o resultado fica serrilhado. Com os arquivos já no tamanho certo, a janela abre rápido sem importar o OpenCV. Os originais têm ~1 MB cada e, com exceção da logo azul, não têm transparência.

2. **What to change:** `mira_interface.py` (`Janela.__init__`) - a logo (`marca/mira-logo.png`) entra no topo, acima de "O que verificar". O ícone da janela passa a ser o `marca/mira.ico` (`iconbitmap`). No Windows, o programa registra um AppUserModelID próprio (`SetCurrentProcessExplicitAppUserModelID`), para a barra de tarefas mostrar o ícone do MIRA e não o do Python. Se um arquivo da marca faltar, a janela abre sem ele.
   **Why to change:** é o pedido. Sem o AppUserModelID, o Windows agrupa a janela com o `pythonw.exe` e mostra o ícone do Python na barra de tarefas. E a falta de uma imagem não pode impedir o MIRA de abrir.

3. **What to change:** `mira_interface.py` - cores da paleta:
   - fundo Branco Gelo `#F2F2EE`;
   - títulos das seções em Azul Profundo `#021849`;
   - lembretes e linha de status em Cinza Técnico `#4F5870`;
   - botão **Iniciar** em Azul Profundo com texto Branco Gelo, Azul Aço `#2D4273` ao passar o mouse e Névoa `#A9B1C6` quando desligado.

   O tema do ttk passa de `vista` para `clam`, porque o tema nativo do Windows ignora a cor dos botões. A fonte continua a Segoe UI.

   **Why to change:** o guia da marca põe a logo azul em fundo claro e o azul como cor principal. As fontes da marca (Barlow Condensed e IBM Plex) não vêm instaladas no Windows, e instalar fontes nos computadores fica fora deste plano.

4. **What to change:** `mira_webcam.py:60` e `desenhar_painel` (`:185-187`) - `AZUL_MARINHO` (`#0A1E50`) passa a se chamar `AZUL_PROFUNDO`, com o valor `#021849`. O `mira-simbolo-barra.png` é carregado uma vez ao abrir o programa e desenhado à esquerda da barra de cima, e o título anda de x=12 para x=40. Se o arquivo faltar, a barra fica como hoje.
   **Why to change:** com a barra na mesma cor do fundo do símbolo, o quadrado do símbolo some e só aparece o desenho branco. Isso coloca a marca no vídeo, que é o que vai aparecer na gravação e na demonstração. A tela de espera (SEM SINAL / AGUARDANDO DRONE) usa a mesma função e ganha o símbolo junto.

5. **What to change:** `README.md`:
   - árvore do pacote, com `marca/`;
   - seção 4.1, com como trocar o ícone do atalho na área de trabalho (botão direito no atalho → Propriedades → Alterar ícone → `marca\mira.ico`).

   **Why to change:** um `.bat` não pode ter ícone próprio. O atalho pode, mas só se for trocado à mão.

6. **What to change:** `CLAUDE.md` (Observações) - nova linha sobre a `marca/`: de onde vêm os arquivos, o tamanho e o recorte de cada um (para gerar de novo se a logo mudar) e a regra das cores (paleta na janela e na barra de cima; cores de status funcionais, fora da paleta).
   **Why to change:** quem mexer depois precisa saber que os arquivos são derivados do zip da marca e que o vermelho e o amarelo não estão errados.

## Riscos

- **O `MIRA.bat` continua com o ícone de engrenagem** dentro da pasta. Só o atalho ganha a logo, e só se a troca do item 5 for feita. Transformar o `.bat` num `.exe` fica fora deste plano.
- **Símbolo pequeno na barra:** em 28 px os traços de circuito somem e sobra "capacete + M". Na tela cheia a imagem inteira é ampliada, e o símbolo pode ficar um pouco borrado.
- **Tema `clam`:** caixas de marcar e opções ficam mais "chapadas" que as do Windows. É o preço de poder pintar o botão.
- **Barra de tarefas:** o AppUserModelID foi pensado para o Windows 10 e 11. Se não funcionar, a barra de tarefas mostra o ícone do Python, mas a janela continua com o ícone do MIRA.
- **Logo atualizada:** se a marca trocar a logo, os três arquivos precisam ser gerados de novo (item 6 diz como).

## What all this shit means

A janela de abertura ganha a cara do MIRA:
- **A logo** (o capacete com o "M" e o nome embaixo) aparece no topo.
- **As cores da marca:** fundo claro, títulos no azul escuro da marca e o botão **Iniciar** em azul.
- **O ícone:** o símbolo do MIRA (o capacete com o "M", branco sobre azul) aparece no canto da janela e na barra de tarefas do Windows, no lugar da cobrinha do Python.

Na janela do vídeo, a faixa azul de cima passa a usar exatamente o azul da marca e ganha o símbolo pequeno à esquerda do título. Assim a marca aparece na gravação e na demonstração.

O que **não** muda de propósito: as cores de alerta. O guia da marca pede para evitar amarelo e usar cinza no lugar de "não conforme", mas ele foi feito para posts e apresentações. No vídeo, quem está olhando precisa bater o olho e ver o vermelho de "falta equipamento" e o amarelo de "analisando". Trocar isso por cinza deixaria o alerta fácil de passar despercebido.

Pontos de atenção:
- **O ícone do atalho:** o arquivo `MIRA.bat` em si não aceita ícone próprio. O atalho na área de trabalho aceita, mas precisa ser trocado à mão uma vez. O passo a passo vai no manual.
- **O símbolo na faixa do vídeo é pequeno:** dá para reconhecer o capacete e o "M", mas os detalhes finos somem.
- **As caixinhas de marcar** ficam com um visual um pouco mais simples que o padrão do Windows. Sem isso, o Windows não deixa pintar o botão de azul.
- **Se a logo da empresa mudar,** os arquivos de imagem do MIRA precisam ser refeitos. O guia interno explica como.
