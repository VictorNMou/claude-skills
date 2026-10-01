# Bloqueio do Claude Code ao Databricks

O Claude Code desta máquina não tem acesso a nenhum workspace Databricks, nem quando o
dono da máquina está logado pela CLI (`databricks auth login`) ou pela extensão do VS Code.
O Claude só desenvolve e analisa código; quem executa notebooks, jobs, consultas e
`bundle deploy`/`run` é sempre o dono da máquina, manualmente.

## Por que um bloqueio técnico

Instruções em `CLAUDE.md` ou na memória dizem ao Claude o que não fazer, mas não o impedem.
Depois de um login, as credenciais ficam em arquivos legíveis por qualquer processo do
usuário (`~/.databrickscfg`, `~/.databricks/token-cache.json`, `.databricks/` do projeto
criado pela extensão, `~/.azure/` no login via Azure CLI). Como os comandos do Claude rodam
com o usuário da máquina, qualquer `databricks ...` ou script com `databricks-sdk` /
`databricks-connect` usaria essas credenciais.

## Camadas

| Camada | O que faz |
|---|---|
| `permissions.deny` | Recusa a CLI `databricks`, a leitura dos arquivos de credencial pelas ferramentas do Claude e o `WebFetch` dos domínios Databricks. |
| Sandbox do Bash | Todo comando roda isolado (macOS Seatbelt): não lê os arquivos de credencial, não recebe as variáveis `DATABRICKS_*`, `ARM_*` e `AZURE_CLIENT_*`, e não sai do sandbox (`allowUnsandboxedCommands: false`). |
| Rede em lista de permissão | `strictAllowlist: true`: só saem os domínios de `allowedDomains`; qualquer outro destino, inclusive IP direto ou um DNS próprio apontando para o workspace, é recusado sem pergunta. Os domínios Databricks também ficam em `deniedDomains`, que vale sobre qualquer lista de permissão. |
| `deniedMcpServers` | Impede conectar servidores MCP do Databricks. |
| `autoMode.hard_deny` | O modo automático recusa qualquer ação no Databricks, mesmo a pedido. |
| Plugin | `databricks@claude-plugins-official` desativado (hooks e skills que levam à CLI). |

O bloqueio existe em dois arquivos com o mesmo conteúdo:

- `~/.claude/settings.json` (usuário): vale em todos os projetos. Um `.claude/settings.json`
  de projeto ainda conseguiria desligar o sandbox (`sandbox.enabled: false`) ou reativar o
  plugin.
- `/Library/Application Support/ClaudeCode/managed-settings.json` (gerenciado, dono `root`):
  tem prioridade sobre todas as outras configurações. Nenhum projeto nem o Claude conseguem
  alterá-lo; mudar exige `sudo`. A fonte versionada é
  [`managed-settings.json`](managed-settings.json), nesta pasta.

## Fora do alcance

- Comandos que o próprio usuário roda com `!` no Claude Code ou no terminal.
- Sessões na nuvem da Anthropic (Claude Code na web, rotinas agendadas, `/code-review ultra`),
  que não leem estes arquivos; elas também não têm credenciais Databricks, a menos que sejam
  configuradas.
- Código que o usuário publica (`bundle deploy`, pasta Git no Databricks).
- Hooks rodam fora do sandbox, mas só os que o usuário configura; os arquivos de configuração
  são protegidos contra escrita pelo sandbox.

## Instalar

Configuração do usuário: copiar os blocos `permissions.deny`, `enabledPlugins`,
`deniedMcpServers`, `autoMode.hard_deny` e `sandbox` de [`managed-settings.json`](managed-settings.json)
para o `~/.claude/settings.json`, mesclando com o que já existe.

Configuração gerenciada (Terminal do macOS, fora do Claude Code, porque o `sudo` pede senha):

```bash
sudo mkdir -p "/Library/Application Support/ClaudeCode"
sudo cp ~/GitHub/claude-skills/seguranca/managed-settings.json "/Library/Application Support/ClaudeCode/managed-settings.json"
sudo chown root:wheel "/Library/Application Support/ClaudeCode/managed-settings.json"
sudo chmod 644 "/Library/Application Support/ClaudeCode/managed-settings.json"
```

Depois de instalar, alterar ou remover, reiniciar o Claude Code.

## Conferir

```bash
cat "/Library/Application Support/ClaudeCode/managed-settings.json"
```

Numa sessão nova, pedir ao Claude para rodar:

```bash
curl -sS -m 8 -o /dev/null -w "%{http_code}\n" https://example.com
curl -sS -m 8 -o /dev/null -w "%{http_code}\n" https://adb-1234567890123456.7.azuredatabricks.net
```

Os dois devem falhar, com "host is not on the allow list" e "host is on the deny list"
respectivamente, e `databricks --version` deve ser recusado pela regra de permissão.

## Liberar um domínio novo

Quando um comando falhar com "host is not on the allow list", acrescentar o domínio em
`sandbox.network.allowedDomains` do `~/.claude/settings.json` (não exige `sudo`; as listas de
permissão do usuário e da configuração gerenciada se somam). Domínios Databricks não podem
ser liberados assim, porque `deniedDomains` da configuração gerenciada prevalece. Para manter
o histórico, atualizar também [`managed-settings.json`](managed-settings.json) e reinstalá-lo.

## Reverter

Em camadas, da mais externa para a mais interna:

1. Só a configuração gerenciada:
   `sudo rm "/Library/Application Support/ClaudeCode/managed-settings.json"`.
   O bloqueio do `~/.claude/settings.json` continua valendo.
2. Partes do `~/.claude/settings.json` (editar no Terminal, porque o sandbox impede o Claude
   de escrever nele):
   - remover `sandbox.network.strictAllowlist`: domínio fora da lista volta a pedir aprovação
     em vez de ser recusado;
   - remover o bloco `sandbox`: desliga o sandbox;
   - remover as entradas ligadas ao Databricks em `permissions.deny`, `deniedMcpServers` e
     `autoMode.hard_deny`;
   - `enabledPlugins."databricks@claude-plugins-official": true` reativa o plugin.
3. `~/.claude/settings.json` inteiro, para o estado anterior ao bloqueio: restaurar o backup
   `~/.claude/settings.json.bak-20261001152638`, se ainda existir.
4. Atualizar os projetos que registram a regra (`CLAUDE.md`, `DECISIONS.md` e memória do
   Claude, por exemplo em `forecast_categorias_plan`).

## Histórico

- **2026-10-01**: bloqueio criado no `~/.claude/settings.json` (regras `deny`, sandbox, plugin
  desativado); ampliado com mais domínios, variáveis de credencial e `deniedMcpServers`; rede
  passa a lista de permissão (`strictAllowlist`); conteúdo replicado em
  `managed-settings.json` para instalação como configuração gerenciada.
