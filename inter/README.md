# Interface web — pasta `inter`

## Autores

- Fábio Salvador Profeta de Andrade
- Leandro Barbosa Pessoa Alvez

Interface de navegador para o Trabalho Prático I. Seleciona ou recebe por arraste uma planta BMP, carrega o exemplo pronto `toy.bmp`, executa BFS na grade de pixels, desenha o menor caminho, apresenta métricas, permite simular o deslocamento e baixar a rota como relatório `.txt` ou imagem `.png`.

## Abrir

Abra `index.html` no navegador. O processamento roda em JavaScript no próprio navegador e não carrega bibliotecas externas. O código Python da raiz continua disponível para a versão de terminal e para a interface Tkinter.

## Organização

- `index.html`: estrutura e controles da página.
- `css/style.css`: identidade visual e adaptação para telas menores.
- `js/interface.js`: leitura do BMP no navegador, classificação das cores, grafo de grade implícito, BFS, desenho, simulação e exportação.
- `exemplos/toy.bmp`: mapa pequeno que pode ser escolhido na lista de exemplos da interface.

Preto é obstáculo; vermelho é origem; verde é destino; outras cores são tratadas como área livre. São considerados movimentos ortogonais com custo 1. A rota retornada é mínima em quantidade de pixels percorridos.
