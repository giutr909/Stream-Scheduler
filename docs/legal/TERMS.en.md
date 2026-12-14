# Terms of Use

*Last updated: 2026-12-14 · apply to Stream Scheduler 1.2.0 and later*

> This is a translation. If it differs from the [Portuguese version](../../TERMS.md), the
> Portuguese version prevails.

These terms set the conditions for using Stream Scheduler ("the app"), an open-source program that
schedules YouTube live broadcasts through the official YouTube API. By installing or using the app
you agree to them. If you do not agree, do not install or use the app.

## 1. What the app is

- The app runs **entirely on your computer**. It has no server of its own, no user accounts, no
  telemetry and no fees.
- It is distributed under the [GNU General Public License, version 3](../../LICENSE)
  (GPL-3.0-only). The license defines what you can do with the code: use, study, modify and
  redistribute it.
- Stream Scheduler is **not affiliated with, sponsored or endorsed by YouTube or Google**.
  "YouTube" and "Google" are trademarks of Google LLC, mentioned only to describe which service the
  app works with.

## 2. Your responsibilities

When you use the app, **you are responsible** for:

- the YouTube account you connect and everything you do with it through the app: creating,
  editing, starting, ending or deleting broadcasts and keys;
- complying with the [YouTube Terms of Service](https://www.youtube.com/t/terms), the
  [Community Guidelines](https://www.youtube.com/howyoutubeworks/policies/community-guidelines/)
  and YouTube's other rules;
- the content you stream and upload: titles, descriptions, thumbnails and video, including
  copyright, image rights and the consent of the people who appear in it;
- the Google Cloud credential (`client_secret.json`) you create and import, and the API quota it
  uses;
- the security of your computer and of your stream keys, which let whoever holds them stream to
  your channel.

### Data protection (LGPD and similar laws)

The app processes data **only on your computer and under your control**. Therefore, under Brazil's
General Data Protection Law (LGPD, Law No. 13,709/2018) and similar laws such as the GDPR, **the
person using the app is the controller** of the personal data processed with it, such as names in
titles and descriptions, images of people in thumbnails, and the event log. It is up to you to have
a legal basis for that processing, to inform the people involved and to handle their requests.

If you use the app on behalf of an organization (church, company, school…), the organization is the
controller. The Stream Scheduler maintainers do not collect, receive, store or share user data and
are therefore **neither controllers nor processors**. Details are in the
[Privacy Policy](PRIVACY.en.md).

## 3. YouTube's and Google's responsibilities

The app only sends requests to the YouTube API on your behalf. From then on:

- the data sent to YouTube (broadcasts, titles, descriptions, thumbnails, video and your account
  information) **is stored and processed by Google**, which is responsible for it on its platform
  under the [YouTube Terms of Service](https://www.youtube.com/t/terms) and the
  [Google Privacy Policy](https://policies.google.com/privacy);
- sign-in, access authorization and its revocation take place in Google's systems;
- API availability, quotas, content moderation, monetization and any decision about your channel
  are **YouTube's**. The app has no control over them.

To access, correct or delete data held by Google, use Google's tools, such as
<https://myaccount.google.com> and <https://takeout.google.com>. To revoke the app's access, use
**Settings → Disconnect** or <https://myaccount.google.com/permissions>.

## 4. No warranty

The app is provided **"as is"**, without warranty of any kind, as stated in sections 15 and 16 of
the GPL-3.0. In particular, it depends on your computer being on and online, on the encoder sending
a signal and on the YouTube API responding. Therefore **there is no guarantee** that a broadcast
will go live or end exactly on time. For important events, monitor the broadcast and have a backup
plan.

## 5. Limitation of liability

To the maximum extent permitted by applicable law, the authors and maintainers of Stream Scheduler
are not liable for direct or indirect damages arising from the use of, or inability to use, the
app, including broadcasts that did not start or end, loss of audience or revenue, channel
suspensions or penalties, misuse of stream keys, and data processing carried out by the user or by
Google. Nothing in these terms limits rights that the law does not allow to be waived, such as
consumer protection rights, where applicable.

## 6. Changes

These terms may change in new versions of the app. Changes are published in this file and recorded
in the [CHANGELOG](../../CHANGELOG.md). Continuing to use a new version means accepting its terms.

## 7. Governing law

These terms are governed by the laws of the Federative Republic of Brazil.

## Contact

Questions: open an [issue](https://github.com/giutr909/Stream-Scheduler/issues). Do not post
personal data, tokens or stream keys in issues.
