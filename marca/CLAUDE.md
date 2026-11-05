# marca/

Arquivos derivados do `MIRA-contexto-de-design.zip` da marca (o zip não fica no repo).

- `mira-logo.png` é a logo azul sem fundo recortada pelo alfa e reduzida para 280 px (com alfa pré-multiplicado).
- `mira.ico` é o símbolo branco sem fundo (RGBA), feito do `mira-simbolo-branco.png`: o fundo escuro (`#031B46`) vira transparência pela distância de cada pixel até a cor do fundo (abaixo de 3% conta como fundo), para a borda do traço continuar suave, e o traço fica no branco da original. O recorte é um quadrado com ~10% de margem em volta do desenho, nos tamanhos 16 a 256 (Pillow). Antes era o símbolo azul sobre fundo branco; o usuário pediu sem fundo (04/11/2026) e escolheu o branco porque a barra de tarefas dele é escura. Efeito aceito: em fundo claro (barra de título da janela, barra de tarefas clara) o símbolo fica fraco. Não voltar ao fundo branco sem ele pedir.
- `mira-simbolo-barra.png` é o símbolo branco (fundo `#021849`) no mesmo recorte, em 28x28.
