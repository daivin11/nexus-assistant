# Gesture Control Lab — contrato local

O NEXUS não captura webcam. O projeto externo reconhece o gesto e envia um evento
estrito. A integração começa **desativada**.

## Ativação explícita

1. No `config.local.json`, defina `"gesture_enabled": true`.
2. Gere uma credencial separada na sessão PowerShell sem imprimi-la:

```powershell
$gestureBytes = New-Object byte[] 32
[System.Security.Cryptography.RandomNumberGenerator]::Fill($gestureBytes)
$env:NEXUS_GESTURE_TOKEN = [Convert]::ToBase64String($gestureBytes)
.\.venv\Scripts\python.exe backend\run.py
```

Use PowerShell 7 para `Fill`. No Windows PowerShell 5.1, substitua essa linha por:

```powershell
$gestureRng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
$gestureRng.GetBytes($gestureBytes)
$gestureRng.Dispose()
```

O processo externo precisa receber a **mesma** variável por um canal local confiável.
Não use token da sessão principal, não inclua segredos no código, logs ou Git.
Se encerrar o terminal/rotacionar o token, reinicie ambos os processos.

## API

`POST http://127.0.0.1:8000/api/gesture/events`

Headers: `Authorization: Bearer <credencial-dedicada>`;
`Origin: http://127.0.0.1:8000` para bridge local;
`Content-Type: application/json`.

| Corpo JSON `event` | Resultado |
| --- | --- |
| `SHOW_SYSTEM_STATUS` | Snapshot real CPU/RAM com timestamp |
| `START_DIAGNOSTIC` | ID de job; acompanhar pelo NEXUS |
| `OPEN_DEVELOPMENT_MODE` | Proposta da rotina development; exige clique de confirmação no NEXUS |
| `OPEN_STUDY_MODE` | Proposta da rotina study; exige clique de confirmação no NEXUS |

Campos extras e eventos desconhecidos: 422. Desativado/token não configurado: 403.
Token incorreto: 401. Frequência >1 evento/5s: 429. Rotina indisponível: 400.
Nenhum evento aceita script, caminho, URL, executável ou parâmetros livres.
Eventos aceitos/rejeitados são registrados no SQLite; execuções confirmadas têm
histórico de etapas. O token de gesto não acessa `/api/actions` nem outros endpoints.

## Testar sem webcam

Com a mesma variável de ambiente em um terminal do cliente:

```powershell
.\.venv\Scripts\python.exe backend\tools\gesture_client.py SHOW_SYSTEM_STATUS
```

Depois espere 5 segundos e envie `OPEN_DEVELOPMENT_MODE`. Se a rotina estiver
configurada, confira a proposta na interface e confirme/cancele. Nada abre antes
da confirmação. Não é necessário instalar MediaPipe para testar o contrato.

## Integração React futura

O ideal é uma bridge local do Gesture Control que mantenha o segredo fora do bundle
React. Origins do browser são apenas `127.0.0.1:5173` e `127.0.0.1:8000`; uma UI
externa em outra porta será bloqueada. Não abra CORS para `*`. A bridge local pode
usar o cliente Python como referência, sem expor a credencial ao navegador.

Implemente debounce no emissor e envie apenas uma transição de gesto estável.
Os testes automatizados cobrem autenticação, enumeração, estado desativado,
frequência e proposta sem execução. Reconhecimento MediaPipe e webcam não foram
validados aqui.
