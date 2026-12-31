"""Write digest.md, the short summary an agent reads first, and find records that lag behind the results."""

from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from readings import ALL, Readings, headline
from records import Records

LIMIT = 12000   # characters
DETAIL = (220, 130, 70, 0)   # length of one entry, tried in this order until the digest fits
MANY_CHANGES, LONG_NEXT, MANY_ITEMS = 8, 300, 15


def attention(records: Records, readings: Readings, today: date) -> list:
    """Things for the agent to settle, computed from the records and the results. None of them is an error."""
    items = readings.notes()
    for vid, version in records.versions.items():
        if records.state(vid) in ("planned", "running"):
            items += _unjudged(records, readings, vid)
        elif version.get("finding") and records.parents(vid):
            items += _doubtful(records, readings, vid)
    changes = records.changes(records.roadmap["current"])
    if len(changes) >= MANY_CHANGES and not any(v.get("removes") for v in records.versions.values()):
        items.append(f"the version in use has {len(changes)} parts and nobody has tried to take one out")
    used = {number for (owner, condition, key), values in readings._values.items() if values for number in readings.voids(owner, condition, key)}
    active = records.conditions.keys() | records.metrics.keys()
    items += [f"void number {n + 1} covers no reading, check what it names" for n, void in enumerate(records.voids)
              if n not in used and active.issuperset(void.get("conditions", []) + void.get("metrics", []))]
    items += [f"{iid}: next should be one step, move the history to a finding" for iid, issue in records.issues.items()
              if "resolved" not in issue and len(issue.get("next", "")) > LONG_NEXT]
    items += [f"{did}: quote the researcher, or set by to 'agent'" for did, d in records.decisions.items() if d.get("by") == "user" and not d.get("quote")]
    items += [f"permission '{p['what']}' ended on {p['until']}, remove it" for p in records.permissions if p.get("until") and p["until"] < today]
    judged = [r for v in records.versions if records.parents(v) for c in readings.scopes() for k in headline(records) if (r := readings.compare(v, records.parents(v)[0], c, k))]
    if judged and all(r["margin"] is None for r in judged):
        items.append("runs are not repeated and no noise is declared, so differences cannot be told from chance")
    return items


def _unjudged(records: Records, readings: Readings, vid: str) -> list:
    items = [] if records.versions[vid].get("criterion") else [f"{vid}: write the criterion before reading its results"]
    ready = [c for c in readings.scopes() if readings.ready(vid, c)]
    if len(ready) == len(readings.scopes()):
        items.append(f"{vid}: results are complete, write the finding and set the status")
    elif ready:
        items.append(f"{vid}: results are in for {', '.join(map(records.label, ready))}, judge whether to go on")
    return items


def _doubtful(records: Records, readings: Readings, vid: str) -> list:
    """Verdicts that lack results, rest on void results, or go against the readings without saying why."""
    version, items = records.versions[vid], []
    if version.get("run", vid) and not any(readings.cell(vid, c, k) for c in readings.scopes() for k in records.metrics):
        items.append(f"{vid}: judged {version['status']} without any reading, check run, or set run = \"\" if there is none")
    cells = [cell for v in (vid, *records.parents(vid)) for c in readings.scopes() for k in headline(records) if (cell := readings.cell(v, c, k))]
    last = max((records.voids[cell["void"]]["date"] for cell in cells if "void" in cell), default=None)
    if last and not version.get("provisional") and not (version.get("rejudged", date.min) >= last or version.get("date", date.min) > last):
        items.append(f"{vid}: judged {version['status']} with results that are now void, judge again and set rejudged or provisional")
    elif version["status"] == "adopted" and not version.get("accepted") and not version.get("provisional"):
        parent = records.parents(vid)[0]
        verdicts = {(c, k): r["verdict"] for c in readings.scopes() for k in headline(records) if (r := readings.compare(vid, parent, c, k))}
        worse = [place(records, c, k) for (c, k), verdict in verdicts.items() if verdict == "worse"]
        if worse:
            items.append(f"{vid}: adopted, but worse than {parent} on {', '.join(worse)}. Say in accepted why that is acceptable")
        elif verdicts and "better" not in verdicts.values():
            items.append(f"{vid}: adopted, but not clearly better than {parent} on any headline metric. Say in accepted why it is kept")
    return items


