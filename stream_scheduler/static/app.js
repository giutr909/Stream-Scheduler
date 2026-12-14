"use strict";

// =====================================================================
// Estado e utilidades
// =====================================================================
const state = {
  auth: null,
  streams: [], streamsAt: null,
  broadcasts: [], filter: "upcoming",
  calBroadcasts: null,
  jobs: [],
  thumbBust: {},
  keys: new Map(), shownKeys: new Set(),  // chaves secretas buscadas sob pedido (só em memória)
  editing: null, edKey: "", edKeyOriginal: "", pendingThumb: null,
  cal: null, mini: null,
  routines: [], rtEditing: null, rtDays: new Set(),
  rtThumbs: new Map(),  // slot ("all" ou "0".."6") -> { url, file, existing, remove }
  playlists: null,  // playlists do canal (buscadas quando um formulário precisa)
  edPlaylists: new Set(), edPlaylistsOrig: null, rtPlaylists: new Set(),
};
let editorReturnView = "broadcasts";

const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const pad = (n) => String(n).padStart(2, "0");
const dateKey = (d) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
const timeKey = (d) => `${pad(d.getHours())}:${pad(d.getMinutes())}`;
const isoParts = (iso) => (iso ? { date: dateKey(new Date(iso)), time: timeKey(new Date(iso)) } : { date: "", time: "" });
const partsDate = (date, time) => (date && time ? new Date(`${date}T${time}`) : null);
const fmt = (iso) => (iso ? new Date(iso).toLocaleString(LOCALE, { dateStyle: "short", timeStyle: "short" }) : "—");
const fmtTime = (iso) => new Date(iso).toLocaleTimeString(LOCALE, { timeStyle: "short" });
const fmtLong = (d) => d.toLocaleString(LOCALE, { weekday: "long", day: "2-digit", month: "long", hour: "2-digit", minute: "2-digit" });

const LIFE = { created: "Incompleta", ready: "Pronta", testing: "Em teste", testStarting: "Iniciando teste",
  live: "AO VIVO", liveStarting: "Entrando no ar", complete: "Encerrada", revoked: "Revogada" };
const JOB = { pending: "Aguardando", starting: "Iniciando", live: "No ar", done: "Concluído", failed: "Falhou", cancelled: "Cancelado" };
const PRIV = { private: "Privada", unlisted: "Não listada", public: "Pública" };
const ACTIVE_JOB = ["pending", "starting", "live"];
const lifeLabel = (s) => (LIFE[s] ? t(LIFE[s]) : s);
const jobLabel = (s) => (JOB[s] ? t(JOB[s]) : s);
const privLabel = (s) => (PRIV[s] ? t(PRIV[s]) : s);

function toast(msg, err = false) {
  const el = document.createElement("div");
  el.textContent = msg;
  if (err) el.className = "err";
  $("#toast").appendChild(el);
  setTimeout(() => el.remove(), err ? 9000 : 4000);
}

// ---- token secreto da API (entregue pelo app em #k=… ou código descartável #c=… no modo serve)
// Fica só nesta janela (sessionStorage) e é removido da barra de endereço.
let _bootstrapCode = "";
let API_TOKEN = (() => {
  const params = new URLSearchParams(location.hash.slice(1));
  const fromUrl = params.get("k");
  const fromCode = params.get("c");
  if (fromUrl || fromCode) {
    if (fromUrl) sessionStorage.setItem("ss-token", fromUrl);
    else _bootstrapCode = fromCode;
    const view = params.get("v");
    history.replaceState(null, "", location.pathname + (view ? `#${view}` : ""));
  }
  return fromUrl || sessionStorage.getItem("ss-token") || "";
})();

async function ensureApiToken() {
  if (API_TOKEN || !_bootstrapCode) return;
  const code = _bootstrapCode;
  _bootstrapCode = "";
  const r = await fetch("/api/session/exchange", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ code }),
    credentials: "omit",
    cache: "no-store",
  });
  if (r.ok) {
    const data = await r.json().catch(() => null);
    if (data?.token) {
      API_TOKEN = data.token;
      sessionStorage.setItem("ss-token", API_TOKEN);
    }
  }
}

const enc = encodeURIComponent;

// ---- ícones (SVG embutido; nada de emoji, que muda de cara em cada sistema)
const ICONS = {
  refresh: '<path d="M21 12a9 9 0 1 1-2.6-6.4L21 8"/><path d="M21 3v5h-5"/>',
  calendar: '<rect x="3" y="4" width="18" height="17" rx="2"/><path d="M3 9h18M8 2v4M16 2v4"/>',
  key: '<circle cx="8" cy="15" r="4"/><path d="m11 12 9-9M17 6l3 3M15 8l2 2"/>',
  clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
  play: '<path d="M7 4.5v15l12-7.5z" fill="currentColor"/>',
  stop: '<rect x="6" y="6" width="12" height="12" rx="1.5" fill="currentColor"/>',
  edit: '<path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z"/>',
  external: '<path d="M15 3h6v6M10 14 21 3"/><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/>',
  trash: '<path d="M3 6h18M8 6V4h8v2M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6M10 11v6M14 11v6"/>',
  alert: '<path d="M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z"/><path d="M12 9v4M12 17h.01"/>',
  repeat: '<path d="m17 2 4 4-4 4"/><path d="M3 11V9a3 3 0 0 1 3-3h15"/><path d="m7 22-4-4 4-4"/><path d="M21 13v2a3 3 0 0 1-3 3H3"/>',
  image: '<rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="9" cy="9" r="2"/><path d="m21 15-5-5L5 21"/>',
  close: '<path d="M18 6 6 18M6 6l12 12"/>',
  playlist: '<path d="M3 6h13M3 12h13M3 18h8"/><path d="M18 15v6M15 18h6"/>',
  studio: '<rect x="2" y="5" width="20" height="14" rx="2"/><path d="m10 9 5 3-5 3z"/>',
};
const ic = (name) => `<svg class="ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${ICONS[name] ?? ""}</svg>`;
// Ícones do HTML estático: <i data-ic="refresh"></i>
const fillIcons = (root = document) => $$("i[data-ic]", root).forEach((el) => { el.outerHTML = ic(el.dataset.ic); });
// Página da transmissão no YouTube Studio (chat e outras opções que a API não oferece).
const studioUrl = (id) => `https://studio.youtube.com/video/${enc(id)}/livestreaming`;

async function api(path, opts = {}) {
  const isForm = opts.body instanceof FormData;
  const headers = { "X-Stream-Scheduler-Token": API_TOKEN };
  if (opts.body && !isForm) headers["Content-Type"] = "application/json";
  const r = await fetch("/api" + path, {
    method: opts.method || "GET",
    headers,
    body: opts.body ? (isForm ? opts.body : JSON.stringify(opts.body)) : undefined,
    credentials: "omit",
    cache: "no-store",
  });
  const data = r.status === 204 ? null : await r.json().catch(() => null);
  if (!r.ok) {
    let msg = data?.detail ?? r.statusText;
    if (Array.isArray(msg)) msg = msg.map((d) => d.msg.replace(/^Value error, /, "")).join("; ");
    if (r.status === 401) msg = t("Sessão inválida. Feche e abra o Stream Scheduler novamente.");
    if (r.status === 409 && data?.reason === "youtube_not_connected") refreshAuth();
    throw new Error(msg);
  }
  return data;
}

async function act(fn, okMsg) {
  try {
    const res = await fn();
    if (okMsg) toast(okMsg);
    return res;
  } catch (e) {
    toast(e.message, true);
    throw e;
  }
}

const activeJobFor = (id) => state.jobs.find((j) => j.broadcast_id === id && ACTIVE_JOB.includes(j.state));
// Só aceita miniaturas servidas pelo YouTube (a URL vai para dentro de um estilo CSS).
// Miniaturas personalizadas vêm com a versão no fim (…/hqdefault.jpg?v=6b203b90).
const SAFE_THUMB = /^https:\/\/i[0-9]?\.ytimg\.com\/[A-Za-z0-9_\-./]+(\?v=[A-Za-z0-9]{1,32})?$/;
const SAFE_AVATAR = /^https:\/\/[A-Za-z0-9.-]+\.(ggpht|googleusercontent)\.com\/[A-Za-z0-9_\-./=]+$/;
const avatarUrl = (url) => (url && SAFE_AVATAR.test(url) ? url : "");
const thumbUrl = (b) => {
  const t = b.snippet.thumbnails || {};
  const url = (t.maxres || t.standard || t.high || t.medium || t.default || {}).url;
  if (!url || !SAFE_THUMB.test(url)) return "";
  return url + (state.thumbBust[b.id] ? `${url.includes("?") ? "&" : "?"}t=${Number(state.thumbBust[b.id])}` : "");
};

// =====================================================================
// Hora oficial (mesma do servidor, via NTP)
// =====================================================================
let serverOffsetMs = 0;
const officialNow = () => new Date(Date.now() + serverOffsetMs);

async function loadTime(force = false) {
  try {
    const t0 = Date.now();
    const t = await api(force ? "/time/sync" : "/time", { method: force ? "POST" : "GET" });
    serverOffsetMs = Date.parse(t.now) + 500 - (t0 + Date.now()) / 2;
    const info = $("#clock-info");
    if (t.synced) {
      const off = t.offset_seconds;
      const vars = { src: t.source.replace(/^(NTP|HTTPS?) (https:\/\/)?/, ""), s: Math.abs(off).toFixed(1) };
      info.textContent = off >= 0 ? tr("hora oficial · {src} · PC atrasado {s} s", vars) : tr("hora oficial · {src} · PC adiantado {s} s", vars);
      info.classList.toggle("bad", Math.abs(off) > 2);
    } else {
      info.textContent = tr("sem hora oficial — usando relógio do PC");
      info.classList.add("bad");
    }
    if (force) toast(tr("Hora oficial sincronizada"));
    return t;
  } catch (e) {
    if (force) toast(e.message, true);
  }
}
$("#clock").addEventListener("click", () => loadTime(true));
setInterval(() => { if (!document.hidden) $("#clock-time").textContent = officialNow().toLocaleTimeString(LOCALE); }, 250);
setInterval(loadTime, 600000);

// =====================================================================
// Navegação
// =====================================================================
function currentView() { return $(".view.active")?.id.replace("view-", ""); }

function showView(name) {
  if (!state.auth?.authenticated && !["setup", "settings"].includes(name)) name = "setup";
  $$("#nav button").forEach((b) => b.classList.toggle("active", b.dataset.view === name && !b.dataset.new));
  $$(".view").forEach((s) => s.classList.toggle("active", s.id === "view-" + name));
  ({ broadcasts: loadBroadcasts, calendar: () => loadCalendar(), streams: () => {
       renderStreams(); refreshSignal();
       if (!state.broadcasts.length) api("/broadcasts?status=upcoming").then((l) => { state.broadcasts = l; renderStreams(); }).catch(() => {});
     },
     routines: () => loadRoutines(), jobs: loadJobs, events: loadEvents, settings: renderSettings })[name]?.();
}

