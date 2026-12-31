{
const D = JSON.parse(document.getElementById("data").textContent), L = D.labels, ALL = "*";
const t = (key, values = {}) => (L[key] ?? key).replace(/\{(\w+)\}/g, (_, name) => values[name] ?? "");
const entries = new Map([...D.versions, ...D.references].map(e => [e.id, e]));
const metrics = new Map(D.metrics.map(m => [m.key, m])), headline = D.metrics.filter(m => m.headline), others = D.metrics.filter(m => !m.headline);
const main = [];   // ids from the starting version to the one in use
for (let v = entries.get(D.current); v; v = entries.get(v.parents[0])) main.unshift(v.id);

/* ---- readings ---- */
const ids = D.conditions.map(c => c.id);
const raw = (id, key, condition, cells = entries.get(id)?.cells) => cells?.[condition]?.[key];
const each = (condition, m) => condition !== ALL ? [condition] : m?.shared ? ids.slice(0, 1) : ids;   // what all conditions share counts once

/* {mean, sd, n} of one reading, {void} if it was invalidated, or null. The average needs every condition. */
function cell(id, key, condition = view.condition, cells) {
  const list = each(condition, metrics.get(key)).map(c => raw(id, key, c, cells)), bad = list.find(c => c?.x != null);
  if (bad) return { void: D.voids[bad.x], mean: list.length === 1 ? mean(Object.values(bad.v)) : null };
  if (list.some(c => !c)) return null;
  const values = list.map(c => Object.values(c.v));
  return { mean: mean(values.map(mean)), sd: list.length === 1 ? deviation(values[0]) : null, n: Math.min(...values.map(v => v.length)) };
}
const compare = (a, b, m, condition = view.condition) => compareCells(each(condition, m).map(c => raw(a, m.key, c)), each(condition, m).map(c => raw(b, m.key, c)), each(condition, m), m);
/* Conditions under which a version is clearly worse than the one it was built on, whatever condition is shown. */
const losses = (v, m) => ids.length > 1 && !m.shared && v.parents?.length ? ids.filter(c => { const d = compare(v.id, v.parents[0], m, c); return d?.verdict === "worse" && d.margin != null; }) : [];
const stateOf = v => [t(v.state), v.provisional && t("provisional")].filter(Boolean).join(t("comma"));
const tone = d => ({ better: "good", worse: "bad" })[d?.verdict] ?? "mute";
const fixed = (value, m) => value.toFixed(m.digits).replace("-", "−");
const signed = (value, m) => (value > 0 ? "+" : "") + fixed(value, m);

/* What the reader has chosen. It opens on the first condition for which the version in use has readings. */
const scopes = [...(D.average ? [{ id: ALL, label: t("average") }] : []), ...D.conditions];
const view = { condition: scopes[0].id, metric: headline[0].key, versus: "", show: "all", a: D.baseline, b: D.current };
view.condition = (scopes.find(s => cell(D.current, view.metric, s.id)?.n) ?? scopes[0]).id;
if (view.a === view.b) view.b = [...entries.keys()].find(id => id !== view.a) ?? view.b;

/* ---- small helpers ---- */
function h(tag, props, ...children) {
  const [name, ...classes] = tag.split("."), node = document.createElement(name || "div");
  if (classes.length) node.className = classes.join(" ");
  for (const [key, value] of Object.entries(props ?? {})) {
    if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
    else if (key === "style") for (const [k, v] of Object.entries(value)) node.style.setProperty(k, v);
    else if (value != null && value !== false) node.setAttribute(key, value === true && !key.startsWith("aria-") ? "" : value);
  }
  node.append(...children.flat(3).filter(c => c != null && c !== false && c !== ""));
  return node;
}
const down = () => h("i.down", { "aria-hidden": true });   // drawn, because fonts show a triangle in very different sizes
const svg = (tag, props, text) => {
  const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [key, value] of Object.entries(props)) node.setAttribute(key, value);
  if (text != null) node.textContent = text;
  return node;
};
const nameOf = id => entries.get(id).name.replace(/^\+ /, "");
const doubled = new Set([...entries.values()].map(e => e.name).filter((name, i, all) => all.indexOf(name) !== i));
const fullName = e => doubled.has(e.name) && e.parents?.length ? e.name + t("bracket", { text: t("on", { name: nameOf(e.parents[0]) }) }) : e.name;
const labelOf = condition => D.conditions.find(c => c.id === condition)?.label ?? "";
const open = id => () => showPanel(id);
const chip = id => h("button.chip", { type: "button", onclick: open(id) }, fullName(entries.get(id)).replace(/^\+ /, ""));
const facts = rows => h("dl.facts", null, rows.filter(([, value]) => value && (!Array.isArray(value) || value.length)).map(([key, value]) => [h("dt", null, t(key)), h("dd", null, value)]));
const heading = (key, extra) => h(".head", null, h("h2", null, t(key)), extra);
const unitRow = m => h("small", null, `${m.unit} ${m.better === "lower" ? "↓" : "↑"}`);
const more = (key, label, ...content) => h("details", { "data-key": key }, h("summary", null, h("span", null, label)), h("div", null, ...content));
const select = (key, options, value, onchange) => h("label", null, h("span", null, t(key)), h("select", { "aria-label": t(key), onchange: e => onchange(e.target.value) }, options.map(([id, label]) => h("option", { value: id, selected: id === value }, label))));

