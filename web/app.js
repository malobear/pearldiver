"use strict";
const $ = (id) => document.getElementById(id);
const MIN = 60e3, HOUR = 60 * MIN;
const GAP = 20 * MIN;       // quiet spell worth pointing out
const TURN = 5 * MIN;       // lines closer than this stay under one name
const MOST = 300;           // search results drawn at once

const state = { gen: 0, last: 0, me: {}, names: {}, messages: [], night: null, query: "", missed: 0, status: ["loading"] };
let on = load("channels", null); // channels ticked in the sidebar; null until the first load

function load(key, fallback) {
  try { return JSON.parse(localStorage.getItem(key)) ?? fallback; } catch { return fallback; }
}
function save(key, value) { try { localStorage.setItem(key, JSON.stringify(value)); } catch {} }

function el(tag, cls, text) {
  const n = document.createElement(tag);
  if (cls) n.className = cls;
  if (text != null) n.textContent = text;
  return n;
}

/* ---- Language: the one picked in the sidebar, or else the browser's. Words are in lang.js. ---- */
let lang, locale, plural;
function setLanguage(code) {
  const browser = [Intl.DateTimeFormat().resolvedOptions().locale, ...navigator.languages];
  const base = (l) => l.split("-")[0].toLowerCase();
  lang = code in LANGUAGES ? code : base(browser.find((l) => base(l) in LANGUAGES) ?? "en");
  locale = browser.find((l) => base(l) === lang) ?? lang; // keeps the browser's own date and time style
  plural = new Intl.PluralRules(locale);
  document.documentElement.lang = $("language").value = lang;
  for (const n of document.querySelectorAll("[data-text]")) n.textContent = tr(n.dataset.text);
  for (const n of document.querySelectorAll("[data-label]")) n.setAttribute("aria-label", tr(n.dataset.label));
  $("search").placeholder = tr("searchEvery");
}
const num = (n) => n.toLocaleString(locale);
function tr(key, vars = {}) {
  let text = LANGUAGES[lang][key];
  if (typeof text === "object") text = text[plural.select(vars.n)] ?? text.other;
  return text.replace(/\{(\w+)\}/g, (_, v) => (typeof vars[v] === "number" ? num(vars[v]) : vars[v]));
}
function label(channel) {
  const [, kind, n] = channel.match(/^(cwls|ls)(\d)$/) ?? [];
  return state.names[channel] ?? (kind ? tr(kind, { n: Number(n) }) : tr(channel));
}

/* ---- Nights run noon to noon, so a session past midnight stays in one piece. ---- */
function nightOf(ms) {
  const d = new Date(ms);
  if (d.getHours() < 12) d.setDate(d.getDate() - 1);
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}
const nightDate = (key) => new Date(`${key}T12:00:00`);
const time = (ms) => new Date(ms).toLocaleTimeString(locale, { timeStyle: "short" });
function nightName(key, long) {
  const now = new Date(), h = now.getHours(), current = nightOf(now);
  const y = new Date(nightDate(current)); y.setDate(y.getDate() - 1);
  const morning = h >= 6 && h < 12;
  const date = nightDate(key).toLocaleDateString(locale, long
    ? { weekday: "long", month: "long", day: "numeric" } : { weekday: "short", month: "short", day: "numeric" });
  const name = key === current ? (morning ? "lastNight" : h >= 12 && h < 18 ? "today" : "tonight")
    : key === nightOf(y) && !morning ? "lastNight" : "";
  if (!name) return date[0].toLocaleUpperCase(locale) + date.slice(1);
  return long ? tr(name) + tr("comma") + date : tr(name);
}
function span(list) {
  const a = time(list[0].t), b = time(list.at(-1).t);
  return a === b ? a : tr("span", { a, b });
}
function duration(ms) {
  const all = Math.round(ms / MIN), h = Math.floor(all / 60), m = all % 60;
  return tr(!h ? "minutes" : m ? "hoursMinutes" : "hours", { h, m });
}

