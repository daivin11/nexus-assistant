# NEXUS — plano de implementação

Especificação: pedido fornecido em 25/11/2026. Execução direta autorizada pelo usuário.

## Arquitetura e decisões
Aplicação local React/Vite + FastAPI, sem empacotador desktop no MVP. Um coletor
em thread dedicada mantém 5 minutos em memória; APIs leem snapshots, sem multiplicar
coleta por aba. CPU de processos normalizada pelos núcleos lógicos; primeira amostra
é indisponível. SQLite guarda somente relatórios e execuções, com retenção limitada.
Token aleatório por sessão; pareamento via fragmento de URL aberto pelo launcher.
Origins e Host estritamente locais; nenhum token exposto por endpoint público.
Configuração de raízes e executáveis é feita em arquivo local, fora da API.
Não haverá shell arbitrário, exclusão de arquivos, IA paga ou telemetria.

## Etapas
- [x] 1. Backend: coletor, autenticação, endpoints; frontend: Overview, Performance e Processes.
- [x] 2. Diagnóstico com janela real de coleta, médias/máximos, evidências e SQLite.
- [x] 3. Registro central e interpretação determinística de português.
- [x] 4. Rotinas configuradas e análise limitada de arquivos, hashes e caminhos seguros.
- [x] 5. Testes, verificações de frontend, navegador, documentação e revisão.

## Verificação
pytest: métricas, CPU inicial, regras, comandos desconhecidos, whitelist, travessia,
links/reparse points, duplicados, autenticação/origem/Host e endpoints.
Frontend: TypeScript, Oxlint, build e smoke E2E com dados reais do backend.
Operações que abrem aplicativos/sites serão testadas com adaptador substituído;
execução interativa final permanece verificável pelo usuário.

## Direção visual
Fonte: requisitos do usuário e craft-details da skill Refero. Pesquisa online Refero
bloqueada por NO_SUBSCRIPTION; nenhuma referência consultada será alegada.
Canvas #0b0e14; superfícies #121720; bordas #26303d; texto #edf2f7; teal #5ee0c0
para ação/CPU, azul para RAM, âmbar para alertas. Segoe UI local, números tabulares,
sidebar persistente, gráfico principal amplo, tabelas compactas, sem imagens externas.
Foco visível, estados de erro/aguardo reais, movimento reduzido, responsividade.

## Riscos a cobrir
Processos encerrados/reutilização de PID; amostra inicial; servidor indisponível;
origem maliciosa mesmo com token; junction/symlink e arquivos mudando; operações
longas concorrentes; resultados parciais por limites; ausência de app configurado.
