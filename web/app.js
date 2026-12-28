"use strict";
const $ = (id) => document.getElementById(id);
const MIN = 60e3, HOUR = 60 * MIN;
const GAP = 20 * MIN;       // quiet spell worth pointing out
const TURN = 5 * MIN;       // lines closer than this stay under one name

const state = { gen: 0, last: 0, me: {}, labels: {}, messages: [], night: null, query: "", missed: 0 };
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

/* ---- Nights run noon to noon, so a session past midnight stays in one piece. ---- */
function nightOf(ms) {
  const d = new Date(ms);
  if (d.getHours() < 12) d.setDate(d.getDate() - 1);
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}
const nightDate = (key) => new Date(`${key}T12:00:00`);
const time = (ms) => new Date(ms).toLocaleTimeString([], { hour: "numeric", minute: "2-digit" });
function nightName(key, long) {
  const now = new Date(), h = now.getHours(), current = nightOf(now);
  const y = new Date(nightDate(current)); y.setDate(y.getDate() - 1);
  const morning = h >= 6 && h < 12;
  const date = nightDate(key).toLocaleDateString([], long
    ? { weekday: "long", month: "long", day: "numeric" } : { weekday: "short", month: "short", day: "numeric" });
  const name = key === current ? (morning ? "Last night" : h >= 12 && h < 18 ? "Today" : "Tonight")
    : key === nightOf(y) && !morning ? "Last night" : "";
  return name ? (long ? `${name}, ${date}` : name) : date;
}
function span(list) {
  const a = time(list[0].t), b = time(list.at(-1).t);
  return a === b ? a : `${a} to ${b}`;
}
function duration(ms) {
  const m = Math.round(ms / MIN), h = Math.floor(m / 60);
  return h ? `${h} h${m % 60 ? ` ${m % 60} min` : ""}` : `${m} min`;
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
  for (const [, who, quoted, word] of query.toLowerCase().matchAll(/(from:)?(?:"([^"]+)"?|([^\s"]+))/g))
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

const speaker = (m) => (m.k === "out" ? state.me[m.r] ?? "You" : m.n);
const lineText = (m) => (m.k === "emote" && m.n ? `${m.n} ${m.x}` : m.x);

function turnFor(m) {
  const turn = el("article", "turn"), who = el("div", "who"), name = speaker(m);
  who.append(el("b", name ? colour(name) : "", name || state.labels[m.c]));
  if (m.k === "out") who.append(el("span", "", `to ${m.n}`));
  if (name && on?.length > 1) who.append(el("span", "", state.labels[m.c]));
  const t = el("span", "", time(m.t)); t.title = new Date(m.t).toLocaleString();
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
    if (quiet >= GAP) notes.push(`${duration(quiet)} later`);
    if (new Date(m.t).getDate() !== new Date(tail.t).getDate())
      notes.push(`Past midnight, now ${new Date(m.t).toLocaleDateString([], { weekday: "long" })}`);
    if (notes.length) { const g = el("div", "gap"); g.append(el("span", "", notes.join(". "))); log.append(g); fresh = true; }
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
  $("subtitle").textContent = `${span(list)}, ${list.length} ${list.length === 1 ? "message" : "messages"}`;
}

function showNight(key, target) {
  const all = nights();
  state.night = all.has(key) ? key : all.keys().next().value ?? null;
  state.missed = 0; tail = null; $("log").replaceChildren(); $("jump").hidden = true;
  sidebar(all);
  if (!state.night) {
    $("title").textContent = "Pearldiver"; $("subtitle").textContent = "";
    $("log").append(el("p", "empty", !on ? "No chat has been saved yet. Messages will show up here as you play." : on.length ? "No messages saved in these channels yet." : "Turn on a channel to see its messages."));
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
  $("subtitle").textContent = hits.length > 300 ? `${hits.length} matches, newest 300 shown`
    : `${hits.length} ${hits.length === 1 ? "match" : "matches"}`;
  $("jump").hidden = true;
  const log = $("log"); log.replaceChildren(); tail = null;
  if (!hits.length) log.append(el("p", "empty", "Nothing matches in the channels you have on. Try fewer words, or turn on more channels."));
  for (const m of hits.slice(0, 300)) {
    const b = el("button", "hit"); b.type = "button";
    const where = on?.length > 1 ? `, ${state.labels[m.c]}` : "";
    b.append(el("small", "", `${nightName(m.d)}, ${time(m.t)}${where}`));
    if (m.k !== "emote") b.append(el("b", colour(speaker(m)), speaker(m)), m.k === "out" ? ` to ${m.n}: ` : ": ");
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
    b.append(el("b", "", nightName(key)), el("span", "count", list.length),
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
  const sig = JSON.stringify([order, order.map((c) => state.labels[c])]);
  if (box.dataset.sig === sig) {
    for (const c of order) box.querySelector(`[data-count="${c}"]`).textContent = counts[c].toLocaleString();
    return;
  }
  box.dataset.sig = sig;
  box.replaceChildren(...order.map((c) => {
    const row = el("label", "channel"), tick = el("input"), n = el("span", "", counts[c].toLocaleString());
    tick.type = "checkbox"; tick.checked = !!on?.includes(c); n.dataset.count = c;
    tick.onchange = () => {
      on = tick.checked ? [...on, c] : on.filter((x) => x !== c);
      save("channels", on);
      state.query ? showSearch() : showNight(state.night);
    };
    row.append(tick, el("span", "", state.labels[c]), n);
    return row;
  }));
}

/* ---- Live updates ---- */
function status(text, live) { $("status").textContent = text; $("status").classList.toggle("live", !!live); }

async function poll() {
  let wait = document.hidden ? 10e3 : 2e3;
  try {
    const res = await fetch(`/api/messages?since=${state.last}&gen=${state.gen}`);
    const data = await res.json();
    if (!res.ok) throw Object.assign(new Error(data.error), { known: true });
    status(data.game ? "Live" : "Game closed", data.game);
    receive(data);
  } catch (e) {
    status(e.known ? e.message : "Pearldiver stopped. Open it again to carry on.");
    wait = 4e3;
  }
  setTimeout(poll, wait);
}

function receive(data) {
  const first = !state.gen;
  Object.assign(state, { gen: data.gen, last: data.last, me: data.me, labels: data.labels });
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
  state.missed += fresh.length;
  $("jump").textContent = `${state.missed} new ${state.missed === 1 ? "message" : "messages"}`;
  $("jump").hidden = false;
}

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
status("Loading");
poll();