/* ---- Data ---- */
const visible = () => state.messages.filter((m) => on?.includes(m.c));
function nights() {
  const map = new Map();
  for (const m of visible()) {
    if (!map.has(m.d)) map.set(m.d, []);
    map.get(m.d).push(m);
  }
  return new Map([...map].sort((a, b) => (a[0] < b[0] ? 1 : -1)));
}

/* ---- Rendering ---- */
const colours = new Map();
function colour(name) {
  if (Object.values(state.me).includes(name)) return "me";
  if (!colours.has(name)) colours.set(name, `c${colours.size % 6}`);
  return colours.get(name);
}

function highlight(node, text, rx) {
  if (!rx) return node.append(text);
  text.split(rx).forEach((part, i) => node.append(i % 2 ? el("mark", "", part) : part));
}
function fill(node, text, rx) {
  for (const part of text.split(/(https?:\/\/[^\s<>"]+)/)) {
    let into = node;
    if (/^https?:\/\//.test(part)) {
      into = el("a"); into.href = part; into.target = "_blank"; into.rel = "noopener noreferrer";
      node.append(into);
    }
    highlight(into, part, rx);
  }
  return node;
}

/* Every word has to match. "Quotes" keep words together, from:name picks who said it. */
function parseQuery(query) {
  const words = [], from = [];
  for (const [, who, quoted, word] of query.toLowerCase().matchAll(/(from[:：])?(?:"([^"]+)"?|([^\s"]+))/g))
    (who ? from : words).push(quoted ?? word);
  const rx = words.length && new RegExp(`(${words.map((w) => w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("|")})`, "i");
  return {
    rx: rx || null,
    test: (m) => {
      const name = speaker(m).toLowerCase(), all = `${name} ${m.n.toLowerCase()} ${m.x.toLowerCase()}`;
      return words.every((w) => all.includes(w)) && from.every((f) => name.includes(f));
    },
  };
}

const speaker = (m) => (m.k === "out" ? state.me[m.r] ?? tr("you") : m.n);
const lineText = (m) => (m.k === "emote" && m.n ? `${m.n} ${m.x}` : m.x);

function turnFor(m) {
  const turn = el("article", "turn"), who = el("div", "who"), name = speaker(m);
  who.append(el("b", name ? colour(name) : "", name || label(m.c)));
  if (m.k === "out") who.append(el("span", "", tr("to", { name: m.n })));
  if (name && on?.length > 1) who.append(el("span", "", label(m.c)));
  const t = el("span", "", time(m.t)); t.title = new Date(m.t).toLocaleString(locale);
  who.append(t);
  turn.append(who, el("div", "lines"));
  return turn;
}

let tail = null; // last message drawn, so live lines can be added without redrawing
function draw(m) {
  const log = $("log");
  let fresh = !tail || speaker(m) !== speaker(tail) || m.c !== tail.c || m.k !== tail.k
    || (m.k === "out" && m.n !== tail.n) || m.t - tail.t > TURN;
  if (tail) {
    const quiet = m.t - tail.t, notes = [];
    if (quiet >= GAP) notes.push(tr("later", { time: duration(quiet) }));
    if (new Date(m.t).getDate() !== new Date(tail.t).getDate())
      notes.push(tr("midnight", { day: new Date(m.t).toLocaleDateString(locale, { weekday: "long" }) }));
    if (notes.length) { const g = el("div", "gap"); g.append(el("span", "", notes.join(tr("stop")))); log.append(g); fresh = true; }
  }
  if (fresh) log.append(turnFor(m));
  const p = fill(el("p", m.k === "emote" ? "emote" : ""), lineText(m));
  p.id = `m${m.i}`; p.title = time(m.t);
  log.lastElementChild.querySelector(".lines").append(p);
  tail = m;
}

