# Segurança

## Versões com suporte

Só a versão mais recente recebe correções de segurança.

| Versão | Suporte |
| --- | --- |
| 1.4.x | ✅ |
| < 1.4 | ❌ |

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
  ele nunca é enviado em requisições nem gravado em log. No modo `serve` com abertura automática do
  navegador, um código descartável de uso único (`#c=…`) é trocado em `POST /api/session/exchange`,
  evitando expor o token nos argumentos de processo ou no histórico do navegador.
- Toda rota `/api/` exige o cabeçalho `X-Stream-Scheduler-Token`, o que bloqueia CSRF de sites
  abertos no navegador e o acesso de outros usuários do PC.
- O cabeçalho `Host` é validado estritamente (contra DNS rebinding) e cabeçalhos `Host` ou
  `Content-Length` duplicados são recusados.
- A comunicação de instância única (`POST /api/app/show`) ignora proxies do sistema (`ProxyHandler({})`).
- A documentação automática da API (`/docs`) é desativada.

### Segredos

- **Windows:** o token OAuth é gravado cifrado com DPAPI mais uma entropia própria do app
  (`token.bin`). Um `token.bin` sem cifra é recusado.
- **Linux:** não há DPAPI. O token fica sem cifra em `~/.local/share/stream-scheduler/token.bin`,
  protegido pelas permissões do sistema: pasta `0700` e arquivos sensíveis `0600`, ou seja, só o seu
  usuário (e o root) consegue ler. Use criptografia de disco ou da pasta pessoal se o computador
  for compartilhado ou portátil.
- **Desconectar** apaga o token, revoga o acesso no Google e apaga os agendamentos, as rotinas e o log locais.
- Agendamentos encerrados, o histórico das rotinas e eventos do log são apagados automaticamente depois de 30 dias.
- A chave de transmissão não vem nas listagens: só é entregue quando o usuário clica em mostrar ou
  copiar. Se ela aparecer embutida em outro campo (endereços HLS/DASH, `?cid=`), é trocada por `{chave}`.
- Credenciais, tokens, banco e logs ficam em `%LOCALAPPDATA%\StreamScheduler` (Windows) ou
  `~/.local/share/stream-scheduler` (Linux), fora do repositório
  (veja o `.gitignore`). Rodando pelo código-fonte ou com `STREAM_SCHEDULER_DATA`, a pasta recebe
  permissões exclusivas do usuário atual, SYSTEM e administradores via caminhos absolutos em
  `%SystemRoot%\System32` (`whoami.exe` / `icacls.exe`); se a restrição falhar, o app recusa iniciar
  em modo inseguro. No POSIX, arquivos sensíveis são criados diretamente com modo `0600` (`os.open`).
- A credencial do Google é regravada só com os campos esperados e os endpoints oficiais antes de cada
  login, inclusive em `run.py auth`. O servidor local de retorno OAuth expira em 5 minutos se o login
  não for concluído.
- O repositório não contém nenhuma credencial: cada usuário cria a sua no Google Cloud.

### Entradas

- Todos os corpos de requisição são validados com Pydantic, e campos não previstos são recusados.
- IDs seguem o padrão `[A-Za-z0-9_-]`. O SQL usa apenas parâmetros.
- Uploads têm limite de tamanho. As imagens são validadas por formato e resolução (contra bombas de
  descompressão).
- Toda miniatura é regravada em JPEG, então EXIF/GPS nunca vai para o YouTube.
- Modelos de título e descrição das rotinas são preenchidos por uma expressão regular com uma lista
  fechada de marcadores (`{data}`, `{hora}`...). O texto do usuário nunca passa por `str.format`, que
  permitiria ler atributos de objetos (`{0.__class__}`). `<` e `>` são trocados, e o título é cortado
  em 100 caracteres.
- Rotinas: dias `0–6`, horários `HH:MM`, antecedência de 1 h a 7 dias, no máximo 50 rotinas; a chave
  escolhida é conferida no YouTube antes de salvar.
- Miniaturas das rotinas passam pela mesma validação das miniaturas avulsas (formato, resolução,
  regravação em JPEG sem metadados) antes de serem guardadas. São lidas só pela API local, com o
  token, e mostradas na janela como `blob:`.
- Playlists: IDs no mesmo padrão `[A-Za-z0-9_-]`, no máximo 20 por transmissão ou rotina. Antes de
  adicionar, o app confere se o vídeo já está na playlist (não repete itens).
