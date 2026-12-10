# Experimentos mensuráveis para o portfólio

Nenhum resultado abaixo foi executado ou presumido. São protocolos para produzir
evidências próprias, com limites explícitos.

## 1. RAM antes/depois de iniciar uma aplicação

1. Anote máquina, versão do Windows, plano de energia e aplicativos abertos.
2. Aguarde 2 minutos sem interação; execute diagnóstico de 60s e exporte o JSON.
3. Inicie uma aplicação específica, aguarde a mesma estabilização e repita.
4. Faça três repetições. Compare média/pico de RAM, não apenas um instante.
5. Relate aplicações concorrentes, cache e variação entre repetições.

## 2. CPU durante uma tarefa reproduzível

Escolha build, compactação ou processamento local com entrada fixa. Registre
horários de início/fim, diagnóstico de 60s, CPU média/máxima e processos em destaque.
Compare execuções frias/quentes separadamente; documente amostragem de 2s e picos
não capturados. Não interprete CPU alta como defeito por si só.

## 3. Ambiente de desenvolvimento

Defina a mesma lista de aplicativos/sites/pastas. Meça manualmente do clique até
o ambiente estar utilizável, com cronômetro, cinco vezes para rotina e cinco para
abertura manual. O histórico de automação registra solicitação, não tempo de
carregamento. Separe tempo ativo do usuário de latência dos aplicativos.

## 4. Estabilidade e custo do monitor

Observe o NEXUS por 30 minutos em repouso e sob carga controlada. Use o Gerenciador
de Tarefas para medir CPU/RAM do próprio backend e navegador. Registre intervalos
entre timestamps, falhas de coleta e reconexão. Alterne abas para testar pausa de
polling em páginas ocultas. Não extrapole a medição para outros computadores.

## 5. Duplicados com verdade conhecida

Crie uma pasta de teste com cópias conhecidas, conteúdo diferente de mesmo tamanho,
arquivo vazio, arquivo grande e junction externa. Autorize só a pasta de teste.
Compare grupos encontrados com o inventário; registre itens ignorados e limites
de hash/tempo. Não use arquivos confidenciais na publicação.

## Estrutura sugerida da publicação

Problema → hipótese → ambiente → método → dados reais → limites → decisão.
Inclua um gráfico derivado dos dados, link para código/testes e o que você mudaria
no próximo experimento. Não publique porcentagens de ganho sem medições repetidas.
