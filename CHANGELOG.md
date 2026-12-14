# Changelog

Todas as mudanças relevantes deste projeto são registradas aqui.

O formato segue o [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/) e o projeto usa
[Versionamento Semântico](https://semver.org/lang/pt-BR/).

## [Não lançado]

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

<<<<<<< HEAD
<<<<<<< Updated upstream
=======
=======
>>>>>>> 2d35db308b681e70dbed01c30ee6608d623e0e98
- **Rotinas (transmissões recorrentes)**: dias da semana, horário de início e de término, chave,
  privacidade e latência. O app cria cada transmissão no YouTube com antecedência configurável
  (1 hora a 7 dias), vincula a chave e agenda o início (e, se marcado, o encerramento) automático.
  Título e descrição vêm de modelos com marcadores (`{data}`, `{hora}`, `{fim}`, `{dia_semana}`,
  `{dia}`, `{mes}`, `{mes_nome}`, `{ano}` e o número sequencial `{n}`), com pré-visualização das
  próximas transmissões. Rotinas podem ser pausadas (o início automático das já criadas é suspenso
  e volta ao reativar), editadas e excluídas. Nova tela **Rotinas** e API `/api/routines`.
<<<<<<< HEAD
- **Miniaturas nas rotinas**: uma geral e, se quiser, uma diferente para cada dia da semana (a do dia
  tem prioridade). As imagens são regravadas em JPEG 1280×720 sem metadados e enviadas ao criar cada
  transmissão; se o YouTube recusar (canal não verificado), a transmissão é criada mesmo assim e o
  aviso aparece na rotina.
- Proteções das rotinas: cada data é reservada antes de chamar a API (nunca duplica), no máximo 5
  criações por minuto, nova tentativa com espera crescente e pausa de 1 h com cota esgotada.
- Prints `08-rotinas.png` e `09-nova-rotina.png` e o capítulo "Rotinas" no manual.
>>>>>>> Stashed changes
=======
- Proteções das rotinas: cada data é reservada antes de chamar a API (nunca duplica), no máximo 5
  criações por minuto, nova tentativa com espera crescente e pausa de 1 h com cota esgotada.
- Prints `08-rotinas.png` e `09-nova-rotina.png` e o capítulo "Rotinas" no manual.
>>>>>>> 2d35db308b681e70dbed01c30ee6608d623e0e98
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

[Não lançado]: https://github.com/giutr909/Stream-Scheduler/compare/v1.3.0...HEAD
[1.3.0]: https://github.com/giutr909/Stream-Scheduler/compare/v1.2.0...v1.3.0
[1.2.0]: https://github.com/giutr909/Stream-Scheduler/releases/tag/v1.2.0
