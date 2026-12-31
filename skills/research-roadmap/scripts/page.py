"""Assemble roadmap.html, one self-contained file, from the records and the readings."""

import base64
import json
from pathlib import Path

from layout import layout
from readings import ALL, Readings, headline
from records import RecordError, Records, fill

ASSETS = Path(__file__).resolve().parent.parent / "assets"
TYPES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".gif": "image/gif", ".webp": "image/webp",
         ".svg": "image/svg+xml", ".mp4": "video/mp4", ".webm": "video/webm"}


def _cells(records: Records, readings: Readings, owner) -> dict:
    """condition -> metric -> {v: repeat -> value, x: number of the void entry}; the page works out means and comparisons."""
    out = {}
    for condition in readings.scopes():
        for key in records.metrics:
            cell = readings.cell(owner, condition, key)
            if cell:
                out.setdefault(condition, {})[key] = {"v": cell["values"]} | ({"x": cell["void"]} if "void" in cell else {})
    return out


def _media(records: Records, vid: str) -> list:
    """Images and videos of one version, embedded. A path with {condition} yields one item per condition."""
    items, problems = [], []
    for entry in records.versions[vid].get("media", []):
        entry = {"file": entry} if isinstance(entry, str) else entry
        for condition in records.conditions if "{condition}" in entry["file"] else [None]:
            path = records.root / fill(entry["file"], condition=condition)
            kind = TYPES.get(path.suffix.lower())
            if kind and not path.is_file() and records.state(vid) in ("planned", "running"):
                continue   # its runs will make it
            if not path.is_file() or not kind:
                problems.append(f"roadmap.toml: versions '{vid}': media file {fill(entry['file'], condition=condition)} "
                                + ("does not exist" if kind else f"must be one of {', '.join(TYPES)}"))
                continue
            source = f"data:{kind};base64,{base64.b64encode(path.read_bytes()).decode()}"
            items.append({"label": entry.get("label", ""), "condition": condition, "src": source, "video": kind.startswith("video")})
    if problems:
        raise RecordError(problems)
    return items


def _versions(records: Records, readings: Readings, place: dict) -> list:
    out = []
    for vid, version in records.versions.items():
        start, added, removed = records.recipe(vid)
        entry = {k: str(version[k]) for k in ("date", "rejudged", "provisional", "idea", "criterion", "finding", "accepted", "note", "commit") if k in version}
        entry |= {"id": vid, "name": records.name(vid), "state": records.state(vid), "at": place[vid],
                  "parents": records.parents(vid), "children": [c for c in records.versions if vid in records.parents(c)],
                  "recipe": {"start": start, "added": added, "removed": removed},
                  "run": version.get("run", vid), "cells": _cells(records, readings, vid), "media": _media(records, vid)}
        if entry["state"] in ("running", "planned"):
            entry["progress"] = readings.progress(vid)
        out.append(entry)
    return out


def _sweeps(records: Records, readings: Readings) -> list:
    out = []
    for sid, sweep in records.sweeps.items():
        sweep = sweep | {"values": sorted(sweep["values"], key=float)}
        series = [{"id": vid, "name": records.name(vid), "cells": [_cells(records, readings, (sid, vid, value)) for value in sweep["values"]]}
                  for vid in sweep["versions"]]
        out.append({k: sweep.get(k, "") for k in ("id", "label", "axis", "values", "about", "log")}
                   | {"series": series, "current": records.roadmap["current"] in sweep["versions"]})
    return out


def _dated(entries, **extra) -> list:
    return [{k: str(v) if k in ("date", "found", "resolved") else v for k, v in entry.items()} | extra for entry in entries]


def assemble(records: Records, readings: Readings, labels: dict, stamp: str) -> dict:
    """Everything the page shows, as plain data."""
    roadmap = records.roadmap
    shown = set(headline(records))
    metrics = [{"key": key, "label": m.get("label", key), "unit": m.get("unit", ""), "better": m["better"], "digits": m.get("digits", 3),
                "headline": key in shown, "about": m.get("about", ""), "noise": m.get("noise"), "shared": records.shared(key)}
               for key, m in records.metrics.items()]
    log = _dated(records.decisions.values(), kind="decision") + _dated(records.findings.values(), kind="finding")
    for entry in log:
        if entry["id"] in records.replaced:
            entry["replacedBy"] = records.replaced[entry["id"]]
    current = roadmap["current"]
    place, edges = layout(records)
    return {
        "title": roadmap["title"], "question": roadmap.get("question", ""), "language": roadmap.get("language", "en"), "stamp": stamp,
        "labels": labels, "baseline": roadmap["baseline"], "current": current,
        "conditions": [{"id": c, "label": records.label(c), "about": e.get("about", "")} for c, e in records.conditions.items()] or [{"id": ALL, "label": "", "about": ""}],
        "average": len(records.conditions) > 1 and roadmap.get("average") is not False,
        "metrics": metrics, "versions": _versions(records, readings, place), "edges": edges,
        "references": [{"id": r, "name": e["label"], "about": e.get("about", ""), "cells": _cells(records, readings, r)} for r, e in records.references.items()],
        "comparisons": [c | {"current": current in (c["with"], c["without"])} for c in records.comparisons],
        "sweeps": _sweeps(records, readings), "issues": _dated(records.issues.values()),
        "log": sorted(log, key=lambda e: e["date"], reverse=True), "voids": _dated(records.voids),
    }


def render(data: dict) -> str:
    """The page template with its style, script and data put in. The data goes last, so nothing in it is taken for a placeholder."""
    text = (ASSETS / "page.html").read_text(encoding="utf-8")
    escape = lambda s: s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")
    parts = {"language": "zh-CN" if data["language"] == "zh" else "en", "title": escape(data["title"]), "about": escape(data["question"]),
             "style": (ASSETS / "page.css").read_text(encoding="utf-8"),
             "script": "".join((ASSETS / name).read_text(encoding="utf-8") for name in ("compare.js", "page.js")),
             "data": json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")}
    for key, value in parts.items():
        text = text.replace("{{" + key + "}}", value)
    return text
