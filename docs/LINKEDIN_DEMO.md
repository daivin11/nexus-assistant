# NEXUS — teste, gravação e LinkedIn

## Começar nesta máquina

1. Abra `E:\projetos\nexus-assistant` e dê dois cliques em **Iniciar NEXUS.cmd**.
2. Mantenha a janela do launcher aberta. Ele abre o navegador com uma sessão autenticada, sem precisar copiar credenciais.
3. Aguarde **Monitoramento ativo**. Se a porta 8000 já estiver ocupada por outro NEXUS, encerre a instância anterior com Ctrl+C e reabra.
4. Para parar, use Ctrl+C na janela do launcher. Fechar só a aba não encerra o coletor.

Python, dependências e interface compilada já foram preparados neste ambiente. Em outro computador, siga a instalação no README. O arquivo `.cmd` é um atalho de inicialização; não é um instalador independente de Python.

## Objetivo e diferencial

O NEXUS ajuda a investigar o consumo do computador durante uma atividade: o que estava acontecendo, quando você iniciou uma tarefa, como CPU e RAM se comportaram e o que mudou entre execuções. Junta sessões, contexto escrito pelo usuário, eventos, relatórios, automações cadastradas e exploração segura de arquivos em uma aplicação local.

Monitores de hardware e ferramentas de diagnóstico já existem. A proposta deste projeto é organizar a investigação por atividade e facilitar uma demonstração reproduzível. Não alegue ineditismo universal, diagnóstico de causa raiz, otimização automática ou substituição de ferramentas profissionais.

## Primeiro teste (5 minutos)

- **Visão geral / Processos:** confirme números atualizados e busque um processo conhecido.
- **Sessões por atividade:** nome `Build do projeto`; contexto `Primeira execução, navegador aberto`. Inicie, marque `Iniciei o build`, execute sua tarefa, aguarde pelo menos 10 segundos e encerre. Para uma medição útil, prefira 30–60 segundos. O NEXUS mede o computador inteiro, não apenas o build.
- Repita com o mesmo nome e contexto atualizado. No histórico, selecione a outra execução na comparação. Confira CPU/RAM médias e duração. Use cargas e tempos semelhantes. Exportar JSON salva o relatório, contexto e eventos.
- **Diagnósticos:** execute uma análise de 10 segundos e confira as evidências dos alertas. Ausência de alertas não prova ausência de problemas.
- **Assistente:** use um comando da interface para listar processos. Respostas padrão são regras e dados locais; não um modelo generativo.
- **Automation Center:** use a rotina de produtividade, revise a proposta e confirme. A configuração de demonstração contém tarefas locais. A rotina de desenvolvimento abre somente a pasta demo após confirmação. Aplicativos pessoais precisam de cadastro explícito em `config.local.json`.
- **Explorador de arquivos:** selecione a raiz `demo`, analise e mostre os dois arquivos de conteúdo igual. Eles são exemplos fictícios identificados; CPU/RAM continuam sendo medições reais.

A preparação criou `config.local.json` somente porque ele ainda não existia. `backend/prepare_demo.py` preserva configurações existentes e autoriza exclusivamente `data/demo-files`. Para repetir em outra instalação: `.\.venv\Scripts\python.exe backend\prepare_demo.py` antes de iniciar.

## Roteiro de vídeo (90–120 segundos)

**0–15s — Problema:** “Já existem ótimos monitores de hardware. Eu quis investigar o desempenho a partir de uma atividade e guardar contexto para comparar tentativas.”

**15–30s — Dados reais:** mostre a visão geral e a lista de processos. “A coleta roda localmente em Python, com atualização a cada dois segundos.”

**30–65s — Diferencial:** abra Sessões por atividade, inicie uma sessão e marque um evento. Use duas sessões previamente gravadas para mostrar o resultado e a comparação. Explique o contexto das duas execuções; não apresente menor CPU como prova de maior velocidade.

**65–85s — Controle:** mostre uma rotina aguardando confirmação e a análise de duplicados na pasta demo.

**85–110s — Engenharia:** “Usei FastAPI, React, TypeScript e SQLite. O núcleo funciona sem IA generativa; há uma integração opcional com Ollama local.” Finalize com o relatório exportável e uma pergunta sobre melhorias.

Antes de gravar, feche notificações e escolha nomes de sessão sem informações pessoais. Processos e nomes de pastas podem aparecer. Use a pasta demo para os arquivos. Não grave tokens, configurações privadas ou documentos pessoais. As capturas em `docs/` são de validação, não um vídeo pronto.

## Texto sugerido para o LinkedIn

Desenvolvi o NEXUS, uma aplicação local para investigar o desempenho do computador durante atividades do dia a dia.

A pergunta que orientou o projeto foi: como guardar o contexto de uma tarefa e comparar o que aconteceu entre duas execuções?

Implementei sessões por atividade: você registra o objetivo, acompanha CPU e RAM, marca eventos e compara os resultados com uma execução anterior. O relatório pode ser exportado em JSON, com as medições e o contexto usados na análise.

O projeto também reúne diagnóstico por regras, consulta de processos, análise de arquivos duplicados e rotinas que exigem confirmação antes de executar ações.

Tecnologias: Python, FastAPI, psutil, React, TypeScript e SQLite. O núcleo roda localmente, sem webcam e sem depender de serviços pagos. IA generativa local é uma integração opcional, separada dos resultados calculados.

Meu foco foi combinar contexto, evidências e controle do usuário. As comparações mostram diferenças observadas; não afirmam, sozinhas, a causa de um problema de desempenho.

No vídeo, mostro o fluxo e algumas decisões de implementação. Que atividade você gostaria de investigar com uma ferramenta assim?

#Python #React #TypeScript #DesenvolvimentoDeSoftware #Projetos #Performance

## Limites honestos da entrega

- Aplicação web local validada neste Windows; sem instalador `.exe` validado.
- Ollama/modelo não foi instalado nesta máquina. Testes de integração usam simulação de respostas; inferência real depende de configuração separada e não é necessária para esta demonstração.
- Não coleta temperatura/FPS/GPU específicos, não prevê falha física e não encerra processos automaticamente.
- Sessões usam uma amostra anterior como base. Ao fechar abruptamente o processo, métricas ainda em memória são perdidas e a sessão é marcada como interrompida na próxima abertura. Encerrar normalmente preserva o relatório disponível.
- Até 30 sessões, cada uma com no máximo 30 minutos; retenção separada dos 200 relatórios/execuções anteriores. Amostras de sessões contêm recursos do sistema, não atribuição por processo. Use Diagnósticos para processos em destaque.
