---
name: optimization-model-conceptual-writeup
description: Playbook para documentar um modelo de otimização (MILP/LP/CP) em dois níveis — o que cada peça representa em termos de negócio, e a formulação matemática correspondente (notação, função-objetivo, restrições como equação) — e para aprofundar uma característica estrutural/limitação do modelo com caminhos de mitigação comparados. Use quando o pedido é "documentar a matemática do modelo", "explicar o modelo em termos de negócio e equação", ou "escrever sobre essa limitação conceitual e como corrigi-la" — distinto de auditar qualidade de código (ver skill irmã `optimization-as-is-to-be-assessment`) ou de planejar a implementação (`modular-optimizer-architecture`).
---

# Documento conceitual e matemático de um modelo de otimização

Destilado de um documento real sobre um otimizador de promoções (MILP, Pyomo/Gurobi):
notação e equação de 15 famílias de restrição, mais uma seção de aprofundamento sobre uma
característica estrutural do processo (o modelo decide sem conhecer o efeito de
canibalização entre os produtos escolhidos) com cinco caminhos de mitigação comparados.
Generaliza para qualquer modelo de otimização em produção que precise de documentação
dupla — negócio e matemática lado a lado — e, opcionalmente, de uma análise aprofundada de
uma limitação conceitual específica.

## Quando usar

- Documentar **o que o modelo faz e por que a formulação é essa**, para um público que
  transita entre negócio (o que cada restrição significa) e técnico (a equação por trás).
- Aprofundar **uma característica estrutural específica** do processo — algo que não é bug
  nem dívida de código, mas uma limitação inerente à forma como o problema foi modelado
  (ex.: uma etapa que decide sem informação que só existe depois) — e comparar caminhos de
  correção.
- **Não** é o playbook certo para diagnóstico de qualidade de código/dívida técnica de
  engenharia (`optimization-as-is-to-be-assessment`) nem para planejar a decomposição do
  código em módulos (`modular-optimizer-architecture`). Este documento não lista bugs nem
  propõe reorganização de arquivo — é conceitual e matemático.

## Estrutura da parte 1: formulação do modelo

1. **Objetivo do documento em uma frase**, incluindo o que ele deliberadamente não é (ex.:
   "não é avaliação de qualidade de código nem lista de bugs").
2. **O que o modelo faz, em uma frase** — a decisão central em linguagem de negócio, antes
   de qualquer símbolo matemático. Quem lê só essa frase já entende o problema.
3. **A que classe de problema isso pertence.** Nomear a estrutura combinatória (ex.:
   *Multiple-Choice Knapsack*, *facility location*, *bin packing*) quando ela se aplica —
   isso explica de uma vez por que o problema é tratável em escala real por um solver
   comercial, e por que certas escolhas de design (ex.: pré-computar cenários discretos em
   vez de otimizar uma variável contínua) foram feitas. Vale nomear também o preço dessa
   escolha (granularidade perdida, no exemplo de origem).
4. **Notação**, em tabela: símbolo, significado, uma linha por símbolo — variáveis de
   decisão, parâmetros (deixando explícito que parâmetros são valores já calculados por uma
   etapa anterior, não recalculados pelo modelo), conjuntos e subconjuntos. Definir tudo
   aqui evita reexplicar símbolo por seção mais adiante.
5. **Variável de decisão e estrutura geral** — a forma geral do problema (maximizar/
   minimizar sujeito a quê), com as funções-objetivo alternativas quando existir mais de
   uma. Se houver uma função-objetivo composta (ex.: combinação ponderada de duas
   métricas), nomear a técnica por trás dela quando aplicável (ex.: normalização por
   ponto-utopia / *compromise programming*) e ser explícito sobre o que ela **não** é (ex.:
   "não é uma fronteira de Pareto — para um peso fixo, é um único ponto de compromisso").
6. **Padrões de linearização recorrentes.** Se restrições diferentes reusam o mesmo truque
   matemático para virar linear (razão → multiplicação cruzada, disjunção lógica → Big-M,
   produto de binárias → linearização exata, coerência de grupo → variável interruptor
   compartilhada), nomear cada padrão **uma vez**, nesta seção — não repetir a explicação
   em cada restrição que o usa, só referenciar o padrão pelo nome. Aqui também é o lugar
   natural para uma nota pontual de evolução da **formulação matemática** (não da
   implementação em código) quando relevante — ex.: Big-M calibrado manualmente vs.
   programação disjuntiva (`pyomo.gdp`) ou restrições indicadoras nativas do solver, que
   eliminam a necessidade de escolher a constante à mão.
7. **Restrições**, organizadas por família/categoria de negócio (não por ordem alfabética
   nem por ordem de aparição no código). Cada restrição:
   - Explica o que ela representa **em negócio primeiro** — por que essa regra existe, que
     risco ela evita.
   - Mostra a equação, reusando a notação da seção de notação.
   - Quando a equação usa um dos padrões nomeados na seção 6, só referencia o padrão em vez
     de re-derivar.
   - Quando a restrição tem variantes (piso/teto, com/sem carro-chefe, por grupo/por SKU
     individual), mostrar a forma geral e como cada variante muda um único elemento dela.