/* The value of a reading, struck out if it is void. */
function valueText(c, m) {
  if (!c) return h("span.none", null, "–");
  if (c.void) return h("span.none", { title: t("voidReason", c.void) }, c.mean != null && [h("s", null, fixed(c.mean, m)), " "], t("void"));
  return h("span", { title: [c.sd != null && `±${fixed(c.sd, m)}`, c.n > 1 && t("repeats", { n: c.n })].filter(Boolean).join(t("comma")) || null }, fixed(c.mean, m));
}
const changeText = (d, m, tag = "small") => d && h(`${tag}.${tone(d)}`, d.verdict === "unclear" ? { title: t("unclear") } : null, `${d.verdict === "unclear" ? "≈ " : ""}${signed(d.change, m)}`);

/* The reading of a version as chosen in the controls: measured, or as a change from another version. */
function reading(v, m, brief = false) {
  const c = cell(v.id, m.key), d = view.versus && v.id !== view.versus && compare(v.id, view.versus, m);
  if (d) return changeText(d, m, "span");
  if (c) return valueText(c, m);
  const partial = ids.filter(id => raw(v.id, m.key, id));
  const progress = v.progress && t(v.progress[1] ? "progress" : "progressSome", { done: v.progress[0], total: v.progress[1] });
  return h("span.none", { title: progress ?? (partial.length ? t("only", { names: partial.map(labelOf).join(t("and")) }) : null) }, v.progress ? (brief && v.progress[1] ? t("partial", { n: v.progress[0], total: v.progress[1] }) : progress)
    : partial.length ? t("partial", { n: partial.length, total: ids.length }) : t("noReading"));
}

/* ---- pictures ---- */
const show = (m, name) => m.video ? h("video", { src: m.src, controls: true, muted: true, playsinline: true }) : h("img", { src: m.src, alt: `${m.label} ${name}`.trim(), loading: "lazy" });
function picture(m, v, named) {   // `named` where pictures of several versions stand together
  const spoiled = m.condition && headline.every(x => raw(v.id, x.key, m.condition)?.x != null);
  return h("figure", null, show(m, v.name), h("figcaption", null, [named && v.name, m.label, labelOf(m.condition), spoiled && t("void")].filter(Boolean).join(t("comma"))));
}

/* ---- top ---- */
function top() {
  const now = entries.get(D.current), pending = D.log.filter(e => e.question && !e.decision && !e.replacedBy), { start, added, removed } = now.recipe;
  const active = ["running", "planned"].flatMap(state => D.versions.filter(v => v.state === state));
  return [
    h("h1", null, D.title),
    D.question && h("p.question", null, D.question),
    h("p.stamp", null, t("updated", { date: D.stamp })),
    h(".using", null, h("div", null, h("p.mute", null, stateOf(now)), h("button.link", { type: "button", onclick: open(now.id) }, nameOf(now.id)),
      added.length + removed.length > 0 && h("ul.steps", null, h("li", null, start), added.map(part => h("li", null, `+ ${part}`)), removed.map(part => h("li", null, `− ${part}`))),
      now.finding && h("p.finding", null, now.finding), now.provisional && h("p.old", null, `${t("provisional")}${t("colon")}${now.provisional}`)),
      now.media.length > 0 && h(".gallery", null, now.media.slice(0, 2).map(m => picture(m, now)))),
    pending.length > 0 && h(".todo", null, h("h2", null, t("waiting")), h("ul", null, pending.map(e => h("li", null, h("p", null, h("b", null, e.question)), e.recommend && h("p", null, `${t("recommend")}${t("colon")}${e.recommend}`))))),
    active.length > 0 && h("ul.active", null, active.map(v => {
      const [done, total] = v.progress;
      return h("li", null, h("span.mute", null, t(v.state)), h("button.link", { type: "button", onclick: open(v.id) }, v.name),
        v.state === "running" && h("span.mute", null, total ? [h("span.bar", null, h("i", { style: { width: `${100 * done / total}%` } })), " ", t("progress", { done, total })] : t("progressSome", { done })));
    })),
  ];
}
const controls = () => h(".controls", null,
  scopes.length > 1 && select("condition", scopes.map(s => [s.id, s.label]), view.condition, id => set({ condition: id })),
  D.metrics.length > 1 && select("metric", D.metrics.map(m => [m.key, m.label]), view.metric, id => set({ metric: id })),
  select("value", [["", t("absolute")], ...[D.baseline, ...D.references.map(r => r.id)].map(id => [id, t("versus", { name: nameOf(id) })])], view.versus, id => set({ versus: id })));