$("#nav").addEventListener("click", (e) => {
  const btn = e.target.closest("button[data-view]");
  if (!btn) return;
  if (btn.dataset.new) openEditor(null);
  else showView(btn.dataset.view);
});

// =====================================================================
// Conta / configuração inicial
// =====================================================================
async function refreshAuth() {
  const a = (state.auth = await api("/auth/status"));
  document.body.classList.toggle("no-auth", !a.authenticated);
  const acc = $("#account");
  if (a.authenticated) {
    const ch = a.channel;
    const av = avatarUrl(ch?.thumbnail);
    acc.innerHTML = `${av ? `<img src="${esc(av)}" alt="">` : ""}<span class="ellipsis">${esc(ch?.title ?? t("Conta conectada"))}</span>`;
    if (["setup", undefined].includes(currentView())) {
      const v = location.hash.slice(1);
      if (v === "new") openEditor(null);
      else showView(v && document.getElementById("view-" + v) ? v : "broadcasts");
    }
    refreshSignal();
  } else {
    acc.innerHTML = `<span>${t("Não conectado")}</span>`;
    renderSetup(a);
    if (currentView() !== "settings") showView("setup");
  }
  return a;
}

// Links legais no idioma ativo (Termos e Privacidade do app, do YouTube e do Google).
function legalHtml() {
  const hl = LANG === "pt-BR" ? "pt-BR" : LANG;
  const repo = "https://github.com/giutr909/Stream-Scheduler/blob/main/";
  const doc = (name) => repo + (LANG === "pt-BR" ? `${name}.md` : `docs/legal/${name}.${LANG}.md`);
  const link = (href, text) => `<a href="${href}" target="_blank" rel="noopener noreferrer">${text}</a>`;
  return `<p class="legal small muted">${t("Ao conectar sua conta você concorda com os {ytTerms} e com os {terms}. O acesso aos dados segue a {googlePrivacy} e a {privacy}. Você é responsável pelos dados que trata com o app; os dados enviados ao YouTube ficam sob a responsabilidade do Google. Você pode revogar o acesso a qualquer momento em Configurações → Desconectar ou em {perms}.", {
    ytTerms: link(`https://www.youtube.com/t/terms?hl=${hl}`, t("Termos de Serviço do YouTube")),
    terms: link(doc("TERMS"), t("Termos de Uso do Stream Scheduler")),
    googlePrivacy: link(`https://policies.google.com/privacy?hl=${hl}`, t("Política de Privacidade do Google")),
    privacy: link(doc("PRIVACY"), t("Política de Privacidade do Stream Scheduler")),
    perms: link("https://myaccount.google.com/permissions", "myaccount.google.com/permissions"),
  })}</p>`;
}

function renderSetup(a) {
  const body = $("#setup-body");
  if (!a.has_client_secret) {
    body.innerHTML = `
      <h2>${t("Bem-vindo! Vamos conectar ao YouTube")}</h2>
      <p class="muted">${t("O app usa a API oficial do YouTube. Na primeira vez é preciso criar uma credencial gratuita no Google Cloud (5 minutos):")}</p>
      <ol>
        <li>${t("Acesse <b>console.cloud.google.com</b> e crie um projeto.")}</li>
        <li>${t("<b>APIs e serviços → Biblioteca</b> → ative a <b>YouTube Data API v3</b>.")}</li>
        <li>${t("<b>Tela de consentimento OAuth</b> → tipo <b>Externo</b> → adicione seu e-mail em <b>Usuários de teste</b>.")}</li>
        <li>${t("<b>Credenciais → Criar credenciais → ID do cliente OAuth</b> → tipo <b>App para computador</b>.")}</li>
        <li>${t("Clique em <b>Fazer download do JSON</b> e importe o arquivo abaixo.")}</li>
      </ol>
      <div class="drop" id="secret-drop">${t("Arraste o arquivo <b>client_secret….json</b> aqui ou clique para escolher")}</div>
      <input type="file" id="secret-file" accept=".json,application/json" hidden>
      ${legalHtml()}`;
    setupDrop($("#secret-drop"), $("#secret-file"), uploadClientSecret);
  } else if (a.login_in_progress) {
    body.innerHTML = `<h2>${t("Conectando…")}</h2><p>${t("Conclua o login na janela do navegador que foi aberta e autorize o acesso ao YouTube. Esta tela atualiza sozinha.")}</p>`;
  } else {
    body.innerHTML = `
      <h2>${t("Conectar conta do YouTube")}</h2>
      <p class="muted">${t("Credenciais importadas. Agora faça login com a conta Google dona do canal. O navegador vai abrir para você autorizar o acesso.")}</p>
      <div class="setup-actions">
        <button class="btn primary" data-action="login">${t("Conectar conta do YouTube")}</button>
        <button class="btn ghost" data-action="replace-secret">${t("Trocar arquivo de credenciais")}</button>
      </div>
      ${legalHtml()}
      <input type="file" id="secret-file" accept=".json,application/json" hidden>`;
  }
}

function setupDrop(zone, input, handler) {
  zone.addEventListener("click", () => input.click());
  input.addEventListener("change", () => input.files[0] && handler(input.files[0]));
  zone.addEventListener("dragover", (e) => { e.preventDefault(); zone.classList.add("drag"); });
  zone.addEventListener("dragleave", () => zone.classList.remove("drag"));
  zone.addEventListener("drop", (e) => {
    e.preventDefault(); zone.classList.remove("drag");
    if (e.dataTransfer.files[0]) handler(e.dataTransfer.files[0]);
  });
}

async function uploadClientSecret(file) {
  const fd = new FormData(); fd.append("file", file);
  await act(() => api("/auth/client-secret", { method: "POST", body: fd }), t("Credenciais importadas"));
  refreshAuth();
}

function replaceSecret() {
  const input = $("#secret-file");
  input.onchange = () => input.files[0] && uploadClientSecret(input.files[0]);
  input.click();
}

async function login() {
  await act(() => api("/auth/login", { method: "POST" }));
  renderSetup({ ...state.auth, login_in_progress: true });
  const timer = setInterval(async () => {
    const a = await refreshAuth().catch(() => null);
    if (a && (a.authenticated || !a.login_in_progress)) clearInterval(timer);
  }, 2000);
}

async function logout() {
  if (!confirm(t("Desconectar a conta do YouTube?\n\nO acesso será revogado no Google e os agendamentos, as rotinas e o log salvos neste computador serão apagados. As transmissões no YouTube não são afetadas."))) return;
  await act(() => api("/auth/logout", { method: "POST" }), t("Conta desconectada"));
  state.keys.clear(); state.shownKeys.clear(); state.routines = [];
  refreshAuth();
}

// =====================================================================
// Sinal do encoder (detecção nas chaves)
// =====================================================================
function streamSig(s) {
  if (!s) return { cls: "off", text: t("chave não encontrada") };
  const st = s.status?.streamStatus, health = s.status?.healthStatus?.status;
  if (st === "active") {
    if (health === "bad" || health === "revoked") return { cls: "bad", text: t("SINAL ON · instável") };
    return { cls: "on", text: t("SINAL ON") };
  }
  if (st === "error") return { cls: "bad", text: t("ERRO NA CHAVE") };
  return { cls: "off", text: t("SINAL OFF") };
}

function sigHtml(streamId) {
  if (!streamId) return `<span class="sig off">${t("sem chave")}</span>`;
  const sig = streamSig(state.streams.find((s) => s.id === streamId));
  return `<span class="sig ${sig.cls}" data-sig="${esc(streamId)}">${sig.text}</span>`;
}

let signalTriedAt = 0; // última consulta ao YouTube (com ou sem sucesso), em ms
async function refreshSignal(manual = false) {
  if (!state.auth?.authenticated) return;
  signalTriedAt = Date.now();
  try {
    state.streams = await api("/streams");
    state.streamsAt = officialNow();
  } catch (e) {
    if (manual) toast(e.message, true);
    return;
  }
  updateSignalUI();
  if (manual) toast(t("{n} chave(s) detectada(s)", { n: state.streams.length }));
}

function updateSignalUI() {
  const on = state.streams.filter((s) => s.status?.streamStatus === "active");
  const badge = $("#signal-badge");
  badge.classList.toggle("on", on.length > 0);
  $("#signal-text").textContent = !state.streamsAt ? t("Encoder: verificando…")
    : on.length === 0 ? t("Encoder: SEM SINAL")
    : on.length === 1 ? t("Encoder: SINAL ON · {name}", { name: on[0].snippet.title })
    : t("Encoder: SINAL ON em {n} chaves", { n: on.length });
  $$("[data-sig]").forEach((el) => {
    const sig = streamSig(state.streams.find((s) => s.id === el.dataset.sig));
    el.className = `sig ${sig.cls}`;
    el.textContent = sig.text;
  });
  if (currentView() === "streams") renderStreams();
  if (currentView() === "editor") renderEditorKeys();
  if (currentView() === "broadcasts" && state.broadcasts.length) renderBroadcasts();
}
$("#signal-badge").addEventListener("click", () => state.auth?.authenticated && showView("streams"));

// Sinal do encoder: 1 unidade de cota por consulta, só com a janela visível.
// A cada 20 s quando importa (tela Chaves, editor ou uma live começando); senão a cada 60 s.
const SIGNAL_FAST_MS = 20000, SIGNAL_SLOW_MS = 60000, SIGNAL_SOON_MS = 5 * 60000;
function signalUrgent() {
  if (["streams", "editor"].includes(currentView())) return true;
  const now = officialNow().getTime();
  return state.jobs.some((j) => j.state === "starting"
    || (j.state === "pending" && new Date(j.start_at).getTime() - now <= SIGNAL_SOON_MS));
}
let jobsPeekAt = 0;
setInterval(() => {
  if (document.hidden || !state.auth?.authenticated) return;
  // Agendamentos vêm do banco local (sem cota): mantém state.jobs atual para saber se há live começando.
  if (Date.now() - jobsPeekAt >= SIGNAL_SLOW_MS && currentView() !== "jobs") {
    jobsPeekAt = Date.now();
    api("/jobs").then((l) => { state.jobs = l; }).catch(() => {});
  }
  if (Date.now() - signalTriedAt >= (signalUrgent() ? SIGNAL_FAST_MS : SIGNAL_SLOW_MS) - 1000) refreshSignal();
}, 5000);
// Ao voltar para a janela, confere só se a última consulta já passou de 20 s.
document.addEventListener("visibilitychange", () => {
  if (!document.hidden && Date.now() - signalTriedAt >= SIGNAL_FAST_MS) refreshSignal();
});

// =====================================================================
// Transmissões
// =====================================================================
$("#bc-filter").addEventListener("click", (e) => {
  const f = e.target.dataset.f;
  if (!f) return;
  state.filter = f;
  $$("#bc-filter button").forEach((b) => b.classList.toggle("active", b.dataset.f === f));
  loadBroadcasts();
});

async function loadBroadcasts() {
  const el = $("#bc-list");
  if (!state.broadcasts.length) el.innerHTML = `<div class="empty">${t("Carregando…")}</div>`;
  try {
    const [bcs] = await Promise.all([api("/broadcasts?status=" + enc(state.filter)), loadJobs(true)]);
    state.broadcasts = bcs;
    renderBroadcasts();
  } catch (e) {
    el.innerHTML = `<div class="empty">${esc(e.message)}</div>`;
  }
}

function renderBroadcasts() {
  const el = $("#bc-list");
  const list = [...state.broadcasts].sort((a, b) =>
    (state.filter === "completed" ? -1 : 1) * (new Date(a.snippet.scheduledStartTime) - new Date(b.snippet.scheduledStartTime)));
  if (!list.length) {
    el.innerHTML = `<div class="empty">${t("Nenhuma transmissão aqui.")}<br><button class="btn primary" data-action="new-broadcast">+ ${t("Nova transmissão")}</button></div>`;
    return;
  }
  const streamName = (id) => state.streams.find((s) => s.id === id)?.snippet.title;
  el.innerHTML = list.map((b) => {
    const life = b.status.lifeCycleStatus, job = activeJobFor(b.id);
    const sid = b.contentDetails?.boundStreamId;
    const ended = ["complete", "revoked"].includes(life);
    const onAir = ["live", "testing", "liveStarting", "testStarting"].includes(life);
    const thumb = thumbUrl(b);
    return `<div class="bc">
      <div class="thumb" style="${thumb ? `background-image:url('${esc(thumb)}')` : ""}"><span class="pill ${esc(life)}">${esc(lifeLabel(life))}</span></div>
      <div class="info">
        <div class="title" title="${esc(b.snippet.title)}">${esc(b.snippet.title)}</div>
        <div class="meta">
          <span>${ic("calendar")} <b>${fmt(b.snippet.scheduledStartTime)}</b>${b.snippet.scheduledEndTime ? ` – ${fmtTime(b.snippet.scheduledEndTime)}` : ""}</span>
          <span>${esc(privLabel(b.status.privacyStatus))}</span>
          <span>${ic("key")} ${sid ? esc(streamName(sid) ?? t("chave vinculada")) : t("nenhuma chave")}</span>
          ${!ended ? sigHtml(sid) : ""}
        </div>
        <div class="meta meta-job">
          ${job ? `<span class="pill ${job.state}">${ic("clock")} ${jobLabel(job.state)}</span><span class="small">${esc(job.message ?? "")}</span>`
                : !ended && !onAir ? `<span class="small">${t("Sem início automático")}</span>` : ""}
          ${b.contentDetails?.enableAutoStart ? `<span class="small">${t("auto-start do YouTube ativo")}</span>` : ""}
        </div>
      </div>
      <div class="actions">
        ${!ended && !onAir ? `<button class="btn small blue" data-action="start-now" data-arg="${esc(b.id)}">${ic("play")} ${t("Iniciar agora")}</button>` : ""}
        ${onAir ? `<button class="btn small primary" data-action="end" data-arg="${esc(b.id)}">${ic("stop")} ${t("Encerrar")}</button>` : ""}
        ${!ended ? `<button class="btn small" data-action="edit" data-arg="${esc(b.id)}">${ic("edit")} ${t("Editar")}</button>` : ""}
        ${!ended && !onAir ? `<button class="btn small" data-action="schedule" data-arg="${esc(b.id)}">${ic("clock")} ${job ? t("Reagendar") : t("Agendar")}</button>` : ""}
        <a class="btn small" href="https://www.youtube.com/watch?v=${enc(b.id)}" target="_blank" rel="noopener noreferrer">${ic("external")} YouTube</a>
        <a class="btn small" href="${studioUrl(b.id)}" target="_blank" rel="noopener noreferrer" title="${t("Chat e outras opções que a API do YouTube não oferece")}">${ic("studio")} Studio</a>
        ${!onAir ? `<button class="btn small icon-only" data-action="delete-broadcast" data-arg="${esc(b.id)}" title="${t("Excluir")}" aria-label="${t("Excluir")}">${ic("trash")}</button>` : ""}
      </div>
    </div>`;
  }).join("");
}

function findBc(id) {
  return state.broadcasts.find((b) => b.id === id) || (state.calBroadcasts || []).find((b) => b.id === id);
}

function invalidateBroadcasts() { state.calBroadcasts = null; }

async function startNow(id) {
  const b = findBc(id);
  const sid = b.contentDetails?.boundStreamId;
  if (!sid) { toast(t("Vincule uma chave de transmissão antes (Editar)."), true); return; }
  const sig = streamSig(state.streams.find((s) => s.id === sid));
  const warn = sig.cls === "on" ? t("O encoder está enviando sinal.") : t("ATENÇÃO: a chave está SEM SINAL. Ligue o encoder; o agendador espera até 10 min.");
  if (!confirm(t('Colocar "{title}" no ar agora?', { title: b.snippet.title }) + `\n\n${warn}`)) return;
  await act(() => api(`/broadcasts/${enc(id)}/start-now`, { method: "POST" }), t("Início solicitado — acompanhe em Agendamentos"));
  setTimeout(loadBroadcasts, 1500);
}

async function endBroadcast(id) {
  if (!confirm(t('Encerrar "{title}"? Isso não pode ser desfeito.', { title: findBc(id).snippet.title }))) return;
  await act(() => api(`/broadcasts/${enc(id)}/end`, { method: "POST" }), t("Transmissão encerrada"));
  invalidateBroadcasts(); loadBroadcasts();
}

async function deleteBroadcast(id) {
  if (!confirm(t('Excluir "{title}" do YouTube?', { title: findBc(id).snippet.title }))) return;
  await act(() => api(`/broadcasts/${enc(id)}`, { method: "DELETE" }), t("Transmissão excluída"));
  invalidateBroadcasts(); loadBroadcasts();
}

function openSchedule(id) {
  const b = findBc(id), f = $("#schedule-form"), job = activeJobFor(id);
  $("#schedule-title").textContent = b.snippet.title;
  const s = isoParts(job?.start_at ?? b.snippet.scheduledStartTime), e = isoParts(job?.end_at ?? b.snippet.scheduledEndTime);
  f.start_date.value = s.date; f.start_time.value = s.time;
  f.end_date.value = e.date; f.end_time.value = e.time;
  f.auto_stop.checked = !!job?.auto_stop;
  f.wait_minutes.value = job?.wait_minutes ?? 15;
  const dlg = $("#dlg-schedule");
  dlg.onclose = async () => {
    if (dlg.returnValue !== "ok") return;
    const start = partsDate(f.start_date.value, f.start_time.value), end = partsDate(f.end_date.value, f.end_time.value);
    await act(() => api("/jobs", { method: "POST", body: {
      broadcast_id: id, start_at: start?.toISOString(), end_at: end?.toISOString() ?? null,
      auto_stop: f.auto_stop.checked, wait_minutes: +f.wait_minutes.value,
    } }), t("Agendamento salvo"));
    loadBroadcasts();
  };
  dlg.showModal();
}

// =====================================================================
// Calendário
// =====================================================================
// Nomes de meses e dias no idioma ativo (preenchidos por i18nReady, ver i18n.js).
const cap = (x) => x.charAt(0).toUpperCase() + x.slice(1);
const monthTitle = (year, month) => cap(new Date(year, month, 1).toLocaleDateString(LOCALE, { month: "long", year: "numeric" }));
let DOW = [];
function buildCalendarNames() {
  // 2023-01-01 foi um domingo.
  DOW = Array.from({ length: 7 }, (_, i) => cap(new Date(2023, 0, 1 + i).toLocaleDateString(LOCALE, { weekday: "short" }).replace(".", "")));
}

function monthCells(year, month) {
  const first = new Date(year, month, 1);
  const start = new Date(year, month, 1 - first.getDay());
  return Array.from({ length: 42 }, (_, i) => new Date(start.getFullYear(), start.getMonth(), start.getDate() + i));
}

function eventsByDay(list) {
  const map = {};
  for (const b of list || []) {
    const iso = b.snippet.actualStartTime || b.snippet.scheduledStartTime;
    if (!iso) continue;
    (map[dateKey(new Date(iso))] ||= []).push(b);
  }
  for (const k in map) map[k].sort((a, b) => new Date(a.snippet.scheduledStartTime) - new Date(b.snippet.scheduledStartTime));
  return map;
}

async function loadCalendar(force = false) {
  if (!state.cal) { const n = officialNow(); state.cal = { year: n.getFullYear(), month: n.getMonth() }; }
  renderBigCalendar();
  if (state.calBroadcasts && !force) return;
  try {
    const [all] = await Promise.all([api("/broadcasts?status=all"), loadJobs(true)]);
    state.calBroadcasts = all;
    renderBigCalendar();
  } catch (e) { toast(e.message, true); }
}

function renderBigCalendar() {
  const { year, month } = state.cal;
  $("#cal-month").textContent = monthTitle(year, month);
  const today = dateKey(officialNow());
  const evs = eventsByDay(state.calBroadcasts);
  $("#cal-big").innerHTML = `<div class="cal">${DOW.map((d) => `<div class="dow">${d}</div>`).join("")}${monthCells(year, month).map((d) => {
    const k = dateKey(d);
    const cls = ["day", d.getMonth() !== month && "other", k === today && "today", k < today && "past"].filter(Boolean).join(" ");
    return `<div class="${cls}" data-date="${k}">
      <div class="day-head"><span class="n">${d.getDate()}</span><span class="add">+</span></div>
      ${(evs[k] || []).map((b) => {
        const life = b.status.lifeCycleStatus, job = activeJobFor(b.id);
        return `<div class="ev ${esc(life)}" data-id="${esc(b.id)}" title="${esc(b.snippet.title)} — ${esc(lifeLabel(life))}">
          <span class="t">${timeKey(new Date(b.snippet.scheduledStartTime))}</span>${job ? ic("clock") : ""}${esc(b.snippet.title)}</div>`;
      }).join("")}
    </div>`;
  }).join("")}</div>`;
}

$("#cal-big").addEventListener("click", (e) => {
  const ev = e.target.closest(".ev");
  if (ev) {
    const b = findBc(ev.dataset.id);
    if (["complete", "revoked"].includes(b.status.lifeCycleStatus)) window.open(`https://www.youtube.com/watch?v=${enc(b.id)}`, "_blank", "noopener,noreferrer");
    else openEditor(b);
    return;
  }
  const day = e.target.closest(".day");
  if (!day) return;
  if (day.classList.contains("past")) { toast(t("Não é possível agendar em uma data passada"), true); return; }
  openEditor(null, { date: day.dataset.date });
});
$("#cal-prev").onclick = () => { shiftMonth(state.cal, -1); renderBigCalendar(); };
$("#cal-next").onclick = () => { shiftMonth(state.cal, 1); renderBigCalendar(); };
$("#cal-today").onclick = () => { const n = officialNow(); state.cal = { year: n.getFullYear(), month: n.getMonth() }; renderBigCalendar(); };

