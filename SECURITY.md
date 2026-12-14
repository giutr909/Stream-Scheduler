# Segurança

## Versões com suporte

Só a versão mais recente recebe correções de segurança.

| Versão | Suporte |
| --- | --- |
| 1.2.x | ✅ |
| < 1.2 | ❌ |

## Como reportar uma vulnerabilidade

**Não abra uma issue pública para vulnerabilidades.** Use o
[reporte privado de vulnerabilidades do GitHub](https://github.com/giutr909/Stream-Scheduler/security/advisories/new)
(aba **Security → Report a vulnerability**).

Inclua a versão, os passos para reproduzir e o impacto esperado. **Nunca** envie tokens,
`client_secret.json`, chaves de transmissão ou outros dados reais: use valores fictícios.

Você recebe uma resposta inicial em até 7 dias. Depois da correção publicada, o reporte é
divulgado no advisory, com crédito a quem reportou, se essa pessoa quiser.

## Modelo de segurança

O Stream Scheduler roda só no computador do usuário. As proteções abaixo valem para o app desktop e
para o modo `serve`.

### Servidor local

- Escuta apenas em `127.0.0.1`; o modo `serve` recusa outros endereços.
- Cada execução gera um token aleatório, que a janela do app recebe pelo fragmento da URL (`#k=…`):
  ele nunca é enviado em requisições nem gravado em log.
- Toda rota `/api/` exige o cabeçalho `X-Stream-Scheduler-Token`, o que bloqueia CSRF de sites
  abertos no navegador e o acesso de outros usuários do PC.
- O cabeçalho `Host` é validado, contra DNS rebinding.
- A documentação automática da API (`/docs`) é desativada.

### Segredos

- O token OAuth é gravado cifrado com DPAPI do Windows mais uma entropia própria do app (`token.bin`).
  Um `token.bin` sem cifra é recusado.
- **Desconectar** apaga o token e também o revoga no Google.
- A chave de transmissão não vem nas listagens: só é entregue quando o usuário clica em mostrar ou
  copiar. Se ela aparecer embutida em outro campo (endereços HLS/DASH, `?cid=`), é trocada por `{chave}`.
- Credenciais, tokens, banco e logs ficam em `%LOCALAPPDATA%\StreamScheduler`, fora do repositório
  (veja o `.gitignore`). Rodando pelo código-fonte, a pasta `data/` recebe permissões só do usuário
  atual, do SYSTEM e dos administradores, em vez de herdar as do disco.
- A credencial do Google é regravada só com os campos esperados e os endpoints oficiais antes de cada
  login, inclusive em `run.py auth`.
- O repositório não contém nenhuma credencial: cada usuário cria a sua no Google Cloud.

### Entradas

- Todos os corpos de requisição são validados com Pydantic, e campos não previstos são recusados.
- IDs seguem o padrão `[A-Za-z0-9_-]`. O SQL usa apenas parâmetros.
- Uploads têm limite de tamanho. As imagens são validadas por formato e resolução (contra bombas de
  descompressão).
- Toda miniatura é regravada em JPEG, então EXIF/GPS nunca vai para o YouTube.

### Navegador

- CSP sem scripts inline, `nosniff`, `X-Frame-Options: DENY`, `no-referrer` e `no-store` na API.
- Links externos abrem no navegador padrão, fora da janela do app.

### Rede e hora oficial

- As APIs do Google são acessadas só por HTTPS, com certificado verificado.
- As respostas NTP são presas à consulta (socket conectado e carimbo de origem aleatório).
- A fonte HTTPS, autenticada, é a âncora: a mediana do NTP só vale se concordar com ela (até 3 s);
  senão, vale o HTTPS.
- Sem HTTPS, as fontes NTP precisam concordar entre si (até 1 s) e o desvio não pode passar de 1 h.

### Agendador

- As mudanças de estado só valem se o agendamento não foi alterado no meio do ciclo, então um
  cancelamento nunca é sobrescrito.

### Cadeia de build

- `build\build.ps1` roda o `pip-audit` no ambiente de build inteiro (inclusive o PyInstaller) e
  interrompe o build se houver vulnerabilidade conhecida.
- O hook `.githooks/commit-msg` recusa mensagens de commit que atribuam coautoria a ferramentas de IA.
  Para ativar num clone novo: `git config core.hooksPath .githooks`.