/* ---- results: version in use, baseline and references on one line per metric ---- */
function results() {
  const columns = [...new Set([D.current, D.baseline, ...D.references.map(r => r.id)])], label = id => id === D.current ? t("current") : nameOf(id);
  const mark = id => id === D.current ? "use" : id === D.baseline ? "base" : "ref";
  const row = m => {
    const cells = columns.map(id => cell(id, m.key)), values = cells.filter(c => c?.n).map(c => c.mean), d = D.current !== D.baseline && compare(D.current, D.baseline, m);
    const low = Math.min(...values), high = Math.max(...values), at = c => high > low ? 100 * (c.mean - low) / (high - low) : 50;
    const [now, base] = [cells[0], cells[columns.indexOf(D.baseline)]];
    return h("tr", null, h("td", null, m.label, h("small", null, `${m.better === "lower" ? "↓" : "↑"} ${t(m.better)}`)),
      h("td.strip", null, high > low && h(".track", { "aria-hidden": true }, d && h(`b.${tone(d)}`, { style: { left: `${Math.min(at(base), at(now))}%`, width: `${Math.abs(at(base) - at(now))}%` } }),
        columns.map((id, i) => cells[i]?.n && h(`i.${mark(id)}`, { style: { left: `${at(cells[i])}%` }, title: `${label(id)} ${fixed(cells[i].mean, m)}` })).reverse())),
      columns.map((id, i) => h("td", { "data-l": label(id) }, valueText(cells[i], m), cells[i]?.n && m.unit && ` ${m.unit}`, id === D.current && changeText(d, m))));
  };
  const table = list => h(".scroll", null, h("table.results", null, h("thead", null, h("tr", null, h("th"), h("th"), columns.map(id => h("th", null, label(id))))), h("tbody", null, list.map(row))));
  const rest = others.filter(m => cell(D.current, m.key));
  return h("section", { id: "results" }, heading("results", h(".key", { "aria-hidden": true }, columns.map(id => h("span", null, h(".track", null, h(`i.${mark(id)}`)), label(id))))),
    table(headline), rest.length > 0 && more("results", t("otherMetrics", { n: rest.length }), table(rest)));
}

/* ---- route: a map from the start on the left to the version in use, one horizontal track per line of work ---- */
const NODE = { w: 176, h: 80, dx: 226, dy: 92, pad: 16 };
const spot = ([column, lane]) => [NODE.pad + column * NODE.dx, NODE.pad + lane * NODE.dy];
let zoom = null, centre = null, fitPaper = () => {};

function wires() {
  /* The line on a version's own track enters it in the middle, the others above or below, sorted by the track they come from. */
  const entry = new Map();
  for (const v of D.versions) {
    const arriving = D.edges.filter(e => e[1] === v.id).map(([from, , lane]) => ({ from, lane: entries.get(from).at[0] + 1 === v.at[0] ? entries.get(from).at[1] : lane }));
    for (const side of arriving.length > 1 ? [-1, 1] : []) arriving.filter(e => Math.sign(e.lane - v.at[1]) === side).sort((a, b) => side * (a.lane - b.lane))
      .forEach((e, i, all) => entry.set(`${e.from} ${v.id}`, side * NODE.h * 0.42 * (i + 1) / (all.length + 0.4)));
  }
  const curve = (xa, ya, xb, yb) => ya === yb ? `H${xb}` : `C${(xa + xb) / 2},${ya} ${(xa + xb) / 2},${yb} ${xb},${yb}`;
  const wire = ([from, to, lane]) => {
    const [a, b] = [entries.get(from), entries.get(to)], [x1, top1] = spot(a.at), [x2, top2] = spot(b.at), gap = NODE.dx - NODE.w;
    const start = x1 + NODE.w, end = x2 - 2, y1 = top1 + NODE.h / 2, y2 = top2 + NODE.h / 2 + (entry.get(`${from} ${to}`) ?? 0), run = NODE.pad + lane * NODE.dy + NODE.h / 2;
    const d = b.at[0] === a.at[0] + 1 ? curve(start, y1, end, y2) : `${curve(start, y1, start + gap, run)}H${x2 - gap}${curve(x2 - gap, run, end, y2)}`;
    const onPath = main.indexOf(to) > 0 && main[main.indexOf(to) - 1] === from;
    return svg("path", { d: `M${start},${y1}${d}`, class: `wire${onPath ? " main" : ""}`, "marker-end": `url(#tip${onPath ? "-main" : ""})`, "data-from": from, "data-to": to });
  };
  return D.edges.map(wire).sort((a, b) => a.classList.contains("main") - b.classList.contains("main"));
}