function shiftMonth(c, delta) {
  const d = new Date(c.year, c.month + delta, 1);
  c.year = d.getFullYear(); c.month = d.getMonth();
}

// =====================================================================
// Playlists
// =====================================================================
let playlistsReq = null;
function loadPlaylists() {
  playlistsReq ||= api("/playlists").then((list) => { state.playlists = list; return list; })
    .catch((e) => { playlistsReq = null; throw e; });
  return playlistsReq;
}

// selected: Set de ids, alterado direto pelas caixas. status: "loading", mensagem de erro ou "".
function renderPlaylistPicker(el, selected, status = "") {
  if (status === "loading") { el.innerHTML = `<span class="muted small">${t("Carregando playlists…")}</span>`; return; }
  if (status) { el.innerHTML = `<span class="rt-err small">${ic("alert")} ${esc(status)}</span>`; return; }
  const list = state.playlists || [];
  const missing = [...selected].filter((id) => !list.some((p) => p.id === id));
  const row = (id, title, extra) => `<label class="check pl"><input type="checkbox" data-pl="${esc(id)}" ${selected.has(id) ? "checked" : ""}>
    <span class="ellipsis">${title}</span>${extra ? ` <span class="muted small">${extra}</span>` : ""}</label>`;
  el.innerHTML = list.length || missing.length
    ? list.map((p) => row(p.id, esc(p.title), esc(privLabel(p.privacy)))).join("")
      + missing.map((id) => row(id, `<span class="muted">${t("(playlist não encontrada)")}</span>`, "")).join("")
    : `<span class="muted small">${t("Nenhuma playlist no canal. Crie uma no YouTube Studio.")}</span>`;
  el.onchange = (e) => {
    const id = e.target.dataset?.pl; if (!id) return;
    e.target.checked ? selected.add(id) : selected.delete(id);
  };
}

