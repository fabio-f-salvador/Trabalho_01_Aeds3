# Relatório técnico — Trabalho Prático I

## 1. Objetivo

Determinar se um equipamento indicado por pixels vermelhos pode alcançar uma região de manutenção indicada por pixels verdes em uma projeção bitmap. Quando existe acesso, o programa apresenta uma sequência de movimentos mínimos entre pixels. Quando não existe, informa que o deslocamento não é possível.

## 2. Leitura da planta

O arquivo é aberto com Pillow e convertido para RGB. Cada pixel recebe uma classificação: preto para obstáculo, vermelho para o equipamento, verde para manutenção e qualquer outra cor para espaço livre. A classificação por intervalos evita depender de uma única cor exata. O leitor valida dimensões e exige ao menos um pixel vermelho e um verde.

## 3. Modelagem em grafo

Cada pixel da imagem representa um vértice. Para a imagem de largura `L`, o pixel da linha `r` e coluna `c` recebe o identificador `r × L + c`; a operação inversa é `divmod(id, L)`. Isso preserva as coordenadas sem armazenar uma tupla para cada pixel.

Há uma aresta de peso 1 entre dois vértices ortogonalmente vizinhos quando o destino não é uma parede preta. São considerados cima, direita, baixo e esquerda. Não há movimento diagonal. A vizinhança é calculada quando solicitada, em vez de materializar listas de adjacência: a conectividade é a mesma do grafo de grade, com menos memória em plantas grandes.

## 4. Busca em largura

A BFS inicia pelos pixels vermelhos, marcando-os como visitados e colocando-os em uma fila FIFO. Em cada iteração, retira o primeiro vértice da fila; se ele for verde, a busca termina. Caso contrário, registra como predecessor cada vizinho transitável ainda não visitado e o adiciona ao fim da fila. Se a fila acabar sem alcançar o verde, não existe rota.

O vetor de predecessores permite reconstruir o caminho do destino até uma das origens e inverter essa sequência. Cada diferença de coordenadas consecutivas vira uma seta: `↑`, `→`, `↓` ou `←`. Como todos os pesos são 1, o primeiro destino encontrado está à menor quantidade possível de movimentos da origem.

## 5. Interface gráfica (ponto extra)

A janela Tkinter permite selecionar uma imagem pelo explorador de arquivos, processá-la e ver a planta com o caminho azul sobreposto. Os pontos inicial e final recebem marcadores próprios. A interface informa a quantidade de passos ou a ausência de rota e permite salvar o resultado em PNG ou BMP. Para rotas extensas, apresenta um resumo de trechos consecutivos, mantendo o percurso visível na planta.

## 6. Custo computacional

Se `V` é o número de pixels e `E` o número de conexões transitáveis, a BFS custa `O(V + E)` no pior caso; numa grade, `E` é no máximo aproximadamente `2V`, portanto o custo é linear no número de pixels. A memória de busca também é `O(V)`. O vetor de predecessores e a fila usam arrays compactos de inteiros para reduzir a memória em imagens grandes.

## 7. Como reproduzir

Instale a dependência indicada em `requirements.txt` e execute `python main.py dados/toy.bmp` para a planta pequena ou `python main.py dados/0_floor.bmp` para a planta maior. Use `python main.py --gui` para demonstrar a seção de ponto extra. Os dois arquivos da pasta `dados/` são cópias dos bitmaps fornecidos para este trabalho.

## 8. Organização do código

As responsabilidades foram separadas em leitura (`bitmap.py`), grafo e busca (`grafo.py`), desenho (`visualizacao.py`), interação textual (`main.py`) e janela (`interface.py`). Essa divisão facilita explicar cada etapa e alterar a forma de exibição sem modificar a BFS.