const pinned = () => { const s = $("scroll"); return s.scrollHeight - s.scrollTop - s.clientHeight < 80; };
const toEnd = () => { const s = $("scroll"); s.scrollTop = s.scrollHeight; };

function heading(list) {
  $("title").textContent = nightName(state.night, true);
  $("subtitle").textContent = span(list) + tr("comma") + tr("count", { n: list.length });
}

function showNight(key, target) {
  const all = nights();
  state.night = all.has(key) ? key : all.keys().next().value ?? null;
  state.missed = 0; tail = null; $("log").replaceChildren(); $("jump").hidden = true;
  sidebar(all);
  if (!state.night) {
    $("title").textContent = "Pearldiver"; $("subtitle").textContent = "";
    $("log").append(el("p", "empty", tr(!on ? "emptyNone" : on.length ? "emptyChannels" : "emptyOff")));
    return;
  }
  const list = all.get(state.night);
  heading(list);
  list.forEach(draw);
  const line = target && $(`m${target}`);
  if (line) { line.classList.add("found"); line.scrollIntoView({ block: "center" }); }
  else if (isLatest() && Date.now() - list.at(-1).t < 30 * MIN) toEnd();
  else $("scroll").scrollTop = 0;
}
const isLatest = () => state.night === nights().keys().next().value;

