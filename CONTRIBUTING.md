# Contribuindo com o Stream Scheduler

Obrigado pelo interesse! Este guia explica como reportar problemas, propor mudanças e preparar o
ambiente.

## Antes de começar

- **Bugs e ideias:** procure nas [issues](https://github.com/giutr909/Stream-Scheduler/issues) se o
  assunto já existe; se não, abra uma usando o modelo correspondente.
- **Vulnerabilidades:** não abra issue pública. Siga o [SECURITY.md](SECURITY.md).
- **Mudanças grandes** (nova tela, nova dependência, mudança de arquitetura): abra uma issue para
  discutir antes de escrever o código.
- **Nunca** publique tokens, `client_secret.json`, chaves de transmissão ou logs com dados reais.
  Ao anexar o `stream-scheduler.log`, revise e apague o que for pessoal.

## Ambiente de desenvolvimento

Requer Windows 10/11 e Python 3.11+.

```sh
git clone https://github.com/giutr909/Stream-Scheduler.git
cd Stream-Scheduler
git config core.hooksPath .githooks
python -m venv .venv
.venv/Scripts/pip install -r requirements.txt
.venv/Scripts/python run.py
```

Para testar com a API de verdade, crie a sua própria credencial no Google Cloud (passo a passo no
[manual](docs/MANUAL.md#primeira-configuração)) e use um canal de testes.

## Padrões do projeto

- **Idioma:** a interface, as mensagens, os comentários e a documentação são em português do Brasil.
- **Traduções:** o app também tem inglês e espanhol. O texto em português é a chave da tradução:
  no front-end use `t("Texto")` e cadastre o texto em `stream_scheduler/static/i18n.js`; no Python
  use `tr("Texto")` e cadastre em `stream_scheduler/i18n.py`. Texto do instalador fica em
  `[CustomMessages]` no `build/installer.iss`.
- **Python:** siga o estilo do código existente (PEP 8, linhas de até 120 caracteres, type hints nas
  funções novas).
- **Interface:** HTML, CSS e JavaScript puros, sem framework nem build de front-end. Não use
  scripts ou handlers inline (a CSP bloqueia). Use as variáveis de cor e tamanho do `:root` em
  `app.css`, e confira a tela em 880×560, 1000×650 e 1320×860.
- **Segurança:** toda rota nova em `/api/` passa pelo token; todo corpo de requisição é validado com
  Pydantic; SQL só com parâmetros. Veja o [SECURITY.md](SECURITY.md).
- **Dependências:** prefira a biblioteca padrão. Uma dependência nova precisa ter licença compatível
  com a GPL v3 e passar no `pip-audit`.
- **Cota da API:** cada chamada ao YouTube gasta cota (10.000 unidades/dia). Evite chamadas em laço e
  documente o custo de recursos novos.

## Commits e pull requests

1. Crie um branch a partir de `main` (`feat/nome-curto`, `fix/nome-curto`, `docs/…`).
2. Faça commits pequenos, com mensagens no imperativo, como "Corrige fuso no calendário".
   O hook `commit-msg` recusa mensagens que atribuam coautoria a ferramentas de IA: o autor do
   commit responde pelo código enviado.
3. Atualize o [CHANGELOG.md](CHANGELOG.md) na seção **Não lançado** e, se mudar o comportamento
   para o usuário, o [manual](docs/MANUAL.md).
4. Abra o pull request preenchendo o modelo, com prints quando mexer na interface.

## Licença das contribuições

Ao enviar uma contribuição, você concorda que ela seja distribuída sob a
[GNU GPL v3](LICENSE), a mesma licença do projeto, e declara que tem o direito de enviá-la.
