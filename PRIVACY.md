# Política de Privacidade

*Última atualização: 14/12/2026 · vale para o Stream Scheduler 1.2.0 e posteriores*

O Stream Scheduler é um app de código aberto que roda **inteiramente no seu computador**. Esta
política explica quais dados ele usa, onde eles ficam e como apagá-los, em linha com a Lei Geral de
Proteção de Dados (LGPD, Lei nº 13.709/2018) e com as
[Políticas para desenvolvedores dos serviços de API do YouTube](https://developers.google.com/youtube/terms/developer-policies).

## Resumo

- **Os mantenedores do projeto não recebem nenhum dado seu.** O app não tem servidor próprio,
  telemetria, estatísticas de uso, anúncios nem relatórios de erro automáticos.
- Os dados ficam **no seu computador**, numa pasta só do seu usuário do Windows.
- O app acessa o YouTube **com a sua autorização** e usando **a sua própria credencial** do Google Cloud.
- Você pode **revogar o acesso e apagar tudo** a qualquer momento.

## Quem é o controlador dos dados

Como o processamento acontece só no seu computador, sob o seu controle, **quem usa o app é o
controlador** dos dados tratados nele (art. 5º, VI, da LGPD). Os mantenedores do Stream Scheduler não
coletam, recebem, armazenam nem compartilham dados dos usuários, e por isso não atuam como
controladores nem operadores.

Se você usa o app em nome de uma organização (igreja, empresa, escola…), a organização é a
controladora e deve informar às pessoas envolvidas como trata os dados delas, por exemplo nomes
que apareçam em títulos e descrições de transmissões.

## Dados acessados no YouTube (API Data v3)

Com a sua autorização (escopo `youtube.force-ssl`), o app lê e altera, **só na sua conta**:

| Dado | Para quê |
| --- | --- |
| Nome e foto do canal | Mostrar qual conta está conectada |
| Transmissões ao vivo (título, descrição, horários, privacidade, status, miniatura) | Listar, criar, editar, iniciar, encerrar e excluir transmissões |
| Chaves de transmissão e saúde do sinal | Mostrar o sinal do encoder, vincular chaves e exibir os dados para configurar o encoder |
| Miniaturas que você escolhe | Enviar a foto da transmissão (a imagem é regravada em JPEG, sem EXIF/GPS) |

O app não acessa vídeos comuns, comentários, inscritos, dados financeiros nem nenhuma outra conta.
O uso dessas informações segue a [Política de Privacidade do Google](https://policies.google.com/privacy),
e, ao conectar a conta, você concorda com os [Termos de Serviço do YouTube](https://www.youtube.com/t/terms)
e com os [Termos de Uso do Stream Scheduler](TERMS.md).

Tudo o que o app envia ao YouTube (transmissões, títulos, descrições, miniaturas) passa a ser
armazenado e tratado **pelo Google**, que é o responsável por esses dados na plataforma dele, conforme
os Termos de Serviço do YouTube e a Política de Privacidade do Google.

## O que fica guardado no seu computador

Na pasta `%LOCALAPPDATA%\StreamScheduler` no Windows, `~/.local/share/stream-scheduler` no Linux ou
`data/` ao rodar pelo código-fonte. A pasta fica acessível só ao seu usuário (no Windows, também ao
SYSTEM e aos administradores; no Linux, ao root):

| Arquivo | Conteúdo | Por quanto tempo |
| --- | --- | --- |
| `client_secret.json` | A credencial OAuth que **você** criou no Google Cloud | Até você trocar ou apagar |
| `token.bin` | O login da conta: cifrado com DPAPI no Windows; no Linux, sem cifra, com permissão só do seu usuário (`0600`) | Até você clicar em **Desconectar** (o token também é revogado no Google) |
<<<<<<< HEAD
<<<<<<< Updated upstream
| `scheduler.db` | Agendamentos (ID e título da transmissão, horários, estado) e o log de eventos | Agendamentos encerrados e eventos: apagados automaticamente após **30 dias**. Tudo é apagado ao **Desconectar** |
=======
| `scheduler.db` | Agendamentos (ID e título da transmissão, horários, estado), rotinas (nome, dias e horários, modelos de título e descrição, miniaturas escolhidas por você, ID da chave e opções da transmissão), o histórico das transmissões criadas pelas rotinas e o log de eventos | Agendamentos encerrados, histórico das rotinas e eventos: apagados automaticamente após **30 dias**. As rotinas ficam até você excluí-las. Tudo é apagado ao **Desconectar** |
>>>>>>> Stashed changes
=======
| `scheduler.db` | Agendamentos (ID e título da transmissão, horários, estado), rotinas (nome, dias e horários, modelos de título e descrição, ID da chave e opções da transmissão), o histórico das transmissões criadas pelas rotinas e o log de eventos | Agendamentos encerrados, histórico das rotinas e eventos: apagados automaticamente após **30 dias**. As rotinas ficam até você excluí-las. Tudo é apagado ao **Desconectar** |
>>>>>>> 2d35db308b681e70dbed01c30ee6608d623e0e98
| `settings.json` | Preferências do app (por enquanto, só o idioma) | Até você apagar a pasta de dados |
| `stream-scheduler.log` | Registro técnico para diagnóstico | Rotativo, no máximo cerca de 4 MB |
| `webview/` | Cache da janela do app | Até você apagar a pasta |

As chaves de transmissão **não** são gravadas em disco: elas são buscadas no YouTube só quando você
clica em mostrar ou copiar.

## Com quem o app se comunica

| Destino | Motivo | O que é enviado |
| --- | --- | --- |
| Google (`accounts.google.com`, `oauth2.googleapis.com`, `www.googleapis.com`, `i.ytimg.com`) | Login, API do YouTube e miniaturas | As requisições da API, autenticadas com o seu token |
| Servidores de hora: NTP.br, `time.google.com`, `pool.ntp.org` | Obter a hora oficial | Um pacote NTP padrão, sem dados pessoais |
| `www.google.com` e `www.cloudflare.com` (HTTPS) | Conferir a hora por um canal seguro | Uma requisição simples, só para ler o cabeçalho de data |

Como em qualquer conexão de internet, esses serviços veem o endereço IP do seu computador.
Nenhum dado é enviado aos mantenedores do Stream Scheduler.

## Seus direitos e como exercê-los

Como os dados estão com você, você exerce os direitos do art. 18 da LGPD diretamente:

- **Acesso:** abra a pasta de dados, a tela **Log**, a tela **Agendamentos** ou a tela **Rotinas**.
- **Revogar o consentimento:** **Configurações → Desconectar**, ou remova o app em
  <https://myaccount.google.com/permissions>.
- **Eliminação:** **Desconectar** apaga os agendamentos, as rotinas e o log. Para apagar tudo, apague a pasta de
  dados, ou desinstale o app e responda **Sim** quando o desinstalador perguntar se deve apagar os
  dados (no Linux: `sudo apt remove stream-scheduler` e apague `~/.local/share/stream-scheduler`). Transmissões e chaves ficam no YouTube e são
  gerenciadas lá.

Para dados mantidos pelo Google, use as ferramentas do Google, como
<https://myaccount.google.com> e <https://takeout.google.com>.

## Crianças

O app é uma ferramenta para donos de canais e não é dirigido a crianças. A opção "conteúdo para
crianças" só repassa ao YouTube a classificação da transmissão.

## Segurança

As medidas técnicas (token cifrado, servidor só local e autenticado, validação de entradas, entre
outras) estão descritas em [SECURITY.md](SECURITY.md).

## Mudanças nesta política

Mudanças são publicadas neste arquivo e registradas no [CHANGELOG](CHANGELOG.md).

Traduções: [English](docs/legal/PRIVACY.en.md) · [Español](docs/legal/PRIVACY.es.md). Em caso de
divergência, vale a versão em português.

## Contato

Dúvidas sobre esta política: abra uma [issue](https://github.com/giutr909/Stream-Scheduler/issues).
Não publique dados pessoais, tokens ou chaves de transmissão em issues.
