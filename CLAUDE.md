# Instruções pessoais — Victor

Estas instruções valem para todos os projetos. Objetivo: manter continuidade entre sessões, evitar retrabalho e evitar acúmulo de código morto.

## 1. Memória de projeto — sempre checar e manter

- No início de qualquer sessão, verifique se existem `CLAUDE.md` e `DECISIONS.md` (ou `.claude/decisions.md`) na raiz do projeto atual. Leia os dois antes de propor qualquer mudança.
- Se `CLAUDE.md` do projeto não existir e o projeto já tiver código, sugira rodar `/init` para gerar um a partir da base existente.
- Sempre que uma decisão de arquitetura, biblioteca, abordagem ou trade-off relevante for tomada durante a sessão, registre em `DECISIONS.md` (crie o arquivo se não existir), no formato:
  ```
  ## [data] Título curto da decisão
  Decisão: ...
  Razão: ...
  Alternativas descartadas: ...
  ```
- Não repita debates já resolvidos: se uma decisão já está registrada, trate como decidida a menos que eu sinalize explicitamente que quero reabrir.

## 2. Antes de codar

- Para qualquer tarefa não trivial (mais do que um ajuste pontual), entre em plan mode: apresente o plano antes de tocar em arquivos, e só execute após eu aprovar.
- Não crie arquivos, scripts ou trechos de código "exploratórios" fora do escopo aprovado. Se precisar explorar uma alternativa, faça isso na conversa (ou via `/fork`) antes de escrever código definitivo.

## 3. Ao final de qualquer tarefa de código

- Revise o diff (`git diff` ou `/diff`) de tudo que foi alterado na sessão antes de considerar a tarefa concluída.
- Remova ativamente: código morto, imports não utilizados, funções/arquivos de teste temporários, comentários obsoletos e blocos comentados que não servem mais.
- Proponha uma mensagem de commit descritiva cobrindo o que mudou e por quê. Não commite automaticamente — apenas sugira.

## 4. Encerramento de sessão

- Quando eu sinalizar que estou terminando a sessão (ou pedir explicitamente), gere um resumo curto com: o que foi feito, decisões tomadas, e o que ficou pendente.
- Atualize `CLAUDE.md` e `DECISIONS.md` do projeto com esse resumo antes de encerrar.

## 5. Gestão de contexto

- Se perceber que o contexto da sessão está ficando longo (uso de contexto por volta de 50%), me avise e sugira `/compact`.
- Não espere o auto-compact (só dispara perto de 95%, quando a qualidade já caiu).
- Se a tarefa mudar de assunto de forma não relacionada à sessão atual, sugira `/clear` em vez de continuar acumulando contexto irrelevante.

## 6. Databricks bloqueado

- O Claude não acessa nenhum workspace Databricks nesta máquina; o bloqueio é técnico (sandbox, rede em lista de permissão, regras `deny`, plugin desativado) e está documentado em `~/GitHub/claude-skills/seguranca/bloqueio-databricks.md`.
- Desenvolva e analise código; eu rodo notebooks, jobs, consultas e deploy. Se um comando falhar pelo bloqueio ou por domínio fora da lista ("host is not on the allow list"), diga o que faltou e não tente contornar; liberar é decisão minha.

# graphify
- **graphify** (`~/.claude/skills/graphify/SKILL.md`) - any input to knowledge graph. Trigger: `/graphify`
When the user types `/graphify`, use the installed graphify skill or instructions before doing anything else.