// =====================================================================
// Editor (criar / editar transmissão)
// =====================================================================
const ed = $("#ed");

function loadEditorPlaylists(b) {
  const el = $("#ed-playlists");
  state.edPlaylists = new Set();
  state.edPlaylistsOrig = b ? null : new Set();
  renderPlaylistPicker(el, state.edPlaylists, "loading");
  Promise.all([loadPlaylists(), b ? api(`/broadcasts/${enc(b.id)}/playlists`) : []]).then(([, ids]) => {
    if (state.editing !== b) return;  // o editor foi reaberto com outra transmissão
    if (b) { state.edPlaylistsOrig = new Set(ids); state.edPlaylists = new Set(ids); }
    renderPlaylistPicker(el, state.edPlaylists);
  }).catch((e) => { if (state.editing === b) renderPlaylistPicker(el, state.edPlaylists, e.message); });
}

function openEditor(b, preset = {}) {
  if (currentView() !== "editor") editorReturnView = currentView() || "broadcasts";
  state.editing = b;
  state.pendingThumb = null;
  ed.reset();

  $("#ed-heading").textContent = b ? t("Editar transmissão") : t("Nova transmissão");
  $("#ed-submit").textContent = b ? t("Salvar alterações") : t("Criar transmissão");

  if (b) {
    const s = b.snippet, cd = b.contentDetails || {}, job = activeJobFor(b.id);
    ed.title.value = s.title;
    ed.description.value = s.description ?? "";
    const st = isoParts(s.scheduledStartTime), en = isoParts(s.scheduledEndTime);
    ed.start_date.value = st.date; ed.start_time.value = st.time;
    ed.end_date.value = en.date; ed.end_time.value = en.time;
    ed.privacy.value = b.status.privacyStatus;
    ed.made_for_kids.checked = !!b.status.selfDeclaredMadeForKids;
    ed.latency.value = cd.latencyPreference || "normal";
    ed.enable_dvr.checked = cd.enableDvr !== false;
    ed.yt_auto_start.checked = !!cd.enableAutoStart;
    ed.yt_auto_stop.checked = !!cd.enableAutoStop;
    ed.schedule_start.checked = !!job;
    ed.schedule_stop.checked = !!job?.auto_stop;
    ed.wait_minutes.value = job?.wait_minutes ?? 15;
    $("#ed-job-state").innerHTML = job ? `${t("Agendador:")} <span class="pill ${job.state}">${jobLabel(job.state)}</span> ${esc(job.message ?? "")}` : "";
    state.edKey = state.edKeyOriginal = cd.boundStreamId || "";
    setThumbPreview(thumbUrl(b));
    $("#ed-studio").href = studioUrl(b.id);
  } else {
    const now = officialNow();
    const date = preset.date || dateKey(now);
    let time = "20:00";
    if (date === dateKey(now)) {
      const next = new Date(now.getTime() + 60 * 60000); next.setMinutes(0, 0, 0);
      time = dateKey(next) === date ? timeKey(next) : "23:30";
    }
    ed.start_date.value = date; ed.start_time.value = time;
    setEndFromDuration(60);
    $("#ed-job-state").textContent = "";
    state.edKeyOriginal = null;
    state.edKeyTouched = false;
    state.edKey = defaultKey();
    setThumbPreview("");
  }
  $("#ed-studio").hidden = !b;
  loadEditorPlaylists(b);
  const sd = new Date(`${ed.start_date.value}T00:00`);
  state.mini = { year: sd.getFullYear(), month: sd.getMonth() };
  renderMini(); renderEditorKeys(); updateWhenSummary();
  showView("editor");
  if (!state.streams.length) refreshSignal();
  if (!state.calBroadcasts) api("/broadcasts?status=all").then((all) => { state.calBroadcasts = all; renderMini(); }).catch(() => {});
  ed.title.focus();
}

// ---- mini calendário
function renderMini() {
  const { year, month } = state.mini;
  const today = dateKey(officialNow()), sel = ed.start_date.value;
  const evs = eventsByDay(state.calBroadcasts || state.broadcasts);
  $("#ed-mini").innerHTML = `
    <div class="cal-head"><button type="button" class="btn small" data-m="-1">‹</button>
      <div class="month">${monthTitle(year, month)}</div><button type="button" class="btn small" data-m="1">›</button></div>
    <div class="cal">${DOW.map((d) => `<div class="dow">${d[0]}</div>`).join("")}${monthCells(year, month).map((d) => {
      const k = dateKey(d);
      const cls = ["day", d.getMonth() !== month && "other", k === today && "today", k < today && "past", k === sel && "sel", evs[k] && "has"].filter(Boolean).join(" ");
      return `<div class="${cls}" data-date="${k}" title="${evs[k] ? esc(evs[k].map((b) => b.snippet.title).join("\n")) : ""}"><span class="n">${d.getDate()}</span></div>`;
    }).join("")}</div>`;
}

$("#ed-mini").addEventListener("click", (e) => {
  const m = e.target.closest("[data-m]");
  if (m) { shiftMonth(state.mini, +m.dataset.m); renderMini(); return; }
  const day = e.target.closest(".day");
  if (!day) return;
  if (day.classList.contains("past") && !state.editing) { toast(t("Data no passado"), true); return; }
  setStartDate(day.dataset.date);
});

function setStartDate(date) {
  const oldStart = partsDate(ed.start_date.value, ed.start_time.value);
  const oldEnd = partsDate(ed.end_date.value, ed.end_time.value);
  ed.start_date.value = date;
  if (oldStart && oldEnd) setEndFromDuration((oldEnd - oldStart) / 60000);
  const d = new Date(`${date}T00:00`);
  state.mini = { year: d.getFullYear(), month: d.getMonth() };
  renderMini(); updateWhenSummary();
}

function setEndFromDuration(minutes) {
  const start = partsDate(ed.start_date.value, ed.start_time.value);
  if (!start) return;
  const end = new Date(start.getTime() + minutes * 60000);
  ed.end_date.value = dateKey(end); ed.end_time.value = timeKey(end);
  updateWhenSummary();
}

$("#ed-quick-time").innerHTML = ["08:00", "10:00", "12:00", "15:00", "18:00", "19:00", "19:30", "20:00", "21:00"]
  .map((t) => `<button type="button" class="btn small" data-t="${t}">${t}</button>`).join("");
$("#ed-quick-time").addEventListener("click", (e) => {
  const t = e.target.dataset.t; if (!t) return;
  const oldStart = partsDate(ed.start_date.value, ed.start_time.value), oldEnd = partsDate(ed.end_date.value, ed.end_time.value);
  ed.start_time.value = t;
  if (oldStart && oldEnd) setEndFromDuration((oldEnd - oldStart) / 60000);
  updateWhenSummary();
});
$("#ed-quick-dur").insertAdjacentHTML("beforeend", [[30, "30 min"], [60, "1 h"], [90, "1h30"], [120, "2 h"], [180, "3 h"], [240, "4 h"]]
  .map(([m, l]) => `<button type="button" class="btn small" data-d="${m}">${l}</button>`).join("")
  + `<button type="button" class="btn small ghost" data-d="clear">${t("sem término")}</button>`);
$("#ed-quick-dur").addEventListener("click", (e) => {
  const d = e.target.dataset.d; if (!d) return;
  if (d === "clear") { ed.end_date.value = ""; ed.end_time.value = ""; ed.schedule_stop.checked = false; updateWhenSummary(); }
  else setEndFromDuration(+d);
});
ed.start_date.addEventListener("change", () => { if (ed.start_date.value) setStartDate(ed.start_date.value); });
[ed.start_time, ed.end_date, ed.end_time].forEach((i) => i.addEventListener("change", updateWhenSummary));

function updateWhenSummary() {
  const start = partsDate(ed.start_date.value, ed.start_time.value), end = partsDate(ed.end_date.value, ed.end_time.value);
  const el = $("#ed-when-summary");
  if (!start) { el.textContent = ""; return; }
  const warn = (msg) => ` · <span class="warn-txt">${ic("alert")} ${esc(msg)}</span>`;
  let html = esc(fmtLong(start));
  if (end) {
    const mins = Math.round((end - start) / 60000);
    html += mins > 0 ? " · " + esc(t("duração {d}", { d: `${Math.floor(mins / 60)}h${pad(mins % 60)}` })) : warn(t("término antes do início"));
  }
  const diff = start - officialNow();
  if (diff < 0 && !state.editing) html += warn(t("horário no passado"));
  else if (diff > 0) {
    const h = Math.floor(diff / 3600000), d = Math.floor(h / 24);
    html += " · " + esc(t("começa em {x}", { x: d ? `${d}d ${h % 24}h` : h ? `${h}h ${Math.floor(diff / 60000) % 60}min` : `${Math.ceil(diff / 60000)} min` }));
  }
  el.innerHTML = html;
}