function route() {
  const m = metrics.get(view.metric), width = NODE.pad * 2 + Math.max(...D.versions.map(v => v.at[0])) * NODE.dx + NODE.w, height = NODE.pad * 2 + Math.max(...D.versions.map(v => v.at[1])) * NODE.dy + NODE.h;
  const layer = svg("svg", { width, height, "aria-hidden": "true" }), defs = svg("defs", {});
  for (const [id, size] of [["tip", 7], ["tip-main", 11]]) {
    const tip = svg("marker", { id, viewBox: "0 0 8 8", refX: 7, refY: 4, markerWidth: size, markerHeight: size, markerUnits: "userSpaceOnUse", orient: "auto" });
    tip.append(svg("path", { d: "M0,0L8,4L0,8z", class: id }));
    defs.append(tip);
  }
  layer.append(defs, ...wires());
  const light = id => {
    const near = new Set(id ? [id, ...entries.get(id).parents, ...entries.get(id).children] : []);
    stage.classList.toggle("lit", Boolean(id));
    for (const wire of layer.querySelectorAll(".wire")) wire.classList.toggle("on", wire.dataset.from === id || wire.dataset.to === id);
    for (const node of stage.querySelectorAll(".node")) node.classList.toggle("on", near.has(node.dataset.id));
  };
  const node = v => {
    const [x, y] = spot(v.at), lost = losses(v, m), state = t(v.provisional ? "provisional" : v.state);   // the box shows the state as well, by colour and border
    const text = [stateOf(v), v.parents.length && `${t("from")} ${v.parents.map(nameOf).join(t("and"))}`].filter(Boolean).join(t("stop"));
    return h(`button.node.${v.state}${main.includes(v.id) ? ".path" : ""}${v.provisional ? ".provisional" : ""}`, { type: "button", "data-id": v.id, title: [v.name, stateOf(v), v.provisional && `${t("provisional")}${t("colon")}${v.provisional}`, v.finding ?? v.idea].filter(Boolean).join("\n"), style: { left: `${x}px`, top: `${y}px`, width: `${NODE.w}px`, height: `${NODE.h}px` },
      onclick: () => dragged || showPanel(v.id), onmouseenter: () => light(v.id), onmouseleave: () => light(), onfocus: e => e.target.matches(":focus-visible") && light(v.id), onblur: () => light() },
      h("b", null, v.name), h("span", null, h("span.state", { "aria-label": text }, state), h("span.num", null, lost.length > 0 && h("span.bad", { title: t("worseOn", { names: lost.map(labelOf).join(t("and")) }) }, down()), reading(v, m, true))));
  };
  const stage = h(".stage", null, layer, [...D.versions].sort((a, b) => a.at[0] - b.at[0] || a.at[1] - b.at[1]).map(node)), box = h(".map", { role: "group", "aria-label": t("route") }, h(".frame", null, stage));
  const resize = (value, x) => {
    const middle = x ?? (box.scrollLeft + box.clientWidth / 2) / zoom;
    zoom = Math.min(1.4, Math.max(Math.min(0.4, fit()), value));
    scale(zoom);
    box.scrollLeft = middle * zoom - box.clientWidth / 2;
    edges();
  };
  const scale = value => {   // names and lines keep a minimum size when the whole route is shown
    stage.style.setProperty("--z", value);
    stage.style.transform = `scale(${value})`;
    Object.assign(stage.parentNode.style, { width: `${width * value}px`, height: `${height * value}px` });
  };
  const edges = () => { box.classList.toggle("left", box.scrollLeft > 4); box.classList.toggle("right", box.scrollLeft + box.clientWidth < box.scrollWidth - 4); };
  const current = spot(entries.get(D.current).at)[0] + NODE.w / 2, fit = () => (box.clientWidth - 4) / width, normal = () => fit() >= 0.8 ? Math.min(1, fit()) : 0.9;
  fitPaper = printing => scale(printing ? Math.min(1, 690 / width) : zoom);
  requestAnimationFrame(() => resize(zoom ?? normal(), centre ?? current));
  box.addEventListener("scroll", () => { centre = (box.scrollLeft + box.clientWidth / 2) / zoom; edges(); }, { passive: true });
  let dragged = false;
  box.addEventListener("pointerdown", e => {   // drag with the mouse; touch scrolls by itself
    dragged = false;
    if (e.pointerType !== "mouse" || e.button) return;
    const from = [e.clientX, box.scrollLeft], move = to => {
      dragged ||= Math.abs(to.clientX - from[0]) > 5;
      if (dragged) { box.classList.add("drag"); box.scrollLeft = from[1] - (to.clientX - from[0]); }
    };
    addEventListener("pointermove", move);
    addEventListener("pointerup", () => { removeEventListener("pointermove", move); box.classList.remove("drag"); }, { once: true });
  });
  const button = (label, text, action) => h("button.tool", { type: "button", "aria-label": label, title: label, onclick: action }, text);
  const states = ["current", "adopted", "superseded", "shelved", "rejected", "control", "running", "planned"].filter(s => D.versions.some(v => v.state === s));
  return h("section", { id: "route" }, heading("route", h(".tools", null, button(t("toCurrent"), t("current"), () => resize(normal(), current)), button(t("whole"), t("whole"), () => resize(fit(), width / 2)),
    button(t("smaller"), "−", () => resize(zoom / 1.2)), button(t("larger"), "+", () => resize(zoom * 1.2)))),
    h("p.hint", null, t("routeHint")), box, h(".legend", { "aria-hidden": true }, states.map(s => h("span", null, h(`i.swatch.${s}`), t(s))),
      D.versions.some(v => losses(v, m).length) && h("span", null, h("span.bad", null, down()), t("worseShort"))));
}

