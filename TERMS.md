# Termos de Uso

*Última atualização: 14/12/2026 · valem para o Stream Scheduler 1.2.0 e posteriores*

Estes termos explicam as condições de uso do Stream Scheduler ("o app"), um programa de código
aberto que agenda transmissões ao vivo do YouTube usando a API oficial do YouTube. Ao instalar ou
usar o app, você concorda com eles. Se não concordar, não instale nem use o app.

Traduções: [English](docs/legal/TERMS.en.md) · [Español](docs/legal/TERMS.es.md). Em caso de
divergência, vale a versão em português.

## 1. O que é o app

- O app roda **inteiramente no seu computador**. Ele não tem servidor próprio, conta de usuário,
  telemetria nem cobrança.
- É distribuído sob a [GNU General Public License, versão 3](LICENSE) (GPL-3.0-only). A licença
  define o que você pode fazer com o código: usar, estudar, modificar e redistribuir.
- O Stream Scheduler **não é afiliado, patrocinado nem endossado pelo YouTube ou pelo Google**.
  "YouTube" e "Google" são marcas da Google LLC, citadas só para descrever com qual serviço o app
  funciona.

## 2. Suas responsabilidades

Ao usar o app, **você é o responsável**:

- pela conta do YouTube que conectar e por tudo o que fizer com ela pelo app: criar, editar,
  iniciar, encerrar ou excluir transmissões e chaves;
- por cumprir os [Termos de Serviço do YouTube](https://www.youtube.com/t/terms), as
  [Diretrizes da Comunidade](https://www.youtube.com/howyoutubeworks/policies/community-guidelines/)
  e as demais regras do YouTube;
- pelo conteúdo que transmitir e enviar: títulos, descrições, miniaturas e vídeo, incluindo direitos
  autorais, direito de imagem e autorização das pessoas que aparecem;
- pela credencial do Google Cloud (`client_secret.json`) que criar e importar, e pelo uso que ela
  fizer da cota da API;
- pela segurança do seu computador e das chaves de transmissão, que dão a quem as tiver o poder de
  transmitir no seu canal.

### Proteção de dados (LGPD)

O app trata dados **só no seu computador e sob o seu controle**. Por isso, nos termos da Lei Geral
de Proteção de Dados (Lei nº 13.709/2018), **quem usa o app é o controlador** dos dados pessoais
tratados com ele, como nomes em títulos e descrições, imagens de pessoas nas miniaturas e o registro
de eventos. Cabe a você ter uma base legal para esse tratamento, informar as pessoas envolvidas e
atender aos pedidos delas.

Se você usa o app em nome de uma organização (igreja, empresa, escola…), a organização é a
controladora. Os mantenedores do Stream Scheduler não coletam, recebem, armazenam nem compartilham
dados dos usuários e, portanto, **não são controladores nem operadores**. Os detalhes estão na
[Política de Privacidade](PRIVACY.md).

## 3. Responsabilidades do YouTube e do Google

O app só envia pedidos à API do YouTube em seu nome. A partir daí:

- os dados enviados ao YouTube (transmissões, títulos, descrições, miniaturas, vídeo e as
  informações da sua conta) **são armazenados e tratados pelo Google**, que é o responsável por eles
  na plataforma, conforme os [Termos de Serviço do YouTube](https://www.youtube.com/t/terms) e a
  [Política de Privacidade do Google](https://policies.google.com/privacy);
- o login, a autorização de acesso e a revogação dela são feitos nos sistemas do Google;
- a disponibilidade da API, as cotas, a moderação de conteúdo, a monetização e qualquer decisão
  sobre o seu canal são **do YouTube**. O app não tem controle sobre elas.

Para acessar, corrigir ou apagar dados mantidos pelo Google, use as ferramentas dele, como
<https://myaccount.google.com> e <https://takeout.google.com>. Para revogar o acesso do app, use
**Configurações → Desconectar** ou <https://myaccount.google.com/permissions>.

## 4. Sem garantia

O app é fornecido **"no estado em que se encontra"**, sem garantia de nenhum tipo, conforme as
seções 15 e 16 da GPL-3.0. Em especial, ele depende do seu computador estar ligado e conectado, do
encoder enviar sinal e da API do YouTube responder. Por isso, **não há garantia** de que uma
transmissão vá ao ar ou seja encerrada exatamente no horário. Para eventos importantes, acompanhe a
transmissão e tenha um plano alternativo.

## 5. Limitação de responsabilidade

Na máxima extensão permitida pela lei aplicável, os autores e mantenedores do Stream Scheduler não
respondem por danos diretos ou indiretos decorrentes do uso ou da impossibilidade de uso do app,
incluindo transmissões que não começaram ou não terminaram, perda de audiência ou de receita,
suspensão ou penalidade no canal, uso indevido de chaves de transmissão e tratamento de dados feito
pelo usuário ou pelo Google. Nada nestes termos limita direitos que a lei não permita afastar, como
os previstos no Código de Defesa do Consumidor, quando aplicável.

## 6. Mudanças

Estes termos podem mudar em novas versões do app. As mudanças são publicadas neste arquivo e
registradas no [CHANGELOG](CHANGELOG.md). Continuar usando uma versão nova significa aceitar os
termos dela.

## 7. Lei aplicável

Estes termos seguem as leis da República Federativa do Brasil.

## Contato

Dúvidas: abra uma [issue](https://github.com/giutr909/Stream-Scheduler/issues). Não publique dados
pessoais, tokens ou chaves de transmissão em issues.
