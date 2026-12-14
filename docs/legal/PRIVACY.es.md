# Política de Privacidad

*Última actualización: 14/12/2026 · aplica a Stream Scheduler 1.2.0 y posteriores*

> Esta es una traducción. Si difiere de la [versión en portugués](../../PRIVACY.md), prevalece la
> versión en portugués.

Stream Scheduler es una app de código abierto que se ejecuta **completamente en tu computadora**.
Esta política explica qué datos usa, dónde quedan y cómo eliminarlos, de acuerdo con la Ley General
de Protección de Datos de Brasil (LGPD, Ley n.º 13.709/2018) y con las
[Políticas para desarrolladores de los servicios de API de YouTube](https://developers.google.com/youtube/terms/developer-policies).

## Resumen

- **Los mantenedores del proyecto no reciben ningún dato tuyo.** La app no tiene servidor propio,
  telemetría, estadísticas de uso, anuncios ni informes de errores automáticos.
- Los datos quedan **en tu computadora**, en una carpeta que solo pertenece a tu usuario.
- La app accede a YouTube **con tu autorización** y con **tu propia** credencial de Google Cloud.
- Puedes **revocar el acceso y borrarlo todo** en cualquier momento.

## Quién es el responsable de los datos

Como el tratamiento ocurre solo en tu computadora, bajo tu control, **quien usa la app es el
responsable (controlador)** de los datos tratados con ella (art. 5, VI, de la LGPD). Los
mantenedores de Stream Scheduler no recopilan, reciben, almacenan ni comparten datos de los
usuarios, por lo que no son responsables ni encargados del tratamiento.

Si usas la app en nombre de una organización (iglesia, empresa, escuela…), la organización es la
responsable y debe informar a las personas involucradas cómo trata sus datos, por ejemplo nombres
que aparezcan en títulos y descripciones de transmisiones. Consulta también los
[Términos de Uso](TERMS.es.md).

## Datos a los que se accede en YouTube (Data API v3)

Con tu autorización (alcance `youtube.force-ssl`), la app lee y modifica, **solo en tu cuenta**:

| Dato | Para qué |
| --- | --- |
| Nombre y foto del canal | Mostrar qué cuenta está conectada |
| Transmisiones en vivo (título, descripción, horarios, privacidad, estado, miniatura) | Listar, crear, editar, iniciar, finalizar y eliminar transmisiones |
| Claves de transmisión y estado de la señal | Mostrar la señal del codificador, vincular claves y mostrar los datos para configurar el codificador |
| Miniaturas que eliges | Subir la imagen de la transmisión (la imagen se vuelve a guardar en JPEG, sin EXIF/GPS) |

La app no accede a videos comunes, comentarios, suscriptores, datos financieros ni a ninguna otra
cuenta. El uso de esta información sigue la [Política de Privacidad de Google](https://policies.google.com/privacy)
y, al conectar la cuenta, aceptas los [Términos del Servicio de YouTube](https://www.youtube.com/t/terms).

Todo lo que la app envía a YouTube (transmisiones, títulos, descripciones, miniaturas) pasa a ser
almacenado y tratado **por Google**, que es el responsable de esos datos en su plataforma, según
los Términos del Servicio de YouTube y la Política de Privacidad de Google.

## Qué se guarda en tu computadora

En `%LOCALAPPDATA%\StreamScheduler` en Windows, `~/.local/share/stream-scheduler` en Linux o
`data/` al ejecutar desde el código fuente. La carpeta solo es accesible para tu usuario (en
Windows, también para SYSTEM y los administradores; en Linux, para root):

| Archivo | Contenido | Por cuánto tiempo |
| --- | --- | --- |
| `client_secret.json` | La credencial OAuth que **tú** creaste en Google Cloud | Hasta que la cambies o la borres |
| `token.bin` | El inicio de sesión de la cuenta: cifrado con DPAPI en Windows; en Linux, sin cifrar, con permiso solo para tu usuario (`0600`) | Hasta que hagas clic en **Desconectar** (el token también se revoca en Google) |
<<<<<<< HEAD
<<<<<<< Updated upstream
| `scheduler.db` | Programaciones (ID y título de la transmisión, horarios, estado) y el registro de eventos | Programaciones terminadas y eventos: se borran automáticamente después de **30 días**. Todo se borra al **Desconectar** |
=======
| `scheduler.db` | Programaciones (ID y título de la transmisión, horarios, estado), rutinas (nombre, días y horarios, plantillas de título y descripción, miniaturas que elegiste, ID de la clave y opciones de la transmisión), el historial de las transmisiones creadas por las rutinas y el registro de eventos | Programaciones terminadas, historial de las rutinas y eventos: se borran automáticamente después de **30 días**. Las rutinas se guardan hasta que las elimines. Todo se borra al **Desconectar** |
>>>>>>> Stashed changes
=======
| `scheduler.db` | Programaciones (ID y título de la transmisión, horarios, estado), rutinas (nombre, días y horarios, plantillas de título y descripción, ID de la clave y opciones de la transmisión), el historial de las transmisiones creadas por las rutinas y el registro de eventos | Programaciones terminadas, historial de las rutinas y eventos: se borran automáticamente después de **30 días**. Las rutinas se guardan hasta que las elimines. Todo se borra al **Desconectar** |
>>>>>>> 2d35db308b681e70dbed01c30ee6608d623e0e98
| `settings.json` | Preferencias de la app (por ahora, solo el idioma) | Hasta que borres la carpeta de datos |
| `stream-scheduler.log` | Registro técnico para diagnóstico | Rotativo, como máximo unos 4 MB |
| `webview/` | Caché de la ventana de la app | Hasta que borres la carpeta |

Las claves de transmisión **no** se guardan en disco: se obtienen de YouTube solo cuando haces clic
en mostrar o copiar.

## Con quién se comunica la app

| Destino | Motivo | Qué se envía |
| --- | --- | --- |
| Google (`accounts.google.com`, `oauth2.googleapis.com`, `www.googleapis.com`, `i.ytimg.com`) | Inicio de sesión, API de YouTube y miniaturas | Las solicitudes de la API, autenticadas con tu token |
| Servidores de hora: NTP.br, `time.google.com`, `pool.ntp.org` | Obtener la hora oficial | Un paquete NTP estándar, sin datos personales |
| `www.google.com` y `www.cloudflare.com` (HTTPS) | Verificar la hora por un canal seguro | Una solicitud simple, solo para leer el encabezado de fecha |

Como en cualquier conexión a internet, estos servicios ven la dirección IP de tu computadora. No se
envía ningún dato a los mantenedores de Stream Scheduler.

## Tus derechos y cómo ejercerlos

Como los datos están contigo, ejerces directamente los derechos del art. 18 de la LGPD:

- **Acceso:** abre la carpeta de datos, la pantalla **Registro**, la pantalla **Programaciones** o la pantalla **Rutinas**.
- **Revocar el consentimiento:** **Configuración → Desconectar**, o quita la app en
  <https://myaccount.google.com/permissions>.
- **Eliminación:** **Desconectar** borra las programaciones, las rutinas y el registro. Para borrarlo todo,
  elimina la carpeta de datos, o desinstala la app y responde **Sí** cuando el desinstalador
  pregunte si debe borrar los datos (en Linux: `sudo apt remove stream-scheduler` y elimina
  `~/.local/share/stream-scheduler`). Las transmisiones y las claves están en YouTube y se
  administran allí.

Para los datos que conserva Google, usa sus herramientas, como <https://myaccount.google.com> y
<https://takeout.google.com>.

## Niños

La app es una herramienta para dueños de canales y no está dirigida a niños. La opción "contenido
para niños" solo transmite a YouTube la clasificación de la transmisión.

## Seguridad

Las medidas técnicas (token cifrado, servidor solo local y autenticado, validación de entradas,
entre otras) se describen en [SECURITY.md](../../SECURITY.md) (en portugués).

## Cambios en esta política

Los cambios se publican en este archivo y se registran en el [CHANGELOG](../../CHANGELOG.md).

## Contacto

Dudas sobre esta política: abre un [issue](https://github.com/giutr909/Stream-Scheduler/issues). No
publiques datos personales, tokens ni claves de transmisión en los issues.