def place(records: Records, condition: str, key: str, bracket: str = " ({text})") -> str:
    """Name of a reading, such as 'Error (Test set A)'."""
    return records.metrics[key].get("label", key) + (bracket.format(text=records.label(condition)) if condition != ALL else "")


def show(value: float, metric: dict) -> str:
    """Rounded as on the page, where a tie goes away from zero."""
    return str(Decimal(value).quantize(Decimal(1).scaleb(-metric.get("digits", 3)), ROUND_HALF_UP))


def number(records: Records, readings: Readings, owner, condition: str, key: str, t: dict) -> str:
    cell, metric = readings.cell(owner, condition, key), records.metrics[key]
    if cell is None:
        return "–"
    text = show(cell["mean"], metric) + (f"±{show(cell['sd'], metric)}" if cell.get("sd") is not None else "")
    return f"~~{text}~~ {t['void']}" if "void" in cell else text


def against(records: Records, readings: Readings, owner, other: str, condition: str, key: str, t: dict) -> str:
    """Such as 'better than x by 0.012 in 4 of 5 repeats' or 'no clear difference from x', or nothing if there is no comparison."""
    result = readings.compare(owner, other, condition, key)
    if not result:
        return ""
    metric, verdict = records.metrics[key], result["verdict"]
    if verdict == "unclear":
        return t["sameAs"].format(name=other) + (f"{t['comma']}{result['change']:+.{metric.get('digits', 3)}f}" if result["change"] else "")
    text = f"{t[verdict + 'Than'].format(name=other)} {t['by'].format(size=show(abs(result['change']), metric))}"
    if result["pairs"]:
        wins, total = result["pairs"]
        text += t["inRepeats"].format(k=wins if verdict == "better" else total - wins, n=total)
    return text + (f"{t['comma']}{t['spreadUnknown']}" if result["margin"] is None else "")


def table(records: Records, readings: Readings, owners: list, t: dict) -> list:
    """Headline metrics of a few versions, one row per metric and condition."""
    lines = ["| | " + " | ".join(f"`{o}`" for o in owners) + " |", "|---" * (len(owners) + 1) + "|"]
    for key in headline(records):
        metric = records.metrics[key]
        unit = f"{t['comma']}{metric['unit']}" if metric.get("unit") else ""
        lines += [f"| {place(records, c, key, t['bracket'])}{unit} {'↓' if metric['better'] == 'lower' else '↑'} | " + " | ".join(number(records, readings, o, c, key, t) for o in owners) + " |"
                  for c in readings.scopes()]
    return lines


def progress(readings: Readings, vid: str, t: dict) -> str:
    done, total = readings.progress(vid)
    return t["progress"].format(done=done, total=total) if total else t["progressSome"].format(done=done)


def recipe(records: Records, vid: str) -> str:
    """The parts of a version in one line."""
    start, added, removed = records.recipe(vid)
    return start + "".join(f" + {part}" for part in added) + "".join(f" − {part}" for part in removed)


def digest(records: Records, readings: Readings, t: dict, today: date, stamp: str) -> str:
    """The most detailed digest that fits the limit."""
    for length in DETAIL:
        text = _write(records, readings, t, today, stamp, length)
        if len(text) <= LIMIT:
            return text
    cut = text[:LIMIT - 120].rsplit("\n", 1)[0]
    return cut + f"\n\n{t['cut']}\n"


