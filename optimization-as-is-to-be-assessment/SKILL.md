---
name: optimization-as-is-to-be-assessment
description: Playbook para produzir um documento de avaliação técnica AS-IS/TO-BE de um otimizador (MILP/Pyomo ou similar) em produção, para consumo de stakeholder (negócio, time de dados, decisão de investimento em refactor). Use quando o pedido é "documentar/avaliar/diagnosticar o estado atual do otimizador", "levantamento técnico pra decidir se vale reestruturar", ou "escrever o AS-IS/TO-BE" — tipicamente pelo agente operations-research ou data-scientist, mas aplicável a qualquer levantamento de dívida técnica de um pipeline de otimização.
---

# Avaliação AS-IS/TO-BE de um otimizador em produção

Destilado de uma série real de documentos (camada de modelagem, workspace/repositório
inteiro, plano de ação do workflow) escritos sobre um otimizador de promoções Pyomo/Gurobi
em produção — usados por negócio e time de dados para decidir prioridade e escopo de uma
reestruturação. Generaliza para qualquer levantamento de dívida técnica de um pipeline de
otimização (MILP/LP/CP) que já roda em produção e que alguém de fora do time de engenharia
vai ler para decidir investimento.

## Quando usar

- Pedido para "documentar o estado atual", "diagnosticar", "levantar dívida técnica" ou
  "propor evolução" de um otimizador já em produção, com saída em documento (não em código).
- O documento vai ser lido por alguém que decide prioridade/investimento (stakeholder,
  time de negócio, time de dados) — não é uma nota de trabalho interna do time de
  engenharia.
- **Não** é o playbook certo para planejar a implementação em si (isso é
  `modular-optimizer-architecture`/`modular-optimizer-convert-problem`) nem para uma
  auditoria de correção matemática da formulação (isso é `code-review` ou trabalho direto
  do agente `operations-research`).

## Regra zero: é documento, não código

Durante esse tipo de exercício, frases como "vamos modificar o arquivo do otimizador para
incluir isso" ou "vamos mudar X" quase sempre significam **atualizar o documento de
avaliação**, não o código-fonte — mesmo que uma reestruturação real esteja rolando em
paralelo, em outra branch. Na dúvida, tratar como pedido sobre o documento. Só tratar como
pedido de código real quando disser explicitamente "vamos implementar" (ou equivalente) e
o contexto não for uma sessão de avaliação/documentação.

## Postura do documento: consumo externo, não nota de trabalho

Mesmo que o autor já tenha começado (ou até terminado) uma refatoração real em outra
branch, ou já tenha documentação técnica interna prévia sobre o assunto, o documento de
avaliação deve ser escrito **como se o levantamento estivesse começando agora**:

- **Terceira pessoa, tom neutro e técnico.** Não é uma conversa com o time, é um relatório.
- **Não revelar trabalho em andamento**: sem mencionar branches de feature ainda não
  mescladas, sem "já corrigimos isso", sem referenciar sessões/análises anteriores como se
  fossem conhecimento prévio do leitor.
- **Arquivo próprio, autocontido.** Se o autor já mantém notas internas de trabalho sobre o
  mesmo código (ex.: um vault de anotações), o documento de avaliação não deve linkar para
  elas nem elas precisam ser editadas/apagadas para "resolver" a contradição entre
  documento-para-fora e nota-de-trabalho-interna — isso não é pedido, e destrói registro.
  A reconciliação (se necessária) é decisão de quem pediu o documento.
- **Ancorar em branch/commit atual da sessão** (`git status`/`git log -1` no momento em que
  o documento é escrito), nunca em branch/commit de uma sessão anterior — mesmo que o
  código seja idêntico, uma âncora errada é uma inconsistência fácil de pegar por quem
  revisa.

## Estrutura do documento

Cada documento desta série seguiu a mesma espinha dorsal — reutilizável mesmo quando o
recorte muda (uma camada específica vs. o repositório inteiro vs. um plano de ação
focado em um único arquivo):

1. **Cabeçalho de âncora**: repositório, branch, commit, e o que exatamente está no
   escopo do levantamento (quais arquivos/camadas) — como uma epígrafe em blockquote,
   antes do título de seção 1. Toda citação técnica no corpo do documento deve ser
   verificável contra esse commit.
