# Arquitetura NEXUS 0.2

## Execução local

React/Vite é servido por FastAPI em `127.0.0.1:8000` no modo normal. Em desenvolvimento,
Vite usa `127.0.0.1:5173`. O launcher gera sessão aleatória por processo e abre a URL
com fragmento descartado pela interface. Sem serviços remotos necessários.

O monitor tem uma thread dedicada e ring buffer de 150 amostras; CPU por processo usa
tempo monotônico e identidade PID/criação. APIs consultam snapshots. Gráficos recebem
projeção leve do histórico, sem copiar processos de toda a janela. UI usa polling
sequencial/cancelável, pausa em abas ocultas e encerra polling de jobs terminados.
Processos/amostras antigas são identificados ou recusados após 10s.

## Diagnósticos e persistência

Jobs têm dois workers, exclusão por tipo e até 20 resultados de sessão. Diagnósticos
consomem somente amostras após a solicitação. Alertas incluem evidência, limite e
recomendação; a comparação mostra diferença em pontos percentuais, sem causalidade.
Janelas diferentes e limites diferentes exigem cuidado na interpretação.

SQLite contém settings, documentos de rotinas, histórico (200 registros) e conversa
(40 mensagens). SQL parametrizado, conexões curtas por operação. Arquivos: histórico
resumido opcional, sem nomes/caminhos de arquivos. Conversas podem conter o que o
usuário escreveu; há botão explícito para limpar e o banco nunca é publicado.

## Ações e assistente

`RuleInterpreter` → `CommandRegistry` (Pydantic) → leitura/diagnóstico ou proposta.
`AssistantService` adiciona contexto real e consulta histórico. Ollama opcional só
produz texto explicativo; saídas/tool_calls jamais executam ferramentas. Ausência,
timeout, resposta inválida ou modelo remoto mantém o modo de regras operacional.

`actions.py` mantém catálogo e rotinas. Editor só seleciona IDs existentes: não
autoriza URLs, executáveis ou pastas novas. Propostas congelam a ordem dos IDs por
120s, até cinco pendentes. Confirmar é single-use e revalida destinos; cancelar não
executa etapas. Resultado registra status por etapa. Autorizações vêm exclusivamente
de `config.local.json`. O identificador `youtube` é reservado ao comando específico.

## Gesture Control

Endpoint desativado por padrão, quatro eventos estritos, credencial dedicada e
limite de um evento/5s. Token de gesto não acessa outras APIs nem confirma ações.
Eventos de abertura geram propostas visíveis na UI. Não há integração MediaPipe
embutida nem acesso à webcam nesta versão.

## Desktop: decisão e compromissos

| Opção | Recursos | Python | Distribuição |
| --- | --- | --- | --- |
| Web local | Reutiliza navegador instalado; custo depende dele | Direto pelo launcher | Mais simples; versão validada |
| Tauri 2 | Usa WebView2 do Windows, sem empacotar Chromium próprio | Processo/sidecar separado | Exige Rust/MSVC, sidecar Python e validação do instalador |
| Electron | Inclui Chromium e Node, normalmente pacote maior | Processo filho/utility process | Ecossistema amplo, porém mais componentes para manter |

Escolha para protótipo: Tauri, para preservar o foco em baixo custo de monitoramento.
O código em `desktop/` é isolado e não altera a execução web. Rust/Cargo não está
disponível aqui: apenas o contrato Python de lifecycle é testável neste ambiente;
janela/compilação/instalador Tauri permanecem pendentes. Não há instalador validado.

Fontes primárias: [Tauri sidecars](https://v2.tauri.app/develop/sidecar/),
[modelo de processos Electron](https://www.electronjs.org/docs/latest/tutorial/process-model),
[chat Ollama](https://docs.ollama.com/api/chat),
[psutil](https://psutil.readthedocs.io/stable/).

## Sessões por atividade — arquitetura 0.3

`ActivitySessions` reaproveita a última amostra do Monitor; não coleta psutil novamente.
Uma thread verifica novas amostras a cada 0,5s, deduplica por relógio monotônico e armazena
somente CPU/RAM/discos, com limite de 30 minutos. O navegador consulta a cada 2s.
Um RLock serializa iniciar, marcar e encerrar. Os limites de diagnóstico ficam congelados
no início. Eventos e metadados ativos são persistidos; finalizar salva o relatório e limpa
o estado ativo na mesma transação SQLite. As últimas 30 sessões têm retenção própria.

Amostras ficam em memória durante a gravação. Fechamento normal preserva os dados
coletados com status interrompido; após queda abrupta, o próximo início recupera apenas
metadados/eventos e deixa explícito que as amostras foram perdidas. A exportação inclui
contexto escrito pelo usuário; revise-o antes de compartilhar.