## Estrutura da parte 2 (opcional): aprofundamento de uma característica estrutural

Quando existe uma característica do processo que vale a pena explicar em profundidade —
tipicamente uma limitação inerente ao desenho do processo, não um bug — dedicar uma seção
própria, maior que qualquer restrição individual da parte 1:

1. **O conceito**, em prosa: o que acontece e por que acontece — geralmente porque duas
   etapas do processo (ex.: duas rodadas de forecast) usam premissas diferentes, e a
   decisão é tomada com a etapa que tem menos informação.
2. **Onde isso ocorre no processo** — um diagrama simples (ASCII, ordem linear de etapas) é
   suficiente e mais legível que descrever a sequência só em texto corrido.
3. **Consequências práticas**, em lista: cada consequência é uma frase concreta sobre o que
   isso significa para a qualidade da decisão ou para os números reportados — não
   generalidades ("pode haver imprecisão"), mas o mecanismo específico (ex.: "o número que
   sustenta a decisão e o número final divergem, e essa diferença não é hoje quantificada").
4. **Contraste com algo que já é bem tratado no mesmo processo.** Se existe uma fonte de
   incerteza relacionada que o processo já mitiga de alguma forma (ex.: shrinkage por
   confiança do forecast), comparar explicitamente: isso deixa mais nítido, por contraste,
   o que falta tratar na característica em foco — e evita a leitura de que "nada aqui é
   tratado com cuidado".
5. **Nuance que corrige uma afirmação simplificada demais.** Depois de descrever a
   característica de forma direta, verificar se a afirmação inicial ("o modelo nunca vê X")
   é totalmente verdadeira — frequentemente existe um tratamento parcial/qualitativo (ex.:
   regras de coordenação binária) que não é a mesma coisa que o tratamento quantitativo que
   falta, mas também não é "tratamento zero". Registrar essa distinção evita uma
   caracterização que soa mais dura (ou mais branda) do que a realidade.

## Estrutura da parte 3 (opcional): caminhos de mitigação

Quando a característica estrutural tem mais de uma solução possível, não escolher uma só
— apresentar o leque, cada uma com o mesmo nível de honestidade sobre custo e limitação:

- **Para o caminho tecnicamente mais direto**, mostrar a formulação matemática da correção
  (não só a ideia em prosa) e nomear explicitamente as dificuldades que ela introduz (ex.:
  termo não-linear, termo bilinear) — junto com a técnica de linearização exata que resolve
  cada dificuldade, quando existir uma (produto de duas binárias tem uma linearização exata
  e barata; vale mostrá-la).
- **Nomear a restrição prática que limita a escala** da solução mais direta (ex.:
  crescimento quadrático do número de pares de interação) e o que precisaria ser validado
  para saber se ela é tratável em produção — não assumir que é ou não é, apontar o que
  decide isso.
- **Registrar restrições de arquitetura do processo** que afetam viabilidade de cada
  caminho (ex.: etapas hoje são um DAG linear sem ciclo — um caminho que exige iteração
  precisa de infraestrutura nova; outro caminho pode não ter esse custo).
- **Registrar dependências externas** (ex.: um caminho depende de um estudo/ativo de dados
  que não existe hoje) — e se esse ativo já estava cogitado por outra frente, dizer isso,
  porque muda o custo relativo do caminho.
- **Fechar com uma tabela comparativa**: uma linha por caminho (incluindo a opção "não
  mudar a decisão, só expor a divergência como métrica" — o caminho de custo mínimo, que
  serve de baseline de comparação), colunas para o que muda, custo de arquitetura, e
  garantia sobre o ótimo/qualidade da correção. A tabela é o que permite a quem decide
  comparar os caminhos sem reler o texto inteiro.

## Princípios gerais (valem para as três partes)

- **Notação definida uma vez, reusada sempre** — nunca reintroduzir um símbolo já definido
  na tabela de notação.
- **Nomear a técnica matemática/estrutural quando ela tem nome estabelecido na literatura**
  (classe de problema, padrão de linearização, técnica de otimização multiobjetivo) — isso
  ancora a explicação em algo verificável externamente, em vez de descrever do zero cada
  vez.
- **Distinguir nota de evolução matemática de proposta de refactor de código.** Uma nota
  sobre melhorar a formulação (ex.: trocar Big-M manual por programação disjuntiva) é
  legítima dentro deste documento porque é sobre a matemática do modelo, não sobre como o
  código está organizado — isso pertence ao documento AS-IS/TO-BE de engenharia
  (`optimization-as-is-to-be-assessment`), não aqui.
- **Honestidade sobre o que cada caminho de mitigação não resolve.** Um caminho barato que
  só resolve visibilidade (não a decisão em si) deve ser descrito como tal — não inflar o
  valor de uma correção parcial.
- **Ancorar em branch/commit** como em qualquer documento técnico sobre código real, ainda
  que o foco aqui seja a matemática, não o código — a formulação documentada precisa
  corresponder ao que o código de fato implementa naquele commit.
