"use strict";
/* The same arithmetic as in readings.py: means, spreads, and whether a difference may be chance.
   A cell is {v: {repeat: value}, x: number of the void entry}. tests/test_roadmap.py holds the two versions together. */
const mean = values => values.reduce((a, b) => a + b, 0) / values.length;
const deviation = values => { const m = mean(values); return values.length < 2 ? null : Math.sqrt(values.reduce((s, v) => s + (v - m) ** 2, 0) / (values.length - 1)); };
const critical = freedom => [12.71, 4.30, 3.18, 2.78, 2.57, 2.45, 2.36, 2.31, 2.26, 2.23][freedom - 1] ?? 1.96 + 2.5 / freedom;

/* Half the 95% interval of the difference of two means: pair by pair if the repeats match, else pooled. Null if they do not vary. */
function chance(a, b) {
  const [ka, kb] = [Object.keys(a), Object.keys(b)], [x, y] = [Object.values(a), Object.values(b)];
  if (ka.length > 1 && ka.length === kb.length && ka.every(k => k in b)) {
    const spread = deviation(ka.map(k => a[k] - b[k]));
    if (spread > 1e-12) return spread / Math.sqrt(ka.length) * critical(ka.length - 1);
  }
  const freedom = x.length + y.length - 2;
  const pooled = [x, y].reduce((s, v) => s + (v.length > 1 ? (v.length - 1) * deviation(v) ** 2 : 0), 0) / Math.max(freedom, 1);
  return pooled > 1e-24 ? Math.sqrt(pooled * (1 / x.length + 1 / y.length)) * critical(freedom) : null;
}

/* Compare lists of cells, one pair per condition. Returns {change, margin, verdict} or null. */
function compareCells(as, bs, conditions, metric) {
  if (as.some((a, i) => !a || !bs[i] || a.x != null || bs[i].x != null)) return null;
  const change = as.reduce((s, a, i) => s + mean(Object.values(a.v)) - mean(Object.values(bs[i].v)), 0) / as.length;
  const margins = as.map((a, i) => (metric.noise != null && typeof metric.noise === "object" ? metric.noise[conditions[i]] : metric.noise) ?? chance(a.v, bs[i].v));
  const margin = margins.includes(null) ? null : Math.sqrt(margins.reduce((s, m) => s + m ** 2, 0)) / margins.length;
  const unclear = Math.abs(change) <= (margin ?? 0) * (1 + 1e-9) + 1e-12;
  return { change, margin, verdict: unclear ? "unclear" : (change < 0) === (metric.better === "lower") ? "better" : "worse" };
}
