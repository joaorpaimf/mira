# Janela de abertura em tela cheia

Pedido do usuário (05/11/2026): a janela de abertura (`mira_interface.py`) deve abrir em tela cheia, porque fica melhor para o cliente final. Hoje ela é uma janela pequena, de tamanho fixo (`resizable(False, False)`), num canto da tela.

## Mudanças

1. **What to change:** `mira_interface.py` (`Janela.__init__`) - abrir em tela cheia de verdade (`attributes("-fullscreen", True)`), sem barra de título e por cima da barra de tarefas.
   - O fundo Branco Gelo ocupa a tela inteira.
   - O bloco de hoje (logo, EPIs, câmera, Iniciar, status) fica no centro da tela (`place(relx=0.5, rely=0.5, anchor="center")` no lugar do `grid()` do quadro principal). A ordem e o conteúdo dos campos não mudam.

   **Why to change:** é o pedido do usuário. A tela cheia de verdade segue a janela do vídeo, que já abre assim, e o centro evita o bloco grudado no canto de cima.

2. **What to change:** `mira_interface.py` (`Janela.__init__`) - teclas: **F11** liga e desliga a tela cheia, **Esc** sai dela.

   **Why to change:** a janela do vídeo usa **F**, mas aqui F não serve: a pessoa digita nos campos (endereço `rtsp://`, caminho do vídeo), e cada F digitado trocaria a tela. F11 é a tecla de tela cheia do Windows e dos navegadores.

3. **What to change:** `mira_interface.py` (`Janela.__init__`) - botão **Fechar**, discreto, embaixo do Iniciar, que chama o `fechar()` de hoje (com a pergunta "O MIRA está aberto. Fechar ele também?" quando o vídeo está rodando).

   **Why to change:** usabilidade. Em tela cheia não aparece o X da barra de título, e o cliente final não vai saber do Alt+F4 nem do Esc.

4. **What to change:** `mira_interface.py` (`aplicar_cores` e `NEGRITO`) - textos maiores: fonte padrão Segoe UI 12 (hoje 9) e títulos e Iniciar em 14 negrito (hoje 10), com mais espaço entre as linhas. A largura das caixas de texto (`width=34`) sobe na mesma proporção, e o `wraplength` do status também.

   **Why to change:** usabilidade. Numa tela de 1920x1080, o bloco de hoje, de ~450 px, fica perdido no meio. Com letra maior, ele ocupa melhor a tela e dá para ler de mais longe.

5. **What to change:** `marca/mira-logo.png` - gerar de novo com 420 px de largura (hoje 280), pela mesma receita do `marca/CLAUDE.md` (logo azul do zip, recortada pelo alfa, alfa pré-multiplicado). A linha do `marca/CLAUDE.md` passa a dizer 420 px.

   **Why to change:** acompanhar o tamanho maior dos textos (item 4). Ampliar a imagem de 280 px dentro do programa deixaria a logo serrilhada.

6. **What to change:** `README.md` (seção 4.1) e `CLAUDE.md` (Arquitetura, item 3) - dizer que a janela abre em tela cheia, que F11 alterna e Esc sai, e que tem o botão Fechar. O texto de rodapé da janela ("No vídeo: Q fecha | F tela cheia | S salva foto") não muda.

   **Why to change:** manutenção. A documentação precisa bater com a janela.

## Riscos

- **O vídeo abrir atrás da janela:** o Windows às vezes não deixa uma janela nova passar na frente da que está em tela cheia. Como o vídeo é aberto pela própria janela de abertura, ele deve vir para a frente. Vou testar com um arquivo de vídeo. Se ele abrir atrás, eu paro e reporto antes de mudar qualquer coisa fora deste plano.
- **Mais de um monitor:** a tela cheia vale para o monitor em que a janela abre, normalmente o principal.
- **Notebook com tela pequena** (1366x768): com a letra maior, o bloco tem ~700 px de altura e ainda cabe. Vou conferir a altura no teste.

## What all this shit means

Hoje, quando você abre o MIRA, aparece uma janelinha no canto da tela. Com a mudança, ela ocupa a tela inteira, com o fundo claro da marca e tudo centralizado: a logo, os EPIs, a câmera e o botão Iniciar. Parece mais um programa de verdade do que uma janelinha do Windows.

Para não ficar tudo minúsculo no meio de uma tela grande, as letras e a logo ficam maiores. A logo é feita de novo num tamanho maior, para não ficar borrada.

Em tela cheia some a barra de cima da janela, com o X de fechar. Por isso entra um botão "Fechar" embaixo do Iniciar. Quem quiser a janela normal aperta Esc, e o F11 coloca de volta em tela cheia. Não dá para usar o F, que é a tecla do vídeo, porque a pessoa digita nos campos, e cada F digitado trocaria a tela.

O vídeo continua igual: abre por cima, em tela cheia, e quando fecha você volta para a janela de abertura. Vou testar se ele realmente aparece na frente. Se não aparecer, eu paro e te aviso antes de mexer em outra coisa.
