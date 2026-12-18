<div align="center">

<img src="stream_scheduler/static/icon.png" alt="" width="96">

# Stream Scheduler

**Agende transmissões ao vivo do YouTube e deixe o app colocá-las no ar no horário certo.**

[![Licença: GPL v3](https://img.shields.io/badge/licen%C3%A7a-GPL--3.0-blue.svg)](LICENSE)
![Plataforma](https://img.shields.io/badge/plataforma-Windows%2010%20%7C%2011%20%C2%B7%20Linux%20(.deb)-0078D6)
![Python](https://img.shields.io/badge/python-3.11%2B-3776AB)
[![Release](https://img.shields.io/github/v/release/giutr909/Stream-Scheduler?label=vers%C3%A3o)](https://github.com/giutr909/Stream-Scheduler/releases/latest)

[Baixar](https://github.com/giutr909/Stream-Scheduler/releases/latest) ·
[Manual do usuário](docs/MANUAL.md) ·
[Novidades](CHANGELOG.md) ·
[Reportar problema](https://github.com/giutr909/Stream-Scheduler/issues/new/choose)

</div>

---

O Stream Scheduler é um app para Windows que usa a **YouTube Data API v3** para criar, editar,
iniciar e encerrar transmissões ao vivo no horário programado.

**Ele não é encoder nem transmissor.** O vídeo continua saindo do seu encoder (OBS, vMix,
hardware…); o app só cuida da agenda e das transições da transmissão no YouTube.

> O Stream Scheduler é um projeto independente. Não é afiliado, patrocinado nem endossado pelo
> YouTube ou pelo Google.

## Sumário

- [Recursos](#recursos)
- [Telas](#telas)
- [Instalação](#instalação)
- [Como o início automático funciona](#como-o-início-automático-funciona)
- [Rotinas (transmissões recorrentes)](#rotinas-transmissões-recorrentes)
- [Limites](#limites)
- [Privacidade e segurança](#privacidade-e-segurança)
- [Como o app protege você](#como-o-app-protege-você)
- [Desenvolvimento](#desenvolvimento)
- [Estrutura do projeto](#estrutura-do-projeto)
- [Contribuindo](#contribuindo)
- [Licença](#licença)

## Recursos

- **App desktop** com janela própria e ícone na bandeja. Fechar a janela mantém o agendador
  rodando; para sair, use **Sair** no menu do ícone da bandeja.
- **Interface responsiva**: a janela se ajusta à tela ao abrir (inclusive notebooks com escala de
  125–150 %) e o layout se reorganiza quando ela é redimensionada.
- **Instalador** (`StreamScheduler-Setup-x.y.z.exe`) com atalhos e a opção "Iniciar com o Windows".
  Não precisa de administrador.
- **Agendar digitando data e hora** (com atalhos de horário e duração) **ou pelo calendário**:
  calendário mensal com todas as transmissões e mini calendário no formulário.
- **Sinal do encoder ON/OFF** (a cada 20 s na tela Chaves, no editor ou com uma live começando;
  a cada 60 s no resto do tempo): no topo, em cada transmissão e em cada
  chave, com a saúde do sinal.
- **Chaves de transmissão**: detectar, criar (RTMP/HLS/DASH), apagar e escolher. Mostra o servidor
  e a chave com botão de copiar, e quais transmissões usam cada chave.
- **Editar a transmissão**: título, descrição, horários, privacidade, latência, DVR, conteúdo
  para crianças, auto-start/auto-stop do YouTube e troca de chave.
- **Miniatura**: arraste ou escolha uma imagem. Imagens grandes viram JPG 1280×720 com menos de 2 MB.
- **Playlists**: escolha em quais playlists do canal cada transmissão entra (ou sai), também nas
  rotinas.
- **Chat**: as opções de chat (replay, modo lento, quem pode conversar, reações) não existem na API
  do YouTube; o botão **Studio** de cada transmissão abre a página certa do YouTube Studio.
- **Início automático** no horário: espera o sinal do encoder e coloca no ar (passando por
  "testing" quando preciso). **Encerramento automático** opcional no término.
- **Rotinas (transmissões recorrentes)**: "toda terça e quinta, das 20:00 às 21:30". O app cria
  cada transmissão no YouTube com antecedência, vincula a chave e coloca no ar no horário. O
  **título e a descrição são gerados por modelo**, com marcadores como `{data}`, `{hora}`,
  `{dia_semana}` e `{n}` (número sequencial): `Live Semanal #{n} — {data}` vira
  `Live Semanal #43 — 15/12/2026`. **Miniatura** geral da rotina ou uma diferente para cada dia da
  semana. **Editar a rotina atualiza as transmissões que ela já criou**, sem excluir nada.
- **Hora oficial pela internet**: NTP.br (Hora Legal Brasileira), com Google, pool.ntp.org e HTTPS
  como alternativas. Todo agendamento usa essa hora, não o relógio do PC.
- Log de eventos e histórico de agendamentos.
- **Três idiomas**: português (Brasil), inglês e espanhol, no app e no instalador. O idioma
  escolhido no instalador vale para o app e pode ser trocado em **Configurações → Idioma**.

## Telas

### Transmissões (ao vivo, agendadas e encerradas)

![Tela de transmissões mostrando lives ao vivo, agendadas e encerradas com indicador de sinal do encoder e ações rápidas](docs/images/02-transmissoes.png)

### Criar e agendar transmissão

![Formulário de nova transmissão com mini calendário, atalhos de horário e duração, seleção de chave com sinal ON e configurações do YouTube](docs/images/03-nova-transmissao.png)

### Calendário mensal

![Calendário mensal exibindo transmissões ao vivo, agendadas com início automático e encerradas](docs/images/04-calendario.png)

### Chaves de transmissão e sinal do encoder

![Tela de chaves de transmissão exibindo SINAL ON/OFF, saúde do sinal, servidor e chave mascarada com botão copiar](docs/images/05-chaves-sinal.png)

### Rotinas: transmissões recorrentes com título e miniatura automáticos

![Tela de rotinas com dias da semana, horário, chave com sinal, próxima transmissão com o título gerado, miniaturas da rotina e os botões Recriar, Editar e Excluir](docs/images/08-rotinas.png)

![Formulário de nova rotina com dias da semana, horário, modelo de título com marcadores, pré-visualização das próximas transmissões e miniaturas para todos os dias e para a quarta-feira](docs/images/09-nova-rotina.png)

### Fila de agendamentos automáticos

![Tela de agendamentos mostrando transmissões no ar, aguardando horário de início e concluídas](docs/images/06-agendamentos.png)

## Instalação

**Requisitos:** Windows 10 ou 11 (64 bits), com o [WebView2 Runtime](https://developer.microsoft.com/microsoft-edge/webview2/)
(já vem no Windows 11), ou Windows 8.1 / Server 2012 / 2012 R2 / 2016 com o instalador `-legacy`
([veja abaixo](#windows-81--server-2012--2012-r2--2016)), e um canal do YouTube com transmissão ao vivo habilitada (a primeira
ativação pode levar 24 h).

1. Baixe `StreamScheduler-Setup-<versão>.exe` em [Releases](https://github.com/giutr909/Stream-Scheduler/releases/latest)
   e execute.
2. Na primeira abertura o app mostra o passo a passo para criar a credencial gratuita no Google Cloud:
   1. Em <https://console.cloud.google.com>, crie um projeto.
   2. Em **APIs e serviços → Biblioteca**, ative a **YouTube Data API v3**.
   3. Em **Tela de consentimento OAuth**, escolha **Externo** e adicione seu e-mail em **Usuários de teste**.
   4. Em **Credenciais → Criar credenciais → ID do cliente OAuth**, escolha **App para computador**.
   5. Baixe o JSON e **arraste-o para a janela do app**.
3. Clique em **Conectar conta do YouTube** e autorize no navegador.

Miniaturas personalizadas exigem canal verificado (<https://www.youtube.com/verify>).
O passo a passo completo, com cada tela, está no [manual](docs/MANUAL.md).

### Windows 8.1 / Server 2012 / 2012 R2 / 2016

Use `StreamScheduler-Setup-<versão>-legacy.exe`. Ele tem as mesmas funções, a mesma interface (janela
própria do app) e as mesmas proteções do instalador normal, com o Python 3.12 mais recente e a UCRT
embutida (não precisa da KB2999226).

- A janela do app precisa do .NET Framework 4.6.2+ e do Microsoft Edge WebView2 Runtime. Se faltar
  algum, o instalador mostra a tarefa **Instalar o que falta para a janela do app**, marcada por
  padrão, e instala os componentes com os instaladores oficiais da Microsoft que vêm embutidos (é
  preciso internet). O WebView2 é instalado pelo Evergreen Bootstrapper, que escolhe a versão certa
  para o sistema (109 no 8.1/2012/2012 R2). O .NET 4.8 pede administrador (UAC) e pode exigir reiniciar.
- O Windows 8 (sem o .1) não suporta esses componentes, e o instalador recusa a instalação.
- Instalação silenciosa: `StreamScheduler-Setup-<versão>-legacy.exe /VERYSILENT /SUPPRESSMSGBOXES`.

### Linux (experimental)

Há um pacote `.deb` para Ubuntu e Debian (amd64, Python 3.10–3.13), gerado por
`build/linux/build_deb.py`:

```sh
sudo apt install ./stream-scheduler_<versão>_amd64.deb
stream-scheduler
```

A primeira configuração é a mesma do Windows. Os dados ficam em `~/.local/share/stream-scheduler`.

> **Windows SmartScreen:** o instalador ainda não é assinado digitalmente, então o Windows pode
> mostrar "O Windows protegeu o computador". Clique em **Mais informações → Executar assim mesmo**.
> Confira o SHA-256 publicado na página da release antes de executar.

## Como o início automático funciona

1. No horário de início, o agendamento passa para **Iniciando**.
2. O app confere se a chave vinculada está recebendo sinal. **Ligue o encoder antes do horário**:
   o YouTube só aceita ir ao ar com o sinal chegando.
3. Com sinal, faz a transição `ready → live`, ou `ready → testing → live` quando a transmissão tem
   "monitor stream" (as criadas pelo YouTube Studio têm).
4. Se o sinal não chegar dentro do tempo de espera (padrão 15 min), o agendamento é marcado como **Falhou**.
5. Com "Encerrar no término" marcado, faz a transição `live → complete` no horário de término.

**O app precisa estar aberto (pode ser só na bandeja)** para executar os agendamentos.
Por isso a opção "Iniciar com o Windows" vem recomendada.

## Rotinas (transmissões recorrentes)

Uma rotina é a receita de uma transmissão que se repete: dias da semana, horário de início e de
término, modelo de título e de descrição, chave, privacidade, latência, miniaturas e playlists.

1. A cada minuto o app confere as rotinas ativas (só no banco local, sem gastar cota).
2. Quando uma ocorrência entra na **antecedência** da rotina (1 hora a 7 dias; padrão 1 dia), o app
   cria a transmissão no YouTube com o título e a descrição gerados, vincula a chave, envia a
   miniatura, põe nas playlists e agenda o início automático (e o encerramento, se marcado).
3. No horário, ela segue o fluxo normal do [início automático](#como-o-início-automático-funciona).

| Marcador (pt) | en | es | Exemplo |
| --- | --- | --- | --- |
| `{data}` | `{date}` | `{fecha}` | 15/12/2026 (12/15/2026 em inglês) |
| `{hora}` | `{time}` | `{hora}` | 20:00 |
| `{fim}` | `{end}` | `{fin}` | 21:30 |
| `{dia_semana}` | `{weekday}` | `{dia_semana}` | terça-feira |
| `{dia}` / `{mes}` / `{ano}` | `{day}` / `{month}` / `{year}` | `{dia}` / `{mes}` / `{año}` | 15 / 12 / 2026 |
| `{mes_nome}` | `{month_name}` | `{nombre_mes}` | dezembro |
| `{n}` | `{n}` | `{n}` | 43 (aumenta a cada transmissão criada) |

Os marcadores dos três idiomas funcionam em qualquer idioma; nomes de dias e meses saem no idioma
do app. Os horários são do fuso configurado no computador.

- Cada ocorrência é registrada **antes** da chamada à API, então ela **nunca vira duas
  transmissões**, mesmo que o app feche no meio.
- **Pausar** uma rotina cancela o início automático das transmissões que ela já criou;
  **reativar** devolve. **Excluir** cancela o início automático; as transmissões continuam no
  YouTube.
- **Miniaturas**: uma para todas as transmissões da rotina e, se quiser, uma diferente para cada dia
  da semana; a do dia tem prioridade. As imagens são regravadas em JPEG 1280×720, sem metadados
  (EXIF/GPS). Exige miniaturas personalizadas liberadas no canal; se o envio falhar, a transmissão é
  criada mesmo assim, o app tenta de novo depois de 3 e de 15 minutos e o aviso aparece na rotina.
- Para **pular uma data**, exclua a transmissão daquela data em **Transmissões**: a rotina não a
  recria sozinha. **Recriar** traz de volta as datas futuras cujas transmissões foram excluídas
  (no app ou no YouTube Studio), sem duplicar as que ainda existem.
- **Editar a rotina** vale para as próximas transmissões e, com a opção **Aplicar as mudanças às
  transmissões que esta rotina já criou** (marcada por padrão), também para as que já existem no
  YouTube: título e descrição gerados de novo, horário, privacidade, latência, DVR, chave,
  miniatura, playlists e o início/encerramento automático, **sem excluir nada**. As que já estão
  começando não mudam; as de um dia tirado da rotina ficam como estão. Mudar o horário nunca cria
  uma segunda transmissão na mesma data. Custa cerca de 51 unidades de cota por transmissão
  atualizada (mais 50 para trocar a chave e 50 para reenviar a miniatura).
- Uma rotina recém-salva espera alguns segundos antes de criar transmissões, para as miniaturas
  chegarem antes.

## Limites

- **Cota da API**: 10.000 unidades/dia por projeto do Google Cloud. Uma consulta de lista custa 1
  unidade; criar, editar, vincular, transicionar, excluir ou enviar miniatura custa 50. O monitor de
  sinal gasta 1 unidade por consulta, só com a janela visível: a cada 60 s normalmente (60/h) e a
  cada 20 s na tela Chaves, no editor ou quando uma live começa em até 5 min. Cada transmissão criada por uma rotina
  custa cerca de 100 unidades (criar + vincular a chave), ou 150 com miniatura, mais 51 por
  playlist (conferir + adicionar). Para proteger a cota, o app cria no máximo
  5 transmissões por minuto, espera cada vez mais entre tentativas que falharam (10 min a 6 h) e
  pausa as rotinas por 1 h quando o YouTube avisa que a cota acabou.
- **Rotinas**: até 50 rotinas, com antecedência máxima de 7 dias.
- **Login em modo de teste**: enquanto o app OAuth estiver em "Teste" no Google Cloud, o login
  expira em 7 dias. Publique o app na tela de consentimento para evitar isso.
- O servidor interno escuta só em `127.0.0.1`.

## Privacidade e segurança

- **Sem telemetria.** Nada é enviado ao desenvolvedor. O app fala só com o Google (login e API do
  YouTube) e com servidores de hora. Veja a [Política de Privacidade](PRIVACY.md).
- **Você usa a sua própria credencial** do Google Cloud. Nenhuma chave de API ou segredo OAuth vem
  embutido no app ou no repositório.
- No Windows o login fica cifrado com DPAPI; no Linux fica num arquivo legível só pelo seu usuário
  (permissão `0600`). **Desconectar** revoga o acesso no Google e apaga os dados locais
  (agendamentos, rotinas e log).
- Agendamentos encerrados, o histórico das rotinas e o log são apagados automaticamente depois de 30 dias.
- Ao conectar sua conta você concorda com os [Termos de Serviço do YouTube](https://www.youtube.com/t/terms)
  e com os [Termos de Uso](TERMS.md) do app; o acesso aos dados segue a
  [Política de Privacidade do Google](https://policies.google.com/privacy).
- **Quem usa o app é o controlador** dos dados tratados nele (LGPD). Os dados enviados ao YouTube
  ficam sob a responsabilidade do Google, conforme os termos e a política de privacidade dele.
- Termos e política em outros idiomas: [English](docs/legal/TERMS.en.md) ([privacy](docs/legal/PRIVACY.en.md)) ·
  [Español](docs/legal/TERMS.es.md) ([privacidad](docs/legal/PRIVACY.es.md)).

Detalhes técnicos de segurança e como reportar uma vulnerabilidade: [SECURITY.md](SECURITY.md).

## Como o app protege você

O Stream Scheduler roda inteiro no seu computador. Não existe servidor do app na internet, conta
no app ou cópia dos seus dados em outro lugar. Abaixo, o que isso significa na prática.

### Sua senha do Google

- O app **nunca vê a sua senha**. O login acontece na página oficial do Google, no seu navegador.
  O app recebe só uma autorização (token) para usar a API do YouTube no seu nome.
- A autorização pedida é a do YouTube (`youtube.force-ssl`). Ela permite gerenciar as
  transmissões, chaves, miniaturas e playlists do canal. Ela **não** dá acesso ao Gmail, ao Drive,
  aos contatos nem a outros serviços do Google.
- Você usa a **sua própria credencial** do Google Cloud. Nenhum segredo do desenvolvedor vem dentro
  do app. Assim, ninguém além de você controla o projeto que acessa a sua conta.
- Você pode cortar o acesso a qualquer momento: no app, em **Desconectar**, ou em
  <https://myaccount.google.com/permissions>.

### O login guardado no computador

- **Windows:** a autorização é gravada **cifrada** com a proteção do próprio Windows (DPAPI) ligada
  ao seu usuário e ao app. Copiado para outro computador ou aberto por outro usuário, o arquivo não
  serve para nada; um arquivo de login sem cifra é recusado. Quando a pasta de dados fica fora de
  `%LOCALAPPDATA%` (código-fonte ou `STREAM_SCHEDULER_DATA`), o app restringe as permissões ao seu
  usuário antes de iniciar e recusa abrir em modo inseguro se o disco não permitir.
- **Linux:** a pasta de dados usa permissão `0700` e os arquivos sensíveis (`token.bin`,
  `client_secret.json`, `instance.json`, banco e log) são criados diretamente com permissão `0600`.
- **Login OAuth com prazo:** se o navegador for fechado sem concluir o login no Google, o servidor
  local de retorno fecha automaticamente após 5 minutos.
- **Desconectar** revoga a autorização no Google e apaga o login, os agendamentos, as rotinas e o
  log do computador.

### Sua chave de transmissão

- A chave secreta (a que vai no OBS) **não aparece nas listas**. Ela só é buscada quando você
  clica em mostrar ou copiar.
- Se o YouTube devolver a chave dentro de outro campo (endereços HLS/DASH), o app a troca por
  `{chave}` antes de mostrar.

### Outros programas e sites abertos no seu PC

A janela do app conversa com um pequeno servidor interno. Esse servidor é protegido para que
nada além da própria janela consiga usá-lo:

- Escuta só no próprio computador (`127.0.0.1`), nunca na rede ou na internet.
- A cada abertura, o app cria uma **senha aleatória nova**, que só a janela conhece. Sem ela, o
  servidor não responde. Um site malicioso aberto no navegador não consegue criar transmissões nem
  ler os seus dados. No modo navegador (`run.py serve`), o navegador recebe um **código descartável
  de uso único** trocado na hora pelo token, sem deixar o token permanente na linha de comando ou no
  histórico.
- Endereços falsos que apontam para o seu computador (ataque de *DNS rebinding*) e cabeçalhos
  duplicados são recusados; a comunicação interna entre instâncias ignora proxies do sistema.
- A janela só carrega código do próprio app, valida endereços de miniaturas/avatares contra domínios
  oficiais do YouTube/Google e bloqueia scripts externos. A fonte e os ícones vêm dentro do app, sem
  chamadas a servidores de terceiros.

### O que você envia ao YouTube

- Toda miniatura é **regravada em JPEG antes do envio**. Os metadados da foto, como **localização
  GPS**, modelo do celular e data, são removidos.
- Imagens são conferidas (formato, tamanho e resolução) antes de serem aceitas.
- Os modelos de título e descrição das rotinas aceitam só os marcadores da lista (`{data}`,
  `{hora}`...). Um texto digitado não consegue executar nada no app.

### Seus dados e a sua privacidade

- **Sem telemetria, sem anúncios, sem rastreamento.** O app fala só com o Google (login e API do
  YouTube) e com servidores de hora, sempre por **HTTPS com certificado verificado** (o relógio
  oficial usa HTTPS como âncora e nunca rebaixa um horário autenticado para NTP sem HTTPS).
- Agendamentos encerrados, histórico das rotinas e log são **apagados sozinhos depois de 30 dias**.
- A cota da API é protegida: limite de transmissões criadas por minuto, espera crescente após
  falhas e pausa automática quando a cota acaba. Um erro não fica repetindo chamadas.
- Uma rotina nunca cria a mesma transmissão duas vezes. Cada data é reservada antes de ir ao
  YouTube e, se a resposta for incerta, o app marca a data como falha para você conferir, em vez
  de arriscar uma duplicata.

### Como o app é gerado

- O código é aberto e pode ser conferido neste repositório.
- Cada build (Windows e Linux `.deb`) verifica as bibliotecas usadas contra a base de
  vulnerabilidades conhecidas (`pip-audit`) e é **interrompido** se encontrar alguma; no `.deb`, a
  extração de pacotes também valida contra *Zip Slip*.
- O build `-legacy` usa o patch mais recente do Python 3.12, é interrompido se algum binário não
  for compatível com o Windows 8.1 / Server 2012 e confere a assinatura digital da Microsoft dos
  instaladores do WebView2 e do .NET que vão embutidos.
- O instalador do Windows nunca abre o app nem links externos com privilégios de Administrador (o
  `-legacy` só pede Administrador, pelo UAC, para instalar o .NET 4.8 quando ele falta). Ele
  ainda não tem assinatura digital: baixe só da página de
  [Releases](https://github.com/giutr909/Stream-Scheduler/releases/latest) e confira o SHA-256
  publicado lá (tanto do `.exe` quanto do `.deb`). No PowerShell:
  `Get-FileHash .\StreamScheduler-Setup-<versão>.exe`.

### O que o app não consegue proteger

Nenhum programa protege contra tudo. Fica com você:

- **Vírus ou programa malicioso rodando com o seu usuário** pode agir como você, inclusive usar o
  app. Mantenha o sistema e o antivírus atualizados.
- **Computador compartilhado com o mesmo usuário:** quem usa o seu login do Windows ou do Linux
  também usa o app. Use contas separadas e senha na tela de bloqueio.
- **Windows 8.1 / Server 2012 / 2012 R2:** o sistema e o WebView2 109 não recebem mais correções
  de segurança da Microsoft. O app limita a janela ao conteúdo local, mas o ideal é migrar para um
  Windows com suporte.
- **Linux:** o login não é cifrado (só protegido por permissões). Em notebook ou PC compartilhado,
  ative a criptografia do disco ou da pasta pessoal.
- **Chave copiada:** depois que você copia a chave para o OBS, ela fica na área de transferência
  e na configuração do OBS. Se a chave vazar, crie uma nova na tela **Chaves**.
- **O arquivo de credencial do Google Cloud** (`client_secret.json`) não deve ser publicado nem
  enviado a ninguém.

Encontrou uma falha? Não abra issue pública: veja como reportar em [SECURITY.md](SECURITY.md).

## Desenvolvimento

Requer Python 3.11+ no Windows.

```sh
git clone https://github.com/giutr909/Stream-Scheduler.git
cd Stream-Scheduler
git config core.hooksPath .githooks
python -m venv .venv
.venv/Scripts/pip install -r requirements.txt
.venv/Scripts/python run.py              # app desktop (janela + bandeja)
.venv/Scripts/python run.py serve        # modo navegador em http://127.0.0.1:8765
.venv/Scripts/python run.py --minimized  # inicia só na bandeja
```

Rodando pelo código-fonte, os dados ficam em `data/` (fora do git). A variável
`STREAM_SCHEDULER_DATA` aponta outra pasta, útil para testar sem mexer na sua configuração.

### Gerar o executável e o instalador

Requer o Inno Setup 6 (`winget install JRSoftware.InnoSetup`).

```sh
python build/build.py
```

O script instala as dependências, roda o `pip-audit` (o build para se houver vulnerabilidade
conhecida), empacota com o PyInstaller, junta `LICENSE`, `PRIVACY.md` e `THIRD-PARTY-NOTICES.txt`
e gera o instalador. Saída: `dist\StreamScheduler\StreamScheduler.exe` e
`dist\StreamScheduler-Setup-<versão>.exe`. A versão vem de `APP_VERSION` em
`stream_scheduler/config.py`. O passo a passo de uma release está em [docs/RELEASING.md](docs/RELEASING.md).

Para Windows 8.1 / Server 2012 / 2012 R2 / 2016, use `python build/build.py --legacy`. Esse
build cria um `.venv-legacy` com o Python 3.12 mais recente (via `uv`, ou passe
`--python <python.exe>`) e roda o mesmo `pip-audit`. Ele troca a UCRT pela redistribuível do Windows
SDK e reprova o build se algum binário importar funções que só existem no Windows 8.1 ou no 10
(`build/legacy/check_win8_compat.py`). Saída: `dist\legacy\StreamScheduler\` e
`dist\StreamScheduler-Setup-<versão>-legacy.exe`.

## Estrutura do projeto

```
run.py                         ponto de entrada (desktop / serve / auth / logout)
stream_scheduler/
  desktop.py                   janela nativa (pywebview), bandeja (pystray), instância única
  web.py                       API REST local (FastAPI)
  scheduler.py                 loop que inicia/encerra transmissões no horário e executa as rotinas
  routines.py                  rotinas: ocorrências por dia da semana e modelos de título/descrição
  youtube_client.py            YouTube Data API v3 + OAuth
  security.py                  token da API local, DPAPI (Windows), cabeçalhos, permissões da pasta
  timeutil.py                  hora oficial (NTP / HTTPS) e datas
  imaging.py                   conversão das miniaturas
  storage.py                   SQLite: agendamentos, rotinas e log
  i18n.py                      idiomas (pt-BR, en, es) das mensagens do servidor e da bandeja
  static/                      interface (index.html, app.js, i18n.js, app.css)
    fonts/                     fonte Inter (SIL OFL 1.1) embutida, com a licença
build/
  build.py                     gera o .exe e o instalador (Windows)
  linux/build_deb.py           gera o pacote .deb (Ubuntu/Debian)
  StreamScheduler.spec         configuração do PyInstaller
  installer.iss                script do Inno Setup
  collect_licenses.py          gera THIRD-PARTY-NOTICES.txt
  screenshots.py               gera os prints de docs/images com dados fictícios
  make_icon.py                 gera o ícone
docs/
  MANUAL.md                    manual do usuário
  RELEASING.md                 checklist de release
  legal/                       termos de uso e política de privacidade em inglês e espanhol
  images/                      capturas de tela das funcionalidades
.github/                       modelos de issue e pull request
```

## Contribuindo

Contribuições são bem-vindas! Leia o [CONTRIBUTING.md](CONTRIBUTING.md) antes de abrir um pull
request. Para dúvidas e bugs, use as [issues](https://github.com/giutr909/Stream-Scheduler/issues).

## Licença

Copyright © 2026 os autores do Stream Scheduler.

Este programa é software livre: você pode redistribuí-lo e/ou modificá-lo sob os termos da
**GNU General Public License, somente a versão 3** (GPL-3.0-only), publicada pela Free Software
Foundation. Ele é distribuído
na esperança de ser útil, mas **sem nenhuma garantia**. Veja o arquivo [LICENSE](LICENSE).

As dependências mantêm as suas próprias licenças (MIT, BSD, Apache-2.0, LGPL-3.0, MPL-2.0 e outras,
todas compatíveis com a GPL v3); o instalador e o pacote `.deb` incluem os textos em
`THIRD-PARTY-NOTICES.txt`.
YouTube é marca registrada do Google LLC.
