# Changelog

Todas as mudanças relevantes deste projeto são registradas aqui.

O formato segue o [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/) e o projeto usa
[Versionamento Semântico](https://semver.org/lang/pt-BR/).

## [Não lançado]

## [1.4.2] - 2026-12-18

Suporte a Windows 8.1 / Server 2012 / 2012 R2 / 2016 com um instalador próprio (`-legacy`).

### Adicionado

- **Build para Windows 8.1 / Server 2012 / 2012 R2 / 2016** (`python build/build.py --legacy`,
  instalador `StreamScheduler-Setup-<versão>-legacy.exe`, `MinVersion=6.2`), com as mesmas funções,
  interface e proteções. Ele usa um ambiente próprio com o Python 3.12 mais recente e a UCRT
  redistribuível do Windows SDK embutida. Também confere automaticamente se algum binário importa
  funções exclusivas do Windows 8.1/10 (`build/legacy/check_win8_compat.py`). Se faltar o .NET
  Framework 4.6.2+ ou o WebView2, o instalador instala os dois com os instaladores oficiais embutidos
  (Evergreen Bootstrapper do WebView2 e instalador web do .NET 4.8). O build confere a assinatura
  Authenticode da Microsoft de cada um. A tarefa vem marcada por padrão e também roda em instalação
  silenciosa. O Windows 8 (sem o .1), que não aceita esses componentes, é recusado pelo instalador.
- **Aviso claro quando a janela não pode abrir**: sem .NET Framework 4.6.2+ ou WebView2, ou se o
  WebView2 falhar ao iniciar, o app mostra o que falta, em vez de abrir uma janela em branco ou cair
  no Internet Explorer.

### Documentação

- README, manual, `SECURITY.md` (build legacy, exceção do UAC para o .NET 4.8, limites do WebView2
  109), `PRIVACY.md` (downloads da Microsoft feitos pelo instalador legacy) e `docs/RELEASING.md`
  atualizados para o instalador `-legacy`.

## [1.4.1] - 2026-12-14

Atualização de segurança: endurecimento do relógio oficial, permissões locais, modo `serve`,
instalador Windows e empacotamento Linux `.deb`.

### Segurança

- **Relógio oficial sem rebaixamento para NTP puro**: após uma sincronização autenticada por HTTPS,
  o app nunca sobrescreve o desvio com respostas NTP sem confirmação HTTPS; adicionada
  `https://www.googleapis.com` como âncora HTTPS de reserva e reduzido o limite do fallback só-NTP
  de 1 hora para 5 minutos.
- **Permissões de pasta *fail-closed* no Windows**: `whoami.exe` e `icacls.exe` são chamados por
  caminho absoluto em `%SystemRoot%\System32` (contra *binary planting*) e, se não for possível
  restringir uma pasta de dados fora de `%LOCALAPPDATA%`, o app recusa iniciar em modo inseguro e
  exibe aviso ao usuário. No Linux/POSIX, arquivos sensíveis (`instance.json`, `client_secret.json`,
  `token.bin`) são criados diretamente com permissão `0600` atômica (`os.open`), e banco e log
  recebem restrição ao dono.
- **Código descartável no modo `run.py serve`**: ao abrir o navegador automaticamente, o app passa
  um código de uso único (`#c=...`) trocado por `POST /api/session/exchange`, evitando expor o
  `API_TOKEN` permanente nos argumentos do processo do navegador ou no histórico.
- **Instalador Windows (`installer.iss`)**: o link opcional de download do WebView2 agora usa
  `ShellExecAsOriginalUser` em vez de `ShellExec`, evitando abrir o navegador elevado em instalações
  *per-machine*.
- **Cadeia de build Linux (`.deb`) e Windows**: `build/linux/build_deb.py` agora trava `proxy-tools`,
  executa `pip-audit` antes da compilação do sdist e depois na lista exata de *wheels* extraídos
  (falhando se algum pacote não tiver metadados de versão), valida extração contra *Zip Slip* e
  exibe o SHA-256 do `.deb`. `build/build.py` prioriza *wheels* binários (`--prefer-binary`).
- **Endurecimento da API e interface**: validação estrita de `Host` e recusa de cabeçalhos
  `Host`/`Content-Length` duplicados; timeout de 5 minutos no servidor local de login OAuth;
  validação de URL do avatar do canal (`SAFE_AVATAR`); isolamento de proxy na comunicação de
  instância única (`ProxyHandler({})`); limite superior em `DELETE /api/jobs/{job_id}`; erros
  inesperados do agendador registram apenas o nome da exceção na interface.

## [1.4.0] - 2026-12-14

Playlists, edição de rotinas que atualiza as transmissões já criadas e interface com fonte e ícones
próprios.

### Adicionado

- **Playlists**: ao criar ou editar uma transmissão, escolha em quais playlists do canal ela entra
  (desmarcar tira da playlist). Nas rotinas, cada transmissão criada já entra nas playlists
  escolhidas. Antes de adicionar, o app confere se o vídeo já está na playlist, para não repetir.
- **Editar a rotina atualiza as transmissões que ela já criou**, sem excluir nada (opção marcada por
  padrão ao salvar): título e descrição gerados de novo, horário, privacidade, latência, DVR,
  conteúdo para crianças, chave, miniatura, playlists e o agendamento do início/encerramento
  automático. Transmissões que já estão começando não mudam; as de um dia tirado da rotina ficam
  como estão (e são informadas). Mudar o horário nunca gera uma segunda transmissão na mesma data.
- Botão **Studio** em cada transmissão e cartão **Chat e personalização** no editor: as opções de
  chat (chat ao vivo, replay, resumo, tradução, modo lento, quem pode conversar, reações) não
  existem na API do YouTube e só podem ser ajustadas no YouTube Studio; o botão abre a página certa.

### Corrigido

- Miniaturas personalizadas não apareciam na lista de transmissões: o YouTube acrescenta a versão
  da imagem no fim do endereço (`...jpg?v=...`) e o filtro de segurança do app recusava esse formato.
- Rotina recém-criada podia criar a primeira transmissão antes de as miniaturas terminarem de
  subir (ficava sem miniatura). Agora o app espera alguns segundos depois de salvar a rotina.

### Alterado

- **Fonte única e de código aberto**: Inter (SIL Open Font License 1.1), embutida no app, para todos
  os textos, inclusive relógio e chaves (números tabulares, zero cortado). Antes a fonte dependia
  do sistema (Segoe UI no Windows, outra no Linux). Licença em `THIRD-PARTY-NOTICES.txt`.
- **Sem emojis**: os ícones da interface são SVG desenhados no próprio app, iguais em qualquer
  sistema.
- **Monitor de sinal gasta menos cota**: confere a cada 60 s em vez de 20 s; continua a cada 20 s na
  tela Chaves, no editor de transmissão e quando uma live começa em até 5 minutos. Com a janela
  aberta o dia todo, o consumo cai de cerca de 4.300 para cerca de 1.500 unidades por dia.
- Prints da documentação refeitos.

## [1.3.0] - 2026-12-14

Rotinas: transmissões recorrentes com título automático.

### Alterado

- Desempenho: índices novos no banco (agendamentos por transmissão e por início, eventos por data),
  que aceleram a limpeza diária e as consultas por transmissão; o relógio do topo não é redesenhado
  com a janela minimizada.
- Desempenho: com o login expirado (ex.: credencial em modo de teste), o app tenta renovar o token
  no máximo uma vez por minuto, em vez de a cada ciclo do agendador e a cada consulta da tela.
- Novo ícone (calendário azul com símbolo de transmissão), diferente do logotipo do YouTube, como
  pedem as diretrizes de marca do Google.
- **Desconectar** (na interface e em `run.py logout`) agora também apaga os agendamentos, as rotinas
  e o log salvos no computador.
- Licença declarada como GPL-3.0-only também no pacote `.deb`.

### Adicionado

- **Rotinas (transmissões recorrentes)**: dias da semana, horário de início e de término, chave,
  privacidade e latência. O app cria cada transmissão no YouTube com antecedência configurável
  (1 hora a 7 dias), vincula a chave e agenda o início (e, se marcado, o encerramento) automático.
  Título e descrição vêm de modelos com marcadores (`{data}`, `{hora}`, `{fim}`, `{dia_semana}`,
  `{dia}`, `{mes}`, `{mes_nome}`, `{ano}` e o número sequencial `{n}`), com pré-visualização das
  próximas transmissões. Rotinas podem ser pausadas (o início automático das já criadas é suspenso
  e volta ao reativar), editadas e excluídas. Nova tela **Rotinas** e API `/api/routines`.
- **Miniaturas nas rotinas**: uma geral e, se quiser, uma diferente para cada dia da semana (a do dia
  tem prioridade). As imagens são regravadas em JPEG 1280×720 sem metadados e enviadas ao criar cada
  transmissão; se o YouTube recusar (canal não verificado), a transmissão é criada mesmo assim e o
  aviso aparece na rotina.
- **Recriar** na rotina: cria de novo as datas futuras cujas transmissões foram excluídas (no app
  ou no YouTube Studio), sem duplicar as que ainda existem; o agendamento da transmissão excluída é
  cancelado.
- Miniatura recusada logo após criar a transmissão: nova tentativa depois de 3 e de 15 minutos. A
  mensagem de erro mostra a resposta do YouTube, sem supor a causa.
- Proteções das rotinas: cada data é reservada antes de chamar a API (nunca duplica), no máximo 5
  criações por minuto, nova tentativa com espera crescente e pausa de 1 h com cota esgotada.
- Prints `08-rotinas.png` e `09-nova-rotina.png` e o capítulo "Rotinas" no manual.
- **Inglês e espanhol**, além do português: interface, mensagens do agendador, bandeja e
  instalador. O idioma vem do instalador (ou do Windows/Linux) e pode ser trocado em
  **Configurações → Idioma** (gravado em `settings.json` na pasta de dados).
- **Termos de Uso** ([TERMS.md](TERMS.md)), mostrados no instalador e linkados no app: o usuário é
  o controlador dos dados tratados no app (LGPD) e os dados enviados ao YouTube ficam sob a
  responsabilidade do Google. Termos e política de privacidade traduzidos para inglês e espanhol
  em `docs/legal/`, incluídos no instalador e no `.deb`.
- Retenção de dados: agendamentos encerrados e eventos do log com mais de 30 dias são apagados
  automaticamente (verificação diária), conforme as políticas da API do YouTube.
- Documentação do pacote `.deb` para Linux (experimental) e de como o token é protegido no Linux.
- `build/screenshots.py`: gera os prints da documentação a partir da interface real, com dados
  fictícios; prints de `docs/images` refeitos com o ícone novo.

## [1.2.0] - 2026-12-13

Primeira versão pública.

### Adicionado

- App desktop para Windows com janela nativa (WebView2), ícone na bandeja e instância única.
- Instalador (Inno Setup) por usuário, sem administrador, com atalhos, opção "Iniciar com o Windows",
  exibição da licença e pergunta sobre apagar os dados ao desinstalar.
- Criação e edição de transmissões: título, descrição, horários, privacidade, latência, DVR,
  conteúdo para crianças, auto-start/auto-stop do YouTube, chave e miniatura.
- Agendamento por data/hora digitada (com atalhos de horário e duração) ou pelo calendário mensal.
- Início automático no horário, esperando o sinal do encoder (`ready → testing → live` quando
  necessário), e encerramento automático opcional.
- Chaves de transmissão: detectar, criar (RTMP/HLS/DASH), apagar, mostrar e copiar; sinal do
  encoder ON/OFF em tempo real.
- Conversão automática de miniaturas para JPEG 1280×720 com menos de 2 MB, sem metadados.
- Hora oficial via NTP.br, com Google, pool.ntp.org e HTTPS como alternativas e âncora.
- Log de eventos e histórico de agendamentos.
- Modo navegador (`run.py serve`) e comandos `auth` e `logout` pelo terminal.
- Aviso dos Termos de Serviço do YouTube e links para as políticas de privacidade na tela de
  conexão e em Configurações → Sobre.
- Documentação: manual do usuário, política de privacidade (LGPD), política de segurança, guia de
  contribuição, checklist de release e modelos de issue e pull request.
- `THIRD-PARTY-NOTICES.txt` com as licenças das dependências, incluído no instalador.

### Interface

- Layout responsivo: a janela abre ajustada à área útil da tela (inclusive com escala de 125–150 %)
  e o tamanho mínimo caiu para 880×560.
- Menu lateral recolhe para ícones em janelas estreitas; editor, cartões de transmissão,
  calendário, chaves e tabelas se reorganizam conforme a largura disponível.
- Tipografia, alturas de botões e campos, espaçamentos e alinhamentos padronizados; foco visível
  para navegação por teclado; barra de ações fixa no rodapé do editor.

### Segurança

- Servidor local só em `127.0.0.1`, com token por execução, validação de `Host` e CSP restritiva.
- Token OAuth cifrado com DPAPI e revogado no Google ao desconectar.
- `pip-audit` obrigatório no build.

[Não lançado]: https://github.com/giutr909/Stream-Scheduler/compare/v1.4.2...HEAD
[1.4.2]: https://github.com/giutr909/Stream-Scheduler/compare/v1.4.1...v1.4.2
[1.4.1]: https://github.com/giutr909/Stream-Scheduler/compare/v1.4.0...v1.4.1
[1.4.0]: https://github.com/giutr909/Stream-Scheduler/compare/v1.3.0...v1.4.0
[1.3.0]: https://github.com/giutr909/Stream-Scheduler/compare/v1.2.0...v1.3.0
[1.2.0]: https://github.com/giutr909/Stream-Scheduler/releases/tag/v1.2.0