/* ---- all versions as a table ---- */
function table() {
  const columns = D.metrics.filter(m => m.headline || m.key === view.metric), chosen = metrics.get(view.metric), sign = chosen.better === "lower" ? 1 : -1;
  const rank = v => { const c = cell(v.id, view.metric); return c?.n ? sign * c.mean : Infinity; }, states = [...new Set(D.versions.map(v => v.state))];
  const rows = view.show === "ranked" ? [...D.versions].sort((a, b) => rank(a) - rank(b)) : D.versions.filter(v => view.show === "all" || view.show === v.state || view.show === "main" && main.includes(v.id));
  const lost = (v, m) => { const names = losses(v, m).map(labelOf).join(t("and")); return names && h("small.bad", null, down(), t("worseOn", { names })); };
  const row = v => h(`tr.${v.state}`, { onclick: () => getSelection().isCollapsed && showPanel(v.id) },
    h("td", null, h("button.link.name", { type: "button", onclick: e => { e.stopPropagation(); showPanel(v.id); } }, v.name), h("span.tag", null, stateOf(v)), (v.finding || v.idea) && h("p", null, v.finding || v.idea)),
    columns.map(m => h("td", { class: m.key === view.metric ? "pick" : "m" }, reading(v, m), lost(v, m))));
  return h("section", { id: "versions" }, heading("versions", h(".pair", null, select("filterStatus", [["all", t("all")], ["main", t("mainPath")], ["ranked", t("ranked", { name: chosen.label })], ...states.map(s => [s, t(s)])], view.show, id => set({ show: id })))),
    h(".scroll", null, h("table.versions", null, h("thead", null, h("tr", null, h("th"), columns.map(m => h("th", { class: m.key === view.metric ? "pick" : "m" }, m.label, unitRow(m))))), h("tbody", null, rows.map(row)))));
}

/* ---- side by side ---- */
function sideBySide() {
  if (entries.size < 2) return null;
  const [a, b] = [entries.get(view.a), entries.get(view.b)], options = [...entries.values()].map(e => [e.id, fullName(e)]), where = each(view.condition);
  const media = e => (e.media ?? []).filter(m => !m.condition || where.includes(m.condition));
  const slots = [...new Map([...media(a), ...media(b)].map(m => [`${m.label}|${m.condition}`, m])).values()];
  const shot = (e, s) => { const m = media(e).find(x => x.label === s.label && x.condition === s.condition); return m ? picture(m, e, true) : h("figure", null, h("span.none", null, "–")); };
  const row = (m, c, first) => (raw(a.id, m.key, c) || raw(b.id, m.key, c)) && h("tr", null, h("td", null, first && [m.label, " ", h("span.mute", null, unitRow(m).textContent)], labelOf(c) && h("small", null, labelOf(c))),
    h("td", null, valueText(cell(a.id, m.key, c), m)), h("td", null, valueText(cell(b.id, m.key, c), m)), h("td", null, changeText(compare(b.id, a.id, m, c), m)));
  const table = list => h(".scroll", null, h("table", null, h("thead", null, h("tr", null, h("th"), h("th", null, a.name), h("th", null, b.name), h("th", null, t("change")))), h("tbody", null, list.map(m => where.map((c, i) => row(m, c, i === 0))))));
  return h("section", { id: "compare" }, heading("compare"),
    h(".pair", null, select("first", options, view.a, id => set({ a: id })), select("second", options, view.b, id => set({ b: id }))),
    slots.length > 0 && h(".shots", { style: { "--n": Math.min(3, slots.length) } }, slots.map(s => h("div", null, shot(a, s), shot(b, s)))),
    table(headline), others.length > 0 && more("compare", t("otherMetrics", { n: others.length }), table(others)));
}

