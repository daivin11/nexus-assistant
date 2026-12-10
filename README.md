# NEXUS — AI Desktop Assistant

**Versão 0.3 — aplicação local no navegador.** Após seguir a instalação abaixo, dê dois cliques em
`Iniciar NEXUS.cmd` e mantenha a janela aberta. Para parar, pressione Ctrl+C nela.
Aguarde “Monitoramento ativo”. Não precisa de webcam, conta ou modelo de IA.
Guia de teste, gravação e texto para publicação: [DEMONSTRAÇÃO](docs/LINKEDIN_DEMO.md).

**Diferencial implementado: sessões por atividade.** Registre uma tarefa com contexto,
acompanhe CPU/RAM, marque acontecimentos, encerre e compare execuções de mesmo nome.
Histórico e exportação JSON guardam evidências; não são uma prova de causalidade nem
um benchmark controlado. Até 30 minutos, 100 marcadores e 30 sessões armazenadas.

Laboratório pessoal de monitoramento e diagnóstico para Windows. Métricas reais,
diagnósticos por regras, comandos em português e automações explicitamente cadastradas.
Funciona localmente, por regras ou com Ollama opcional, sem conta, chave de API ou serviço pago.

O MVP é um aplicativo local acessado pelo navegador. Não é ainda um executável
desktop empacotado. O nome “AI Desktop Assistant” representa a direção do projeto;
as respostas padrão vêm de regras determinísticas; a IA local opcional é identificada separadamente.

![Visão geral com métricas reais do ambiente de validação](docs/overview.png)

## Funcionalidades

- **Overview:** CPU, RAM, armazenamento, uptime, processos e gráfico recente.
- **Performance:** histórico de CPU/RAM em memória e todas as unidades acessíveis.
- **Processes:** ordenação por CPU/RAM e pesquisa por nome/PID, até 500 processos acessíveis.
- **Diagnostics:** coleta de 6–60s, médias/máximos, alertas, processos em destaque,
  recomendações contextualizadas, histórico SQLite e exportação JSON.
- **Assistant:** comandos permitidos em português; não executa scripts nem shell.
- **Automation Center:** desenvolvimento, estudos e produtividade, destinos
  cadastrados, validação prévia, feedback por ação e histórico.
- **File Explorer:** contagem, tamanho, extensões, maiores arquivos, SHA-256 para
  candidatos a duplicados e abertura da pasta do arquivo. Somente leitura.
- **Settings:** limites persistentes do diagnóstico, autorizações e tarefas locais.
- **Sessões por atividade:** base inicial, linha do tempo, eventos, relatório e comparação entre execuções.

## Requisitos e tecnologias

Windows 10/11, Python 3.11+ e Node.js 22.12+ (ou 24 LTS). Validado neste ambiente com
Python 3.14.4 e Node.js 24.15.0. Nenhum privilégio de administrador é necessário.

Backend: FastAPI, Uvicorn, psutil, Pydantic e SQLite nativo. Frontend: React,
TypeScript, Vite, Tailwind CSS, Lucide, Recharts e Motion. Testes: pytest e
Playwright/Chromium; lint: Ruff e Oxlint (gerado pelo template atual do Vite).
Versões resolvidas registradas em `backend/requirements-lock.txt` e
`frontend/package-lock.json`.

## Instalação no Windows

