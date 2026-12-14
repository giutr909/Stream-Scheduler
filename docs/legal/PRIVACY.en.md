# Privacy Policy

*Last updated: 2026-12-14 · applies to Stream Scheduler 1.2.0 and later*

> This is a translation. If it differs from the [Portuguese version](../../PRIVACY.md), the
> Portuguese version prevails.

Stream Scheduler is an open-source app that runs **entirely on your computer**. This policy explains
what data it uses, where that data lives and how to delete it, in line with Brazil's General Data
Protection Law (LGPD, Law No. 13,709/2018) and the
[YouTube API Services Developer Policies](https://developers.google.com/youtube/terms/developer-policies).

## Summary

- **The project maintainers receive none of your data.** The app has no server of its own, no
  telemetry, no usage statistics, no ads and no automatic crash reports.
- Data stays **on your computer**, in a folder that belongs only to your user account.
- The app accesses YouTube **with your authorization** and with **your own** Google Cloud credential.
- You can **revoke access and delete everything** at any time.

## Who the data controller is

Since processing happens only on your computer, under your control, **the person using the app is
the controller** of the data processed with it (LGPD art. 5, VI). The Stream Scheduler maintainers
do not collect, receive, store or share user data, and so are neither controllers nor processors.

If you use the app on behalf of an organization (church, company, school…), the organization is the
controller and must tell the people involved how it handles their data, for example names that
appear in broadcast titles and descriptions. See also the [Terms of Use](TERMS.en.md).

## Data accessed on YouTube (Data API v3)

With your authorization (scope `youtube.force-ssl`), the app reads and changes, **in your account
only**:

| Data | Purpose |
| --- | --- |
| Channel name and picture | Show which account is connected |
| Live broadcasts (title, description, times, privacy, status, thumbnail) | List, create, edit, start, end and delete broadcasts |
| Stream keys and signal health | Show the encoder signal, link keys and display the data needed to set up the encoder |
| Thumbnails you choose | Upload the broadcast picture (the image is re-encoded as JPEG, without EXIF/GPS) |

The app does not access regular videos, comments, subscribers, financial data or any other
account. Use of this information follows the [Google Privacy Policy](https://policies.google.com/privacy),
and by connecting the account you agree to the [YouTube Terms of Service](https://www.youtube.com/t/terms).

Everything the app sends to YouTube (broadcasts, titles, descriptions, thumbnails) is then stored
and processed **by Google**, which is responsible for that data on its platform under the YouTube
Terms of Service and the Google Privacy Policy.

## What is stored on your computer

In `%LOCALAPPDATA%\StreamScheduler` on Windows, `~/.local/share/stream-scheduler` on Linux, or
`data/` when running from source. The folder is accessible only to your user (on Windows, also to
SYSTEM and administrators; on Linux, to root):

| File | Contents | How long |
| --- | --- | --- |
| `client_secret.json` | The OAuth credential **you** created in Google Cloud | Until you replace or delete it |
| `token.bin` | The account sign-in: encrypted with DPAPI on Windows; on Linux, unencrypted, readable only by your user (`0600`) | Until you click **Disconnect** (the token is also revoked at Google) |
<<<<<<< HEAD
<<<<<<< Updated upstream
| `scheduler.db` | Schedules (broadcast ID and title, times, status) and the event log | Finished schedules and events: deleted automatically after **30 days**. Everything is deleted on **Disconnect** |
=======
| `scheduler.db` | Schedules (broadcast ID and title, times, status), routines (name, days and times, title and description templates, thumbnails you chose, key ID and broadcast options), the history of broadcasts created by routines, and the event log | Finished schedules, routine history and events: deleted automatically after **30 days**. Routines stay until you delete them. Everything is deleted on **Disconnect** |
>>>>>>> Stashed changes
=======
| `scheduler.db` | Schedules (broadcast ID and title, times, status), routines (name, days and times, title and description templates, key ID and broadcast options), the history of broadcasts created by routines, and the event log | Finished schedules, routine history and events: deleted automatically after **30 days**. Routines stay until you delete them. Everything is deleted on **Disconnect** |
>>>>>>> 2d35db308b681e70dbed01c30ee6608d623e0e98
| `settings.json` | App preferences (currently only the language) | Until you delete the data folder |
| `stream-scheduler.log` | Technical log for troubleshooting | Rotating, about 4 MB at most |
| `webview/` | App window cache | Until you delete the folder |

Stream keys are **not** written to disk: they are fetched from YouTube only when you click show or
copy.

## Who the app talks to

| Destination | Reason | What is sent |
| --- | --- | --- |
| Google (`accounts.google.com`, `oauth2.googleapis.com`, `www.googleapis.com`, `i.ytimg.com`) | Sign-in, YouTube API and thumbnails | API requests, authenticated with your token |
| Time servers: NTP.br, `time.google.com`, `pool.ntp.org` | Get the official time | A standard NTP packet, with no personal data |
| `www.google.com` and `www.cloudflare.com` (HTTPS) | Check the time over a secure channel | A simple request, only to read the date header |

As with any internet connection, these services see your computer's IP address. No data is sent to
the Stream Scheduler maintainers.

## Your rights and how to exercise them

Because the data is with you, you exercise the rights of LGPD art. 18 directly:

- **Access:** open the data folder, the **Log** screen, the **Schedules** screen or the **Routines** screen.
- **Withdraw consent:** **Settings → Disconnect**, or remove the app at
  <https://myaccount.google.com/permissions>.
- **Deletion:** **Disconnect** deletes the schedules, the routines and the log. To delete everything, delete the
  data folder, or uninstall the app and answer **Yes** when the uninstaller asks whether to delete
  the data (on Linux: `sudo apt remove stream-scheduler` and delete
  `~/.local/share/stream-scheduler`). Broadcasts and keys live on YouTube and are managed there.

For data held by Google, use Google's tools, such as <https://myaccount.google.com> and
<https://takeout.google.com>.

## Children

The app is a tool for channel owners and is not directed at children. The "made for kids" option
only passes the broadcast's classification on to YouTube.

## Security

The technical measures (encrypted token, local-only authenticated server, input validation, among
others) are described in [SECURITY.md](../../SECURITY.md) (in Portuguese).

## Changes to this policy

Changes are published in this file and recorded in the [CHANGELOG](../../CHANGELOG.md).

## Contact

Questions about this policy: open an [issue](https://github.com/giutr909/Stream-Scheduler/issues).
Do not post personal data, tokens or stream keys in issues.
