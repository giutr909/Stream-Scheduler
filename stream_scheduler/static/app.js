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
const fmt = (iso) => (iso ? new Date(iso).toLocaleString("pt-BR", { dateStyle: "short", timeStyle: "short" }) : "—");
const fmtLong = (d) => d.toLocaleString("pt-BR", { weekday: "long", day: "2-digit", month: "long", hour: "2-digit", minute: "2-digit" });

const LIFE = { created: "Incompleta", ready: "Pronta", testing: "Em teste", testStarting: "Iniciando teste",
  live: "AO VIVO", liveStarting: "Entrando no ar", complete: "Encerrada", revoked: "Revogada" };
const JOB = { pending: "Aguardando", starting: "Iniciando", live: "No ar", done: "Concluído", failed: "Falhou", cancelled: "Cancelado" };
const PRIV = { private: "Privada", unlisted: "Não listada", public: "Pública" };
const ACTIVE_JOB = ["pending", "starting", "live"];

function toast(msg, err = false) {
  const el = document.createElement("div");
  el.textContent = msg;
  if (err) el.className = "err";
  $("#toast").appendChild(el);
  setTimeout(() => el.remove(), err ? 9000 : 4000);
}

// ---- token secreto da API (entregue pelo app no fragmento #k=… da URL)
// Fica só nesta janela (sessionStorage) e é removido da barra de endereço.
const API_TOKEN = (() => {
  const params = new URLSearchParams(location.hash.slice(1));
  const fromUrl = params.get("k");
  if (fromUrl) {
    sessionStorage.setItem("ss-token", fromUrl);
    const view = params.get("v");
    history.replaceState(null, "", location.pathname + (view ? `#${view}` : ""));
  }
  return fromUrl || sessionStorage.getItem("ss-token") || "";
})();

const enc = encodeURIComponent;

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
    if (r.status === 401) msg = "Sessão inválida. Feche e abra o Stream Scheduler novamente.";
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
const SAFE_THUMB = /^https:\/\/i[0-9]?\.ytimg\.com\/[A-Za-z0-9_\-./]+$/;
const thumbUrl = (b) => {
  const t = b.snippet.thumbnails || {};
  const url = (t.maxres || t.standard || t.high || t.medium || t.default || {}).url;
  if (!url || !SAFE_THUMB.test(url)) return "";
  return url + (state.thumbBust[b.id] ? `?t=${Number(state.thumbBust[b.id])}` : "");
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
      info.textContent = `hora oficial · ${t.source.replace(/^(NTP|HTTPS?) (https:\/\/)?/, "")} · PC ${off >= 0 ? "atrasado" : "adiantado"} ${Math.abs(off).toFixed(1)} s`;
      info.classList.toggle("bad", Math.abs(off) > 2);
    } else {
      info.textContent = "sem hora oficial — usando relógio do PC";
      info.classList.add("bad");
    }
    if (force) toast("Hora oficial sincronizada");
    return t;
  } catch (e) {
    if (force) toast(e.message, true);
  }
}
$("#clock").addEventListener("click", () => loadTime(true));
setInterval(() => { $("#clock-time").textContent = officialNow().toLocaleTimeString("pt-BR"); }, 250);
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
     jobs: loadJobs, events: loadEvents, settings: renderSettings })[name]?.();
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
    acc.innerHTML = `${ch?.thumbnail ? `<img src="${esc(ch.thumbnail)}" alt="">` : ""}<span class="ellipsis">${esc(ch?.title ?? "Conta conectada")}</span>`;
    if (["setup", undefined].includes(currentView())) {
      const v = location.hash.slice(1);
      if (v === "new") openEditor(null);
      else showView(v && $("#view-" + v) ? v : "broadcasts");
    }
    refreshSignal();
  } else {
    acc.innerHTML = `<span>Não conectado</span>`;
    renderSetup(a);
    if (currentView() !== "settings") showView("setup");
  }
  return a;
}