function showSearch() {
  const q = parseQuery(state.query), hits = visible().filter(q.test).reverse();
  $("title").textContent = state.query;
  $("subtitle").textContent = tr(hits.length > MOST ? "matchesCut" : "matches", { n: hits.length, max: MOST });
  $("jump").hidden = true;
  const log = $("log"); log.replaceChildren(); tail = null;
  if (!hits.length) log.append(el("p", "empty", tr("emptySearch")));
  for (const m of hits.slice(0, MOST)) {
    const b = el("button", "hit"); b.type = "button";
    const where = [nightName(m.d), time(m.t)];
    if (on?.length > 1) where.push(label(m.c));
    b.append(el("small", "", where.join(tr("comma"))));
    if (m.k !== "emote") b.append(el("b", colour(speaker(m)), speaker(m)), m.k === "out" ? tr("hitTo", { name: m.n }) : tr("hitSays"));
    fill(b, lineText(m).replace(/https?:\/\//g, ""), q.rx);
    b.onclick = () => { $("search").value = state.query = ""; showNight(m.d, m.i); };
    log.append(b);
  }
  $("scroll").scrollTop = 0;
  sidebar();
}

function sidebar(all = nights()) {
  const nav = $("nights"), keep = nav.scrollTop, keepX = nav.scrollLeft;
  const focused = document.activeElement?.dataset?.night;
  nav.replaceChildren(...[...all].map(([key, list]) => {
    const b = el("button", "night"); b.type = "button"; b.dataset.night = key;
    if (key === state.night && !state.query) b.setAttribute("aria-current", "true");
    b.append(el("b", "", nightName(key)), el("span", "count", num(list.length)),
      el("span", "span", span(list)));
    b.onclick = () => { $("search").value = state.query = ""; showNight(key); };
    return b;
  }));
  nav.scrollTop = keep; nav.scrollLeft = keepX;
  if (focused) nav.querySelector(`[data-night="${focused}"]`)?.focus();
}

function channelList() {
  const counts = {};
  for (const m of state.messages) counts[m.c] = (counts[m.c] || 0) + 1;
  const order = Object.keys(counts).sort((a, b) => counts[b] - counts[a]);
  const box = $("channel-list");
  const sig = JSON.stringify([order, order.map(label), locale]);
  if (box.dataset.sig === sig) {
    for (const c of order) box.querySelector(`[data-count="${c}"]`).textContent = num(counts[c]);
    return;
  }
  box.dataset.sig = sig;
  box.replaceChildren(...order.map((c) => {
    const row = el("label", "channel"), tick = el("input"), n = el("span", "", num(counts[c]));
    tick.type = "checkbox"; tick.checked = !!on?.includes(c); n.dataset.count = c;
    tick.onchange = () => {
      on = tick.checked ? [...on, c] : on.filter((x) => x !== c);
      save("channels", on);
      state.query ? showSearch() : showNight(state.night);
    };
    row.append(tick, el("span", "", label(c)), n);
    return row;
  }));
}

/* ---- Live updates ---- */
function status(key, details = []) {
  state.status = [key, details];
  const list = new Intl.ListFormat(locale, { type: "disjunction" }).format(details);
  $("status").textContent = tr(key, { details: list });
  $("status").classList.toggle("live", key === "live");
}

async function poll() {
  let wait = document.hidden ? 10e3 : 2e3;
  try {
    const res = await fetch(`/api/messages?since=${state.last}&gen=${state.gen}`);
    const data = await res.json();
    if (!res.ok) throw Object.assign(new Error(data.error), data);
    status(data.game ? "live" : "closed");
    receive(data);
  } catch (e) {
    status(e.code in LANGUAGES.en ? e.code : "stopped", e.details);
    wait = 4e3;
  }
  setTimeout(poll, wait);
}

function receive(data) {
  const first = !state.gen;
  Object.assign(state, { gen: data.gen, last: data.last, me: data.me, names: data.names });
  if (data.reset) state.messages = [];
  for (const m of data.messages) { m.d = nightOf(m.t); state.messages.push(m); }
  if (data.messages.length && state.messages.some((m, i, all) => i && all[i - 1].t > m.t))
    state.messages.sort((a, b) => a.t - b.t || a.i - b.i);
  if (!on && state.messages.length) {
    const used = [...new Set(state.messages.map((m) => m.c))], start = data.start.filter((c) => used.includes(c));
    on = start.length ? start : used.filter((c) => c !== "shout" && c !== "novice");
  }
  if (!data.messages.length && !data.reset) return;
  channelList();
  if (first || data.reset) return state.query ? showSearch() : showNight(state.night);

  const fresh = data.messages.filter((m) => on?.includes(m.c));
  if (!fresh.length || state.query) return;
  if (!state.night) return showNight(null);
  const here = fresh.filter((m) => m.d === state.night), follow = pinned();
  here.forEach(draw);
  const all = nights();
  sidebar(all);
  if (here.length) heading(all.get(state.night));
  if (here.length && follow) return toEnd();
  showMissed(state.missed + fresh.length);
}

function showMissed(n) {
  state.missed = n;
  $("jump").textContent = tr("newMessages", { n });
  $("jump").hidden = false;
}

$("language").append(...Object.entries(LANGUAGES).map(([code, words]) => {
  const o = el("option", "", words.name); o.value = o.lang = code;
  return o;
}));
$("language").onchange = (e) => {
  setLanguage(e.target.value);
  save("language", lang);
  status(...state.status);
  if (!state.gen) return; // nothing loaded yet
  const s = $("scroll"), keep = s.scrollTop, missed = $("jump").hidden ? 0 : state.missed;
  channelList();
  state.query ? showSearch() : showNight(state.night);
  s.scrollTop = keep;
  if (missed) showMissed(missed);
};

$("jump").onclick = () => { if (!isLatest()) showNight(null); toEnd(); state.missed = 0; $("jump").hidden = true; };
$("scroll").onscroll = () => {
  if (!$("jump").hidden && pinned() && isLatest()) { state.missed = 0; $("jump").hidden = true; }
};
let typing;
$("search").oninput = (e) => {
  clearTimeout(typing);
  typing = setTimeout(() => {
    state.query = e.target.value.trim();
    state.query ? showSearch() : showNight(state.night);
  }, 120);
};
document.addEventListener("keydown", (e) => {
  if (e.key === "/" && document.activeElement !== $("search")) { e.preventDefault(); $("search").focus(); }
});
if (matchMedia("(max-width: 760px)").matches) $("channels").open = false;
setLanguage(load("language", null));
status("loading");
poll();