No PowerShell, a partir da pasta do projeto:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements-lock.txt
cd frontend
npm ci
npm run build
cd ..
```

O lock Python inclui ferramentas de teste. Para instalação mínima, use
`backend/requirements.txt`; para desenvolvimento sem lock, `requirements-dev.txt`.
A instalação precisa de internet para baixar dependências. A execução de métricas,
diagnósticos e análise de arquivos funciona offline. Sites abertos por rotinas
naturalmente usam a conexão do navegador.

Ativar o ambiente é opcional: `.\.venv\Scripts\Activate.ps1`. Os comandos desta
documentação usam o executável diretamente, sem alterar a política do PowerShell.

## Iniciar a aplicação

```powershell
.\.venv\Scripts\python.exe backend\run.py
```

O launcher inicia **127.0.0.1:8000** e abre o navegador com uma credencial de sessão
aleatória no fragmento da URL. A interface remove o fragmento imediatamente e
guarda o token em `sessionStorage` desta aba. Ele não é escrito em disco pelo
backend nem mostrado no terminal. Feche com **Ctrl+C** no terminal.

Use a aba aberta pelo launcher. Digitar o endereço em outra aba pode resultar em
“Sessão inválida”. Após reiniciar o servidor, use a nova aba aberta. Não compartilhe
a URL inicial nem o token. Não execute vários workers ou `--reload`: o estado do
monitor e o token pertencem a uma instância.

### Desenvolvimento com atualização automática do frontend

Terminal 1:

```powershell
cd frontend
npm run dev
```

Terminal 2, a partir da raiz:

```powershell
.\.venv\Scripts\python.exe backend\run.py --dev
```

O launcher abre **http://127.0.0.1:5173**. Use `127.0.0.1`, não `localhost`:
Host/origens são deliberadamente restritos. Reinicie o backend após alterar Python
ou autorizações. `--no-browser` inicia apenas o servidor, útil em verificações;
não há endpoint público para recuperar o token.

## Autorizar pastas e aplicativos

As raízes e aplicativos começam vazios. Para habilitar as suas rotinas:

```powershell
Copy-Item config.example.json config.local.json
```

Edite o arquivo **localmente**, substituindo os exemplos por caminhos existentes:

```json
"roots": {
  "downloads": "C:\\Users\\SEU_USUARIO\\Downloads",
  "projects": "E:\\projetos",
  "studies": "C:\\Users\\SEU_USUARIO\\Documents\\Estudos"
},
"applications": {
  "vscode": "C:\\Users\\SEU_USUARIO\\AppData\\Local\\Programs\\Microsoft VS Code\\Code.exe"
}
```

Esses trechos substituem os campos correspondentes no JSON completo, não formam
um arquivo independente. Reinicie o backend. `config.local.json` é ignorado pelo Git.
Pastas ausentes, UNC, links simbólicos, junctions e caminhos redirecionados são
rejeitados. Não autorize a raiz inteira de uma unidade quando uma pasta específica
é suficiente. Pastas do OneDrive com reparse points também podem ser recusadas.

Cada rotina aceita até 10 destinos, identificados por `app:nome`, `site:nome`,
`folder:nome` ou `tasks:local`. Sites devem ser HTTPS. Aplicativos devem ser `.exe`
locais existentes; não são aceitos argumentos livres, `.bat`, `.cmd` ou scripts.
Escolha somente aplicativos em que confia. O clique em **Confirmar execução** autoriza
a abertura dos destinos exibidos. O retorno confirma solicitação ao Windows, não
que a janela terminou de carregar. Falhas por destino são mostradas.

As tarefas são strings no campo `tasks`. O modo produtividade padrão apenas exibe
essa lista; adicione seus destinos para abrir aplicativos e páginas. Os modos
desenvolvimento/estudos ficam desabilitados até configurar todos os seus destinos.
Nenhuma pasta pessoal foi automaticamente autorizada durante a implementação.

## Comandos do assistente

| Comando | Ação real |
| --- | --- |
| `Abra o YouTube.` | Solicita abertura do destino HTTPS cadastrado |
| `Mostre os processos que mais usam memória.` | Retorna os cinco maiores da última coleta |
| `Processos por CPU` | Ordena a última coleta por CPU |
| `Analise meu computador.` | Inicia análise de 10s e mostra o relatório |
| `Abra meu ambiente de desenvolvimento.` | Executa a rotina development |
| `Modo estudos` | Executa a rotina study |
| `Modo produtividade` | Executa a rotina productivity |

Acentos, caixa e pontuação final são normalizados. Frases desconhecidas,
comandos compostos e negações são recusados, evitando interpretar parcialmente
uma instrução. O registro central valida ID e parâmetros antes da execução.
O protocolo `Interpreter` permite adicionar um interpretador futuro sem contornar
o registro. Ollama é opcional, desativado por padrão e somente local.

## Arquitetura

```text
backend/
  run.py                    # launcher local, token e navegador
  app/
    main.py                 # lifecycle, segurança e endpoints de monitoramento
    config.py               # schemas e configuração local
    api/                    # diagnósticos, settings, jobs, automações, chat e arquivos
    services/               # monitor, regras, comandos, automações, análise, jobs
    database/store.py       # SQLite parametrizado e retenção
    utils/paths.py          # confinamento e handles nativos Windows
  tests/                    # unitários, integração e servidor isolado E2E