/* ---- what each part contributes ---- */
function contributions() {
  if (!D.comparisons.length) return null;
  const change = (c, m) => compare(c.with, c.without, m), widest = new Map(headline.map(m => [m.key, Math.max(...D.comparisons.map(c => Math.abs(change(c, m)?.change ?? 0))) || 1]));
  const bar = (c, m) => {
    const d = change(c, m), w = d ? 50 * Math.abs(d.change) / widest.get(m.key) : 0, spoiled = [c.with, c.without].some(id => cell(id, m.key)?.void);
    return h("td", { "data-l": m.label }, d ? h(`.delta.${tone(d)}`, null, h("i", { style: { "--x": `${d.change < 0 ? 50 - w : 50}%`, "--w": `${Math.max(w, 1)}%` } }), changeText(d, m, "span")) : h("span.none", null, spoiled ? t("void") : "–"));
  };
  return h("section", { id: "contributions" }, heading("ablations"), h(".scroll", null, h("table.parts", null,
    h("thead", null, h("tr", null, h("th"), headline.map(m => h("th", null, m.label, unitRow(m))))),
    h("tbody", null, D.comparisons.map(c => h("tr", null, h("td", null, c.label, c.about && h("small", null, c.about), h("small", null, `${t("with")}${t("colon")}${nameOf(c.with)}`), h("small", null, `${t("without")}${t("colon")}${nameOf(c.without)}`),
      !c.current && h("small.old", null, t("notCurrent"))), headline.map(m => bar(c, m))))))));
}

/* ---- sweeps ---- */
function sweeps() {
  if (!D.sweeps.length) return null;
  const m = metrics.get(view.metric);
  return h("section", { id: "sweeps" }, heading("sweeps", h("span.mute", null, m.label + (m.unit ? t("bracket", { text: m.unit }) : "") + t("comma") + t(m.better))), D.sweeps.map(s => {
    const extra = s.series.filter(x => x.id !== D.current && x.id !== D.baseline).map(x => x.id), colour = id => id === D.current ? "var(--route)" : id === D.baseline ? "var(--mute)" : `var(--s${extra.indexOf(id) + 1})`;
    const series = s.series.map(x => ({ name: nameOf(x.id), colour: colour(x.id), cells: x.cells.map(cells => cell(null, m.key, view.condition, cells)) }));
    const box = h(".chart"), some = series.some(x => x.cells.some(c => c?.n));
    if (some) new ResizeObserver(() => chart(box, s, series, m)).observe(box);
    const numbers = h(".scroll", null, h("table", null, h("thead", null, h("tr", null, h("th", null, s.axis), s.values.map(v => h("th", null, v)))), h("tbody", null, series.map(x => h("tr", null, h("td", null, x.name), x.cells.map(c => h("td", null, valueText(c, m))))))));
    return [h("h3", null, s.label), !s.current && h("p.old", null, t("notCurrent")), s.about && h("p.hint", null, s.about),
      some ? [h(".legend", null, series.map(x => h("span", null, h("i", { style: { background: x.colour } }), x.name))), box, more(`sweep-${s.id}`, t("numbers"), numbers)] : h("p.mute", null, t("noReading"))];
  }));
}
function ticks(low, high) {
  if (low === high) [low, high] = [low - (Math.abs(low) || 1) * 0.1, high + (Math.abs(high) || 1) * 0.1];
  const rough = (high - low) / 4, power = 10 ** Math.floor(Math.log10(rough)), step = [1, 2, 5, 10].find(n => n * power >= rough) * power, out = [];
  for (let v = Math.floor(low / step) * step; v < high + step * 0.999; v += step) out.push(+v.toPrecision(12));
  return { list: out, digits: Math.max(0, -Math.floor(Math.log10(step) + 1e-9)) };
}
function chart(box, sweep, series, m) {
  const width = box.clientWidth, height = width < 560 ? 240 : 300, left = 60, right = 16, bottom = 46, head = 12;
  if (!width || box.dataset.w == width) return;
  box.dataset.w = width;
  const points = series.flatMap(s => s.cells).filter(c => c?.n), place = v => sweep.log ? Math.log(v) : +v, [first, final] = [place(sweep.values[0]), place(sweep.values.at(-1))];
  const { list: ys, digits } = ticks(Math.min(...points.map(c => c.mean - (c.sd ?? 0))), Math.max(...points.map(c => c.mean + (c.sd ?? 0))));
  const X = v => left + (final > first ? (place(v) - first) / (final - first) : 0.5) * (width - left - right), Y = v => head + (ys.at(-1) - v) / (ys.at(-1) - ys[0]) * (height - head - bottom);
  const plot = svg("svg", { viewBox: `0 0 ${width} ${height}`, height, role: "img", "aria-label": sweep.label + t("comma") + m.label }), text = (x, y, value, anchor) => plot.append(svg("text", { x, y, "text-anchor": anchor }, value));
  for (const v of ys) { plot.append(svg("line", { x1: left, x2: width - right, y1: Y(v), y2: Y(v), class: "grid" })); text(left - 10, Y(v) + 4, fixed(v, { digits }), "end"); }
  let last = -99;
  for (const v of sweep.values) if (X(v) - last > 12 + 8 * String(v).length) { text(X(v), height - bottom + 20, v, "middle"); last = X(v); }
  text((left + width - right) / 2, height - 4, sweep.axis, "middle");
  for (const s of series) {
    const drawn = sweep.values.map((v, i) => [X(v), s.cells[i]]);
    let pen = false;   // the line breaks where a result is missing or void
    const d = drawn.map(([x, c]) => { const step = c?.n ? `${pen ? "L" : "M"}${x},${Y(c.mean)}` : ""; pen = Boolean(c?.n); return step; }).join("");
    for (const [x, c] of drawn) if (c?.sd) plot.append(svg("line", { x1: x, x2: x, y1: Y(c.mean - c.sd), y2: Y(c.mean + c.sd), stroke: s.colour, "stroke-width": 1.5, opacity: 0.45 }));
    plot.append(svg("path", { d, fill: "none", stroke: s.colour, "stroke-width": 2 }));
    for (const [x, c] of drawn) if (c?.n) plot.append(svg("circle", { cx: x, cy: Y(c.mean), r: 4, fill: s.colour, stroke: "var(--ground)", "stroke-width": 2 }));
  }
  const cursor = svg("line", { y1: head, y2: height - bottom, stroke: "var(--mute)", "stroke-width": 1, visibility: "hidden" }), tip = h(".tip", { hidden: true });
  plot.append(cursor);
  plot.onpointermove = e => {
    const x = e.clientX - plot.getBoundingClientRect().left, i = sweep.values.reduce((best, v, j) => Math.abs(X(v) - x) < Math.abs(X(sweep.values[best]) - x) ? j : best, 0), at = X(sweep.values[i]);
    cursor.setAttribute("x1", at); cursor.setAttribute("x2", at); cursor.setAttribute("visibility", "visible");
    tip.hidden = false;
    tip.replaceChildren(h("div.mute", null, `${sweep.axis} ${sweep.values[i]}`), ...series.map(s => h("div", null, h("i", { style: { background: s.colour } }), `${s.name} `, h("b.num", null, valueText(s.cells[i], m)), s.cells[i]?.sd != null && ` ±${fixed(s.cells[i].sd, m)}`)));
    tip.style.left = `${Math.max(0, Math.min(width - tip.offsetWidth, at > width / 2 ? at - tip.offsetWidth - 12 : at + 12))}px`;
  };
  plot.onpointerleave = () => { tip.hidden = true; cursor.setAttribute("visibility", "hidden"); };
  box.replaceChildren(plot, tip);
}

