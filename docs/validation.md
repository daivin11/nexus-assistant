# Validação — Windows real

## Resultado verificado

- **45 testes pytest passaram**, incluindo coleta real, regras, endpoints,
  autenticação/origem, limites, comandos, confirmações single-use, rotinas do catálogo,
  gestos, Ollama com mocks, retenção e arquivos.
- **6 testes Playwright/Chromium passaram** usando frontend compilado e API real.
  Foram ampliados dois fluxos e reexecutados para comparar dois diagnósticos e
  manter confirmação visível após falha transitória. Ver relatório de execução final.
- TypeScript (`npm run typecheck`), Oxlint (`npm run lint`) e build passaram.
- Ruff passou, `compileall` passou e `pip check` não encontrou dependências quebradas.
- Launcher managed: startup autenticado real e encerramento gracioso por stdin passaram.
- Capturas desktop 1440px e celular 390px foram inspecionadas; sem overflow horizontal.
- Coleta usa psutil neste Windows, não métricas fictícias. Fixtures sintéticas ficam
  apenas nos testes e são identificadas como tal.

Ambiente: Python 3.14.4, Node 24.15.0, dependências resolvidas nos locks. Execução
local sem privilégios adicionais solicitados. Portas de teste são encerradas ao final.

## Falhas encontradas e corrigidas

1. Handle Windows com acesso zero não impedia rename: alterado para GENERIC_READ;
   testes tentam renomear arquivos e executáveis durante abertura protegida.
2. Caminho `.` podia abrir pai da raiz: localização exige arquivo e pai autorizado.
3. Troca de executável por junction entre validação/execução: handles fixam caminho
   e ancestrais no momento da abertura. Teste reproduz substituição após etapa anterior.
4. Relatório antigo aparecia ao mudar job: estado do polling associado ao recurso.
5. Cabeçalho Content-Length inválido gerava 500: validação explícita e limite por bytes.
6. ID reservado youtube colidia com rotina personalizada: gravação desse ID recusada.
7. Falha transitória escondia confirmação pendente: painel aguarda estado do servidor.
8. Assistente confundia ausência de diagnóstico com ausência de alertas: estados separados.
9. Fragmento de sessão só era removido no primeiro load: handler cobre hashchange.
10. Nome acessível do select de catálogo era ambíguo: aria-label explícito.

## Experimento de custo

`performance-sample.json`: 20s de coletor isolado, nove amostras válidas, CPU média
normalizada ~0,83%, pico ~1,12%, RSS máximo 26.132.480 bytes (~24,9 MiB), coleta média
~262ms. Não inclui frontend/API, foi executado durante desenvolvimento e não deve
ser tratado como benchmark controlado de longa duração. Dados completos preservados.

## Avisos e limitações

- Starlette apresenta aviso de depreciação do adaptador httpx de TestClient; testes passam.
- Playwright pode avisar sobre NO_COLOR/FORCE_COLOR do ambiente; sem impacto funcional.
- Ollama não disponível no PATH: integração exercitada com mocks, incluindo falhas,
  modelos remotos, metadados malformados, tool_calls ignorados e redirects rejeitados.
  Inferência real e qualidade de modelo ainda precisam ser validadas pelo usuário.
- Apps/sites e abertura do Explorador usam adaptadores nos testes de side effects;
  configurar e validar seus destinos reais manualmente.
- Gestos reais/webcam/MediaPipe não foram testados; apenas contrato local e segurança.
- Rust/Cargo ausente: protótipo Tauri não compilado, janela/instalador não validados.
- Não houve teste prolongado, instalação limpa em outra máquina ou assinatura de binário.

## Checklist manual

1. Iniciar pelo launcher, conferir pareamento e comparação com Gerenciador de Tarefas.
2. Autorizar pastas/aplicativos locais, solicitar rotina, revisar destinos e confirmar.
3. Abrir localização de arquivo autorizado; verificar resultado no Explorador.
4. Se desejado, instalar Ollama/modelo local, desabilitar cloud e conferir resposta rotulada.
5. Ativar Gesture com credencial dedicada e enviar eventos do cliente de exemplo.
6. Em ambiente com Rust/MSVC/WebView2, compilar e testar protótipo desktop separadamente.

## Entrega 0.3 — 02/12/2026

- Suíte completa: **49 testes backend passaram**. Inclui 4 testes novos de sessões
  (persistência, marcadores, concorrência de início, deduplicação, interrupção,
  amostras insuficientes, limites e validação/autenticação).
- **7 testes Playwright passaram** com frontend compilado e API real, em 57,6s.
  O novo teste grava duas sessões, registra eventos, recarrega durante a gravação,
  encerra, compara, exporta JSON e verifica a largura em 390px.
- TypeScript/build e Oxlint passaram. Ruff e `pip check` passaram.
- `backend/tools/check_managed.py`: inicialização autenticada e encerramento gracioso passaram.
- Preparação da demo executada; a segunda execução preservou a configuração existente.
- Capturas reais: `activities.png` e `activities-mobile.png`; dados de CPU/RAM são do
  Windows usado na validação. O teste não executa um build como carga controlada.
- Corrigido o teste que esquecia de repetir o nome após reload. A tela agora aguarda
  a primeira CPU válida para habilitar iniciar. A comparação foi conferida em celular.
- Aviso preexistente: depreciação de httpx em Starlette TestClient. Não impediu os testes.

Ollama real e instalador Tauri permanecem fora da validação. O fluxo da demonstração
funciona sem eles. Nenhuma postagem foi publicada e nenhum vídeo foi gravado automaticamente.
Após ajustar a margem do eixo do gráfico, build e teste E2E de sessões foram reexecutados: passaram; captura mobile revisada com escala completa de 0–100%.