frontend/
  src/components/           # painéis, gráficos, tabela e estado de jobs
  src/pages/                # telas funcionais
  src/hooks/usePoll.ts       # polling sequencial, cancelamento e visibilidade
  src/services/api.ts       # sessão e transporte
  src/types/                # contratos TypeScript
  tests/                    # fluxos de navegador com backend real
docs/                       # plano, segurança, validação, experimentos e capturas
config.example.json
```

Um coletor dedicado amostra o sistema aproximadamente a cada 2s. Requisições
consultam snapshots; abrir mais abas não cria coletores adicionais. A primeira
amostra de CPU é indisponível. CPU por processo é calculada por deltas de tempos
de CPU/tempo monotônico/núcleos lógicos, com identidade PID + criação, preservando
comparabilidade com o Gerenciador de Tarefas. Processos encerrados/protegidos são
ignorados; o total ativo pode exceder a quantidade acessível.

Histórico em memória: 150 amostras (~5 minutos); nenhuma gravação contínua de
processos em disco. Jobs: uma análise por tipo, dois workers, 20 resultados na
sessão. SQLite em `data/nexus.sqlite3`: até 200 relatórios/execuções no total;
consulta mostra até 100 de cada tipo. Diagnósticos guardam apenas processos em
destaque, estatísticas e alertas. Resumos de arquivos são opcionais; até 40 mensagens de conversa são persistidas localmente e podem ser limpas pela interface.

## Segurança e limitações

- Bind somente em loopback; token obrigatório para todas as APIs, incluindo leitura.
- Origin obrigatório em mutações, CORS restrito, validação de Host e CSP no build servido.
- Limite de corpo de 16 KiB, 60 mutações/minuto e intervalo de 5s entre rotinas/jobs do mesmo tipo.
- Token e caminhos completos não são registrados em logs de acesso; access log desativado.
- Telemetria do framework desabilitada explicitamente, sem exportadores ou fontes externas.
- Nenhuma entrada do chat vira código. Nenhum `shell=True`, exclusão, movimentação ou encerramento de processos.
- Arquivos: até 10.000 arquivos/20.000 entradas, 20s e 256 MiB de leitura para hashes.
  Resultados limitados/inacessíveis são marcados como parciais; maiores 20 arquivos e até 100 grupos.
- Leitura de conteúdo usa handles Windows, bloqueia reparse points e mantém ancestrais
  presos durante acesso. Hard links são ignorados na comparação de conteúdo.
- A análise não detecta falhas físicas, malware ou problemas que não aparecem nas métricas.
  CPU sustentada é inferida entre amostras consecutivas; picos entre amostras podem escapar.
- Não existe proteção contra malware já executando como o mesmo usuário/administrador.
  O arquivo local de autorização e a própria instalação são parte da base de confiança.
- Interfaces do Windows, arquivos em uso, antivírus e permissões podem impedir uma ação.
  Limites de tempo são cooperativos: chamadas de I/O do sistema podem demorar a retornar.

Veja [modelo de segurança](docs/SECURITY.md) e [validação](docs/validation.md).

## Testes

```powershell
cd backend
..\.venv\Scripts\python.exe -m pytest -q
..\.venv\Scripts\python.exe -m ruff check .
cd ..\frontend
npm run typecheck
npm run lint
npm run build
npx playwright install chromium
npm run test:e2e
```

Pare o servidor manual antes do E2E: o teste usa a porta 8000, token aleatório,
configuração e SQLite temporários. Métricas de sistema são reais; arquivos de
teste sintéticos ficam em diretório temporário explicitamente autorizado.
Testes de abertura de apps/sites usam adaptadores, sem abrir sites pessoais.

## Próximas versões

Empacotamento desktop/instalador assinado, paginação de processos, exportação de
relatórios em outros formatos, progresso/cancelamento de análise de arquivos,
seletor nativo de autorizações, notificações opcionais e integração com modelo local
via protocolo de interpretação. Ações futuras continuarão passando pela whitelist.

Veja [experimentos mensuráveis](docs/experiments.md) para usar o projeto no portfólio.

## Evolução 0.2: IA opcional, contexto e integrações

O modo de regras continua sendo o padrão. Agora há comparação de diagnósticos,
histórico de alertas, informações do Windows, custo do coletor, conversa local
limitada a 40 mensagens e rotinas personalizadas pelo catálogo seguro.
O Automation Center permite nome, descrição e ordem de até 10 ações. Ao solicitar
uma rotina, o painel global mostra os destinos; só **Confirmar execução** os abre.
O mesmo vale para chat e eventos de gestos. Propostas expiram em 2 minutos e não
podem ser reutilizadas. `youtube` é identificador reservado.

### Ollama local — instalação opcional pelo usuário

Nenhum Ollama/modelo foi instalado automaticamente. Baixe o aplicativo somente da
[página oficial para Windows](https://ollama.com/download/windows). Escolha um modelo
local compatível com sua RAM/VRAM e baixe-o deliberadamente; não use variantes cloud.

No terminal do Ollama, com o aplicativo anterior encerrado:

```powershell
$env:OLLAMA_HOST = '127.0.0.1:11434'
$env:OLLAMA_NO_CLOUD = '1'
ollama serve
```

Em outro terminal, `ollama list` mostra modelos já instalados. Para baixar um modelo
escolhido por você, use `ollama pull NOME_DO_MODELO_LOCAL`, substituindo o nome.
Configure no `config.local.json` e reinicie o NEXUS:

```json
"ollama_enabled": true,
"ollama_model": "NOME_EXATO_MOSTRADO_EM_OLLAMA_LIST"
```

A integração usa endereço fixo loopback, sem proxy/redirect. Verifica metadados de
modelo GGUF local e recusa modelos remotos/cloud. Só envia a esse serviço local um
resumo de métricas, processos em destaque, último diagnóstico e seis mensagens de
contexto. Não lê conteúdo de arquivos para o modelo. `OLLAMA_NO_CLOUD=1` também
bloqueia recursos cloud no próprio Ollama ([documentação oficial](https://docs.ollama.com/faq)).

Respostas aparecem como **IA LOCAL**, com aviso de revisão; dados diretos aparecem
como **SISTEMA / REGRAS**. A IA não recebe ferramentas executáveis. Limite de resposta,
timeout de I/O e uma pergunta por vez evitam sobrecarga. Se o Ollama falhar, o NEXUS
responde com métricas e regras. Modelos podem errar: números e alertas oficiais são
os da interface/relatórios, não conclusões geradas.

### Histórico de arquivos

Para permitir salvar resumos opcionais, configure `"file_history_enabled": true` e
marque a opção na página de arquivos antes de analisar. O resumo não grava nomes
nem caminhos de arquivos. Análise continua estritamente sem alterações.

O produto e a demonstração não dependem de gestos ou webcam. O adaptador experimental
da fase anterior permanece isolado e desativado por padrão, fora do fluxo da interface.

### Desktop e demonstração

[Comparação web/Tauri/Electron](docs/ARCHITECTURE.md) e [protótipo Tauri](desktop/README.md).
O protótipo não foi compilado por ausência de Rust/Cargo. Não há instalador validado;
a aplicação web local continua sendo a entrega executável.

[Auditoria](docs/PROJECT_STATUS.md) · [Segurança](docs/SECURITY.md) ·
[Roteiro de demonstração](docs/LINKEDIN_DEMO.md) · [Validação](docs/validation.md)