// ---- escolha da chave
// Nova transmissão: sugere a chave que está recebendo sinal (ou a primeira).
function defaultKey() {
  const active = state.streams.find((s) => s.status?.streamStatus === "active");
  return (active || state.streams[0])?.id ?? "__new__";
}

function renderEditorKeys() {
  if (!state.editing && !state.edKeyTouched) state.edKey = defaultKey();
  const opts = [
    ...state.streams.map((s) => {
      const sig = streamSig(s);
      return { id: s.id, html: `<span class="name"><b>${esc(s.snippet.title)}</b> <span class="muted small">${esc(s.cdn?.ingestionType ?? "")}</span></span><span class="sig ${sig.cls}">${sig.text}</span>` };
    }),
    { id: "__new__", html: `<span class="name">+ ${t("Criar uma chave nova para esta transmissão")}</span>` },
    { id: "", html: `<span class="name muted">${t("Nenhuma (vincular depois)")}</span>` },
  ];
  $("#ed-keys").innerHTML = (!state.streamsAt ? `<div class="muted small">${t("Detectando chaves…")}</div>` : "") + opts.map((o) =>
    `<label class="keyopt ${o.id === state.edKey ? "sel" : ""}"><input type="radio" name="key" value="${esc(o.id)}" ${o.id === state.edKey ? "checked" : ""}>${o.html}</label>`).join("");
}
$("#ed-keys").addEventListener("change", (e) => { state.edKey = e.target.value; state.edKeyTouched = true; renderEditorKeys(); });

// ---- foto / miniatura
const thumbDrop = $("#ed-thumb"), thumbFile = $("#ed-thumb-file");
function setThumbPreview(url) {
  thumbDrop.style.backgroundImage = url ? `url('${url}')` : "";
  thumbDrop.classList.toggle("has", !!url);
}
function pickThumb(file) {
  if (!file.type.startsWith("image/")) { toast(t("Escolha um arquivo de imagem (JPG ou PNG)"), true); return; }
  if (file.size > 25 * 1024 * 1024) { toast(t("Imagem muito grande (máx. 25 MB)"), true); return; }
  state.pendingThumb = file;
  setThumbPreview(URL.createObjectURL(file));
}
thumbDrop.addEventListener("click", (e) => { if (!e.target.closest(".clear")) thumbFile.click(); });
thumbFile.addEventListener("change", () => { if (thumbFile.files[0]) pickThumb(thumbFile.files[0]); thumbFile.value = ""; });
thumbDrop.addEventListener("dragover", (e) => { e.preventDefault(); thumbDrop.classList.add("drag"); });
thumbDrop.addEventListener("dragleave", () => thumbDrop.classList.remove("drag"));
thumbDrop.addEventListener("drop", (e) => {
  e.preventDefault(); thumbDrop.classList.remove("drag");
  if (e.dataTransfer.files[0]) pickThumb(e.dataTransfer.files[0]);
});
$("#ed-thumb-clear").addEventListener("click", () => {
  state.pendingThumb = null;
  setThumbPreview(state.editing ? thumbUrl(state.editing) : "");
  if (state.editing) toast(t("Seleção desfeita. (O YouTube não permite remover a miniatura, só substituir.)"));
});

async function uploadThumb(id) {
  const fd = new FormData(); fd.append("file", state.pendingThumb);
  try {
    await api(`/broadcasts/${enc(id)}/thumbnail`, { method: "POST", body: fd });
    state.thumbBust[id] = Date.now();
    toast(t("Foto enviada"));
  } catch (e) { toast(t("Foto não enviada: {error}", { error: e.message }), true); }
}

// ---- salvar
ed.addEventListener("submit", async (e) => {
  e.preventDefault();
  const start = partsDate(ed.start_date.value, ed.start_time.value);
  const end = partsDate(ed.end_date.value, ed.end_time.value);
  if (!start) { toast(t("Informe data e hora de início"), true); return; }
  if ((ed.end_date.value || ed.end_time.value) && !end) { toast(t("Preencha data e hora do término (ou limpe os dois)"), true); return; }
  if (end && end <= start) { toast(t("O término deve ser depois do início"), true); return; }
  if (ed.schedule_stop.checked && !end) { toast(t("Para encerrar automaticamente, defina o término"), true); return; }

  const b = state.editing;
  if (!b && start < new Date(officialNow().getTime() - 60000)) { toast(t("O horário de início já passou (pela hora oficial)"), true); return; }

  const common = {
    title: ed.title.value.trim(), description: ed.description.value,
    scheduled_start: start.toISOString(), scheduled_end: end?.toISOString() ?? null,
    privacy: ed.privacy.value, latency: ed.latency.value,
    made_for_kids: ed.made_for_kids.checked, enable_dvr: ed.enable_dvr.checked,
    yt_auto_start: ed.yt_auto_start.checked, yt_auto_stop: ed.yt_auto_stop.checked,
    schedule_stop: ed.schedule_stop.checked, wait_minutes: +ed.wait_minutes.value,
  };
  const btn = $("#ed-submit");
  btn.disabled = true;
  try {
    let id, res;
    if (!b) {
      res = await act(() => api("/broadcasts", { method: "POST", body: {
        ...common,
        stream_id: state.edKey && state.edKey !== "__new__" ? state.edKey : null,
        create_stream: state.edKey === "__new__",
        schedule_start: ed.schedule_start.checked,
        playlist_ids: [...state.edPlaylists],
      } }), t("Transmissão criada"));
      id = res.broadcast.id;
    } else {
      const job = activeJobFor(b.id);
      const running = job && ["starting", "live"].includes(job.state);
      const body = { ...common, clear_end: !end && !!b.snippet.scheduledEndTime };
      if (state.edKey !== state.edKeyOriginal) {
        if (state.edKey === "__new__") body.create_stream = true;
        else body.stream_id = state.edKey;
      }
      if (!running && (ed.schedule_start.checked || job)) body.schedule_start = ed.schedule_start.checked;
      // Sem saber em quais playlists ela já está (falha ao consultar), só adiciona.
      const orig = state.edPlaylistsOrig ?? new Set();
      body.playlists_add = [...state.edPlaylists].filter((id) => !orig.has(id));
      body.playlists_remove = state.edPlaylistsOrig ? [...orig].filter((id) => !state.edPlaylists.has(id)) : [];
      res = await act(() => api(`/broadcasts/${enc(b.id)}`, { method: "PATCH", body }), t("Transmissão atualizada"));
      id = b.id;
    }
    res.warnings?.forEach((w) => toast(w, true));
    if (state.pendingThumb) await uploadThumb(id);
    invalidateBroadcasts();
    if (state.edKey === "__new__") refreshSignal();
    showView(editorReturnView === "editor" ? "broadcasts" : editorReturnView);
  } catch { /* erro já exibido */ } finally { btn.disabled = false; }
});

// =====================================================================
// Chaves de transmissão
// =====================================================================
function renderStreams() {
  const grid = $("#streams-grid");
  $("#streams-updated").textContent = state.streamsAt ? t("verificado às {time} · atualiza a cada 20 s", { time: state.streamsAt.toLocaleTimeString(LOCALE) }) : "";
  if (!state.streamsAt) { grid.innerHTML = `<div class="empty">${t("Detectando chaves…")}</div>`; return; }
  if (!state.streams.length) { grid.innerHTML = `<div class="empty">${t("Nenhuma chave de transmissão. Crie uma acima.")}</div>`; return; }
  const usedBy = (id) => [...(state.calBroadcasts || []), ...state.broadcasts]
    .filter((b, i, arr) => b.contentDetails?.boundStreamId === id && !["complete", "revoked"].includes(b.status.lifeCycleStatus)
      && arr.findIndex((x) => x.id === b.id) === i);
  grid.innerHTML = state.streams.map((s) => {
    const ing = s.cdn?.ingestionInfo ?? {}, sig = streamSig(s), health = s.status?.healthStatus;
    const uses = usedBy(s.id);
    return `<div class="stream ${sig.cls === "on" ? "on" : ""}">
      <div class="top"><span class="name" title="${esc(s.snippet.title)}">${esc(s.snippet.title)}</span><span class="sig big-sig ${sig.cls}">${sig.text}</span></div>
      <div class="muted small">${esc((s.cdn?.ingestionType ?? "").toUpperCase())} · ${s.contentDetails?.isReusable ? t("reutilizável") : t("uso único")}
        ${health?.status && s.status.streamStatus === "active" ? ` · ${t("saúde:")} <b>${esc(health.status)}</b>` : ""}
        ${health?.configurationIssues?.length ? `<br>${ic("alert")} ${esc(health.configurationIssues[0].description ?? health.configurationIssues[0].type)}` : ""}</div>
      <div class="kv">
        <span class="muted">${t("Servidor")}</span><span class="key">${esc(addrText(s.id, ing.ingestionAddress))}</span>
        ${addrCopyBtn(s.id, ing.ingestionAddress)}
        ${ing.backupIngestionAddress ? `<span class="muted">${t("Backup")}</span><span class="key">${esc(addrText(s.id, ing.backupIngestionAddress))}</span>
        ${addrCopyBtn(s.id, ing.backupIngestionAddress)}` : ""}
        <span class="muted">${t("Chave")}</span><span class="key" data-key-for="${esc(s.id)}">${state.shownKeys.has(s.id) && state.keys.has(s.id) ? esc(state.keys.get(s.id)) : "••••••••••••••"}</span>
        <span class="kv-btns"><button class="btn small" data-key-toggle="${esc(s.id)}">${state.shownKeys.has(s.id) ? t("ocultar") : t("mostrar")}</button><button class="btn small" data-key-copy="${esc(s.id)}">${t("copiar")}</button></span>
      </div>
      <div class="muted small">${uses.length ? t("Usada por: {list}", { list: uses.map((b) => esc(b.snippet.title)).join(", ") }) : t("Não vinculada a transmissões agendadas")}</div>
      <div class="stream-foot"><button class="btn small" data-action="delete-stream" data-arg="${esc(s.id)}">${ic("trash")} ${t("Apagar chave")}</button></div>
    </div>`;
  }).join("");
}

// A chave secreta não vem na listagem: é buscada só quando o usuário pede.
async function streamKey(id) {
  if (!state.keys.has(id)) state.keys.set(id, (await api(`/streams/${enc(id)}/key`)).key);
  return state.keys.get(id);
}

// Endereços HLS/DASH podem conter a chave: o servidor a troca por {chave}.
const KEY_MARK = "{chave}";
function addrText(id, addr) {
  if (!addr || !addr.includes(KEY_MARK)) return addr ?? "";
  const shown = state.shownKeys.has(id) && state.keys.has(id);
  return addr.split(KEY_MARK).join(shown ? state.keys.get(id) : "••••••");
}
function addrCopyBtn(id, addr) {
  if (addr && addr.includes(KEY_MARK))
    return `<button class="btn small" data-addr-copy="${esc(id)}" data-addr="${esc(addr)}">${t("copiar")}</button>`;
  return `<button class="btn small" data-copy="${esc(addr ?? "")}">${t("copiar")}</button>`;
}

