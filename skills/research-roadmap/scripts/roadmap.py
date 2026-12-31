#!/usr/bin/env python3
"""Research roadmap: check the records, pull numbers from run outputs, and write the digest and the page.

    roadmap.py init [--title T] [--language en|zh]   start a research/ folder in the project
    roadmap.py build                                 check everything, then write readings.json, digest.md and roadmap.html
    roadmap.py check                                 the same checks without writing
    roadmap.py show [id ...] [--against id]          entries in full, or a table of all versions

Needs Python 3.11 or later and nothing else. Runs from any folder of the project, or with --project from anywhere."""

import argparse
import json
import os
import re
import sys
from datetime import date, datetime, timezone
from pathlib import Path

sys.dont_write_bytecode = True   # an installed skill should stay as it is

import digest as digests  # noqa: E402
import page as pages  # noqa: E402
from readings import ALL, Readings, headline  # noqa: E402
from records import RecordError, Records, find_folder  # noqa: E402

LARGE_PAGE = 8_000_000
STAMP = re.compile(r"\d{4}-\d\d-\d\d \d\d:\d\d UTC")


def init(root: Path, title: str, language: str):
    folder = root / "research"
    if (folder / "roadmap.toml").exists():
        raise RecordError([f"{folder / 'roadmap.toml'} exists already"])
    folder.mkdir(parents=True, exist_ok=True)
    for template in sorted((pages.ASSETS / "templates").glob("*.toml")):
        text = template.read_text(encoding="utf-8").replace("PROJECT_TITLE", json.dumps(title, ensure_ascii=False)[1:-1])
        target = folder / template.name
        if not target.exists():
            _write(target, text.replace("PAGE_LANGUAGE", language))
            print(f"wrote {target.relative_to(root)}")


def _write(path: Path, text: str):
    path.write_text(text, encoding="utf-8", newline="\n")


def load_labels(language: str) -> dict:
    return json.loads((pages.ASSETS / "labels.json").read_text(encoding="utf-8"))[language]


def load_readings(records: Records) -> Readings:
    try:
        return Readings(records)
    except (ValueError, KeyError, AttributeError, TypeError) as error:
        raise RecordError([f"readings.json is damaged ({error}). Restore it from Git, or delete it if all result files still exist"]) from None


