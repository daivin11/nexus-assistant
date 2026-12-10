# Protótipo desktop Tauri 2 — ainda não compilado neste ambiente

O ambiente disponível não possui `cargo`/Rust. Estes arquivos implementam a camada
de janela e lifecycle, mas **não representam um instalador ou binário validado**.
A opção de distribuição atual continua sendo a aplicação web local validada.

O protótipo usa WebView2 do Windows, inicia o Python específico de `.venv` sem shell,
transmite uma sessão aleatória por ambiente privado ao filho e abre apenas loopback.
Não expõe comandos Tauri/shell ao conteúdo web. Na saída envia sinal por stdin e
aguarda o encerramento do backend; kill é apenas fallback após 10 segundos.
Nenhuma credencial é impressa. A credencial de Gesture, se habilitada, é separada.

Para validar em máquina de desenvolvimento com Rust/MSVC Build Tools/WebView2:

```powershell
# A partir da raiz, após instalar backend e frontend conforme README
cd desktop
npm install
npm run check
npm run dev
```

Pare qualquer backend já ativo na porta 8000. Verifique abertura, pareamento,
gráficos, navegação, confirmação e encerramento do processo Python ao fechar.
O caminho do projeto é resolvido em compilação para este protótipo de desenvolvimento.
`bundle.active=false` impede tratar esse código como distribuição pronta.

Para distribuição: substituir o Python do projeto por sidecar empacotado e testado,
incluir o build frontend, usar diretório de dados por usuário, fixar Cargo.lock,
testar instalação/atualização/desinstalação e assinatura. Não execute `tauri build`
esperando um instalador funcional deste protótipo.