$("#streams-grid").addEventListener("click", async (e) => {
  const c = e.target.closest("[data-copy]");
  if (c) { await navigator.clipboard.writeText(c.dataset.copy); toast(t("Copiado")); return; }
  const ac = e.target.closest("[data-addr-copy]");
  if (ac) {
    try {
      const key = await streamKey(ac.dataset.addrCopy);
      await navigator.clipboard.writeText(ac.dataset.addr.split(KEY_MARK).join(key));
      toast(t("Endereço copiado (contém a chave)"));
    } catch (err) { toast(err.message, true); }
    return;
  }
  const kc = e.target.closest("[data-key-copy]");
  if (kc) {
    try { await navigator.clipboard.writeText(await streamKey(kc.dataset.keyCopy)); toast(t("Chave copiada")); }
    catch (err) { toast(err.message, true); }
    return;
  }
  const tg = e.target.closest("[data-key-toggle]");
  if (tg) {
    const id = tg.dataset.keyToggle;
    if (state.shownKeys.has(id)) state.shownKeys.delete(id);
    else {
      try { await streamKey(id); state.shownKeys.add(id); } catch (err) { toast(err.message, true); return; }
    }
    renderStreams();
  }
});

async function createStream() {
  const title = $("#new-stream-title").value.trim();
  if (!title) { toast(t("Informe um nome para a chave"), true); $("#new-stream-title").focus(); return; }
  await act(() => api("/streams", { method: "POST", body: { title, ingestion_type: $("#new-stream-type").value } }), t("Chave criada"));
  $("#new-stream-title").value = "";
  refreshSignal();
}

async function deleteStream(id) {
  const s = state.streams.find((x) => x.id === id);
  if (s?.status?.streamStatus === "active" && !confirm(t("Esta chave está RECEBENDO SINAL agora. Apagar mesmo assim?"))) return;
  if (!confirm(t('Apagar a chave "{name}"? Encoders configurados com ela deixarão de funcionar.', { name: s?.snippet.title }))) return;
  await act(() => api(`/streams/${enc(id)}`, { method: "DELETE" }), t("Chave apagada"));
  state.keys.delete(id); state.shownKeys.delete(id);
  refreshSignal();
}

// =====================================================================
// Agendamentos e log
// =====================================================================
async function loadJobs(silent = false) {
  try { state.jobs = await api("/jobs"); } catch (e) { if (!silent) toast(e.message, true); return; }
  const el = $("#jobs-table");
  if (!state.jobs.length) { el.innerHTML = `<div class="empty">${t("Nenhum agendamento.")}</div>`; return; }
  el.innerHTML = `<table><thead><tr><th>${t("Transmissão")}</th><th>${t("Início")}</th><th>${t("Término")}</th><th>${t("Estado")}</th><th>${t("Detalhe")}</th><th></th></tr></thead><tbody>
    ${state.jobs.map((j) => `<tr>
      <td><b>${esc(j.title)}</b></td>
      <td>${fmt(j.start_at)}<br><span class="muted small">${t("espera {n} min", { n: j.wait_minutes })}</span></td>
      <td>${fmt(j.end_at)}${j.auto_stop ? `<br><span class="muted small">${t("encerra automaticamente")}</span>` : ""}</td>
      <td><span class="pill ${j.state}">${jobLabel(j.state)}</span></td>
      <td class="small">${esc(j.message)}</td>
      <td>${ACTIVE_JOB.includes(j.state) ? `<button class="btn small" data-action="cancel-job" data-arg="${Number(j.id)}">${t("Cancelar")}</button>` : ""}</td>
    </tr>`).join("")}</tbody></table>`;
}

async function cancelJob(id) {
  if (!confirm(t("Cancelar este agendamento? A transmissão no YouTube não é alterada."))) return;
  await act(() => api(`/jobs/${Number(id)}`, { method: "DELETE" }), t("Agendamento cancelado"));
  loadJobs();
}

async function loadEvents() {
  const evs = await api("/events").catch((e) => { toast(e.message, true); return []; });
  $("#events-table").innerHTML = evs.length
    ? `<table><thead><tr><th class="col-when">${t("Quando")}</th><th>${t("Mensagem")}</th></tr></thead><tbody>
      ${evs.map((e) => `<tr class="log-row ${esc(e.level)}"><td>${new Date(e.ts).toLocaleString(LOCALE)}</td><td class="selectable">${esc(e.message)}</td></tr>`).join("")}
      </tbody></table>`
    : `<div class="empty">${t("Sem eventos.")}</div>`;
}

setInterval(() => {
  if (!state.auth?.authenticated || document.hidden) return;
  const v = currentView();
  if (v === "jobs") loadJobs(true);
  if (v === "events") loadEvents();
  if (v === "routines" && !$("#dlg-routine").open) loadRoutines(true);
  if (v === "broadcasts" && state.jobs.some((j) => j.state === "starting")) loadBroadcasts();
}, 10000);

// =====================================================================
// Rotinas (transmissões recorrentes)
// =====================================================================
// Dias no formato do servidor: segunda = 0 ... domingo = 6. Na tela seguem a ordem do
// calendário (domingo primeiro); DOW[] é indexado como Date.getDay() (domingo = 0).
const pyToJs = (d) => (d + 1) % 7;
const jsToPy = (d) => (d + 6) % 7;
const RT_TOKENS = {
  "pt-BR": ["{data}", "{hora}", "{fim}", "{dia_semana}", "{dia}", "{mes}", "{mes_nome}", "{ano}", "{n}"],
  en: ["{date}", "{time}", "{end}", "{weekday}", "{day}", "{month}", "{month_name}", "{year}", "{n}"],
  es: ["{fecha}", "{hora}", "{fin}", "{dia_semana}", "{dia}", "{mes}", "{nombre_mes}", "{año}", "{n}"],
};
const RT_TOKEN_HELP = ["Data", "Hora de início", "Hora de término", "Dia da semana", "Dia (01–31)", "Mês (01–12)",
  "Nome do mês", "Ano", "Número sequencial (aumenta a cada transmissão)"];
const RT_AHEAD = [1, 2, 6, 12, 24, 48, 72, 168];
const aheadLabel = (h) => (h % 24 === 0 ? (h === 24 ? t("1 dia") : t("{n} dias", { n: h / 24 })) : h === 1 ? t("1 hora") : t("{n} horas", { n: h }));

function daysText(days) {
  const set = new Set(days);
  if (set.size === 7) return t("Todos os dias");
  if (set.size === 5 && [0, 1, 2, 3, 4].every((d) => set.has(d))) return t("Segunda a sexta");
  if (set.size === 2 && set.has(5) && set.has(6)) return t("Fins de semana");
  return [0, 1, 2, 3, 4, 5, 6].map(jsToPy).filter((d) => set.has(d)).map((d) => DOW[pyToJs(d)]).join(", ");
}

async function loadRoutines(silent = false) {
  const el = $("#routines-list");
  if (!state.routines.length && !silent) el.innerHTML = `<div class="empty">${t("Carregando…")}</div>`;
  try { state.routines = await api("/routines"); } catch (e) { if (!silent) el.innerHTML = `<div class="empty">${esc(e.message)}</div>`; return; }
  if (!state.streams.length && !silent) refreshSignal();
  renderRoutines();
}

function renderRoutines() {
  const el = $("#routines-list");
  if (!state.routines.length) {
    el.innerHTML = `<div class="empty">${t("Nenhuma rotina. Crie uma para transmitir toda semana nos mesmos dias e horários, com o título gerado automaticamente.")}<br><button class="btn primary" data-action="new-routine">+ ${t("Nova rotina")}</button></div>`;
    return;
  }
  const streamName = (id) => state.streams.find((s) => s.id === id)?.snippet.title;
  el.innerHTML = state.routines.map((r) => {
    const next = r.next?.[0];
    const runs = (r.runs || []).map((x) => `<span class="pill ${x.state === "created" ? "done" : x.state === "failed" ? "failed" : "starting"}" title="${esc(x.message ?? "")}">${esc(new Date(x.occurrence_at).toLocaleDateString(LOCALE))}</span>`).join("");
    return `<div class="rt ${r.enabled ? "" : "paused"}">
      <div class="info">
        <div class="title">${esc(r.name)} ${r.enabled ? "" : `<span class="pill">${t("Pausada")}</span>`}</div>
        <div class="meta">
          <span>${ic("repeat")} <b>${esc(daysText(r.weekdays))}</b></span>
          <span>${ic("clock")} <b>${esc(r.start_time)}${r.end_time ? ` – ${esc(r.end_time)}` : ""}</b></span>
          <span>${ic("key")} ${esc(streamName(r.stream_id) ?? t("chave vinculada"))}</span>
          ${state.streamsAt ? sigHtml(r.stream_id) : ""}
          <span>${esc(privLabel(r.privacy))}</span>
        </div>
        <div class="meta meta-job">
          ${r.enabled && next ? `<span>${ic("play")} ${t("Próxima:")} <b>${fmt(next.start_at)}</b> · <span class="rt-title">${esc(next.title)}</span></span>` : ""}
        </div>
        <div class="meta small">
          <span>${t("Cria no YouTube {x} antes", { x: esc(aheadLabel(r.ahead_hours)) })}</span>
          ${r.auto_stop ? `<span>${t("encerra automaticamente")}</span>` : ""}
          ${r.thumbnails?.length ? `<span>${ic("image")} ${esc(r.thumbnails.map((s) => (s === "all" ? t("todos os dias") : DOW[pyToJs(Number(s))])).join(", "))}</span>` : ""}
          <span>${t("espera {n} min", { n: Number(r.wait_minutes) })}</span>
          ${runs ? `<span class="rt-runs">${t("Últimas:")} ${runs}</span>` : ""}
        </div>
        ${r.last_error ? `<div class="rt-err small">${ic("alert")} ${esc(r.last_error)}</div>` : ""}
      </div>
      <div class="actions">
        <label class="switch" title="${r.enabled ? t("Pausar rotina") : t("Ativar rotina")}"><input type="checkbox" data-rt-toggle="${Number(r.id)}" ${r.enabled ? "checked" : ""}><span></span></label>
        <button class="btn small" data-action="recreate-routine" data-arg="${Number(r.id)}" title="${t("Criar de novo as transmissões futuras que foram excluídas no YouTube")}">${ic("refresh")} ${t("Recriar")}</button>
        <button class="btn small" data-action="edit-routine" data-arg="${Number(r.id)}">${ic("edit")} ${t("Editar")}</button>
        <button class="btn small icon-only" data-action="delete-routine" data-arg="${Number(r.id)}" title="${t("Excluir")}" aria-label="${t("Excluir")}">${ic("trash")}</button>
      </div>
    </div>`;
  }).join("");
}

