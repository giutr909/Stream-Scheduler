# Changelog

Todas as mudanças relevantes deste projeto são registradas aqui.

O formato segue o [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/) e o projeto usa
[Versionamento Semântico](https://semver.org/lang/pt-BR/).

## [Não lançado]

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

[Não lançado]: https://github.com/giutr909/Stream-Scheduler/compare/v1.2.0...HEAD
[1.2.0]: https://github.com/giutr909/Stream-Scheduler/releases/tag/v1.2.0
