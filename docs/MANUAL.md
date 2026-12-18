# Manual do Stream Scheduler

Versão 1.4.2 · atualizado em 18/12/2026

## Sumário

1. [Introdução](#introdução)
2. [Requisitos e instalação](#requisitos-e-instalação)
3. [Primeira configuração](#primeira-configuração)
4. [Conhecendo a tela](#conhecendo-a-tela)
5. [Chaves de transmissão e sinal do encoder](#chaves-de-transmissão-e-sinal-do-encoder)
6. [Criar e agendar uma transmissão](#criar-e-agendar-uma-transmissão)
7. [Usando o calendário](#usando-o-calendário)
8. [Gerenciar transmissões](#gerenciar-transmissões)
9. [Como o início automático funciona](#como-o-início-automático-funciona)
10. [Rotinas: transmissões recorrentes](#rotinas-transmissões-recorrentes)
11. [Configurações](#configurações)
12. [Solução de problemas](#solução-de-problemas)
13. [Limites e boas práticas](#limites-e-boas-práticas)
14. [Desinstalação e dados](#desinstalação-e-dados)
15. [Privacidade, termos e licença](#privacidade-termos-e-licença)

## Introdução

O Stream Scheduler é um app para Windows que agenda, inicia e encerra transmissões ao vivo do YouTube sozinho, no horário programado. Ele se conecta à sua conta do YouTube pela API oficial e fica rodando em segundo plano, perto do relógio do Windows.

**O que o app faz:**

- Cria transmissões agendadas no YouTube, com título, descrição, horário, privacidade e foto (miniatura).
- Mostra suas transmissões em lista e em calendário.
- Mostra se o encoder está enviando sinal (ON/OFF) para cada chave de transmissão.
- Cria, apaga e escolhe chaves de transmissão.
- Coloca a transmissão no ar no horário marcado e, se você quiser, encerra no horário de término.
- Repete transmissões toda semana com as **rotinas** (por exemplo, "toda quarta, das 19:30 às 21:00"), criando cada uma no YouTube com título e descrição gerados automaticamente com a data e o horário.
- Usa a hora oficial da internet (NTP.br), e não o relógio do computador.

**O que o app não faz:** ele não é um encoder nem um transmissor. O vídeo continua saindo do seu programa ou equipamento de transmissão (OBS, vMix, Streamlabs, encoder de hardware etc.). O Stream Scheduler só controla a transmissão no YouTube.

## Requisitos e instalação

**Você precisa de:**

- Windows 10 ou 11, 64 bits. Para Windows 8.1, Server 2012, 2012 R2 ou 2016 (64 bits), use o instalador `-legacy` (veja abaixo).
- Conexão com a internet.
- Uma conta Google dona de um canal do YouTube com a transmissão ao vivo habilitada. Na primeira ativação, o YouTube pode levar até 24 horas para liberar.
- Um encoder (OBS, vMix etc.) para enviar o vídeo.

**Para instalar:**

1. Dê dois cliques em `StreamScheduler-Setup-1.4.2.exe`. Não é preciso ser administrador.
2. Se aparecer a tela azul "O Windows protegeu o computador", clique em **Mais informações** e depois em **Executar assim mesmo**. O aviso aparece porque o instalador não tem assinatura digital.
3. Escolha o idioma da instalação: português (Brasil), inglês ou espanhol. Ele também será o idioma do app (dá para trocar depois em **Configurações → Idioma**).
4. Aceite a licença (GNU GPL v3) e leia os **Termos de Uso**. Eles explicam que você é o responsável pelos dados que trata com o app (LGPD) e que os dados enviados ao YouTube ficam sob a responsabilidade do Google.
5. Escolha as opções:
    - **Criar atalho na Área de Trabalho.**
    - **Iniciar com o Windows** (recomendado): o app abre sozinho, minimizado, quando o computador liga. Assim os agendamentos nunca ficam sem rodar.
6. Clique em **Instalar** e, no fim, deixe marcado **Abrir o Stream Scheduler agora**.

O app usa o Microsoft Edge WebView2, que já vem no Windows 11. Se ele estiver faltando, o instalador avisa e oferece a página de download.

**Windows 8.1 / Server 2012 / 2012 R2 / 2016:** instale `StreamScheduler-Setup-1.4.2-legacy.exe`. Ele tem as mesmas funções e a mesma janela. Se faltar o .NET Framework 4.6.2 (ou mais novo) ou o WebView2, o instalador instala os dois (é preciso internet; o .NET pede administrador e pode exigir reiniciar o computador). O Windows 8 sem o .1 não é suportado.

## Primeira configuração

A primeira configuração é feita uma única vez e leva cerca de 10 minutos. Ela tem duas partes: criar uma credencial gratuita no Google Cloud e conectar a sua conta do YouTube.

### Parte 1: criar a credencial no Google Cloud

O YouTube exige que cada app tenha a sua própria credencial. Ela é gratuita.

1. Acesse [console.cloud.google.com](https://console.cloud.google.com) com a conta Google dona do canal.
2. No topo da página, clique no seletor de projetos e em **Novo projeto**. Dê um nome, por exemplo "Stream Scheduler", e clique em **Criar**.
3. No menu, abra **APIs e serviços → Biblioteca**. Procure **YouTube Data API v3** e clique em **Ativar**.
4. Abra **APIs e serviços → Tela de consentimento OAuth**:
    - Tipo de usuário: **Externo**.
    - Preencha o nome do app e o seu e-mail nos campos obrigatórios.
    - Em **Usuários de teste**, adicione o e-mail da conta dona do canal.
5. Abra **APIs e serviços → Credenciais → Criar credenciais → ID do cliente OAuth**:
    - Tipo de aplicativo: **App para computador**.
    - Clique em **Criar**.
6. Na janela que aparece, clique em **Fazer download do JSON**. O arquivo baixado tem um nome parecido com `client_secret_123….json`.

### Parte 2: conectar a conta

1. Abra o Stream Scheduler. Na primeira vez ele mostra a tela **Bem-vindo**.

![Tela Bem-vindo da primeira configuração com o passo a passo e a área para importar o arquivo client_secret.json](images/01-setup.png)

2. Arraste o arquivo JSON baixado para o quadro tracejado, ou clique no quadro e escolha o arquivo.
3. Clique em **Conectar conta do YouTube**. O navegador abre a página de login do Google.
4. Entre com a conta dona do canal e autorize o acesso. O Google pode mostrar o aviso "O Google não verificou este app": clique em **Continuar**. O aviso aparece porque a credencial é sua e está em modo de teste.
5. Quando o navegador mostrar "Conta conectada ao Stream Scheduler", volte ao app. O nome do canal aparece no canto superior direito.

Se aparecer o erro "Credencial do tipo Aplicativo da Web", a credencial foi criada com o tipo errado. Repita o passo 5 da Parte 1 escolhendo **App para computador**.

## Conhecendo a tela

A janela tem uma barra no topo, que fica sempre visível, e um menu à esquerda.

![Tela principal do Stream Scheduler com a barra superior, menu lateral e cartões de transmissões](images/02-transmissoes.png)

**Barra do topo:**

- **Encoder** (à esquerda): fica verde com "SINAL ON" quando alguma chave está recebendo vídeo do encoder, e cinza com "SEM SINAL" quando nenhuma está. Clique nele para abrir a tela de chaves.
- **Relógio** (à direita): mostra a hora oficial obtida pela internet. Embaixo aparece a fonte (por exemplo, a.st1.ntp.br) e quanto o relógio do computador está adiantado ou atrasado. Clique no relógio para sincronizar de novo.
- **Conta**: o nome e a foto do canal conectado.

**Menu lateral:**

| Item | Para que serve |
| --- | --- |
| + Nova transmissão | Cria e agenda uma transmissão |
| Transmissões | Lista as transmissões agendadas, ao vivo e encerradas |
| Calendário | Mostra as transmissões no mês e permite agendar clicando num dia |
| Chaves e sinal | Chaves de transmissão, sinal do encoder e dados para configurar o encoder |
| Rotinas | Transmissões que se repetem toda semana, criadas e colocadas no ar sozinhas |
| Agendamentos | O que o app vai iniciar ou encerrar sozinho, e o andamento de cada um |
| Log | Histórico de tudo o que o app fez |
| Configurações | Conta, iniciar com o Windows, hora oficial e credenciais |

**Tamanho da janela:** a janela se ajusta à tela ao abrir e pode ser redimensionada à vontade. Em janelas estreitas (menos de 1000 pixels), o menu lateral mostra só os ícones: passe o mouse sobre um ícone para ver o nome. O formulário de transmissão passa a ter uma coluna só, e os botões **Cancelar** e **Criar/Salvar** continuam fixos no rodapé.

**Janela e bandeja:** fechar a janela no X não fecha o app. Ele continua rodando como um ícone na bandeja, perto do relógio do Windows, para que os agendamentos aconteçam. Para abrir de novo, dê dois cliques no ícone. Para fechar de vez, clique com o botão direito no ícone e escolha **Sair (para o agendador)**.

## Chaves de transmissão e sinal do encoder

A chave de transmissão é o endereço para onde o encoder envia o vídeo. Cada transmissão agendada precisa estar ligada a uma chave, e a mesma chave pode ser usada em várias transmissões, uma de cada vez.

### Ver as chaves e o sinal

Abra **Chaves e sinal** no menu. O app detecta todas as chaves da sua conta e mostra um cartão para cada uma, com:

![Tela Chaves e sinal exibindo chaves RTMP, indicador SINAL ON/OFF, saúde do sinal e botões de copiar](images/05-chaves-sinal.png)

- **Sinal**: o indicador de sinal do encoder (veja a tabela abaixo).
- **Saúde**: a qualidade do sinal informada pelo YouTube (good, ok, bad) e avisos de configuração, como bitrate ou resolução fora do recomendado.
- **Servidor**, **Backup** e **Chave**: os dados para configurar o encoder. A chave fica escondida e só é buscada no YouTube quando você clica em **mostrar** ou **copiar**. Em chaves HLS ou DASH, o endereço do servidor contém a chave: ele também aparece mascarado, e o botão **copiar** dele copia o endereço completo, já com a chave.
- **Usada por**: as transmissões agendadas que usam essa chave.

| Indicador | Significado |
| --- | --- |
| SINAL ON (verde) | O encoder está enviando vídeo para esta chave |
| SINAL ON · instável (amarelo) | O vídeo está chegando, mas com problemas de qualidade |
| SINAL OFF (cinza) | Nenhum vídeo chegando nesta chave |
| ERRO NA CHAVE (amarelo) | O YouTube informou um erro na chave |

O app confere o sinal enquanto a janela está visível: a cada 20 segundos na tela **Chaves**, no editor de transmissão e quando uma live começa em até 5 minutos; no resto do tempo, a cada 60 segundos. Para conferir na hora, clique em **Detectar**. O YouTube pode levar alguns segundos para perceber que o encoder começou ou parou.

### Configurar o encoder

1. Em **Chaves e sinal**, clique em **copiar** ao lado de **Servidor**.
2. No encoder, cole o endereço no campo de servidor. No OBS, fica em **Configurações → Transmissão → Serviço: Personalizado**.
3. Volte ao app, clique em **copiar** ao lado de **Chave** e cole no campo de chave de transmissão do encoder.
4. Inicie a transmissão no encoder. Depois de alguns segundos, o cartão da chave deve mostrar **SINAL ON**.

Com o encoder enviando sinal, a transmissão ainda não está pública: ela só vai ao ar quando o app (ou você) inicia a transmissão no YouTube.

### Criar uma chave

Digite um nome no campo **Nome da nova chave** (por exemplo, "OBS Estúdio"), escolha o tipo e clique em **+ Criar chave**. Use **RTMP**, a menos que o seu encoder peça HLS ou DASH. Também dá para criar uma chave na hora de criar a transmissão.

### Apagar uma chave

Clique em **Apagar chave** no cartão e confirme. Encoders configurados com essa chave param de funcionar. Se a chave estiver recebendo sinal, o app pede uma confirmação a mais.

## Criar e agendar uma transmissão

Clique em **+ Nova transmissão** no menu, ou clique num dia do calendário. O formulário tem cinco partes; só o título e o horário de início são obrigatórios.

![Formulário Nova transmissão com mini calendário, horários, chave de transmissão, miniatura e opções do YouTube](images/03-nova-transmissao.png)

### 1. Título e descrição

O título aparece para o público no YouTube (até 100 caracteres). A descrição é opcional.

### 2. Quando

Dá para informar o horário de dois jeitos, e eles podem ser misturados:

- **Digitando**: preencha a data e a hora nos campos **Início**. Os botões de horário (08:00, 10:00 … 21:00) preenchem a hora com um clique.
- **Pelo calendário**: clique num dia no mini calendário ao lado. As setas ‹ e › trocam o mês. Os dias com um ponto vermelho já têm transmissão marcada.

O **Término previsto** é opcional. Para preencher rápido, use os botões de **Duração** (30 min, 1 h, 1h30, 2 h, 3 h, 4 h); **sem término** apaga o campo. Se você mudar o dia ou a hora de início, o término acompanha e a duração continua a mesma.

Embaixo dos campos aparece um resumo, por exemplo: "domingo, 14 de dezembro às 20:00 · duração 1h30 · começa em 22h 15min". Ele avisa se o horário estiver no passado.

### 3. Chave de transmissão

Escolha a chave para onde o encoder vai enviar o vídeo. Cada chave aparece com o indicador de sinal ao lado, e o app já sugere a que está com **SINAL ON**. Outras opções:

- **+ Criar uma chave nova para esta transmissão**: o app cria uma chave com o nome da transmissão.
- **Nenhuma (vincular depois)**: a transmissão fica sem chave. Ela não pode ir ao ar até você escolher uma em **Editar**.

**Detectar chaves e sinal** atualiza a lista.

### 4. Agendador

- **Colocar no ar automaticamente no horário de início**: o app inicia a transmissão sozinho no horário. Vem marcado.
- **Encerrar automaticamente no horário de término**: o app encerra a transmissão no término previsto. Exige o término preenchido.
- **Esperar o sinal do encoder por até (minutos)**: quanto tempo o app espera o encoder começar a enviar vídeo depois do horário de início. O padrão é 15 minutos.

### 5. Foto e configurações do YouTube (coluna da direita)

**Foto (miniatura):** arraste uma imagem para o quadro ou clique nele para escolher. Use JPG ou PNG, de preferência em 1280×720 (formato 16:9). Imagens maiores são reduzidas automaticamente. O YouTube só aceita miniatura personalizada de canais verificados (veja [Solução de problemas](#solução-de-problemas)).

| Opção | O que faz |
| --- | --- |
| Privacidade | **Pública**: todos veem. **Não listada**: só quem tem o link. **Privada**: só você. |
| Latência | Atraso entre o encoder e o público. **Normal** tem melhor qualidade; **Baixa** e **Ultrabaixa** ajudam a conversar com o chat. |
| Permitir DVR | O público pode voltar e rever trechos durante a transmissão. |
| Conteúdo para crianças | Marque se o conteúdo for feito para crianças (regra do YouTube; desativa o chat e outros recursos). |
| Auto-start do YouTube | O próprio YouTube coloca no ar assim que o encoder começa a enviar, mesmo antes do horário agendado. |
| Auto-stop do YouTube | O próprio YouTube encerra quando o encoder para de enviar. |

Para não ir ao ar antes da hora, deixe **Auto-start do YouTube** desmarcado e use o agendador do app.

**Playlists:** marque as playlists do canal em que a transmissão deve entrar. Ao editar, as caixas já vêm marcadas com as playlists em que ela está; desmarcar tira a transmissão da playlist. Para criar uma playlist, use o YouTube Studio e clique em **Atualizar** no app depois (ou reabra o formulário).

**Chat e personalização:** chat ao vivo, replay do chat, resumo e tradução do chat, modo lento, quem pode conversar (qualquer pessoa, inscritos, aprovados) e reações ao vivo **não fazem parte da API do YouTube**: nenhum app de terceiros consegue mudar essas opções. Ajuste-as no YouTube Studio; o botão **Studio** de cada transmissão (e **Abrir no YouTube Studio**, ao editar) abre a página certa.

### Salvar

Clique em **Criar transmissão**. A transmissão é criada no YouTube, a chave é vinculada, a foto é enviada e o início automático é agendado. Ela aparece em **Transmissões** e no **Calendário**.

## Usando o calendário

O **Calendário** mostra o mês inteiro com todas as transmissões do canal, cada uma com o horário e o título no seu dia. O dia de hoje fica marcado com um círculo vermelho.

![Calendário mensal com transmissões ao vivo, agendadas e encerradas](images/04-calendario.png)

- **Agendar**: clique num dia vazio (ou no + que aparece ao passar o mouse). O formulário de nova transmissão abre com esse dia já preenchido.
- **Editar**: clique numa transmissão para abrir o formulário de edição. Se ela já foi encerrada, abre a página dela no YouTube.
- **Navegar**: use ‹ e › para trocar o mês e **Hoje** para voltar ao mês atual. O botão **Atualizar** recarrega as transmissões do YouTube.

| Cor da transmissão | Significado |
| --- | --- |
| Azul | Agendada |
| Vermelho | Ao vivo |
| Cinza | Encerrada |

O ícone ⏰ antes do título indica que o app vai colocar essa transmissão no ar sozinho. Dias que já passaram não aceitam novos agendamentos.

## Gerenciar transmissões

A tela **Transmissões** lista cada transmissão num cartão com foto, status, horário, privacidade, chave, sinal do encoder e situação do agendamento. Os filtros no topo mostram **Agendadas**, **Ao vivo**, **Encerradas** ou **Todas**; **Atualizar** recarrega a lista do YouTube.

| Status | Significado |
| --- | --- |
| Pronta | Criada e com chave vinculada; pode ir ao ar |
| Incompleta | Sem chave vinculada; não pode ir ao ar |
| Em teste / Iniciando teste | Em pré-visualização, ainda não pública |
| Entrando no ar / AO VIVO | Indo ao ar ou já no ar |
| Encerrada | Já terminou |

**Ações de cada transmissão:**

| Botão | O que faz |
| --- | --- |
| Iniciar agora | Coloca no ar imediatamente. O app espera até 10 minutos pelo sinal do encoder. Antes de confirmar, avisa se a chave está sem sinal. |
| Encerrar | Termina a transmissão que está no ar. Não pode ser desfeito. |
| Editar | Abre o formulário com os dados atuais (veja abaixo). |
| Agendar / Reagendar | Define ou muda só o horário em que o app inicia e encerra, sem mudar os dados da transmissão. |
| YouTube | Abre a transmissão no navegador. |
| Studio | Abre a transmissão no YouTube Studio, onde ficam as opções de chat. |
| Lixeira | Exclui a transmissão do YouTube e cancela o agendamento. |

### Editar

O formulário de edição é o mesmo da criação. Você pode mudar o título, a descrição, os horários, a privacidade, a latência, as opções do YouTube, a chave e a foto. Clique em **Salvar alterações**.

- **Horário**: se o início automático estiver agendado, ele passa para o novo horário.
- **Chave**: escolher outra chave troca o vínculo no YouTube. "Nenhuma" desvincula.
- **Foto**: escolher uma imagem nova substitui a atual. O YouTube não permite apagar a miniatura, só trocar.
- **Playlists**: marcar põe na playlist; desmarcar tira dela.
- **Latência**: só pode ser mudada antes de a transmissão ir ao ar.

Transmissões encerradas não podem ser editadas.

## Como o início automático funciona

No horário de início, o app confere se o encoder está enviando sinal para a chave da transmissão e, só então, coloca a transmissão no ar. Essa é uma regra do YouTube: sem vídeo chegando, ele não permite ir ao ar.

```mermaid
flowchart LR
    A["Aguardando<br/><small>antes do horário</small>"] -- horário de início --> B["Iniciando<br/><small>confere a chave</small>"]
    B --> C{"Chave com<br/>SINAL ON?"}
    C -- sim --> D["No ar<br/><small>transmissão ao vivo</small>"]
    C -- não --> E["Aguardando sinal<br/><small>confere a cada 15 s</small>"]
    E -- dentro do prazo --> B
    E -- "prazo esgotado (padrão 15 min)" --> F["Falhou<br/><small>nada vai ao ar</small>"]
    D -- "no término, se marcado" --> G["Concluído<br/><small>transmissão encerrada</small>"]
    style D fill:#dbeafe,stroke:#2563eb,stroke-width:2px
    style F fill:#fee2e2,stroke:#dc2626,stroke-width:2px
```

Se o encoder começar a enviar dentro do prazo de espera, a transmissão vai ao ar na hora. Se o prazo acabar sem sinal, o agendamento fica como **Falhou** e a transmissão continua agendada no YouTube, sem ir ao ar.

Transmissões criadas pelo YouTube Studio passam antes por uma pré-visualização (status "Em teste"). O app faz essa etapa sozinho, e ela leva alguns segundos a mais.

### Tela Agendamentos

A tela **Agendamentos** lista tudo o que o app vai fazer ou já fez: a transmissão, o horário de início e de término, o tempo de espera, o estado e o detalhe do último passo (por exemplo, "Aguardando sinal do encoder na chave (status: inactive)"). A lista se atualiza a cada 10 segundos.

![Tela Agendamentos mostrando transmissões no ar, aguardando horário de início e concluídas](images/06-agendamentos.png)

Além dos estados do diagrama, existe **Cancelado**: o agendamento foi cancelado por você, substituído por um novo, ou a transmissão foi excluída. Para cancelar, clique em **Cancelar** na linha do agendamento; a transmissão no YouTube não muda.

Se você encerrar a transmissão fora do app (pelo YouTube Studio, por exemplo), o app percebe em até 5 minutos e marca o agendamento como **Concluído**.

## Rotinas: transmissões recorrentes

Use uma rotina quando a mesma transmissão se repete toda semana: um culto de domingo, uma live às terças e quintas, uma aula de segunda a sexta. Você configura uma vez e o app cria cada transmissão no YouTube, com o título certo, e coloca no ar no horário.

![Tela Rotinas com três rotinas: dias da semana, horário, chave, próxima transmissão com o título gerado, miniaturas, últimas datas criadas e os botões Recriar, Editar e Excluir](images/08-rotinas.png)

Cada rotina da lista mostra:

- os dias, o horário, a chave (com o sinal do encoder) e a privacidade;
- **Próxima:** a data da próxima transmissão e o título que ela vai ter;
- a antecedência, se encerra sozinha, o tempo de espera e, com o ícone de imagem, as miniaturas cadastradas ("todos os dias" e os dias que têm imagem própria);
- **Últimas:** as datas já criadas;
- à direita: a chave para **pausar ou ativar**, **Recriar**, **Editar** e a lixeira para **excluir**.

### Criar uma rotina

Clique em **Rotinas** no menu e depois em **+ Nova rotina**.

![Formulário de nova rotina com dias da semana, horários, modelo de título com marcadores, a pré-visualização das próximas transmissões e as miniaturas de todos os dias e da quarta-feira](images/09-nova-rotina.png)

1. **Nome da rotina**: só para você identificar a rotina no app (não vai para o YouTube).
2. **Dias da semana**: clique nos dias para marcar ou desmarcar. Os atalhos **Segunda a sexta**, **Fins de semana** e **Todos os dias** marcam vários de uma vez.
3. **Início** e **Término**: o horário de cada transmissão, no fuso do computador. Se o término for menor que o início (por exemplo, 23:00 a 01:00), a transmissão passa da meia-noite. O término é opcional, mas é necessário para encerrar automaticamente.
4. **Modelo do título** e **Modelo da descrição**: o texto de cada transmissão, com marcadores que o app troca pelos dados da data (veja a tabela abaixo). Clique num campo e depois num marcador para inseri-lo onde está o cursor.
5. **Próximas transmissões**: a pré-visualização mostra as cinco próximas datas e o título que cada uma vai ter. Confira antes de salvar.
6. **Miniaturas**: clique em **Todos os dias** para escolher a imagem usada em todas as transmissões da rotina. Para usar outra imagem num dia específico, clique no quadro daquele dia (aparece um quadro para cada dia marcado). A imagem do dia tem prioridade sobre a de todos os dias. O **X** no canto remove a imagem. Imagens grandes viram JPG 1280×720 com menos de 2 MB, e os dados da foto (como a localização do GPS) são apagados. As miniaturas só são enviadas ao YouTube se o canal for verificado ([youtube.com/verify](https://www.youtube.com/verify)).
7. **Chave de transmissão**: a chave em que o encoder vai enviar o sinal. Use uma chave reutilizável (todas as criadas pelo app são).
   **Playlists**: as playlists do canal em que cada transmissão da rotina vai entrar.
8. **Privacidade**, **Latência**, **DVR** e **Conteúdo para crianças**: as mesmas opções da transmissão avulsa, aplicadas a todas as transmissões da rotina.
9. **Criar no YouTube com antecedência de**: quanto tempo antes do início o app cria a transmissão no YouTube (de 1 hora a 7 dias). Com 1 dia, a transmissão de domingo aparece no YouTube no sábado, e o público já pode ver o aviso "programada".
10. **Esperar sinal do encoder por até**: o mesmo tempo de espera do início automático.
11. **Próximo número do marcador {n}**: o número que a próxima transmissão vai receber. Se a sua live já está no episódio 42, coloque 43.
12. **Encerrar automaticamente no horário de término**: encerra cada transmissão sozinho no término.
13. **Rotina ativa**: desmarque para salvar a rotina sem começar a usá-la.
14. **Aplicar as mudanças às transmissões que esta rotina já criou** (só ao editar; vem marcada): veja [Pausar, recriar, editar e excluir](#pausar-recriar-editar-e-excluir).

Clique em **Salvar rotina**. O app espera alguns segundos (para as miniaturas chegarem) e, em até um minuto, as transmissões que estiverem dentro da antecedência aparecem em **Transmissões** e em **Agendamentos**.

### Marcadores do título e da descrição

| Marcador | Vira | Exemplo |
| --- | --- | --- |
| `{data}` | Data da transmissão | 16/12/2026 |
| `{hora}` | Hora de início | 19:30 |
| `{fim}` | Hora de término | 21:00 |
| `{dia_semana}` | Dia da semana por extenso | quarta-feira |
| `{dia}` | Dia, com dois dígitos | 16 |
| `{mes}` | Mês, com dois dígitos | 12 |
| `{mes_nome}` | Nome do mês | dezembro |
| `{ano}` | Ano | 2026 |
| `{n}` | Número sequencial, que aumenta a cada transmissão criada | 12 |

Exemplo: o modelo `Culto de Quarta #{n} · {data} às {hora}` gera "Culto de Quarta #12 · 16/12/2026 às 19:30", depois "Culto de Quarta #13 · 23/12/2026 às 19:30", e assim por diante.

Os marcadores também funcionam em inglês (`{date}`, `{time}`, `{end}`, `{weekday}`, `{day}`, `{month}`, `{month_name}`, `{year}`) e em espanhol (`{fecha}`, `{fin}`, `{nombre_mes}`, `{año}`), em qualquer idioma do app. Os nomes de dias e meses saem no idioma escolhido em Configurações. Um texto entre chaves que não seja marcador fica como está. O YouTube não aceita os sinais `<` e `>`; o app os troca por `‹` e `›`. Títulos com mais de 100 caracteres são cortados.

### Pausar, recriar, editar e excluir

- **Pausar** (chave à direita da rotina): a rotina para de criar transmissões, e o início automático das transmissões que ela já criou é cancelado. As transmissões continuam no YouTube. Ao **reativar**, o início automático das transmissões futuras volta.
- **Editar**: as mudanças valem para as próximas transmissões que a rotina criar. Com **Aplicar as mudanças às transmissões que esta rotina já criou** marcada (padrão), as transmissões futuras que já existem no YouTube também são atualizadas, **sem excluir nada**: título e descrição (gerados de novo, mantendo o número `{n}` de cada uma), horário, privacidade, latência, DVR, conteúdo para crianças, chave, miniatura (se você trocou alguma), playlists e o início/encerramento automático. Cuidados:
  - transmissões que começam nos próximos 2 minutos ou que já estão entrando no ar não mudam;
  - se você tirou um dia da semana da rotina, a transmissão já criada para aquele dia fica como está (o app avisa); exclua-a em **Transmissões**, se quiser;
  - mudar o horário move a transmissão já criada para o novo horário do mesmo dia: nunca aparece uma segunda transmissão na mesma data;
  - cada transmissão atualizada gasta cerca de 51 unidades de cota (mais 50 para trocar a chave e 50 para reenviar a miniatura).
  Desmarque a opção se quiser mudar só as próximas.
- **Excluir**: apaga a rotina e cancela o início automático das transmissões que ela criou. As transmissões continuam no YouTube; exclua-as em **Transmissões**, se quiser.
- **Pular uma data** (feriado, por exemplo): exclua a transmissão daquela data em **Transmissões**. A rotina não cria de novo a mesma data sozinha, nem ao pausar e reativar.
- **Recriar**: se você excluiu transmissões da rotina (no app ou no YouTube Studio) e quer de volta, clique em **Recriar**. O app confere no YouTube quais transmissões futuras da rotina não existem mais e cria essas datas de novo, em até um minuto. As que ainda existem não mudam, então nada é duplicado.
- **Trocar a miniatura da rotina** vale para as próximas transmissões e, com a opção de aplicar marcada, também para as que já foram criadas. Para mudar a foto de uma só transmissão, use **Transmissões → Editar**.

### Como a rotina trabalha

A cada minuto o app confere as rotinas ativas. Quando a próxima data entra na antecedência, ele cria a transmissão no YouTube, vincula a chave, envia a miniatura do dia (ou a de todos os dias), põe nas playlists e cria o agendamento de início automático. Se o YouTube recusar a miniatura, a transmissão é criada mesmo assim, e o app tenta enviar a miniatura de novo depois de 3 e de 15 minutos (logo depois de criada, a transmissão às vezes ainda não aceita miniatura). Se ainda assim não der, o aviso com a resposta do YouTube fica na rotina; envie a foto em **Transmissões → Editar**. A partir daí, tudo segue como em [Como o início automático funciona](#como-o-início-automático-funciona).

Na lista de rotinas, **Últimas** mostra as datas já criadas: verde quando deu certo, vermelho quando falhou (passe o mouse para ver o motivo). Se o YouTube recusar a criação, o erro aparece em vermelho na rotina e no **Log**, e o app tenta de novo depois de 10 minutos, depois de 20, 40, e assim por diante, até 6 horas. Editar ou reativar a rotina faz o app tentar na hora.

Cuidados:

- O app precisa estar aberto (pode ser só na bandeja) para criar as transmissões. Se ficar fechado, as datas que passaram nesse tempo são puladas; ele não cria transmissões no passado.
- Cada data é registrada antes de o app pedir a criação ao YouTube, então a mesma data nunca vira duas transmissões. Se o app ou a internet cair bem no meio do pedido, a data fica como **falhou** com o aviso "confira no YouTube": veja em **Transmissões** se ela foi criada e, se não foi, crie-a à mão.
- Cada transmissão criada por rotina gasta cerca de 100 unidades da cota diária da API, ou 150 com miniatura (veja [Limites e boas práticas](#limites-e-boas-práticas)).

## Configurações

![Tela Configurações com conta conectada, inicialização automática, hora oficial NTP, credenciais e informações do app](images/07-configuracoes.png)

| Opção | O que faz |
| --- | --- |
| Conta do YouTube | Mostra o canal conectado. **Desconectar** remove o login do computador, cancela a autorização no Google e apaga os agendamentos, as rotinas e o log salvos no computador. As transmissões no YouTube não são afetadas. |
| Idioma | Troca o idioma do app entre português (Brasil), inglês e espanhol. A tela recarrega na hora. Na primeira vez, o app usa o idioma escolhido no instalador ou, se não houver, o do Windows. |
| Iniciar com o Windows | Liga ou desliga a abertura automática do app, minimizado na bandeja, quando o computador liga. Recomendado: ligado. |
| Hora oficial | Mostra a fonte da hora, quanto o relógio do computador está adiantado ou atrasado e a última sincronização. **Sincronizar agora** busca a hora de novo. |
| Credenciais do Google Cloud | Mostra onde está o arquivo de credencial. **Importar outro arquivo** troca a credencial (por exemplo, ao mudar de projeto no Google Cloud). |
| Sobre | Versão do app, pasta onde ficam os dados, licença e links para os Termos de Serviço do YouTube, os Termos de Uso do app e as políticas de privacidade. |

A hora oficial vem do NTP.br, o serviço que distribui a Hora Legal Brasileira. Se ele não responder, o app usa servidores do Google e outras fontes. O app sincroniza ao abrir e depois a cada 30 minutos. Para não ser enganado por um servidor de hora falso na rede (por exemplo, num Wi-Fi público), o app confere a hora também com um site seguro (HTTPS): se as duas discordarem, vale a do site seguro. Os horários são mostrados no fuso horário configurado no Windows.

## Solução de problemas

| Problema | Causa provável | O que fazer |
| --- | --- | --- |
| Agendamento "Falhou: tempo de espera esgotado" | O encoder não enviou sinal até o fim da espera | Ligue o encoder antes do horário e confira se a chave mostra SINAL ON. Aumente a espera se precisar. |
| "Nenhuma chave de transmissão vinculada" | A transmissão está sem chave | Em **Editar**, escolha uma chave e salve. |
| A chave fica em SINAL OFF com o encoder ligado | Servidor ou chave errados no encoder, ou encoder ligado em outra chave | Copie de novo o servidor e a chave em **Chaves e sinal** e cole no encoder. Clique em **Detectar**. |
| A transmissão foi ao ar antes da hora | **Auto-start do YouTube** está ligado | Em **Editar**, desmarque Auto-start do YouTube. |
| "O YouTube recusou a miniatura" | O canal não é verificado | Verifique o canal em [youtube.com/verify](https://www.youtube.com/verify) e envie a foto de novo em **Editar**. |
| O app pede para conectar a conta de novo a cada 7 dias | A credencial do Google Cloud está em modo de teste | Veja "Login expira em 7 dias" em [Limites e boas práticas](#limites-e-boas-práticas). |
| Erro "The user is not enabled for live streaming" | O canal não tem a transmissão ao vivo ativada | No YouTube Studio, ative a transmissão ao vivo e aguarde até 24 horas. |
| Erro de cota ("quota exceeded") | O limite diário da API acabou | Aguarde a renovação, à meia-noite do horário do Pacífico (EUA). Veja [Limites e boas práticas](#limites-e-boas-práticas). |
| "Sem hora oficial — usando relógio do PC" | A internet ou o firewall bloqueia a consulta de hora | Confira a conexão e clique no relógio para tentar de novo. Enquanto isso, o app usa o relógio do Windows. |
| A rotina não criou a transmissão | O app estava fechado, a rotina está pausada, ou o YouTube recusou (veja o aviso vermelho na rotina) | Confira se a rotina está ativa e se o app fica aberto na bandeja. Leia o erro na rotina ou no **Log**. Depois de corrigir, edite e salve a rotina para tentar na hora. |
| Excluí as transmissões da rotina e ela não criou de novo | De propósito: excluir uma transmissão pula aquela data | Clique em **Recriar** na rotina. |
| A miniatura aparecia em branco na lista, mas estava certa no YouTube | Versões até 1.3.0 não exibiam miniaturas personalizadas (endereço com `?v=`) | Corrigido na 1.4.0. |
| Não acho as opções de chat (replay, modo lento, só inscritos) | A API do YouTube não oferece essas opções | Ajuste no YouTube Studio pelo botão **Studio** da transmissão. |
| "Não foi possível pôr na playlist" | Playlist excluída no YouTube ou sem permissão | Atualize a lista de playlists (reabra o formulário) e escolha de novo. |
| "Miniatura não enviada. YouTube: The thumbnail can't be set for the specified video" | O YouTube não liberou miniaturas personalizadas para o canal conectado, ou ainda não aceitava a miniatura logo depois de criar a transmissão | Teste trocar a foto em **Transmissões → Editar**. Se der o mesmo erro, abra [youtube.com/verify](https://www.youtube.com/verify) com o **mesmo canal** conectado ao app (contas com vários canais podem estar em outro) e confira se as miniaturas personalizadas estão liberadas. |
| Uma data da rotina aparece como falhou com "confira no YouTube" | O app ou a internet caiu no meio da criação | Veja em **Transmissões** se ela existe. Se não existir, crie-a à mão; a rotina segue normalmente nas próximas datas. |
| Fechei a janela e o app sumiu | Ele continua na bandeja | Dê dois cliques no ícone perto do relógio do Windows (pode estar escondido na seta ^). |

Para investigar outros problemas, abra o **Log** no menu: ele registra cada passo do agendador, com a mensagem de erro do YouTube quando houver. Um registro mais técnico fica em `stream-scheduler.log`, na pasta de dados (veja [Desinstalação e dados](#desinstalação-e-dados)).

## Limites e boas práticas

**Boas práticas:**

- Deixe o app aberto (pode ser só na bandeja) e o computador ligado e sem hibernação no horário das transmissões. Com o app fechado, nada é iniciado.
- Mantenha **Iniciar com o Windows** ligado.
- Ligue o encoder de 5 a 10 minutos antes do horário e confira o **SINAL ON** na chave certa.
- Faça um teste com uma transmissão **Privada** antes da primeira transmissão pública.
- Use uma chave por encoder. Duas transmissões no mesmo horário precisam de chaves diferentes.

**Cota diária da API:** o Google dá 10.000 unidades por dia para cada projeto. O uso normal fica bem abaixo disso:

| Ação | Custo |
| --- | --- |
| Listar transmissões ou chaves, conferir o sinal | 1 unidade |
| Criar, editar, excluir, vincular chave, iniciar ou encerrar | 50 unidades |
| Enviar foto | 50 unidades |
| Transmissão criada por uma rotina (criar + vincular chave) | cerca de 100 unidades (150 com miniatura) |
| Pôr uma transmissão numa playlist (conferir + adicionar) | 51 unidades |
| Atualizar uma transmissão já criada ao editar a rotina | cerca de 51 unidades (mais 50 por chave trocada e 50 por miniatura) |

O monitor de sinal gasta 1 unidade por consulta, só com a janela visível: a cada 60 segundos normalmente e a cada 20 segundos na tela **Chaves**, no editor ou quando uma live está para começar. Enquanto espera o encoder no horário de início, o agendador gasta 2 unidades a cada 15 segundos. Se a cota acabar, ela renova à meia-noite do horário do Pacífico (EUA). Conferir as rotinas não gasta cota: só a criação de cada transmissão. Para não esgotar a cota, o app cria no máximo 5 transmissões por minuto e, se o YouTube avisar que a cota acabou, pausa as rotinas por 1 hora. Você pode ter até 50 rotinas.

**Login expira em 7 dias:** enquanto a credencial estiver em modo de teste no Google Cloud, o Google desconecta a conta a cada 7 dias e os agendamentos param. Para evitar, publique o app: no Google Cloud, abra **APIs e serviços → Tela de consentimento OAuth** e clique em **Publicar app**. Como só você usa a credencial, não é preciso passar pela verificação do Google; o aviso "app não verificado" continua aparecendo no login.

## Desinstalação e dados

Os dados do app ficam na pasta `%LOCALAPPDATA%\StreamScheduler` (cole esse endereço na barra do Explorador de Arquivos para abrir):

| Arquivo | Conteúdo |
| --- | --- |
| `client_secret.json` | A credencial do Google Cloud |
| `token.bin` | O login da sua conta do YouTube, cifrado com a proteção do Windows (só o seu usuário, neste computador, consegue abrir) |
| `scheduler.db` | Agendamentos, rotinas (com as miniaturas delas) e log. Agendamentos encerrados, o histórico das rotinas e eventos com mais de 30 dias são apagados automaticamente |
| `instance.json` | Dados da execução atual do app (porta e chave de acesso temporária) |
| `stream-scheduler.log` | Registro técnico, para diagnóstico |

As transmissões e as chaves ficam no YouTube, não no computador. Apagar a pasta ou desinstalar o app não apaga nada no YouTube.

**Para desinstalar:**

1. Clique com o botão direito no ícone da bandeja e escolha **Sair (para o agendador)**.
2. Abra **Configurações do Windows → Aplicativos → Aplicativos instalados**, procure **Stream Scheduler** e clique em **Desinstalar**.
3. No fim, o desinstalador pergunta se deve apagar também os dados (login, agendamentos e log). Responda **Não** se pretende reinstalar e manter a configuração.

Para usar o app em outro computador, instale e faça a primeira configuração de novo, usando o mesmo arquivo de credencial. Não deixe dois computadores com agendamentos para a mesma transmissão.

## Privacidade, termos e licença

- **Sem telemetria.** O app não envia nada ao desenvolvedor. Ele só se comunica com o Google (login e API do YouTube) e com servidores de hora (NTP.br, Google, pool.ntp.org e, por HTTPS, Google e Cloudflare). Detalhes em [PRIVACY.md](../PRIVACY.md).
- **Termos.** Ao instalar ou usar o app, você concorda com os [Termos de Uso](../TERMS.md), mostrados também no instalador. Ao conectar sua conta, você concorda com os [Termos de Serviço do YouTube](https://www.youtube.com/t/terms). O acesso aos dados segue a [Política de Privacidade do Google](https://policies.google.com/privacy).
- **Quem responde pelos dados.** Você (ou a organização em nome da qual usa o app) é o controlador dos dados tratados no app, nos termos da LGPD: nomes em títulos e descrições, imagens das miniaturas e o log. Os dados enviados ao YouTube ficam sob a responsabilidade do Google, conforme os termos e a política de privacidade dele. Os mantenedores do app não recebem dados.
- **Revogar o acesso.** Use **Configurações → Desconectar**, ou remova o app em <https://myaccount.google.com/permissions>.
- **Apagar seus dados.** Apague a pasta `%LOCALAPPDATA%\StreamScheduler` ou responda **Sim** à pergunta do desinstalador (veja [Desinstalação e dados](#desinstalação-e-dados)).
- **Licença.** O Stream Scheduler é software livre sob a [GNU GPL v3](../LICENSE). O app não é afiliado, patrocinado nem endossado pelo YouTube ou pelo Google.