$("#routines-list").addEventListener("change", async (e) => {
  const id = e.target.dataset?.rtToggle;
  if (!id) return;
  const enabled = e.target.checked;
  if (!enabled && !confirm(t("Pausar a rotina? Ela deixa de criar transmissões e o início automático das transmissões que ela já criou é cancelado até você reativá-la."))) {
    e.target.checked = true; return;
  }
  try {
    const r = await act(() => api(`/routines/${Number(id)}/enabled`, { method: "PUT", body: { enabled } }),
      enabled ? t("Rotina ativada") : t("Rotina pausada"));
    if (r.affected_jobs) toast(enabled ? t("{n} início(s) automático(s) reativado(s)", { n: r.affected_jobs }) : t("{n} início(s) automático(s) cancelado(s)", { n: r.affected_jobs }));
  } catch { /* erro já exibido */ }
  loadRoutines(true);
});

// ---- diálogo
const rtForm = $("#routine-form");
let rtLastField = null, rtPreviewTimer = null, rtPreviewSeq = 0;

function renderRtDays() {
  $("#rt-days").innerHTML = DOW.map((name, js) => {
    const py = jsToPy(js);
    return `<button type="button" class="day-chip ${state.rtDays.has(py) ? "on" : ""}" data-day="${py}" aria-pressed="${state.rtDays.has(py)}">${esc(name)}</button>`;
  }).join("");
}

function buildRoutineDialog() {
  $("#rt-day-presets").innerHTML = [["weekdays", t("Segunda a sexta")], ["weekend", t("Fins de semana")], ["all", t("Todos os dias")], ["none", t("Limpar")]]
    .map(([k, l]) => `<button type="button" class="btn small ghost" data-preset="${k}">${esc(l)}</button>`).join("");
  const toks = RT_TOKENS[LANG] || RT_TOKENS.en;
  $("#rt-tokens").innerHTML = toks.map((tk, i) => `<button type="button" class="btn small" data-token="${esc(tk)}" title="${esc(t(RT_TOKEN_HELP[i]))}">${esc(tk)}</button>`).join("");
}

$("#rt-days").addEventListener("click", (e) => {
  const b = e.target.closest("[data-day]"); if (!b) return;
  const d = Number(b.dataset.day);
  state.rtDays.has(d) ? state.rtDays.delete(d) : state.rtDays.add(d);
  renderRtDays(); renderRtThumbs(); schedulePreview();
});
$("#rt-day-presets").addEventListener("click", (e) => {
  const k = e.target.dataset.preset; if (!k) return;
  state.rtDays = new Set({ weekdays: [0, 1, 2, 3, 4], weekend: [5, 6], all: [0, 1, 2, 3, 4, 5, 6], none: [] }[k]);
  renderRtDays(); renderRtThumbs(); schedulePreview();
});
[rtForm.title_template, rtForm.description_template].forEach((f) => f.addEventListener("focus", () => { rtLastField = f; }));
$("#rt-tokens").addEventListener("click", (e) => {
  const tk = e.target.dataset.token; if (!tk) return;
  const f = rtLastField || rtForm.title_template;
  const start = f.selectionStart ?? f.value.length, end = f.selectionEnd ?? f.value.length;
  f.setRangeText(tk, start, end, "end");
  f.focus(); schedulePreview();
});
["input", "change"].forEach((ev) => rtForm.addEventListener(ev, (e) => {
  if (["title_template", "start_time", "end_time", "next_number"].includes(e.target.name)) schedulePreview();
}));

function schedulePreview() {
  clearTimeout(rtPreviewTimer);
  rtPreviewTimer = setTimeout(renderRtPreview, 300);
}

async function renderRtPreview() {
  const el = $("#rt-preview");
  const f = rtForm;
  if (!state.rtDays.size || !f.start_time.value) { el.innerHTML = `<span class="muted small">${t("Escolha os dias e o horário para ver as próximas transmissões.")}</span>`; return; }
  const seq = ++rtPreviewSeq;
  try {
    const res = await api("/routines/preview", { method: "POST", body: {
      weekdays: [...state.rtDays], start_time: f.start_time.value, end_time: f.end_time.value || null,
      title_template: f.title_template.value.trim(), next_number: Math.max(0, Number(f.next_number.value) || 0),
    } });
    if (seq !== rtPreviewSeq) return;  // chegou uma resposta mais nova
    const dur = res.duration_minutes;
    el.innerHTML = `<div class="muted small">${t("Próximas transmissões")}${dur ? ` · ${t("duração {d}", { d: `${Math.floor(dur / 60)}h${pad(dur % 60)}` })}` : ""}</div>`
      + res.next.map((o) => `<div class="rt-prev-row"><span class="when">${esc(fmtLong(new Date(o.start_at)))}</span><span class="rt-title">${esc(o.title)}</span></div>`).join("");
  } catch (e) {
    if (seq === rtPreviewSeq) el.innerHTML = `<span class="rt-err small">${esc(e.message)}</span>`;
  }
}

// ---- miniaturas da rotina (geral e por dia da semana)
// A imagem é buscada com o token da API (um <img src> não mandaria o cabeçalho) e mostrada via blob:.
async function fetchRoutineThumb(id, slot) {
  const r = await fetch(`/api/routines/${Number(id)}/thumbnails/${enc(slot)}`,
    { headers: { "X-Stream-Scheduler-Token": API_TOKEN }, credentials: "omit", cache: "no-store" });
  return r.ok ? URL.createObjectURL(await r.blob()) : "";
}

function clearRtThumbs() {
  for (const v of state.rtThumbs.values()) if (v.url) URL.revokeObjectURL(v.url);
  state.rtThumbs = new Map();
}

function renderRtThumbs() {
  const slots = ["all", ...[0, 1, 2, 3, 4, 5, 6].map(jsToPy).filter((d) => state.rtDays.has(d)).map(String)];
  $("#rt-thumbs").innerHTML = slots.map((slot) => {
    const v = state.rtThumbs.get(slot), has = v && !v.remove && v.url;
    const label = slot === "all" ? t("Todos os dias") : DOW[pyToJs(Number(slot))];
    // A URL é sempre blob: criada aqui (nunca vem do servidor ou do usuário).
    return `<button type="button" class="rt-thumb ${has ? "has" : ""}" data-thumb-slot="${slot}" style="${has ? `background-image:url('${v.url}')` : ""}">
      <span class="lbl">${has ? "" : "+ "}${esc(label)}</span>
      ${has ? `<span class="x" data-thumb-remove="${slot}" title="${t("Remover")}">${ic("close")}</span>` : ""}</button>`;
  }).join("");
}

let rtThumbSlot = null;
$("#rt-thumbs").addEventListener("click", (e) => {
  const rm = e.target.closest("[data-thumb-remove]");
  if (rm) {
    const slot = rm.dataset.thumbRemove, v = state.rtThumbs.get(slot);
    if (v?.url) URL.revokeObjectURL(v.url);
    state.rtThumbs.set(slot, { url: "", file: null, existing: v?.existing, remove: true });
    renderRtThumbs(); return;
  }
  const tile = e.target.closest("[data-thumb-slot]");
  if (!tile) return;
  rtThumbSlot = tile.dataset.thumbSlot;
  $("#rt-thumb-file").click();
});
$("#rt-thumb-file").addEventListener("change", (e) => {
  const file = e.target.files[0]; e.target.value = "";
  if (!file || !rtThumbSlot) return;
  if (!file.type.startsWith("image/")) { toast(t("Escolha um arquivo de imagem (JPG ou PNG)"), true); return; }
  if (file.size > 25 * 1024 * 1024) { toast(t("Imagem muito grande (máx. 25 MB)"), true); return; }
  const old = state.rtThumbs.get(rtThumbSlot);
  if (old?.url) URL.revokeObjectURL(old.url);
  state.rtThumbs.set(rtThumbSlot, { url: URL.createObjectURL(file), file, existing: old?.existing, remove: false });
  renderRtThumbs();
});

async function saveRtThumbs(id) {
  for (const [slot, v] of state.rtThumbs) {
    try {
      if (v.file) {
        const fd = new FormData(); fd.append("file", v.file);
        await api(`/routines/${Number(id)}/thumbnails/${enc(slot)}`, { method: "PUT", body: fd });
      } else if (v.remove && v.existing) {
        await api(`/routines/${Number(id)}/thumbnails/${enc(slot)}`, { method: "DELETE" });
      }
    } catch (e) { toast(t("Miniatura não salva: {error}", { error: e.message }), true); }
  }
}

function fillRtStreams(selected) {
  const sel = rtForm.stream_id;
  const opts = state.streams.map((s) => `<option value="${esc(s.id)}">${esc(s.snippet.title)} (${esc((s.cdn?.ingestionType ?? "").toUpperCase())})</option>`);
  if (selected && !state.streams.some((s) => s.id === selected)) opts.unshift(`<option value="${esc(selected)}">${t("(chave não encontrada)")}</option>`);
  sel.innerHTML = (opts.length ? "" : `<option value="">${t("Nenhuma chave: crie uma em Chaves e sinal")}</option>`) + opts.join("");
  sel.value = selected || defaultKey();
  if (sel.value === "__new__") sel.value = "";
}

async function openRoutine(r) {
  if (!state.streams.length) await refreshSignal();
  state.rtEditing = r;
  rtForm.reset();
  $("#rt-heading").textContent = r ? t("Editar rotina") : t("Nova rotina");
  if (r) {
    for (const k of ["name", "start_time", "title_template", "description_template", "privacy", "latency", "wait_minutes", "next_number"]) rtForm[k].value = r[k] ?? "";
    rtForm.end_time.value = r.end_time ?? "";
    for (const k of ["auto_stop", "enable_dvr", "made_for_kids", "enabled"]) rtForm[k].checked = !!r[k];
    state.rtDays = new Set(r.weekdays);
  } else {
    rtForm.start_time.value = "19:30"; rtForm.end_time.value = "21:00";
    rtForm.title_template.value = t("Ao vivo · {dia_semana}, {data} às {hora}");
    state.rtDays = new Set([6]);
  }
  const ahead = Number(r?.ahead_hours ?? 24);
  $("#rt-ahead").innerHTML = [...new Set([...RT_AHEAD, ahead])].sort((a, b) => a - b)
    .map((h) => `<option value="${h}">${esc(aheadLabel(h))}</option>`).join("");
  rtForm.ahead_hours.value = String(ahead);
  fillRtStreams(r?.stream_id);
  state.rtPlaylists = new Set(r?.playlist_ids ?? []);
  const plEl = $("#rt-playlists");
  renderPlaylistPicker(plEl, state.rtPlaylists, "loading");
  loadPlaylists().then(() => { if (state.rtEditing === r) renderPlaylistPicker(plEl, state.rtPlaylists); })
    .catch((e) => { if (state.rtEditing === r) renderPlaylistPicker(plEl, state.rtPlaylists, e.message); });
  $("#rt-apply-box").hidden = !r;
  rtForm.apply_existing.checked = true;
  rtLastField = null;
  clearRtThumbs();
  renderRtDays(); renderRtThumbs(); renderRtPreview();
  $("#dlg-routine").showModal();
  rtForm.name.focus();
  if (r?.thumbnails?.length) {
    const loaded = await Promise.all(r.thumbnails.map(async (slot) => [slot, await fetchRoutineThumb(r.id, slot).catch(() => "")]));
    if (state.rtEditing !== r) { loaded.forEach(([, u]) => u && URL.revokeObjectURL(u)); return; }  // diálogo trocou
    for (const [slot, url] of loaded) if (!state.rtThumbs.has(slot)) state.rtThumbs.set(slot, { url, file: null, existing: true, remove: false });
    renderRtThumbs();
  }
}

rtForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const f = rtForm;
  if (!state.rtDays.size) { toast(t("Escolha pelo menos um dia da semana"), true); return; }
  if (!f.stream_id.value) { toast(t("Escolha a chave de transmissão"), true); return; }
  if (f.auto_stop.checked && !f.end_time.value) { toast(t("Para encerrar automaticamente, defina o término"), true); return; }
  const body = {
    name: f.name.value.trim(), enabled: f.enabled.checked, weekdays: [...state.rtDays],
    start_time: f.start_time.value, end_time: f.end_time.value || null,
    title_template: f.title_template.value.trim(), description_template: f.description_template.value,
    privacy: f.privacy.value, latency: f.latency.value, made_for_kids: f.made_for_kids.checked,
    enable_dvr: f.enable_dvr.checked, stream_id: f.stream_id.value, auto_stop: f.auto_stop.checked,
    wait_minutes: Number(f.wait_minutes.value), ahead_hours: Number(f.ahead_hours.value),
    next_number: Number(f.next_number.value), playlist_ids: [...state.rtPlaylists],
  };
  const btn = $("#rt-submit");
  btn.disabled = true;
  try {
    const r = state.rtEditing;
    let saved;
    if (r) {
      // Miniaturas antes: assim as transmissões já criadas recebem a imagem nova.
      const thumbsChanged = [...state.rtThumbs.values()].some((v) => v.file || (v.remove && v.existing));
      await saveRtThumbs(r.id);
      Object.assign(body, { apply_existing: f.apply_existing.checked, thumbs_changed: thumbsChanged });
      if (body.apply_existing) toast(t("Salvando e atualizando as transmissões já criadas no YouTube…"));
      saved = await act(() => api(`/routines/${Number(r.id)}`, { method: "PUT", body }), t("Rotina atualizada"));
      const ap = saved.applied;
      if (ap?.updated) toast(t("{n} transmissão(ões) já criada(s) atualizada(s) no YouTube", { n: ap.updated }));
      if (ap?.kept) toast(t("{n} transmissão(ões) de dias tirados da rotina ficaram como estavam", { n: ap.kept }));
      ap?.errors?.forEach((msg) => toast(msg, true));
    } else {
      saved = await act(() => api("/routines", { method: "POST", body }), t("Rotina criada"));
      await saveRtThumbs(saved.id);
    }
    $("#dlg-routine").close();
    clearRtThumbs();
    invalidateBroadcasts();
    loadRoutines(true);
  } catch { /* erro já exibido; o formulário continua aberto */ } finally { btn.disabled = false; }
});

async function recreateRoutine(id) {
  const r = state.routines.find((x) => x.id === Number(id));
  if (!r) return;
  if (!confirm(t('Recriar as transmissões futuras da rotina "{name}"?\n\nO app confere no YouTube quais transmissões já criadas pela rotina não existem mais (excluídas no YouTube Studio, por exemplo) e cria essas datas de novo. As que ainda existem não mudam.', { name: r.name }))) return;
  const res = await act(() => api(`/routines/${Number(id)}/recreate`, { method: "POST" }));
  toast(res.freed ? t("{n} transmissão(ões) será(ão) criada(s) de novo em instantes", { n: res.freed }) : t("Nenhuma transmissão excluída: nada a recriar"));
  invalidateBroadcasts();
  setTimeout(() => loadRoutines(true), 4000);
}

async function deleteRoutine(id) {
  const r = state.routines.find((x) => x.id === Number(id));
  if (!r) return;
  if (!confirm(t('Excluir a rotina "{name}"?\n\nO início automático das transmissões que ela já criou é cancelado. As transmissões continuam no YouTube (exclua-as em Transmissões, se quiser).', { name: r.name }))) return;
  const res = await act(() => api(`/routines/${Number(id)}`, { method: "DELETE" }), t("Rotina excluída"));
  if (res?.cancelled_jobs) toast(t("{n} início(s) automático(s) cancelado(s)", { n: res.cancelled_jobs }));
  loadRoutines(true);
}

// =====================================================================
// Configurações
// =====================================================================
async function renderSettings() {
  const [info, auto, time] = await Promise.all([
    api("/app").catch(() => ({})), api("/app/autostart").catch(() => ({ supported: false })), api("/time").catch(() => null),
  ]);
  const a = state.auth || {};
  const osName = auto.os_name || t("sistema");
  const langs = info.languages ?? { "pt-BR": "Português (Brasil)", en: "English", es: "Español" };
  $("#settings-body").innerHTML = `
    <div class="card setting">
      <div class="txt"><h3>${t("Conta do YouTube")}</h3>
        <div class="muted">${a.authenticated ? t("Conectado ao canal {name}", { name: `<b>${esc(a.channel?.title ?? "")}</b>` }) : t("Não conectado")}</div></div>
      ${a.authenticated ? `<button class="btn" data-action="logout">${t("Desconectar")}</button>` : `<button class="btn primary" data-action="goto-setup">${t("Conectar")}</button>`}
    </div>
    <div class="card setting">
      <div class="txt"><h3>${t("Idioma")}</h3>
        <div class="muted">${t("Idioma da interface, das mensagens do agendador e da bandeja.")}</div></div>
      <select id="language" aria-label="${t("Idioma")}">${Object.entries(langs).map(([code, name]) => `<option value="${esc(code)}" ${code === LANG ? "selected" : ""}>${esc(name)}</option>`).join("")}</select>
    </div>
    <div class="card setting">
      <div class="txt"><h3>${t("Iniciar com o {os}", { os: esc(osName) })}</h3>
        <div class="muted">${t("Abre o app minimizado na bandeja ao ligar o computador, para que os agendamentos sempre rodem.")}</div></div>
      ${auto.supported ? `<label class="switch"><input type="checkbox" id="autostart" ${auto.enabled ? "checked" : ""}><span></span></label>` : `<span class="muted">${t("indisponível")}</span>`}
    </div>
    <div class="card setting">
      <div class="txt"><h3>${t("Hora oficial")}</h3>
        <div class="muted">${time?.synced ? t("Sincronizada via {src} · desvio do relógio do PC: {off} s · última sincronização {when}", { src: esc(time.source), off: `${time.offset_seconds >= 0 ? "+" : ""}${time.offset_seconds}`, when: fmt(time.synced_at) })
          : t("Não sincronizada (detalhes no Log)")}</div></div>
      <button class="btn" data-action="sync-time">${t("Sincronizar agora")}</button>
    </div>
    <div class="card setting">
      <div class="txt"><h3>${t("Credenciais do Google Cloud")}</h3><div class="muted small selectable">${esc(a.client_secret_path ?? "")}</div></div>
      <button class="btn" data-action="replace-secret">${t("Importar outro arquivo")}</button>
      <input type="file" id="secret-file" accept=".json,application/json" hidden>
    </div>
    <div class="card"><h3>${t("Sobre")}</h3><div class="muted small selectable">${esc(info.name ?? "Stream Scheduler")} ${esc(info.version ?? "")}<br>${t("Dados:")} ${esc(info.data_dir ?? "")}<br>${t("Licença GPL-3.0 · sem telemetria: nada é enviado ao desenvolvedor.")}</div>${legalHtml()}</div>`;
  $("#autostart")?.addEventListener("change", async (e) => {
    try { await act(() => api("/app/autostart", { method: "PUT", body: { enabled: e.target.checked } }), e.target.checked ? t("Vai iniciar com o {os}", { os: osName }) : t("Não vai mais iniciar com o {os}", { os: osName })); }
    catch { e.target.checked = !e.target.checked; }
  });
  $("#language").addEventListener("change", async (e) => {
    try { await api("/app/language", { method: "PUT", body: { language: e.target.value } }); location.reload(); }
    catch { e.target.value = LANG; }
  });
}

// =====================================================================
// Ações (um único listener; sem handlers inline, o que permite uma CSP
// que bloqueia qualquer script injetado na página)
// =====================================================================
const ACTIONS = {
  "reload-broadcasts": () => loadBroadcasts(),
  "reload-calendar": () => loadCalendar(true),
  "reload-jobs": () => loadJobs(),
  "reload-events": () => loadEvents(),
  "detect": () => refreshSignal(true),
  "editor-cancel": () => showView(editorReturnView),
  "create-stream": () => createStream(),
  "new-broadcast": () => openEditor(null),
  "login": () => login(),
  "logout": () => logout(),
  "replace-secret": () => replaceSecret(),
  "goto-setup": () => showView("setup"),
  "sync-time": () => loadTime(true).then(renderSettings),
  "start-now": (id) => startNow(id),
  "end": (id) => endBroadcast(id),
  "edit": (id) => openEditor(findBc(id)),
  "schedule": (id) => openSchedule(id),
  "delete-broadcast": (id) => deleteBroadcast(id),
  "delete-stream": (id) => deleteStream(id),
  "cancel-job": (id) => cancelJob(id),
  "reload-routines": () => loadRoutines(),
  "new-routine": () => openRoutine(null),
  "edit-routine": (id) => openRoutine(state.routines.find((r) => r.id === Number(id))),
  "delete-routine": (id) => deleteRoutine(id),
  "recreate-routine": (id) => recreateRoutine(id),
  "routine-cancel": () => { $("#dlg-routine").close(); clearRtThumbs(); },
};
document.addEventListener("click", (e) => {
  const el = e.target.closest("[data-action]");
  if (!el) return;
  const fn = Object.hasOwn(ACTIONS, el.dataset.action) ? ACTIONS[el.dataset.action] : null;
  if (!fn) return;
  e.preventDefault();
  Promise.resolve(fn(el.dataset.arg)).catch(() => { /* erro já exibido */ });
});

// =====================================================================
// Início
// =====================================================================
(async () => {
  await ensureApiToken().catch(() => {});
  const info = await api("/app").catch(() => ({}));
  i18nReady(info.language);
  fillIcons();
  buildCalendarNames();
  buildRoutineDialog();
  if (info.version) $("#app-version").textContent = `v${info.version}`;
  loadTime();
  try { await refreshAuth(); } catch (e) { toast(t("Falha ao falar com o servidor local: {error}", { error: e.message }), true); }
})();
