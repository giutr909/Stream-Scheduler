// Stream Scheduler: interface translations.
//
// The Portuguese (pt-BR) text is the key itself (gettext style): t("Texto")
// returns the translation for the active language, or the original text when
// there is none. Placeholders use {name} and are filled from the `vars` object.
// The server picks the language (GET /api/app → language). To change it, use
// PUT /api/app/language; the page reloads.
"use strict";

let LANG = "pt-BR";
let LOCALE = "pt-BR";

// [pt-BR] → [en, es]
const I18N = {
  // ---- static HTML (index.html) ----
  "Sinal do encoder nas chaves de transmissão (clique para ver as chaves)": ["Encoder signal on the stream keys (click to see the keys)", "Señal del codificador en las claves de transmisión (haz clic para ver las claves)"],
  "Encoder: verificando…": ["Encoder: checking…", "Codificador: verificando…"],
  "Hora oficial obtida pela internet. Clique para sincronizar.": ["Official time fetched from the internet. Click to sync.", "Hora oficial obtenida de internet. Haz clic para sincronizar."],
  "Nova transmissão": ["New broadcast", "Nueva transmisión"],
  "Transmissões": ["Broadcasts", "Transmisiones"],
  "Calendário": ["Calendar", "Calendario"],
  "Chaves e sinal": ["Keys & signal", "Claves y señal"],
  "Agendamentos": ["Schedules", "Programaciones"],
  "Log": ["Log", "Registro"],
  "Configurações": ["Settings", "Configuración"],
  "Agendadas": ["Scheduled", "Programadas"],
  "Ao vivo": ["Live", "En vivo"],
  "Encerradas": ["Ended", "Finalizadas"],
  "Todas": ["All", "Todas"],
  "Atualizar": ["Refresh", "Actualizar"],
  "Hoje": ["Today", "Hoy"],
  "Clique em um dia para agendar · clique numa transmissão para editar": ["Click a day to schedule · click a broadcast to edit", "Haz clic en un día para programar · haz clic en una transmisión para editarla"],
  "Título *": ["Title *", "Título *"],
  "Ex.: Culto de domingo — ao vivo": ["E.g.: Sunday service — live", "Ej.: Culto del domingo — en vivo"],
  "Descrição": ["Description", "Descripción"],
  "Quando": ["When", "Cuándo"],
  "Início * (digite ou escolha no calendário)": ["Start * (type it or pick it on the calendar)", "Inicio * (escríbelo o elígelo en el calendario)"],
  "Término previsto": ["Expected end", "Fin previsto"],
  "Duração:": ["Duration:", "Duración:"],
  "Chave de transmissão": ["Stream key", "Clave de transmisión"],
  "— onde o encoder envia o sinal": ["— where the encoder sends the signal", "— donde el codificador envía la señal"],
  "Detectar chaves e sinal": ["Detect keys and signal", "Detectar claves y señal"],
  "Agendador": ["Scheduler", "Programador"],
  "Colocar no ar automaticamente no horário de início": ["Go live automatically at the start time", "Salir al aire automáticamente a la hora de inicio"],
  "Encerrar automaticamente no horário de término": ["End automatically at the end time", "Finalizar automáticamente a la hora de fin"],
  "Esperar o sinal do encoder por até (minutos)": ["Wait for the encoder signal for up to (minutes)", "Esperar la señal del codificador hasta (minutos)"],
  "Foto (miniatura)": ["Picture (thumbnail)", "Imagen (miniatura)"],
  "Arraste uma imagem aqui": ["Drag an image here", "Arrastra una imagen aquí"],
  "ou clique para escolher": ["or click to choose", "o haz clic para elegir"],
  "JPG ou PNG · 1280×720 ideal": ["JPG or PNG · 1280×720 ideal", "JPG o PNG · 1280×720 ideal"],
  "Remover": ["Remove", "Quitar"],
  "Imagens grandes são redimensionadas automaticamente. O canal precisa ser verificado no YouTube para usar miniaturas personalizadas.": ["Large images are resized automatically. The channel must be verified on YouTube to use custom thumbnails.", "Las imágenes grandes se redimensionan automáticamente. El canal debe estar verificado en YouTube para usar miniaturas personalizadas."],
  "Configurações do YouTube": ["YouTube settings", "Configuración de YouTube"],
  "Privacidade": ["Privacy", "Privacidad"],
  "Privada": ["Private", "Privada"],
  "Não listada": ["Unlisted", "No listada"],
  "Pública": ["Public", "Pública"],
  "Latência": ["Latency", "Latencia"],
  "Normal": ["Normal", "Normal"],
  "Baixa": ["Low", "Baja"],
  "Ultrabaixa": ["Ultra-low", "Ultrabaja"],
  "Permitir DVR (voltar a transmissão)": ["Allow DVR (rewind the broadcast)", "Permitir DVR (retroceder la transmisión)"],
  "Conteúdo para crianças": ["Made for kids", "Contenido para niños"],
  "Auto-start do YouTube": ["YouTube auto-start", "Inicio automático de YouTube"],
  "Auto-stop do YouTube": ["YouTube auto-stop", "Parada automática de YouTube"],
  "Auto-start: o YouTube vai ao ar assim que o encoder conectar, mesmo antes do horário. Auto-stop: encerra quando o encoder parar.": ["Auto-start: YouTube goes live as soon as the encoder connects, even before the start time. Auto-stop: ends when the encoder stops.", "Inicio automático: YouTube sale al aire en cuanto el codificador se conecta, incluso antes de la hora. Parada automática: finaliza cuando el codificador se detiene."],
  "Cancelar": ["Cancel", "Cancelar"],
  "Criar transmissão": ["Create broadcast", "Crear transmisión"],
  "Chaves e sinal do encoder": ["Keys and encoder signal", "Claves y señal del codificador"],
  "Detectar": ["Detect", "Detectar"],
  "Nome da nova chave": ["New key name", "Nombre de la nueva clave"],
  "Criar chave": ["Create key", "Crear clave"],
  "Atualiza sozinho a cada 10 s.": ["Refreshes by itself every 10 s.", "Se actualiza solo cada 10 s."],
  "Agendar início automático": ["Schedule automatic start", "Programar inicio automático"],
  "Iniciar em": ["Start at", "Iniciar el"],
  "Término": ["End", "Fin"],
  "Encerrar automaticamente no término": ["End automatically at the end time", "Finalizar automáticamente al terminar"],
  "Esperar sinal do encoder por até (min)": ["Wait for the encoder signal for up to (min)", "Esperar la señal del codificador hasta (min)"],
  "Agendar": ["Schedule", "Programar"],

  // ---- app.js ----
  "Sessão inválida. Feche e abra o Stream Scheduler novamente.": ["Invalid session. Close and reopen Stream Scheduler.", "Sesión no válida. Cierra y vuelve a abrir Stream Scheduler."],
  "Conta conectada": ["Account connected", "Cuenta conectada"],
  "Não conectado": ["Not connected", "No conectado"],
  "Ao conectar sua conta você concorda com os {ytTerms} e com os {terms}. O acesso aos dados segue a {googlePrivacy} e a {privacy}. Você é responsável pelos dados que trata com o app; os dados enviados ao YouTube ficam sob a responsabilidade do Google. Você pode revogar o acesso a qualquer momento em Configurações → Desconectar ou em {perms}.": [
    "By connecting your account you agree to the {ytTerms} and the {terms}. Data access follows the {googlePrivacy} and the {privacy}. You are responsible for the data you handle with the app; data sent to YouTube is Google's responsibility. You can revoke access at any time in Settings → Disconnect or at {perms}.",
    "Al conectar tu cuenta aceptas los {ytTerms} y los {terms}. El acceso a los datos sigue la {googlePrivacy} y la {privacy}. Eres responsable de los datos que tratas con la app; los datos enviados a YouTube quedan bajo la responsabilidad de Google. Puedes revocar el acceso en cualquier momento en Configuración → Desconectar o en {perms}."],
  "Termos de Serviço do YouTube": ["YouTube Terms of Service", "Términos del Servicio de YouTube"],
  "Termos de Uso do Stream Scheduler": ["Stream Scheduler Terms of Use", "Términos de Uso de Stream Scheduler"],
  "Política de Privacidade do Google": ["Google Privacy Policy", "Política de Privacidad de Google"],
  "Política de Privacidade do Stream Scheduler": ["Stream Scheduler Privacy Policy", "Política de Privacidad de Stream Scheduler"],
  "Bem-vindo! Vamos conectar ao YouTube": ["Welcome! Let's connect to YouTube", "¡Bienvenido! Vamos a conectar con YouTube"],
  "O app usa a API oficial do YouTube. Na primeira vez é preciso criar uma credencial gratuita no Google Cloud (5 minutos):": ["The app uses the official YouTube API. The first time, you need to create a free credential in Google Cloud (5 minutes):", "La app usa la API oficial de YouTube. La primera vez hay que crear una credencial gratuita en Google Cloud (5 minutos):"],
  "Acesse <b>console.cloud.google.com</b> e crie um projeto.": ["Go to <b>console.cloud.google.com</b> and create a project.", "Entra en <b>console.cloud.google.com</b> y crea un proyecto."],
  "<b>APIs e serviços → Biblioteca</b> → ative a <b>YouTube Data API v3</b>.": ["<b>APIs & Services → Library</b> → enable the <b>YouTube Data API v3</b>.", "<b>APIs y servicios → Biblioteca</b> → habilita la <b>YouTube Data API v3</b>."],
  "<b>Tela de consentimento OAuth</b> → tipo <b>Externo</b> → adicione seu e-mail em <b>Usuários de teste</b>.": ["<b>OAuth consent screen</b> → type <b>External</b> → add your e-mail under <b>Test users</b>.", "<b>Pantalla de consentimiento de OAuth</b> → tipo <b>Externo</b> → agrega tu correo en <b>Usuarios de prueba</b>."],
  "<b>Credenciais → Criar credenciais → ID do cliente OAuth</b> → tipo <b>App para computador</b>.": ["<b>Credentials → Create credentials → OAuth client ID</b> → type <b>Desktop app</b>.", "<b>Credenciales → Crear credenciales → ID de cliente de OAuth</b> → tipo <b>App de escritorio</b>."],
  "Clique em <b>Fazer download do JSON</b> e importe o arquivo abaixo.": ["Click <b>Download JSON</b> and import the file below.", "Haz clic en <b>Descargar JSON</b> e importa el archivo abajo."],
  "Arraste o arquivo <b>client_secret….json</b> aqui ou clique para escolher": ["Drag the <b>client_secret….json</b> file here or click to choose", "Arrastra el archivo <b>client_secret….json</b> aquí o haz clic para elegir"],
  "Conectando…": ["Connecting…", "Conectando…"],
  "Conclua o login na janela do navegador que foi aberta e autorize o acesso ao YouTube. Esta tela atualiza sozinha.": ["Finish signing in in the browser window that opened and authorize access to YouTube. This screen updates by itself.", "Completa el inicio de sesión en la ventana del navegador que se abrió y autoriza el acceso a YouTube. Esta pantalla se actualiza sola."],
  "Conectar conta do YouTube": ["Connect YouTube account", "Conectar cuenta de YouTube"],
  "Credenciais importadas. Agora faça login com a conta Google dona do canal. O navegador vai abrir para você autorizar o acesso.": ["Credentials imported. Now sign in with the Google account that owns the channel. The browser will open so you can authorize access.", "Credenciales importadas. Ahora inicia sesión con la cuenta de Google dueña del canal. El navegador se abrirá para que autorices el acceso."],
  "Trocar arquivo de credenciais": ["Replace credentials file", "Cambiar archivo de credenciales"],
  "Credenciais importadas": ["Credentials imported", "Credenciales importadas"],
  "Desconectar a conta do YouTube?\n\nO acesso será revogado no Google e os agendamentos, as rotinas e o log salvos neste computador serão apagados. As transmissões no YouTube não são afetadas.": [
    "Disconnect the YouTube account?\n\nAccess will be revoked at Google, and the schedules, routines and log saved on this computer will be deleted. Broadcasts on YouTube are not affected.",
    "¿Desconectar la cuenta de YouTube?\n\nEl acceso se revocará en Google y se borrarán las programaciones, las rutinas y el registro guardados en este equipo. Las transmisiones en YouTube no se ven afectadas."],
  "Conta desconectada": ["Account disconnected", "Cuenta desconectada"],
  "chave não encontrada": ["key not found", "clave no encontrada"],
  "SINAL ON · instável": ["SIGNAL ON · unstable", "SEÑAL ON · inestable"],
  "SINAL ON": ["SIGNAL ON", "SEÑAL ON"],
  "ERRO NA CHAVE": ["KEY ERROR", "ERROR EN LA CLAVE"],
  "SINAL OFF": ["SIGNAL OFF", "SEÑAL OFF"],
  "sem chave": ["no key", "sin clave"],
  "{n} chave(s) detectada(s)": ["{n} key(s) detected", "{n} clave(s) detectada(s)"],
  "Encoder: SEM SINAL": ["Encoder: NO SIGNAL", "Codificador: SIN SEÑAL"],
  "Encoder: SINAL ON · {name}": ["Encoder: SIGNAL ON · {name}", "Codificador: SEÑAL ON · {name}"],
  "Encoder: SINAL ON em {n} chaves": ["Encoder: SIGNAL ON on {n} keys", "Codificador: SEÑAL ON en {n} claves"],
  "Carregando…": ["Loading…", "Cargando…"],
  "Nenhuma transmissão aqui.": ["No broadcasts here.", "No hay transmisiones aquí."],
  "chave vinculada": ["linked key", "clave vinculada"],
  "nenhuma chave": ["no key", "ninguna clave"],
  "Sem início automático": ["No automatic start", "Sin inicio automático"],
  "auto-start do YouTube ativo": ["YouTube auto-start on", "inicio automático de YouTube activo"],
  "Iniciar agora": ["Start now", "Iniciar ahora"],
  "Encerrar": ["End", "Finalizar"],
  "Editar": ["Edit", "Editar"],
  "Reagendar": ["Reschedule", "Reprogramar"],
  "Excluir": ["Delete", "Eliminar"],
  "Vincule uma chave de transmissão antes (Editar).": ["Link a stream key first (Edit).", "Vincula una clave de transmisión primero (Editar)."],
  "O encoder está enviando sinal.": ["The encoder is sending a signal.", "El codificador está enviando señal."],
  "ATENÇÃO: a chave está SEM SINAL. Ligue o encoder; o agendador espera até 10 min.": ["WARNING: the key has NO SIGNAL. Turn on the encoder; the scheduler waits up to 10 min.", "ATENCIÓN: la clave está SIN SEÑAL. Enciende el codificador; el programador espera hasta 10 min."],
  'Colocar "{title}" no ar agora?': ['Put "{title}" live now?', '¿Poner "{title}" al aire ahora?'],
  "Início solicitado — acompanhe em Agendamentos": ["Start requested — follow it in Schedules", "Inicio solicitado — síguelo en Programaciones"],
  'Encerrar "{title}"? Isso não pode ser desfeito.': ['End "{title}"? This cannot be undone.', '¿Finalizar "{title}"? Esto no se puede deshacer.'],
  "Transmissão encerrada": ["Broadcast ended", "Transmisión finalizada"],
  'Excluir "{title}" do YouTube?': ['Delete "{title}" from YouTube?', '¿Eliminar "{title}" de YouTube?'],
  "Transmissão excluída": ["Broadcast deleted", "Transmisión eliminada"],
  "Agendamento salvo": ["Schedule saved", "Programación guardada"],
  "Não é possível agendar em uma data passada": ["You can't schedule on a past date", "No se puede programar en una fecha pasada"],
  "Editar transmissão": ["Edit broadcast", "Editar transmisión"],
  "Salvar alterações": ["Save changes", "Guardar cambios"],
  "Agendador:": ["Scheduler:", "Programador:"],
  "Data no passado": ["Date in the past", "Fecha en el pasado"],
  "sem término": ["no end", "sin fin"],
  "duração {d}": ["duration {d}", "duración {d}"],
  "término antes do início": ["end before start", "fin antes del inicio"],
  "horário no passado": ["time in the past", "hora en el pasado"],
  "começa em {x}": ["starts in {x}", "empieza en {x}"],
  "Criar uma chave nova para esta transmissão": ["Create a new key for this broadcast", "Crear una clave nueva para esta transmisión"],
  "Nenhuma (vincular depois)": ["None (link later)", "Ninguna (vincular después)"],
  "Detectando chaves…": ["Detecting keys…", "Detectando claves…"],
  "Escolha um arquivo de imagem (JPG ou PNG)": ["Choose an image file (JPG or PNG)", "Elige un archivo de imagen (JPG o PNG)"],
  "Imagem muito grande (máx. 25 MB)": ["Image too large (max. 25 MB)", "Imagen demasiado grande (máx. 25 MB)"],
  "Seleção desfeita. (O YouTube não permite remover a miniatura, só substituir.)": ["Selection cleared. (YouTube doesn't allow removing a thumbnail, only replacing it.)", "Selección deshecha. (YouTube no permite quitar la miniatura, solo reemplazarla.)"],
  "Foto enviada": ["Picture uploaded", "Imagen enviada"],
  "Foto não enviada: {error}": ["Picture not uploaded: {error}", "Imagen no enviada: {error}"],
  "Informe data e hora de início": ["Enter the start date and time", "Indica la fecha y hora de inicio"],
  "Preencha data e hora do término (ou limpe os dois)": ["Fill in the end date and time (or clear both)", "Completa la fecha y hora de fin (o borra ambas)"],
  "O término deve ser depois do início": ["The end must be after the start", "El fin debe ser posterior al inicio"],
  "Para encerrar automaticamente, defina o término": ["To end automatically, set the end time", "Para finalizar automáticamente, define el fin"],
  "O horário de início já passou (pela hora oficial)": ["The start time has already passed (by the official time)", "La hora de inicio ya pasó (según la hora oficial)"],
  "Transmissão criada": ["Broadcast created", "Transmisión creada"],
  "Transmissão atualizada": ["Broadcast updated", "Transmisión actualizada"],
  "verificado às {time} · atualiza a cada 20 s": ["checked at {time} · refreshes every 20 s", "verificado a las {time} · se actualiza cada 20 s"],
  "Nenhuma chave de transmissão. Crie uma acima.": ["No stream keys. Create one above.", "No hay claves de transmisión. Crea una arriba."],
  "reutilizável": ["reusable", "reutilizable"],
  "uso único": ["single use", "uso único"],
  "saúde:": ["health:", "estado:"],
  "Servidor": ["Server", "Servidor"],
  "Backup": ["Backup", "Respaldo"],
  "Chave": ["Key", "Clave"],
  "ocultar": ["hide", "ocultar"],
  "mostrar": ["show", "mostrar"],
  "copiar": ["copy", "copiar"],
  "Usada por: {list}": ["Used by: {list}", "Usada por: {list}"],
  "Não vinculada a transmissões agendadas": ["Not linked to scheduled broadcasts", "No vinculada a transmisiones programadas"],
  "Apagar chave": ["Delete key", "Borrar clave"],
  "Copiado": ["Copied", "Copiado"],
  "Endereço copiado (contém a chave)": ["Address copied (it contains the key)", "Dirección copiada (contiene la clave)"],
  "Chave copiada": ["Key copied", "Clave copiada"],
  "Informe um nome para a chave": ["Enter a name for the key", "Indica un nombre para la clave"],
  "Chave criada": ["Key created", "Clave creada"],
  "Esta chave está RECEBENDO SINAL agora. Apagar mesmo assim?": ["This key is RECEIVING A SIGNAL right now. Delete it anyway?", "Esta clave está RECIBIENDO SEÑAL ahora. ¿Borrarla de todos modos?"],
  'Apagar a chave "{name}"? Encoders configurados com ela deixarão de funcionar.': ['Delete the key "{name}"? Encoders set up with it will stop working.', '¿Borrar la clave "{name}"? Los codificadores configurados con ella dejarán de funcionar.'],
  "Chave apagada": ["Key deleted", "Clave borrada"],
  "Nenhum agendamento.": ["No schedules.", "No hay programaciones."],
  "Transmissão": ["Broadcast", "Transmisión"],
  "Início": ["Start", "Inicio"],
  "Estado": ["Status", "Estado"],
  "Detalhe": ["Details", "Detalle"],
  "espera {n} min": ["waits {n} min", "espera {n} min"],
  "encerra automaticamente": ["ends automatically", "finaliza automáticamente"],
  "Cancelar este agendamento? A transmissão no YouTube não é alterada.": ["Cancel this schedule? The broadcast on YouTube is not changed.", "¿Cancelar esta programación? La transmisión en YouTube no se modifica."],
  "Agendamento cancelado": ["Schedule cancelled", "Programación cancelada"],
  "Mensagem": ["Message", "Mensaje"],
  "Sem eventos.": ["No events.", "Sin eventos."],
  "sistema": ["system", "sistema"],
  "Conta do YouTube": ["YouTube account", "Cuenta de YouTube"],
  "Conectado ao canal {name}": ["Connected to the channel {name}", "Conectado al canal {name}"],
  "Desconectar": ["Disconnect", "Desconectar"],
  "Conectar": ["Connect", "Conectar"],
  "Idioma": ["Language", "Idioma"],
  "Idioma da interface, das mensagens do agendador e da bandeja.": ["Language of the interface, scheduler messages and tray.", "Idioma de la interfaz, de los mensajes del programador y de la bandeja."],
  "Iniciar com o {os}": ["Start with {os}", "Iniciar con {os}"],
  "Abre o app minimizado na bandeja ao ligar o computador, para que os agendamentos sempre rodem.": ["Opens the app minimized to the tray when the computer starts, so schedules always run.", "Abre la app minimizada en la bandeja al encender el equipo, para que las programaciones siempre se ejecuten."],
  "indisponível": ["unavailable", "no disponible"],
  "Hora oficial": ["Official time", "Hora oficial"],
  "Sincronizada via {src} · desvio do relógio do PC: {off} s · última sincronização {when}": ["Synced via {src} · PC clock offset: {off} s · last sync {when}", "Sincronizada vía {src} · desvío del reloj del PC: {off} s · última sincronización {when}"],
  "Não sincronizada (detalhes no Log)": ["Not synced (details in the Log)", "No sincronizada (detalles en el Registro)"],
  "Sincronizar agora": ["Sync now", "Sincronizar ahora"],
  "Credenciais do Google Cloud": ["Google Cloud credentials", "Credenciales de Google Cloud"],
  "Importar outro arquivo": ["Import another file", "Importar otro archivo"],
  "Sobre": ["About", "Acerca de"],
  "Dados:": ["Data:", "Datos:"],
  "Licença GPL-3.0 · sem telemetria: nada é enviado ao desenvolvedor.": ["GPL-3.0 license · no telemetry: nothing is sent to the developer.", "Licencia GPL-3.0 · sin telemetría: no se envía nada al desarrollador."],
  "Vai iniciar com o {os}": ["Will start with {os}", "Se iniciará con {os}"],
  "Não vai mais iniciar com o {os}": ["Will no longer start with {os}", "Ya no se iniciará con {os}"],
  "Falha ao falar com o servidor local: {error}": ["Could not reach the local server: {error}", "No se pudo comunicar con el servidor local: {error}"],
  "hora oficial · {src} · PC atrasado {s} s": ["official time · {src} · PC behind by {s} s", "hora oficial · {src} · PC atrasado {s} s"],
  "hora oficial · {src} · PC adiantado {s} s": ["official time · {src} · PC ahead by {s} s", "hora oficial · {src} · PC adelantado {s} s"],
  "sem hora oficial — usando relógio do PC": ["no official time — using the PC clock", "sin hora oficial — usando el reloj del PC"],
  "Hora oficial sincronizada": ["Official time synced", "Hora oficial sincronizada"],
  // broadcast / schedule states
  "Incompleta": ["Incomplete", "Incompleta"],
  "Pronta": ["Ready", "Lista"],
  "Em teste": ["Testing", "En prueba"],
  "Iniciando teste": ["Starting test", "Iniciando prueba"],
  "AO VIVO": ["LIVE", "EN VIVO"],
  "Entrando no ar": ["Going live", "Saliendo al aire"],
  "Encerrada": ["Ended", "Finalizada"],
  "Revogada": ["Revoked", "Revocada"],
  "Aguardando": ["Waiting", "En espera"],
  "Iniciando": ["Starting", "Iniciando"],
  "No ar": ["Live", "Al aire"],
  "Concluído": ["Done", "Completado"],
  "Falhou": ["Failed", "Falló"],
  "Cancelado": ["Cancelled", "Cancelado"],
<<<<<<< HEAD
<<<<<<< Updated upstream
=======
=======
>>>>>>> 2d35db308b681e70dbed01c30ee6608d623e0e98
  // ---- rotinas ----
  "Rotinas": ["Routines", "Rutinas"],
  "Transmissões recorrentes: o app cria cada uma no YouTube e coloca no ar no horário.": ["Recurring broadcasts: the app creates each one on YouTube and takes it live on time.", "Transmisiones recurrentes: la app crea cada una en YouTube y la pone al aire a la hora."],
  "Nova rotina": ["New routine", "Nueva rutina"],
  "Editar rotina": ["Edit routine", "Editar rutina"],
  "Nome da rotina *": ["Routine name *", "Nombre de la rutina *"],
  "Ex.: Culto de domingo": ["E.g.: Sunday service", "Ej.: Culto del domingo"],
  "Dias da semana *": ["Days of the week *", "Días de la semana *"],
  "Início *": ["Start *", "Inicio *"],
  "Modelo do título *": ["Title template *", "Plantilla del título *"],
  "Modelo da descrição": ["Description template", "Plantilla de la descripción"],
  "Marcadores (clique para inserir no campo selecionado)": ["Placeholders (click to insert into the selected field)", "Marcadores (haz clic para insertarlos en el campo seleccionado)"],
  "Chave de transmissão *": ["Stream key *", "Clave de transmisión *"],
  "Criar no YouTube com antecedência de": ["Create on YouTube ahead by", "Crear en YouTube con una antelación de"],
  "Próximo número do marcador {n}": ["Next number for the {n} placeholder", "Próximo número del marcador {n}"],
  "Rotina ativa": ["Routine enabled", "Rutina activa"],
  "Salvar rotina": ["Save routine", "Guardar rutina"],
  "Data": ["Date", "Fecha"],
  "Hora de início": ["Start time", "Hora de inicio"],
  "Hora de término": ["End time", "Hora de fin"],
  "Dia da semana": ["Day of the week", "Día de la semana"],
  "Dia (01–31)": ["Day (01–31)", "Día (01–31)"],
  "Mês (01–12)": ["Month (01–12)", "Mes (01–12)"],
  "Nome do mês": ["Month name", "Nombre del mes"],
  "Ano": ["Year", "Año"],
  "Número sequencial (aumenta a cada transmissão)": ["Sequence number (goes up with each broadcast)", "Número secuencial (aumenta con cada transmisión)"],
  "1 dia": ["1 day", "1 día"],
  "{n} dias": ["{n} days", "{n} días"],
  "1 hora": ["1 hour", "1 hora"],
  "{n} horas": ["{n} hours", "{n} horas"],
  "Todos os dias": ["Every day", "Todos los días"],
  "Segunda a sexta": ["Monday to Friday", "Lunes a viernes"],
  "Fins de semana": ["Weekends", "Fines de semana"],
  "Limpar": ["Clear", "Limpiar"],
  "Nenhuma rotina. Crie uma para transmitir toda semana nos mesmos dias e horários, com o título gerado automaticamente.": ["No routines. Create one to broadcast every week on the same days and times, with the title generated automatically.", "No hay rutinas. Crea una para transmitir cada semana los mismos días y horarios, con el título generado automáticamente."],
  "Pausada": ["Paused", "Pausada"],
  "Próxima:": ["Next:", "Próxima:"],
  "Cria no YouTube {x} antes": ["Creates on YouTube {x} ahead", "Crea en YouTube {x} antes"],
  "Últimas:": ["Latest:", "Últimas:"],
  "Pausar rotina": ["Pause routine", "Pausar rutina"],
  "Ativar rotina": ["Enable routine", "Activar rutina"],
  "Pausar a rotina? Ela deixa de criar transmissões e o início automático das transmissões que ela já criou é cancelado até você reativá-la.": ["Pause the routine? It stops creating broadcasts, and the automatic start of the broadcasts it already created is cancelled until you enable it again.", "¿Pausar la rutina? Deja de crear transmisiones y el inicio automático de las transmisiones que ya creó se cancela hasta que la vuelvas a activar."],
  "Rotina ativada": ["Routine enabled", "Rutina activada"],
  "Rotina pausada": ["Routine paused", "Rutina pausada"],
  "Rotina criada": ["Routine created", "Rutina creada"],
  "Rotina atualizada": ["Routine updated", "Rutina actualizada"],
  "Rotina excluída": ["Routine deleted", "Rutina eliminada"],
  "{n} início(s) automático(s) reativado(s)": ["{n} automatic start(s) re-enabled", "{n} inicio(s) automático(s) reactivado(s)"],
  "{n} início(s) automático(s) cancelado(s)": ["{n} automatic start(s) cancelled", "{n} inicio(s) automático(s) cancelado(s)"],
  "Escolha os dias e o horário para ver as próximas transmissões.": ["Pick the days and time to see the upcoming broadcasts.", "Elige los días y el horario para ver las próximas transmisiones."],
  "Próximas transmissões": ["Upcoming broadcasts", "Próximas transmisiones"],
  "(chave não encontrada)": ["(key not found)", "(clave no encontrada)"],
  "Nenhuma chave: crie uma em Chaves e sinal": ["No keys: create one in Keys & signal", "Sin claves: crea una en Claves y señal"],
  "Ao vivo · {dia_semana}, {data} às {hora}": ["Live · {weekday}, {date} at {time}", "En vivo · {dia_semana}, {fecha} a las {hora}"],
  "Escolha pelo menos um dia da semana": ["Pick at least one day of the week", "Elige al menos un día de la semana"],
<<<<<<< HEAD
  "Miniaturas (clique para escolher a imagem)": ["Thumbnails (click to choose the image)", "Miniaturas (haz clic para elegir la imagen)"],
  "A miniatura do dia da semana tem prioridade sobre a de todos os dias. Imagens grandes são redimensionadas para 1280×720. O canal precisa ser verificado no YouTube para usar miniaturas.": ["The weekday thumbnail takes priority over the every-day one. Large images are resized to 1280×720. The channel must be verified on YouTube to use thumbnails.", "La miniatura del día de la semana tiene prioridad sobre la de todos los días. Las imágenes grandes se redimensionan a 1280×720. El canal debe estar verificado en YouTube para usar miniaturas."],
  "todos os dias": ["every day", "todos los días"],
  "Miniatura não salva: {error}": ["Thumbnail not saved: {error}", "Miniatura no guardada: {error}"],
  "Escolha a chave de transmissão": ["Pick the stream key", "Elige la clave de transmisión"],
  "Excluir a rotina \"{name}\"?\n\nO início automático das transmissões que ela já criou é cancelado. As transmissões continuam no YouTube (exclua-as em Transmissões, se quiser).": ["Delete the routine \"{name}\"?\n\nThe automatic start of the broadcasts it already created is cancelled. The broadcasts stay on YouTube (delete them in Broadcasts if you want).", "¿Eliminar la rutina \"{name}\"?\n\nSe cancela el inicio automático de las transmisiones que ya creó. Las transmisiones siguen en YouTube (elimínalas en Transmisiones si quieres)."],
>>>>>>> Stashed changes
=======
  "Escolha a chave de transmissão": ["Pick the stream key", "Elige la clave de transmisión"],
  "Excluir a rotina \"{name}\"?\n\nO início automático das transmissões que ela já criou é cancelado. As transmissões continuam no YouTube (exclua-as em Transmissões, se quiser).": ["Delete the routine \"{name}\"?\n\nThe automatic start of the broadcasts it already created is cancelled. The broadcasts stay on YouTube (delete them in Broadcasts if you want).", "¿Eliminar la rutina \"{name}\"?\n\nSe cancela el inicio automático de las transmisiones que ya creó. Las transmisiones siguen en YouTube (elimínalas en Transmisiones si quieres)."],
>>>>>>> 2d35db308b681e70dbed01c30ee6608d623e0e98
};