const LEGAL = `<p class="legal small muted">Ao conectar sua conta você concorda com os
  <a href="https://www.youtube.com/t/terms" target="_blank" rel="noopener noreferrer">Termos de Serviço do YouTube</a>.
  O acesso aos dados segue a <a href="https://policies.google.com/privacy" target="_blank" rel="noopener noreferrer">Política de Privacidade do Google</a>
  e a <a href="https://github.com/giutr909/Stream-Scheduler/blob/main/PRIVACY.md" target="_blank" rel="noopener noreferrer">Política de Privacidade do Stream Scheduler</a>.
  Você pode revogar o acesso a qualquer momento em Configurações → Desconectar ou em
  <a href="https://myaccount.google.com/permissions" target="_blank" rel="noopener noreferrer">myaccount.google.com/permissions</a>.</p>`;

function renderSetup(a) {
  const body = $("#setup-body");
  if (!a.has_client_secret) {
    body.innerHTML = `
      <h2>Bem-vindo! Vamos conectar ao YouTube</h2>
      <p class="muted">O app usa a API oficial do YouTube. Na primeira vez é preciso criar uma credencial gratuita no Google Cloud (5 minutos):</p>
      <ol>
        <li>Acesse <b>console.cloud.google.com</b> e crie um projeto.</li>
        <li><b>APIs e serviços → Biblioteca</b> → ative a <b>YouTube Data API v3</b>.</li>
        <li><b>Tela de consentimento OAuth</b> → tipo <b>Externo</b> → adicione seu e-mail em <b>Usuários de teste</b>.</li>
        <li><b>Credenciais → Criar credenciais → ID do cliente OAuth</b> → tipo <b>App para computador</b>.</li>
        <li>Clique em <b>Fazer download do JSON</b> e importe o arquivo abaixo.</li>
      </ol>
      <div class="drop" id="secret-drop">Arraste o arquivo <b>client_secret….json</b> aqui ou clique para escolher</div>
      <input type="file" id="secret-file" accept=".json,application/json" hidden>
      ${LEGAL}`;
    setupDrop($("#secret-drop"), $("#secret-file"), uploadClientSecret);
  } else if (a.login_in_progress) {
    body.innerHTML = `<h2>Conectando…</h2><p>Conclua o login na janela do navegador que foi aberta e autorize o acesso ao YouTube. Esta tela atualiza sozinha.</p>`;
  } else {
    body.innerHTML = `
      <h2>Conectar conta do YouTube</h2>
      <p class="muted">Credenciais importadas. Agora faça login com a conta Google dona do canal.
      O navegador vai abrir para você autorizar o acesso.</p>
      <div class="setup-actions">
        <button class="btn primary" data-action="login">Conectar conta do YouTube</button>
        <button class="btn ghost" data-action="replace-secret">Trocar arquivo de credenciais</button>
      </div>
      ${LEGAL}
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
  await act(() => api("/auth/client-secret", { method: "POST", body: fd }), "Credenciais importadas");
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
  if (!confirm("Desconectar a conta do YouTube? Agendamentos pendentes não serão executados até reconectar.")) return;
  await act(() => api("/auth/logout", { method: "POST" }), "Conta desconectada");
  state.keys.clear(); state.shownKeys.clear();
  refreshAuth();
}

// =====================================================================
// Sinal do encoder (detecção nas chaves)
// =====================================================================
function streamSig(s) {
  if (!s) return { cls: "off", text: "chave não encontrada" };
  const st = s.status?.streamStatus, health = s.status?.healthStatus?.status;
  if (st === "active") {
    if (health === "bad" || health === "revoked") return { cls: "bad", text: "SINAL ON · instável" };
    return { cls: "on", text: "SINAL ON" };
  }
  if (st === "error") return { cls: "bad", text: "ERRO NA CHAVE" };
  return { cls: "off", text: "SINAL OFF" };
}

function sigHtml(streamId) {
  if (!streamId) return `<span class="sig off">sem chave</span>`;
  const sig = streamSig(state.streams.find((s) => s.id === streamId));
  return `<span class="sig ${sig.cls}" data-sig="${esc(streamId)}">${sig.text}</span>`;
}

async function refreshSignal(manual = false) {
  if (!state.auth?.authenticated) return;
  try {
    state.streams = await api("/streams");
    state.streamsAt = officialNow();
  } catch (e) {
    if (manual) toast(e.message, true);
    return;
  }
  updateSignalUI();
  if (manual) toast(`${state.streams.length} chave(s) detectada(s)`);
}

function updateSignalUI() {
  const on = state.streams.filter((s) => s.status?.streamStatus === "active");
  const badge = $("#signal-badge");
  badge.classList.toggle("on", on.length > 0);
  $("#signal-text").textContent = !state.streamsAt ? "Encoder: verificando…"
    : on.length === 0 ? "Encoder: SEM SINAL"
    : on.length === 1 ? `Encoder: SINAL ON · ${on[0].snippet.title}`
    : `Encoder: SINAL ON em ${on.length} chaves`;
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

// Verifica o sinal a cada 20 s (1 unidade de cota por consulta) com a janela visível.
setInterval(() => { if (!document.hidden) refreshSignal(); }, 20000);
document.addEventListener("visibilitychange", () => { if (!document.hidden) refreshSignal(); });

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
  if (!state.broadcasts.length) el.innerHTML = `<div class="empty">Carregando…</div>`;
  try {
    const [bcs] = await Promise.all([api("/broadcasts?status=" + state.filter), loadJobs(true)]);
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
    el.innerHTML = `<div class="empty">Nenhuma transmissão aqui.<br><button class="btn primary" data-action="new-broadcast">+ Nova transmissão</button></div>`;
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
      <div class="thumb" style="${thumb ? `background-image:url('${esc(thumb)}')` : ""}"><span class="pill ${esc(life)}">${esc(LIFE[life] ?? life)}</span></div>
      <div class="info">
        <div class="title" title="${esc(b.snippet.title)}">${esc(b.snippet.title)}</div>
        <div class="meta">
          <span>🗓 <b>${fmt(b.snippet.scheduledStartTime)}</b>${b.snippet.scheduledEndTime ? ` – ${fmt(b.snippet.scheduledEndTime).split(" ").pop()}` : ""}</span>
          <span>${esc(PRIV[b.status.privacyStatus] ?? b.status.privacyStatus)}</span>
          <span>🔑 ${sid ? esc(streamName(sid) ?? "chave vinculada") : "nenhuma chave"}</span>
          ${!ended ? sigHtml(sid) : ""}
        </div>
        <div class="meta meta-job">
          ${job ? `<span class="pill ${job.state}">⏰ ${JOB[job.state]}</span><span class="small">${esc(job.message ?? "")}</span>`
                : !ended && !onAir ? `<span class="small">Sem início automático</span>` : ""}
          ${b.contentDetails?.enableAutoStart ? `<span class="small">auto-start do YouTube ativo</span>` : ""}
        </div>
      </div>
      <div class="actions">
        ${!ended && !onAir ? `<button class="btn small blue" data-action="start-now" data-arg="${esc(b.id)}">▶ Iniciar agora</button>` : ""}
        ${onAir ? `<button class="btn small primary" data-action="end" data-arg="${esc(b.id)}">■ Encerrar</button>` : ""}
        ${!ended ? `<button class="btn small" data-action="edit" data-arg="${esc(b.id)}">✎ Editar</button>` : ""}
        ${!ended && !onAir ? `<button class="btn small" data-action="schedule" data-arg="${esc(b.id)}">⏰ ${job ? "Reagendar" : "Agendar"}</button>` : ""}
        <a class="btn small" href="https://www.youtube.com/watch?v=${enc(b.id)}" target="_blank" rel="noopener noreferrer">YouTube ↗</a>
        ${!onAir ? `<button class="btn small" data-action="delete-broadcast" data-arg="${esc(b.id)}" title="Excluir">🗑</button>` : ""}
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
  if (!sid) { toast("Vincule uma chave de transmissão antes (Editar).", true); return; }
  const sig = streamSig(state.streams.find((s) => s.id === sid));
  const warn = sig.cls === "on" ? "O encoder está enviando sinal." : "ATENÇÃO: a chave está SEM SINAL. Ligue o encoder; o agendador espera até 10 min.";
  if (!confirm(`Colocar "${b.snippet.title}" no ar agora?\n\n${warn}`)) return;
  await act(() => api(`/broadcasts/${enc(id)}/start-now`, { method: "POST" }), "Início solicitado — acompanhe em Agendamentos");
  setTimeout(loadBroadcasts, 1500);
}

async function endBroadcast(id) {
  if (!confirm(`Encerrar "${findBc(id).snippet.title}"? Isso não pode ser desfeito.`)) return;
  await act(() => api(`/broadcasts/${enc(id)}/end`, { method: "POST" }), "Transmissão encerrada");
  invalidateBroadcasts(); loadBroadcasts();
}

async function deleteBroadcast(id) {
  if (!confirm(`Excluir "${findBc(id).snippet.title}" do YouTube?`)) return;
  await act(() => api(`/broadcasts/${enc(id)}`, { method: "DELETE" }), "Transmissão excluída");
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
    } }), "Agendamento salvo");
    loadBroadcasts();
  };
  dlg.showModal();
}

// =====================================================================
// Calendário
// =====================================================================
const MONTHS = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"];
const DOW = ["Dom", "Seg", "Ter", "Qua", "Qui", "Sex", "Sáb"];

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
  $("#cal-month").textContent = `${MONTHS[month][0].toUpperCase()}${MONTHS[month].slice(1)} de ${year}`;
  const today = dateKey(officialNow());
  const evs = eventsByDay(state.calBroadcasts);
  $("#cal-big").innerHTML = `<div class="cal">${DOW.map((d) => `<div class="dow">${d}</div>`).join("")}${monthCells(year, month).map((d) => {
    const k = dateKey(d);
    const cls = ["day", d.getMonth() !== month && "other", k === today && "today", k < today && "past"].filter(Boolean).join(" ");
    return `<div class="${cls}" data-date="${k}">
      <div class="day-head"><span class="n">${d.getDate()}</span><span class="add">+</span></div>
      ${(evs[k] || []).map((b) => {
        const life = b.status.lifeCycleStatus, job = activeJobFor(b.id);
        return `<div class="ev ${esc(life)}" data-id="${esc(b.id)}" title="${esc(b.snippet.title)} — ${esc(LIFE[life] ?? life)}">
          <span class="t">${timeKey(new Date(b.snippet.scheduledStartTime))}</span>${job ? "⏰ " : ""}${esc(b.snippet.title)}</div>`;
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
  if (day.classList.contains("past")) { toast("Não é possível agendar em uma data passada", true); return; }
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
// Editor (criar / editar transmissão)
// =====================================================================
const ed = $("#ed");

function openEditor(b, preset = {}) {
  if (currentView() !== "editor") editorReturnView = currentView() || "broadcasts";
  state.editing = b;
  state.pendingThumb = null;
  ed.reset();

  $("#ed-heading").textContent = b ? "Editar transmissão" : "Nova transmissão";
  $("#ed-submit").textContent = b ? "Salvar alterações" : "Criar transmissão";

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
    $("#ed-job-state").innerHTML = job ? `Agendador: <span class="pill ${job.state}">${JOB[job.state]}</span> ${esc(job.message ?? "")}` : "";
    state.edKey = state.edKeyOriginal = cd.boundStreamId || "";
    setThumbPreview(thumbUrl(b));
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
      <div class="month">${MONTHS[month]} ${year}</div><button type="button" class="btn small" data-m="1">›</button></div>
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
  if (day.classList.contains("past") && !state.editing) { toast("Data no passado", true); return; }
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
  + `<button type="button" class="btn small ghost" data-d="clear">sem término</button>`);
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
  let txt = `▶ ${fmtLong(start)}`;
  if (end) {
    const mins = Math.round((end - start) / 60000);
    txt += mins > 0 ? ` · duração ${Math.floor(mins / 60)}h${pad(mins % 60)}` : " · ⚠ término antes do início";
  }
  const diff = start - officialNow();
  if (diff < 0 && !state.editing) txt += " · ⚠ horário no passado";
  else if (diff > 0) {
    const h = Math.floor(diff / 3600000), d = Math.floor(h / 24);
    txt += ` · começa em ${d ? `${d}d ${h % 24}h` : h ? `${h}h ${Math.floor(diff / 60000) % 60}min` : `${Math.ceil(diff / 60000)} min`}`;
  }
  el.textContent = txt;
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
    { id: "__new__", html: `<span class="name">+ Criar uma chave nova para esta transmissão</span>` },
    { id: "", html: `<span class="name muted">Nenhuma (vincular depois)</span>` },
  ];
  $("#ed-keys").innerHTML = (!state.streamsAt ? `<div class="muted small">Detectando chaves…</div>` : "") + opts.map((o) =>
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
  if (!file.type.startsWith("image/")) { toast("Escolha um arquivo de imagem (JPG ou PNG)", true); return; }
  if (file.size > 25 * 1024 * 1024) { toast("Imagem muito grande (máx. 25 MB)", true); return; }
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
  if (state.editing) toast("Seleção desfeita. (O YouTube não permite remover a miniatura, só substituir.)");
});

async function uploadThumb(id) {
  const fd = new FormData(); fd.append("file", state.pendingThumb);
  try {
    await api(`/broadcasts/${enc(id)}/thumbnail`, { method: "POST", body: fd });
    state.thumbBust[id] = Date.now();
    toast("Foto enviada");
  } catch (e) { toast("Foto não enviada: " + e.message, true); }
}

// ---- salvar
ed.addEventListener("submit", async (e) => {
  e.preventDefault();
  const start = partsDate(ed.start_date.value, ed.start_time.value);
  const end = partsDate(ed.end_date.value, ed.end_time.value);
  if (!start) { toast("Informe data e hora de início", true); return; }
  if ((ed.end_date.value || ed.end_time.value) && !end) { toast("Preencha data e hora do término (ou limpe os dois)", true); return; }
  if (end && end <= start) { toast("O término deve ser depois do início", true); return; }
  if (ed.schedule_stop.checked && !end) { toast("Para encerrar automaticamente, defina o término", true); return; }

  const b = state.editing;
  if (!b && start < new Date(officialNow().getTime() - 60000)) { toast("O horário de início já passou (pela hora oficial)", true); return; }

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
      } }), "Transmissão criada");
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
      res = await act(() => api(`/broadcasts/${enc(b.id)}`, { method: "PATCH", body }), "Transmissão atualizada");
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
  $("#streams-updated").textContent = state.streamsAt ? `verificado às ${state.streamsAt.toLocaleTimeString("pt-BR")} · atualiza a cada 20 s` : "";
  if (!state.streamsAt) { grid.innerHTML = `<div class="empty">Detectando chaves…</div>`; return; }
  if (!state.streams.length) { grid.innerHTML = `<div class="empty">Nenhuma chave de transmissão. Crie uma acima.</div>`; return; }
  const usedBy = (id) => [...(state.calBroadcasts || []), ...state.broadcasts]
    .filter((b, i, arr) => b.contentDetails?.boundStreamId === id && !["complete", "revoked"].includes(b.status.lifeCycleStatus)
      && arr.findIndex((x) => x.id === b.id) === i);
  grid.innerHTML = state.streams.map((s) => {
    const ing = s.cdn?.ingestionInfo ?? {}, sig = streamSig(s), health = s.status?.healthStatus;
    const uses = usedBy(s.id);
    return `<div class="stream ${sig.cls === "on" ? "on" : ""}">
      <div class="top"><span class="name" title="${esc(s.snippet.title)}">${esc(s.snippet.title)}</span><span class="sig big-sig ${sig.cls}">${sig.text}</span></div>
      <div class="muted small">${esc((s.cdn?.ingestionType ?? "").toUpperCase())} · ${s.contentDetails?.isReusable ? "reutilizável" : "uso único"}
        ${health?.status && s.status.streamStatus === "active" ? ` · saúde: <b>${esc(health.status)}</b>` : ""}
        ${health?.configurationIssues?.length ? `<br>⚠ ${esc(health.configurationIssues[0].description ?? health.configurationIssues[0].type)}` : ""}</div>
      <div class="kv">
        <span class="muted">Servidor</span><span class="key">${esc(addrText(s.id, ing.ingestionAddress))}</span>
        ${addrCopyBtn(s.id, ing.ingestionAddress)}
        ${ing.backupIngestionAddress ? `<span class="muted">Backup</span><span class="key">${esc(addrText(s.id, ing.backupIngestionAddress))}</span>
        ${addrCopyBtn(s.id, ing.backupIngestionAddress)}` : ""}
        <span class="muted">Chave</span><span class="key" data-key-for="${esc(s.id)}">${state.shownKeys.has(s.id) && state.keys.has(s.id) ? esc(state.keys.get(s.id)) : "••••••••••••••"}</span>
        <span class="kv-btns"><button class="btn small" data-key-toggle="${esc(s.id)}">${state.shownKeys.has(s.id) ? "ocultar" : "mostrar"}</button><button class="btn small" data-key-copy="${esc(s.id)}">copiar</button></span>
      </div>
      <div class="muted small">${uses.length ? `Usada por: ${uses.map((b) => esc(b.snippet.title)).join(", ")}` : "Não vinculada a transmissões agendadas"}</div>
      <div class="stream-foot"><button class="btn small" data-action="delete-stream" data-arg="${esc(s.id)}">🗑 Apagar chave</button></div>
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
    return `<button class="btn small" data-addr-copy="${esc(id)}" data-addr="${esc(addr)}">copiar</button>`;
  return `<button class="btn small" data-copy="${esc(addr ?? "")}">copiar</button>`;
}

$("#streams-grid").addEventListener("click", async (e) => {
  const c = e.target.closest("[data-copy]");
  if (c) { await navigator.clipboard.writeText(c.dataset.copy); toast("Copiado"); return; }
  const ac = e.target.closest("[data-addr-copy]");
  if (ac) {
    try {
      const key = await streamKey(ac.dataset.addrCopy);
      await navigator.clipboard.writeText(ac.dataset.addr.split(KEY_MARK).join(key));
      toast("Endereço copiado (contém a chave)");
    } catch (err) { toast(err.message, true); }
    return;
  }
  const kc = e.target.closest("[data-key-copy]");
  if (kc) {
    try { await navigator.clipboard.writeText(await streamKey(kc.dataset.keyCopy)); toast("Chave copiada"); }
    catch (err) { toast(err.message, true); }
    return;
  }
  const t = e.target.closest("[data-key-toggle]");
  if (t) {
    const id = t.dataset.keyToggle;
    if (state.shownKeys.has(id)) state.shownKeys.delete(id);
    else {
      try { await streamKey(id); state.shownKeys.add(id); } catch (err) { toast(err.message, true); return; }
    }
    renderStreams();
  }
});

async function createStream() {
  const title = $("#new-stream-title").value.trim();
  if (!title) { toast("Informe um nome para a chave", true); $("#new-stream-title").focus(); return; }
  await act(() => api("/streams", { method: "POST", body: { title, ingestion_type: $("#new-stream-type").value } }), "Chave criada");
  $("#new-stream-title").value = "";
  refreshSignal();
}

async function deleteStream(id) {
  const s = state.streams.find((x) => x.id === id);
  if (s?.status?.streamStatus === "active" && !confirm("Esta chave está RECEBENDO SINAL agora. Apagar mesmo assim?")) return;
  if (!confirm(`Apagar a chave "${s?.snippet.title}"? Encoders configurados com ela deixarão de funcionar.`)) return;
  await act(() => api(`/streams/${enc(id)}`, { method: "DELETE" }), "Chave apagada");
  state.keys.delete(id); state.shownKeys.delete(id);
  refreshSignal();
}

// =====================================================================
// Agendamentos e log
// =====================================================================
async function loadJobs(silent = false) {
  try { state.jobs = await api("/jobs"); } catch (e) { if (!silent) toast(e.message, true); return; }
  const el = $("#jobs-table");
  if (!state.jobs.length) { el.innerHTML = `<div class="empty">Nenhum agendamento.</div>`; return; }
  el.innerHTML = `<table><thead><tr><th>Transmissão</th><th>Início</th><th>Término</th><th>Estado</th><th>Detalhe</th><th></th></tr></thead><tbody>
    ${state.jobs.map((j) => `<tr>
      <td><b>${esc(j.title)}</b></td>
      <td>${fmt(j.start_at)}<br><span class="muted small">espera ${j.wait_minutes} min</span></td>
      <td>${fmt(j.end_at)}${j.auto_stop ? `<br><span class="muted small">encerra automaticamente</span>` : ""}</td>
      <td><span class="pill ${j.state}">${JOB[j.state] ?? j.state}</span></td>
      <td class="small">${esc(j.message)}</td>
      <td>${ACTIVE_JOB.includes(j.state) ? `<button class="btn small" data-action="cancel-job" data-arg="${Number(j.id)}">Cancelar</button>` : ""}</td>
    </tr>`).join("")}</tbody></table>`;
}

async function cancelJob(id) {
  if (!confirm("Cancelar este agendamento? A transmissão no YouTube não é alterada.")) return;
  await act(() => api(`/jobs/${Number(id)}`, { method: "DELETE" }), "Agendamento cancelado");
  loadJobs();
}

async function loadEvents() {
  const evs = await api("/events").catch((e) => { toast(e.message, true); return []; });
  $("#events-table").innerHTML = evs.length
    ? `<table><thead><tr><th class="col-when">Quando</th><th>Mensagem</th></tr></thead><tbody>
      ${evs.map((e) => `<tr class="log-row ${esc(e.level)}"><td>${new Date(e.ts).toLocaleString("pt-BR")}</td><td class="selectable">${esc(e.message)}</td></tr>`).join("")}
      </tbody></table>`
    : `<div class="empty">Sem eventos.</div>`;
}

setInterval(() => {
  if (!state.auth?.authenticated || document.hidden) return;
  const v = currentView();
  if (v === "jobs") loadJobs(true);
  if (v === "events") loadEvents();
  if (v === "broadcasts" && state.jobs.some((j) => j.state === "starting")) loadBroadcasts();
}, 10000);

// =====================================================================
// Configurações
// =====================================================================
async function renderSettings() {
  const [info, auto, time] = await Promise.all([
    api("/app").catch(() => ({})), api("/app/autostart").catch(() => ({ supported: false })), api("/time").catch(() => null),
  ]);
  const a = state.auth || {};
  $("#settings-body").innerHTML = `
    <div class="card setting">
      <div class="txt"><h3>Conta do YouTube</h3>
        <div class="muted">${a.authenticated ? `Conectado ao canal <b>${esc(a.channel?.title ?? "")}</b>` : "Não conectado"}</div></div>
      ${a.authenticated ? `<button class="btn" data-action="logout">Desconectar</button>` : `<button class="btn primary" data-action="goto-setup">Conectar</button>`}
    </div>
    <div class="card setting">
      <div class="txt"><h3>Iniciar com o ${esc(auto.os_name || "sistema")}</h3>
        <div class="muted">Abre o app minimizado na bandeja ao ligar o computador, para que os agendamentos sempre rodem.</div></div>
      ${auto.supported ? `<label class="switch"><input type="checkbox" id="autostart" ${auto.enabled ? "checked" : ""}><span></span></label>` : `<span class="muted">indisponível</span>`}
    </div>
    <div class="card setting">
      <div class="txt"><h3>Hora oficial</h3>
        <div class="muted">${time?.synced ? `Sincronizada via ${esc(time.source)} · desvio do relógio do PC: ${time.offset_seconds >= 0 ? "+" : ""}${time.offset_seconds} s · última sincronização ${fmt(time.synced_at)}`
          : "Não sincronizada (detalhes no Log)"}</div></div>
      <button class="btn" data-action="sync-time">Sincronizar agora</button>
    </div>
    <div class="card setting">
      <div class="txt"><h3>Credenciais do Google Cloud</h3><div class="muted small selectable">${esc(a.client_secret_path ?? "")}</div></div>
      <button class="btn" data-action="replace-secret">Importar outro arquivo</button>
      <input type="file" id="secret-file" accept=".json,application/json" hidden>
    </div>
    <div class="card"><h3>Sobre</h3><div class="muted small selectable">${esc(info.name ?? "Stream Scheduler")} ${esc(info.version ?? "")}<br>Dados: ${esc(info.data_dir ?? "")}<br>Licença GPL-3.0 · sem telemetria: nada é enviado ao desenvolvedor.</div>${LEGAL}</div>`;
  $("#autostart")?.addEventListener("change", async (e) => {
    const osName = auto.os_name || "sistema";
    try { await act(() => api("/app/autostart", { method: "PUT", body: { enabled: e.target.checked } }), e.target.checked ? `Vai iniciar com o ${osName}` : `Não vai mais iniciar com o ${osName}`); }
    catch { e.target.checked = !e.target.checked; }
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
  loadTime();
  api("/app").then((i) => { $("#app-version").textContent = `v${i.version}`; }).catch(() => {});
  try { await refreshAuth(); } catch (e) { toast("Falha ao falar com o servidor local: " + e.message, true); }
})();
