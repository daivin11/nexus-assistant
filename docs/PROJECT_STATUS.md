# Auditoria do projeto — 25/11/2026

## Estado na entrada da Fase 2

Projeto inspecionado em E:/projetos/nexus-assistant. Não havia repositório Git
prévio. O MVP foi criado nesta sessão, sem sobrescrever implementação anterior.

| Área | Evidência | Estado inicial da Fase 2 |
| --- | --- | --- |
| Monitor | psutil em Windows real, loop de 2s, 150 amostras | Funcional; faltam informações básicas e alertas no Overview |
| API/frontend | 4 fluxos Playwright com backend real passaram | Integrados; sessão obrigatória e estado offline |
| Diagnóstico | Janela 6–60s, médias/picos, SQLite, exportação | Funcional; comparação ainda ausente |
| Assistente | Registro tipado, intenções, processos, diagnóstico e rotinas | Funcional por regras; falta contexto persistente/IA opcional |
| Automações | Catálogo local, whitelist, resultados e histórico | Funcional condicionado à configuração; falta editor seguro e modo trabalho |
| Arquivos | SHA-256, extensões, limites e localização | Funcional; histórico opcional ausente |
| Ollama | Nenhuma integração ou modelo instalado pelo projeto | Ausente |
| Gesture Control | Nenhuma interface | Ausente |
| Desktop | Web local + launcher Python | Funcional; instalador/protótipo ausente |

## Testes e problemas encontrados

- 25 testes backend passaram antes da ampliação de testes de corrida.
- A suíte ampliada encontrou 2 falhas / 28 sucessos: handles com dwDesiredAccess=0
  não impediam renomeação. Corrigir acesso de leitura antes de acrescentar recursos.
- Quatro testes E2E passaram: telemetria real, processos, diagnóstico/histórico,
  comandos, rotina de tarefas, arquivos de teste autorizados, settings e desconexão.
- TypeScript, lint Oxlint e build passaram. Build acusa chunk grande de gráficos.
- Ruff passou após organização/formatação. Starlette avisa sobre depreciação do
  adaptador httpx de TestClient; não houve falha funcional por esse aviso.
- Dados fictícios existem somente como fixtures explicitamente identificadas em
  testes de arquivos/regras; nenhum painel usa métricas simuladas.
- Apps/sites foram verificados por adaptadores; abertura interativa pessoal exige
  configuração e validação manual. Nenhuma pasta pessoal foi autorizada.

## Plano de evolução

1. Corrigir proteção Windows e regressões; medir custo do monitor.
2. Informações do sistema, alertas com evidências e comparação de diagnósticos.
3. Conversa local limitada, contexto e Ollama local opcional com mocks.
4. Catálogo seguro, rotinas personalizadas, confirmação de ações e histórico detalhado.
5. Histórico opcional de arquivos e integração Gesture inicialmente desativada.
6. Avaliação desktop/protótipo, documentação e nova verificação completa.

O estado final e números de verificação serão registrados após a execução.

## Estado final da implementação

MVP original funcional e evoluído: sistema real com indicadores/alertas, diagnóstico
com evidências/comparação/histórico, contexto de conversa local limitado, Ollama
opcional (mocks), catálogo/editor de rotinas, confirmação explícita, resumos opcionais
de arquivos e contrato Gesture com credencial separada. Documentação solicitada criada.

45 testes backend e 6 fluxos E2E passaram. TypeScript, lint e build passaram; lifecycle
Python managed verificado. Consulte validation.md para evidências e avisos.

Pendências externas explícitas: inferência com Ollama/modelo real, gestos por webcam,
configuração e abertura interativa dos aplicativos pessoais, compilação/instalador
Tauri (Rust/Cargo ausente). Não há dados simulados apresentados como medições reais.
A camada desktop é um protótipo em código, não um instalador funcional comprovado.

## Entrega 0.3 — sessões por atividade (02/12/2026)

Implementados: nome/contexto, amostra-base, gravação independente da navegação,
marcadores, relatório, histórico local, exportação e comparação de execuções do mesmo nome.
Limites: 30 minutos, 100 marcadores, 30 sessões. Sessões interrompidas são identificadas.
Os cálculos usam medições do sistema inteiro e não afirmam causalidade.

Foi criado `Iniciar NEXUS.cmd`. A configuração de demonstração autoriza apenas
`data/demo-files`, com exemplos identificados e tarefas locais. Configurações prévias
são preservadas pelo preparador. Nenhuma pasta pessoal foi autorizada.

Gesture saiu da interface e do roteiro; seu adaptador legado permanece desativado.
O produto funciona sem webcam e sem Ollama. O protótipo Tauri não faz parte da entrega
validada: use a aplicação local no navegador.

Consulte `LINKEDIN_DEMO.md` para início, teste, roteiro de vídeo e texto da postagem;
consulte `validation.md` para os resultados da execução final desta entrega.