def _write(records: Records, readings: Readings, t: dict, today: date, stamp: str, length: int) -> str:
    def brief(text, prefix=""):
        text = " ".join((text or "").split())
        return "" if not text or not length else prefix + (text if len(text) <= length else text[:length].rstrip() + "…")

    def section(title, lines):
        return [f"## {title}", "", *lines, ""] if lines else []

    roadmap, versions, current = records.roadmap, records.versions, records.roadmap["current"]
    path = records.main_path()
    pending = [d for d in records.decisions.values() if not d.get("decision") and d["id"] not in records.replaced]
    waits = {vid: t["and"].join(f"`{d['id']}`" for d in pending if vid in d.get("versions", [])) for d in pending for vid in d.get("versions", [])}
    days = [e[k] for group in (versions, records.issues, records.decisions, records.findings) for e in group.values() for k in ("date", "rejudged", "found", "resolved") if k in e]
    lines = [f"# {roadmap['title']}", "", stamp + (t["comma"] + t["lastEntry"].format(date=max(days)) if days else ""), ""]
    lines += [f"**{t['question']}** {roadmap['question']}", ""] if roadmap.get("question") else []
    lines += [f"**{t['current']}** `{current}` = {recipe(records, current)}", ""]
    if (records.folder / "resume.md").exists():
        lines += [f"**{t['unattended'].format(file='`research/resume.md`')}**", ""]
    lines += section(t["waiting"], [f"- `{d['id']}` {d['question']}" + (f" {t['recommend']}{t['colon']}{d['recommend']}" if d.get("recommend") else "")
                                    + (t["bracket"].format(text=t["concerns"] + t["colon"] + t["and"].join(d["versions"])) if d.get("versions") else "") for d in pending])
    lines += section(t["results"], table(records, readings, list(dict.fromkeys([roadmap["baseline"], *path[-2:], *records.references])), t))

    active = []
    for vid, v in versions.items():
        if records.state(vid) in ("running", "planned"):
            values = [f"{place(records, c, k, t['bracket'])} {number(records, readings, vid, c, k, t)}" + (t["bracket"].format(text=verdict) if (verdict := against(records, readings, vid, records.parents(vid)[0], c, k, t)) else "")
                      for c in readings.scopes() for k in headline(records) if records.parents(vid) and readings.cell(vid, c, k)]
            active.append(f"- `{vid}` {records.name(vid)}" + t["bracket"].format(text=t[records.state(vid)] + t["comma"] + progress(readings, vid, t) + (t["comma"] + t["waitsFor"].format(names=waits[vid]) if vid in waits else ""))
                          + brief(v.get("criterion"), f" {t['criterion']}{t['colon']}") + (f" {t['semicolon'].join(values)}" if values else ""))
    lines += section(t["and"].join(t[label] for state, label in (("running", "runningNow"), ("planned", "plannedNext")) if any(records.state(v) == state for v in versions)), active)
    todo = attention(records, readings, today)
    lines += section(t["settle"], [f"- {item}" for item in todo[:MANY_ITEMS]] + ["- " + t["more"].format(n=len(todo) - MANY_ITEMS, command="`check`")] * (len(todo) > MANY_ITEMS))
    lines += section(t["permissions"], [f"- {p['what']}" + (f" {t['limits']}{t['colon']}{p['limits']}" if p.get("limits") else "") + t["bracket"].format(text=str(p["date"]) + (f" – {p['until']}" if p.get("until") else ""))
                                              for p in records.permissions if not p.get("until") or p["until"] >= today])
    solved = [i for i in records.issues.values() if "resolved" in i]
    lines += section(t["issues"], [f"- `{i['id']}` {i['title']}" + t["bracket"].format(text=f"{t[i.get('state', 'open')]}{t['comma']}{i['found']}") + brief(i.get("next"), f" {t['next']}{t['colon']}") for i in records.issues.values() if "resolved" not in i])
    log = [(d["date"], d["id"], " ".join(filter(None, (d["decision"], d.get("why"))))) for d in records.decisions.values() if d.get("decision")]
    log += [(f["date"], f["id"], f["text"]) for f in records.findings.values()]
    log = sorted((row for row in log if row[1] not in records.replaced), key=lambda row: row[0], reverse=True)
    lines += section(t["decisions"], [f"- {day} `{eid}`{brief(text, ' ')}" for day, eid, text in log])
    tried = [f"- `{v}` {records.name(v)}" + t["bracket"].format(text=t[records.state(v)] + brief(versions[v].get("provisional"), t["comma"] + t["provisional"] + t["colon"])) + brief(versions[v].get("finding"), " ")
             + (brief(versions[v].get("note"), " ") if records.state(v) == "shelved" else "")   # when to try it again
             for v in versions if records.state(v) not in ("running", "planned")]
    lines += section(t["versions"], tried)
    lines += section(t["resolvedIssues"], [f"- `{i['id']}` {i['title']}{brief(i['fix'], ' ' + t['fix'] + t['colon'])}" for i in solved])
    lines += section(t["sweeps"], [f"- `{sid}` {s['label']}" for sid, s in records.sweeps.items()])
    return "\n".join(lines + [t["detail"].format(command="`roadmap.py show <id> ...`"), ""])