- Editar uma rotina e aplicar às transmissões já criadas muda o horário registrado de cada data sob
  a mesma trava usada pelo agendador para reservar datas, então a mesma data nunca vira duas
  transmissões. Uma rotina recém-salva só cria transmissões depois de alguns segundos.
- Endereços de miniaturas e avatares vindos da API só são exibidos se passarem por listas fechadas
  de domínios oficiais do YouTube/Google (`i.ytimg.com`, `*.ggpht.com`, `*.googleusercontent.com`).
- A fonte da interface (Inter, SIL OFL 1.1) e os ícones (SVG) vêm dentro do app: a janela não
  carrega nada de servidores de fontes ou de ícones.

### Navegador

- CSP sem scripts inline, `nosniff`, `X-Frame-Options: DENY`, `no-referrer` e `no-store` na API.
- Links externos abrem no navegador padrão, fora da janela do app.

### Windows 8.1 / Server 2012 / 2012 R2

Nesses sistemas o WebView2 mais novo disponível é o 109, que não recebe correções de segurança
desde 2023, e o próprio Windows já está fora do suporte da Microsoft. Por isso a janela do app só
carrega a interface local (`127.0.0.1`, com a CSP acima) e as miniaturas do YouTube, e os links
externos abrem no navegador do sistema. O Server 2016 recebe o WebView2 atual.

### Rede e hora oficial

- As APIs do Google são acessadas só por HTTPS, com certificado verificado.
- As respostas NTP são presas à consulta (socket conectado e carimbo de origem aleatório).
- A fonte HTTPS autenticada (`www.google.com`, `www.cloudflare.com` e `www.googleapis.com`) é a
  âncora: a mediana do NTP só vale se concordar com ela (até 3 s); senão, vale o HTTPS. Uma vez
  autenticado por HTTPS, o desvio nunca é rebaixado para NTP sem HTTPS.
- Sem HTTPS no início, as fontes NTP precisam concordar entre si (até 1 s) e o desvio não pode
  passar de 5 minutos.

### Agendador

- As mudanças de estado só valem se o agendamento não foi alterado no meio do ciclo, então um
  cancelamento nunca é sobrescrito.
- Rotinas: cada ocorrência é reservada no banco (`UNIQUE` por rotina e horário) antes da chamada à
  API, então nunca vira duas transmissões. Se o YouTube recusar (erro 4xx), a reserva é desfeita e a
  data é tentada de novo; se a resposta for incerta (erro 5xx ou rede), a data fica como falha para
  conferência, em vez de arriscar uma transmissão duplicada. Uma criação interrompida pelo
  fechamento do app também fica como falha.
- Proteção da cota da API: no máximo 5 transmissões criadas por minuto, espera crescente após falhas
  (10 min a 6 h) e pausa de 1 h quando o YouTube informa cota esgotada. Conferir as rotinas usa só o
  banco local.

### Cadeia de build

- `build/build.py` (Windows) e `build/linux/build_deb.py` (Linux `.deb`) rodam o `pip-audit` nas
  dependências do pacote e interrompem o build se houver vulnerabilidade conhecida (no `.deb`, o
  sdist travado é auditado antes da compilação e a extração de *wheels* valida contra *Zip Slip*).
- No instalador Windows (`build/installer.iss`), ações pós-instalação e abertura de links usam o
  usuário original (`runasoriginaluser` / `ShellExecAsOriginalUser`), nunca privilégios elevados. A
  única exceção é a instalação do .NET Framework 4.8 pelo instalador legacy, que o próprio .NET exige
  como administrador: ela pede confirmação pelo UAC e só acontece se o componente estiver faltando.
- Build legacy (`build/build.py --legacy`, Windows 8.1 / Server 2012 / 2012 R2 / 2016):
  - usa um ambiente separado com o patch mais recente do Python 3.12 e passa pelo mesmo `pip-audit`;
  - troca a UCRT pela redistribuível oficial do Windows SDK;
  - é interrompido se algum binário importar funções que não existem no Windows 8.1 / Server 2012
    (`build/legacy/check_win8_compat.py`);
  - baixa os instaladores embutidos (Evergreen Bootstrapper do WebView2 e instalador web do .NET 4.8)
    de `go.microsoft.com` por HTTPS e é **interrompido** se a assinatura Authenticode de algum deles
    não for válida e da Microsoft Corporation. O instalador só os executa se o componente faltar.
- O hook `.githooks/commit-msg` recusa mensagens de commit que atribuam coautoria a ferramentas de IA.
  Para ativar num clone novo: `git config core.hooksPath .githooks`.