/* ---- issues, decisions, definitions ---- */
const words = e => e.decision || e.text || e.question;
function issues() {
  const card = i => h("details", null, h("summary", null, h("b", null, i.title), !i.resolved && h("span.mute", null, t(i.state ?? "open")), h("time", null, i.resolved ?? i.found), !i.resolved && i.next && h("p", null, `${t("next")}${t("colon")}${i.next}`)),
    facts([["symptom", i.symptom], ["guess", i.guess], ["fix", i.fix], ["concerns", i.versions?.length && h(".chips", null, i.versions.map(chip))]]));
  const [unsolved, solved] = [D.issues.filter(i => !i.resolved), D.issues.filter(i => i.resolved)];
  return D.issues.length > 0 && h("section", { id: "issues" }, heading("issues", h("span.mute", null, `${unsolved.length}`)), unsolved.map(card),
    solved.length > 0 && h("details", null, h("summary", null, h("b.mute", null, t("resolvedIssues") + t("bracket", { text: solved.length }))), h("div", null, solved.map(card))));
}
function log() {
  const list = D.log.filter(e => e.decision || e.kind === "finding");
  if (!list.length) return null;
  const item = e => h(`li${e.replacedBy ? ".replaced" : ""}`, null, h("time", null, e.date), h("div", null, h("p", null, words(e)), e.why && h("p", null, e.why), e.quote && h("p", null, h("q", null, e.quote)),
    h("p", null, h("small", null, [e.kind === "finding" ? t("finding") : t(`by_${e.by}`), e.evidence?.length && `${t("evidence")}${t("colon")}${e.evidence.join(t("comma"))}`, e.replacedBy && t("replacedBy", { name: words(D.log.find(x => x.id === e.replacedBy)) })].filter(Boolean).join(t("stop"))))));
  return h("section", { id: "decisions" }, heading("decisions"), h("ul.log", null, list.slice(0, 8).map(item)),
    list.length > 8 && h("details", null, h("summary", null, t("older")), h("ul.log", null, list.slice(8).map(item))));
}
function definitions() {
  const about = [...D.metrics.map(m => [m.label, [t(m.better), m.about]]), ...D.conditions.map(c => [c.label, [c.about]]), ...D.references.map(r => [r.name, [r.about]]), ...D.voids.map(v => [t("void"), [t("voidReason", v)]]), ["≈", [t("unclear")]], ids.length > 1 && [h("span.bad", null, down()), [t("worseNote")]]].filter(Boolean);
  return h("section", { id: "definitions" }, h("details", null, h("summary", null, h("b", null, t("definitions"))),
    h("dl.facts", null, about.filter(([name, text]) => name && text.some(Boolean)).map(([name, text]) => [h("dt", null, name), h("dd", null, text.filter(Boolean).join(t("stop")))]))));
}

