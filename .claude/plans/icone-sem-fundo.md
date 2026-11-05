# Ícone do MIRA sem fundo (símbolo branco)

Pedido do usuário (04/11/2026): o ícone da barra de tarefas sem o quadrado branco, como PNG transparente. Ele escolheu o símbolo **branco**, porque a barra de tarefas dele é escura e o símbolo azul-marinho sumiria nela.

- Hoje o `marca/mira.ico` é o símbolo azul sobre fundo branco (plano `icone-fundo-branco.md`).
- Esse mesmo arquivo é usado no canto da janela de abertura, na barra de tarefas e no atalho da área de trabalho (se o ícone foi trocado à mão).
- Nenhum código muda: o `mira_interface.py` já carrega `marca/mira.ico`.

## Mudanças

1. **What to change:** `marca/mira.ico` - gerar de novo a partir do `mira-simbolo-branco.png` do `MIRA-contexto-de-design.zip`.
   - O fundo escuro do arquivo vira transparência. Cada pixel ganha uma transparência pela distância entre a cor dele e a do fundo (abaixo de 3% conta como fundo), então a borda do traço continua suave. A cor do traço continua o branco da original.
   - O recorte é o de hoje: um quadrado com ~10% de margem em volta do desenho.
   - Os tamanhos são os de hoje: 16, 24, 32, 48, 64, 128 e 256, com transparência (RGBA, Pillow).

   **Why to change:** é o pedido do usuário, o ícone sem o quadrado branco em volta. Essa mesma receita já foi usada no `app/icon.svg` do portal, e a borda continua sem serrilhado em fundo de qualquer cor.

2. **What to change:** `marca/CLAUDE.md` (linha do `mira.ico`) - descrever o arquivo novo: símbolo branco sem fundo, a receita acima e o motivo (a barra de tarefas escura do usuário). Registrar também que o fundo branco foi trocado a pedido do usuário e que, por isso, o ícone fica fraco em fundo claro.

   **Why to change:** manutenção. A linha de hoje descreve o ícone com fundo branco e diz que ele foi feito para aparecer em barra clara e escura. Se ela não mudar, a próxima pessoa pode "consertar" o ícone de volta para o fundo branco.

## Riscos

- **Canto da janela:** a barra de título da janela de abertura é clara, e ali o símbolo branco fica bem fraco. Com uma barra de tarefas clara, ele também quase some. O Windows usa um ícone só para os dois lugares, então não dá para ter as duas cores sem mexer no código.
- **Atalho já criado:** o Windows guarda o ícone antigo do atalho por um tempo (cache). Para atualizar, escolha o `marca\mira.ico` de novo em Propriedades → Alterar ícone, ou reinicie o computador.

## What all this shit means

Hoje o ícone do MIRA na barra de tarefas é o símbolo azul dentro de um quadradinho branco. A ideia é tirar esse quadrado e deixar só o desenho do símbolo, em branco, solto sobre a barra. Na sua barra de tarefas, que é escura, ele vai aparecer limpo, como os ícones dos outros programas.

A troca é só do arquivo da imagem, sem mexer no programa. O MIRA já pega o ícone desse arquivo, então basta trocar a imagem e abrir de novo. As bordas do desenho continuam lisas, sem serrilhado.

Também vou atualizar a anotação que explica como esse ícone foi feito. Hoje ela diz que o fundo branco existe de propósito. Se ninguém mudar isso, alguém pode ler e colocar o fundo branco de volta achando que é um erro.

Tem dois efeitos colaterais. O mesmo ícone aparece no cantinho de cima da janela do MIRA, que é clara, e ali o símbolo branco vai ficar bem apagado. E, se o atalho da área de trabalho estiver com o ícone antigo, o Windows pode demorar um pouco para mostrar o novo. Nesse caso, é só escolher o ícone de novo nas propriedades do atalho ou reiniciar o computador.