const _LANG_INDEX = { en: 0, es: 1 };
const _LOCALES = { "pt-BR": "pt-BR", en: "en-US", es: "es" };

function t(text, vars) {
  const i = _LANG_INDEX[LANG];
  let out = i === undefined ? text : (I18N[text]?.[i] ?? text);
  if (vars) out = out.replace(/\{(\w+)\}/g, (m, k) => (Object.hasOwn(vars, k) ? String(vars[k]) : m));
  return out;
}
const tr = t; // alias for places where a local variable is named "t"

// Translates a static text, keeping leading symbols such as "↻ " or "+ ".
function _translateStatic(text) {
  const m = /^(\s*)([↻+⏰✎■▶🗑]\s*)?(.*?)(\s*)$/su.exec(text);
  if (!m || !m[3]) return text;
  const tx = t(m[3]);
  return tx === m[3] ? text : m[1] + (m[2] ?? "") + tx + m[4];
}

function i18nReady(lang) {
  if (!Object.hasOwn(_LOCALES, lang)) {
    const nav = (navigator.language || "").toLowerCase();
    lang = nav.startsWith("pt") ? "pt-BR" : nav.startsWith("es") ? "es" : "en";
  }
  LANG = lang;
  LOCALE = _LOCALES[lang];
  document.documentElement.lang = lang;
  if (lang === "pt-BR") return;
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let n = walker.nextNode(); n; n = walker.nextNode()) {
    if (n.parentElement?.closest("script,style")) continue;
    const v = _translateStatic(n.nodeValue);
    if (v !== n.nodeValue) n.nodeValue = v;
  }
  for (const el of document.querySelectorAll("[title],[placeholder],[aria-label]")) {
    for (const a of ["title", "placeholder", "aria-label"]) {
      const v = el.getAttribute(a);
      if (v) el.setAttribute(a, _translateStatic(v));
    }
  }
}