/* ---- details of one version ---- */
const panel = document.getElementById("panel");
function showPanel(id) {
  const v = entries.get(id), isVersion = "state" in v, base = [v.parents?.[0], D.baseline].find(o => o && o !== id && D.metrics.some(m => ids.some(c => compare(id, o, m, c))));
  const rows = D.metrics.filter(m => ids.some(c => raw(id, m.key, c))).map(m => h("tr", null, h("td", null, m.label, unitRow(m)),
    ids.map(c => { const x = cell(id, m.key, c); return h("td", null, valueText(x, m), x?.sd != null && h("small", null, `±${fixed(x.sd, m)}`), base && changeText(compare(id, base, m, c), m)); })));
  const voids = D.voids.filter((_, i) => Object.values(v.cells).some(c => Object.values(c).some(x => x.x === i)));
  const linked = D.issues.filter(i => i.versions?.includes(id)), notes = D.log.filter(e => e.versions?.includes(id) && !e.replacedBy);
  const title = h("h2", { id: "panel-title", tabindex: -1 }, v.name), { start, added, removed } = v.recipe ?? {};
  panel.replaceChildren(h(".inside", null,
    h("header", null, h("div", null, title, h("p.mute", null, [isVersion ? stateOf(v) : t("reference"), v.date].filter(Boolean).join(t("comma")))), h("button.close", { type: "button", "aria-label": t("close"), onclick: () => panel.close() }, "×")),
    facts([["idea", v.idea || v.about], ["criterion", v.criterion], ["finding", v.finding], ["accepted", v.accepted], ["note", v.note]]),
    v.provisional && h("p.old", null, `${t("provisional")}${t("colon")}${v.provisional}`),
    voids.map(x => h("p.old", null, t("voidReason", x))),
    v.media?.length > 0 && h(".gallery", null, v.media.map(m => picture(m, v))),
    rows.length > 0 && h("div", null, h("h3", null, t("results")), base && h("p.hint", null, t("comparedWith", { name: nameOf(base) })), h(".scroll", null, h("table", null,
      ids.length > 1 && h("thead", null, h("tr", null, h("th"), D.conditions.map(c => h("th", null, c.label)))), h("tbody", null, rows)))),
    isVersion && facts([["from", v.parents.length && h(".chips", null, v.parents.map(chip))], ["leadsTo", v.children.length && h(".chips", null, v.children.map(chip))],
      ["contains", [start, ...added.map(p => ` + ${p}`), ...removed.map(p => ` − ${p}`)].join("")], ["issues", linked.length && linked.map(i => h("p", null, i.title))],
      ["decisions", notes.length && notes.map(e => h("p", null, e.decision || e.text || `${t("waiting")}${t("colon")}${e.question}`))], ["run", v.run], ["commit", v.commit]])));
  if (!panel.open) panel.showModal();
  panel.scrollTop = 0;
  title.focus();
  if (location.hash.slice(1) !== encodeURIComponent(id)) history.replaceState(null, "", `#${encodeURIComponent(id)}`);
}
panel.addEventListener("click", e => { if (e.target === panel) panel.close(); });
panel.addEventListener("close", () => history.replaceState(null, "", location.pathname + location.search));

/* ---- drawing ---- */
const page = document.getElementById("page"), parts = { results, route, table, sideBySide, contributions, sweeps }, nodes = {};
function draw() {
  for (const [name, part] of Object.entries(parts)) {
    const node = part() || document.createComment(name), old = nodes[name];
    for (const box of old?.querySelectorAll?.("details[open]") ?? []) node.querySelector(`[data-key="${CSS.escape(box.dataset.key)}"]`)?.setAttribute("open", "");
    old?.replaceWith(node);
    nodes[name] = node;
  }
}
function set(change) {
  const section = document.activeElement?.closest("section")?.id, label = document.activeElement?.getAttribute("aria-label");
  Object.assign(view, change);
  draw();
  if (section) document.getElementById(section)?.querySelector(`select[aria-label="${CSS.escape(label)}"]`)?.focus({ preventScroll: true });
}
draw();
const printed = h("p.printed");   // on paper the choices are words, not controls
page.append(...[...top(), controls(), printed, ...Object.values(nodes), issues(), log(), definitions()].filter(Boolean));
const fromLink = () => { try { const id = decodeURIComponent(location.hash.slice(1)); if (entries.has(id)) showPanel(id); } catch { /* not one of our links */ } };
addEventListener("hashchange", fromLink);
let closed = [];
addEventListener("beforeprint", () => {
  closed = [...document.querySelectorAll("details:not([open])")];
  for (const box of closed) box.open = true;
  printed.textContent = [...document.querySelectorAll(".controls select")].map(s => `${s.getAttribute("aria-label")}${t("colon")}${s.selectedOptions[0].text}`).join(t("stop"));
  fitPaper(true);
});
addEventListener("afterprint", () => { for (const box of closed) box.open = false; fitPaper(false); });
fromLink();
}
