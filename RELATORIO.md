# Relatório técnico

## Autores

- Fábio Salvador Profeta de Andrade
- Leandro Barbosa Pessoa Alvez

## Entrada e validação

A planta é carregada com Pillow e convertida para RGB. Cada coordenada é
classificada como preta, vermelha, verde ou livre. A classificação usa limites
de intensidade para tolerar pequenas variações produzidas por programas de
imagem.

A leitura exige pelo menos uma origem vermelha e uma célula de manutenção
verde. Caso o arquivo não exista, esteja corrompido ou não tenha um dos
marcadores, o programa informa o problema.

## Representação da rede

Cada pixel transitável corresponde a uma célula da matriz `linha, coluna`.
Uma célula preta não participa da busca. Os vizinhos são consultados apenas nas
direções norte, leste, sul e oeste. Assim, não há arestas diagonais e todas
possuem custo 1.

A rede não mantém uma lista explícita de arestas em memória. Ela é uma grade
implícita: a função `adjacentes` calcula os vizinhos válidos a partir de cada
célula. Isso torna a implementação independente da construção de um grafo
cheio de objetos.

## Busca em largura

Todas as células vermelhas são colocadas inicialmente em uma fila. Um
dicionário guarda o ponto anterior de cada célula descoberta. Quando a busca
retira uma célula verde da fila, reconstrói a rota através dos predecessores.

O uso de fila garante que a primeira manutenção encontrada seja alcançada
pela menor quantidade de movimentos. Se a fila se esgota sem encontrar verde,
não existe trajeto.

## Transformação da rota

Cada par consecutivo do trajeto é convertido em uma seta:

- acima: `↑`
- direita: `→`
- abaixo: `↓`
- esquerda: `←`

Rotas maiores que cinquenta movimentos também são mostradas em blocos
compressos para facilitar a leitura.

## Interface gráfica

A interface Tkinter usa seleção de arquivo, painel visual dividido e área de
resultado. Ela desenha o trajeto sobre uma cópia da imagem original e permite
exportar o resultado em PNG ou BMP.

## Testes e complexidade

Os testes cobrem o bitmap `toy.bmp`, um caminho linear sintetizado e um mapa
bloqueado. Na grade, a busca visita no máximo cada célula uma vez e calcula
seus vizinhos em tempo constante.

Em uma planta com `V` células e `E` conexões:

- busca em largura: `O(V + E)`
- memória da fila e dos predecessores: `O(V)`
- caso de grade: `E` é limitado por aproximadamente `2V`