def build(records: Records, write: bool):
    readings, today = load_readings(records), date.today()
    labels = load_labels(records.roadmap.get("language", "en"))
    render = lambda stamp: (digests.digest(records, readings, labels, today, labels["updated"].format(date=stamp)),
                            pages.render(pages.assemble(records, readings, labels, stamp)))
    targets = (records.folder / "digest.md", records.folder / "roadmap.html")
    written = tuple(path.read_text(encoding="utf-8") if path.exists() else "" for path in targets)
    # Keep the old time stamp when nothing else changed, so a rebuild leaves no diff.
    old = STAMP.search(written[0].partition("**")[0].partition("\n")[2])
    texts = render(old[0] if old else datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"))
    fresh = texts == written
    report = [f"changed: {line}" for line in readings.changes()] + [f"to settle: {item}" for item in digests.attention(records, readings, today)]
    if readings.gone():
        report.append(f"stored: numbers of {readings.gone()} result files that are not on this machine")
    if write:   # before anything is printed, because the reader may stop early
        readings.save()
        if not fresh:
            for path, text in zip(targets, render(datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"))):
                _write(path, text)
    print(*report, sep="\n", end="\n" * bool(report))
    if not write:
        print("records are consistent" + ("" if fresh else ", but the digest and the page are out of date, run build"))
        return
    if fresh:
        print("the digest and the page are up to date")
        return
    print(*(f"wrote {path}" for path in targets), sep="\n")
    if targets[1].stat().st_size > LARGE_PAGE:
        print(f"note: the page has {targets[1].stat().st_size / 1e6:.0f} MB, use smaller media files")


def _print_table(rows: list):
    widths = [max(len(row[i]) for row in rows) for i in range(len(rows[0]))]
    for row in rows:
        print("  ".join(text.ljust(width) for text, width in zip(row, widths)).rstrip())


def show_all(records: Records, readings: Readings, t: dict):
    columns = [(c, k) for k in headline(records) for c in readings.scopes()]
    rows = [["id", "status", "from", "change", *(digests.place(records, c, k) for c, k in columns)]]
    for vid in records.versions:
        rows.append([vid, records.state(vid), ", ".join(records.parents(vid)) or "–", records.name(vid), *(digests.number(records, readings, vid, c, k, t) for c, k in columns)])
    _print_table(rows)


def show_version(records: Records, readings: Readings, name: str, others: list, t: dict):
    if name in records.versions:
        print(f"state: {records.state(name)}\nconsists of: {digests.recipe(records, name)}")
        for kind, group in (("issue", records.issues), ("decision", records.decisions), ("finding", records.findings)):
            for eid, entry in group.items():
                if name in entry.get("versions", []):
                    print(f"{kind}: {eid} – {entry.get('title') or entry.get('decision') or entry.get('text') or 'open: ' + entry.get('question', '')}")
        others = others or list(dict.fromkeys([*records.parents(name), records.roadmap["baseline"]]))
    for key in records.metrics:
        for condition in readings.scopes():
            verdicts = [digests.against(records, readings, name, other, condition, key, t) for other in others if other != name]
            text = "; ".join(filter(None, verdicts))
            print(f"{digests.place(records, condition, key)}: {digests.number(records, readings, name, condition, key, t)}" + (f" ({text})" if text else ""))
    used = {cell["void"] for c in readings.scopes() for k in records.metrics if (cell := readings.cell(name, c, k)) and "void" in cell}
    for number in sorted(used):
        print(f"void since {records.voids[number]['date']}: {records.voids[number]['reason']}")


def show_sweep(records: Records, readings: Readings, sid: str, t: dict):
    sweep = records.sweeps[sid]
    for key in headline(records):
        for condition in readings.scopes():
            print(f"\n{digests.place(records, condition, key)}")
            rows = [[sweep["axis"], *map(str, sweep["values"])]]
            rows += [[records.name(v), *(digests.number(records, readings, (sid, v, value), condition, key, t) for value in sweep["values"])] for v in sweep["versions"]]
            _print_table(rows)


def show(records: Records, names: list, against: str | None):
    readings, t = load_readings(records), load_labels("en")   # like everything else printed for the agent
    known = records.versions | records.references
    groups = (known, records.sweeps, records.issues, records.decisions, records.findings)
    unknown = [n for n in names if not any(n in group for group in groups)] + ([against] if against and against not in known else [])
    if unknown:
        raise RecordError([f"no entry is called '{name}'" for name in unknown])
    if not names:
        show_all(records, readings, t)
    for position, name in enumerate(names):
        if position:
            print()
        entry = next(group[name] for group in groups if name in group)
        for key, value in entry.items():
            if key != "media":
                print(f"{key}: {', '.join(map(str, value)) if isinstance(value, list) else value}")
        if name in records.replaced:
            print(f"replaced by: {records.replaced[name]}")
        if name in known:
            show_version(records, readings, name, [against] if against else [], t)
        elif name in records.sweeps:
            show_sweep(records, readings, name, t)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="roadmap.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--project", type=Path, default=Path.cwd(), help="project folder (default: the current one)")
    commands = parser.add_subparsers(dest="command", required=True)
    start = commands.add_parser("init", help="start a research/ folder")
    start.add_argument("--title", default="Untitled project")
    start.add_argument("--language", choices=("en", "zh"), default="en")
    commands.add_parser("build", help="check, then write readings, digest and page")
    commands.add_parser("check", help="check without writing")
    look = commands.add_parser("show", help="print entries, or a table of all versions")
    look.add_argument("ids", nargs="*")
    look.add_argument("--against", help="compare with this version or reference instead of the parent and the baseline")
    args = parser.parse_args(argv)
    root = args.project.resolve()
    try:
        if args.command == "init":
            init(root, args.title, args.language)
            return 0
        records = Records(find_folder(root))
        if args.command == "show":
            show(records, args.ids, args.against)
        else:
            build(records, write=args.command == "build")
    except RecordError as error:
        print("\n".join(f"error: {p}" for p in error.problems), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")   # Windows consoles may default to an encoding without minus signs
    try:
        code = main()
        sys.stdout.flush()
    except BrokenPipeError:   # the reader, such as `head`, has seen enough
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        code = 0
    sys.exit(code)
