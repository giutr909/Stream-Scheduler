# Como publicar uma release

Checklist para os mantenedores.

## 1. Preparar

- [ ] `main` atualizado e sem mudanças pendentes (`git status`).
- [ ] Versão nova em `APP_VERSION` (`stream_scheduler/config.py`) e no `?v=` de `app.css` e `app.js`
      em `stream_scheduler/static/index.html` (força a janela a recarregar a interface).
- [ ] `CHANGELOG.md`: mover os itens de **Não lançado** para `## [x.y.z] - AAAA-MM-DD` e atualizar
      os links no fim do arquivo.
- [ ] `docs/MANUAL.md`: versão e data no topo; nome do instalador na seção de instalação.
- [ ] `PRIVACY.md`: revisar se algum dado novo passou a ser lido, gravado ou enviado.
- [ ] `SECURITY.md`: tabela de versões com suporte.
- [ ] Se a interface mudou: refazer os prints de `docs/images/` com dados fictícios:
      `python build/screenshots.py` (requer `pip install playwright` num ambiente separado;
      veja o cabeçalho do script).

## 2. Testar

- [ ] `python run.py` abre a janela e o ícone da bandeja; fechar a janela mantém o app na bandeja.
- [ ] Primeira configuração com uma pasta de dados vazia (`STREAM_SCHEDULER_DATA`).
- [ ] Criar, editar e excluir uma transmissão num canal de testes; agendar o início com o encoder ligado.
- [ ] Interface em 880×560, 1000×650 e 1320×860, e com escala do Windows em 125 % e 150 %.

## 3. Gerar

```sh
python build/build.py
```

- [ ] O build passou no `pip-audit`.
- [ ] Build legacy: `python build/build.py --legacy` (passa no `pip-audit` e no `check_win8_compat.py`).
      Testar o `-legacy.exe` num Windows 8.1 ou Server 2012 R2 e num Server 2016: com e sem WebView2
      (sem ele, o instalador deve instalar o WebView2 e o .NET 4.8 e a janela abrir normalmente).
- [ ] `dist\StreamScheduler\` contém `LICENSE`, `PRIVACY.md` e `THIRD-PARTY-NOTICES.txt`.
- [ ] Instalar, abrir, desinstalar (testar as duas respostas sobre apagar os dados).

## 4. Publicar

```sh
git commit -am "Versão x.y.z"
git tag -a vx.y.z -m "Versão x.y.z"
git push origin main --follow-tags
```

No GitHub, crie a release a partir da tag `vx.y.z`:

- Título: `Stream Scheduler x.y.z`.
- Descrição: a seção da versão no CHANGELOG, mais o SHA-256 do instalador.
- Anexe `StreamScheduler-Setup-x.y.z.exe` e `StreamScheduler-Setup-x.y.z-legacy.exe` (com o SHA-256 de cada um).