2. **Objetivo e escopo**: o que o documento cobre e, importante, o que **não** cobre
   (ex.: "não é objetivo revisar a lógica de negócio das regras em si, o foco é
   qualidade de engenharia do código que as implementa"). Metodologia em uma frase:
   leitura direta do código combinada com conversa com quem opera o processo, para
   separar o que é impacto operacional real do que é só manutenibilidade.
3. **O que o sistema faz hoje**: visão geral funcional (não ainda diagnóstico) — a
   unidade de decisão do modelo, as peças principais, e uma tabela "peça → localização
   → tamanho aproximado" quando o recorte é grande o suficiente para justificar. Isso dá
   ao leitor não-técnico um mapa antes de entrar nos problemas.
4. **Diagnóstico (AS-IS)**: uma subseção numerada por padrão problemático encontrado —
   não por arquivo. Cada subseção:
   - Nomeia o padrão no título (não "problema 1", mas "acoplamento a estado global em
     tempo de importação").
   - Cita código real com `arquivo.py:linha`, incluindo trecho literal quando ajuda
     ("acompanhe o código" em vez de "confie na descrição").
   - Explica a consequência prática, não só o desvio de estilo — "por que isso importa
     para quem opera o processo", citando confirmação com o time de negócio/dados quando
     ela existir.
   - Quando o padrão foi confirmado como relevante em conversa com quem opera o processo
     (não só leitura de código), dizer isso explicitamente — dá peso diferente na
     priorização.
5. **Separar achados de estilo dos achados de risco de comportamento.** Uma seção à
   parte (não misturada no AS-IS) para qualquer achado que sugira bug real, não apenas
   dívida de manutenibilidade — divergência de tipo, comparação case-sensitive que nunca
   casa, laço que reprocessa dado com índice errado, etc. Para cada um: (a) o que foi
   confirmado por leitura direta linha a linha, (b) o que **não** foi possível confirmar
   sem rodar em runtime, e (c) a ação recomendada (tipicamente "inspecionar em ambiente
   de execução antes de decidir se há correção", nunca "corrigir agora"). Isso importa
   porque orienta o leitor a tratar esses itens como mudança de comportamento de negócio,
   não como refactor neutro — ver o princípio de fechamento abaixo.
6. **Síntese de prioridades (TO-BE)**, em níveis (P0, P1, P2...), **não** como lista
   plana por impacto — a ordem reflete dependência real entre os itens ("corrigir X
   antes de resolver o acoplamento a estado global significa fazer essa mudança sem
   poder validá-la com teste automatizado, porque o próprio import falha fora do
   ambiente de produção"). Cada nível de prioridade explica por que habilita o seguinte.
   Dentro de um nível, é legítimo apontar que um item específico é de menor risco e pode
   ser adiantado fora da sequência geral (ex.: renomear um componente não muda a
   expressão matemática, logo é validável por comparação direta de resultado) — mas
   isso deve ser justificado, não assumido.
7. **Princípio de fechamento**: uma seção curta lembrando que qualquer achado da seção
   de risco de comportamento (5) deve ser tratado como mudança de comportamento de
   negócio quando corrigido — validado por comparação de resultado (mesma entrada, antes
   e depois) — enquanto reorganização estrutural pura (mover arquivo, nomear variável)
   não deveria alterar nenhum resultado numérico. Deixar essa distinção explícita evita
   que as duas categorias sejam tratadas com o mesmo nível de cautela.
8. **Apêndices fora do escopo central**, quando existir um achado relevante mas
   adjacente ao foco do documento (ex.: ausência de infraestrutura como código para o
   deploy do pipeline, quando o documento é sobre a camada de modelagem) — registrar como
   recomendação de baixa prioridade em vez de forçar dentro da síntese principal.

## Documentos em camadas: não duplique, referencie

Quando o levantamento cresce e passa a fazer sentido em mais de um documento (ex.: um
documento por camada, mais um documento de repositório inteiro, mais um plano de ação
para um arquivo específico), cada documento novo deve declarar no cabeçalho de escopo que
uma camada já foi coberta em outro documento e não repetir o detalhe — só referenciar
como componente do todo. O documento de repositório inteiro existe para capturar o que só
aparece numa visão de conjunto (a mesma fórmula de negócio implementada em N lugares
divergentes, por exemplo) — não para reafirmar o que o documento de camada já disse.

## Rigor de verificação antes de entregar

Depois de escrever o documento, rodar pelo menos uma passada de auto-verificação antes de
considerar pronto, mesmo sem o usuário pedir:

- Reconferir cada citação `arquivo:linha` contra o código atual (grep/leitura direta) —
  contagem de linhas erradas por causa de arquivo sem newline final, número de
  função/subseção errado, e citação aproximada quando deveria ser exata são os erros mais
  comuns encontrados nessa passada.
- Checar toda referência cruzada interna entre seções (ex.: "ver seção 4" apontando para
  a seção certa).
- Se o documento cita confirmação com o time de negócio/dados, reconferir que a frase
  reflete o que foi de fato discutido, não uma extrapolação.

Esperar pelo menos uma rodada de "confirme tudo, veja se não deixou passar nada" do lado
de quem pediu o documento antes de considerar aprovado — esse tipo de entregável
tipicamente passa por 1-2 rodadas de correção real antes da aprovação final.

## Onde persistir

Se o autor mantém um vault de anotações técnicas sobre o mesmo sistema (Obsidian ou
equivalente), o documento de avaliação para stakeholder é um arquivo à parte dentro dessa
mesma área de projeto — não substitui as notas técnicas internas (arquitetura, restrições,
observações de dívida técnica caso a caso), que continuam existindo e servindo a um público
diferente (quem trabalha no código, não quem decide investimento). Ver a seção "Postura do
documento" acima para a regra de não linkar de um para o outro.
