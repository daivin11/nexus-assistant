# Modelo de segurança do MVP

## Fronteiras

O navegador acessa somente a API local. O launcher cria um token por processo e
transfere pelo fragmento, que não é enviado em requisições HTTP. A aplicação o
remove da URL e usa Authorization. Todas as leituras são autenticadas. Sites
externos são barrados por token, Origin e Host, não apenas CORS. O backend não
oferece endpoint para obter a credencial. O launcher não escreve a credencial em disco.

O build é servido pelo próprio backend com CSP que impede scripts/fontes/conexões
externas e embedding em frames. Desenvolvimento usa Vite em loopback separado;
use apenas para desenvolvimento. O token continua obrigatório.

O usuário local controla `config.local.json`: é uma fronteira administrativa,
não um input do chat. A API altera apenas limites numéricos. Programas cadastrados
podem ter comportamentos próprios; a whitelist não certifica um executável como seguro.

## Arquivos e execução

Paths absolutos/relativos de entrada são verificados contra raiz nomeada.
Travessia, ADS, UNC, symlink e junction são recusados. Após validação lexical,
handles são abertos do volume até o arquivo com OPEN_REPARSE_POINT e sem
FILE_SHARE_WRITE/DELETE, fixando cada ancestral. O caminho final do handle deve
corresponder exatamente ao nome esperado; não se confia em resolver um link.
Leitura SHA-256 usa handle duplicado, verifica tamanho/mtime e recusa hard links.
Nenhuma leitura por hash ocorre em arquivo que não passou por esse fluxo.

Abrir localização exige arquivo regular e abre apenas seu diretório pai contido
na raiz. Rotinas validam todos os destinos primeiro e repetem a proteção por
handles antes de abrir pastas/executáveis. Shell não recebe parâmetros livres.

## Limites e retenção

Operações demoradas têm exclusão por tipo e pool de dois workers. Intervalo mínimo
de 5s; 60 mutações por minuto e corpos até 16 KiB. Coletor compartilhado e histórico
circular evitam amostrar por requisição. Jobs antigos são removidos após 20;
SQLite retém 200 registros. Erros de jobs usam mensagem genérica sem paths.

## Fora do modelo

Não é sandbox contra outro processo com privilégios do mesmo usuário, administrador,
drivers ou alterações na instalação. Não impede mudanças feitas pelo próprio
aplicativo aberto. Handles reduzem corridas de arquivos; a interação do Explorador
após receber a solicitação já pertence ao Windows/usuário. Não há garantia de que
um aplicativo terminou de iniciar, apenas confirmação de que a abertura foi solicitada.

Nunca publique `data/`, `config.local.json`, tokens ou relatórios contendo nomes de
programas que você não queira divulgar. Revise capturas de tela antes de publicação.

## Fase 2

Aberturas exigem proposta e confirmação explícita, single-use com validade de 120s.
O editor de rotinas não pode expandir autorizações. IDs de destino são revalidados
no momento da confirmação; nenhuma etapa contém script livre.

Ollama usa conexão direta 127.0.0.1:11434, sem proxies/redirects, verifica GGUF local,
recusa metadados remote_host/remote_model e nomes cloud. Não envia tools ao modelo e
ignora tool_calls retornados. Recomenda-se OLLAMA_NO_CLOUD=1 no próprio serviço.
Respostas geradas não são fatos certificados: ficam rotuladas e não executam ações.

Gesture usa NEXUS_GESTURE_TOKEN separado (mínimo 32 caracteres). Esse token é aceito
somente no endpoint de eventos, nunca na confirmação ou leitura geral. Origem e
limite de frequência continuam obrigatórios. Integração começa desativada.

Conversa: até 40 mensagens SQLite, truncadas a 6.000 caracteres cada. Usuário pode
limpar explicitamente. Conteúdo digitado pode ser pessoal: banco data/ não deve ser
compartilhado. Histórico opcional de arquivos salva somente agregados, não paths.
