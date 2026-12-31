"""Load and check the three hand-written files: roadmap.toml, issues.toml and record.toml."""

import difflib
import math
import re
import tomllib
from datetime import date, datetime
from pathlib import Path

STATUSES = ("planned", "running", "adopted", "shelved", "rejected", "control")
JUDGED = ("adopted", "shelved", "rejected")
ISSUE_STATES = ("open", "queued", "investigating")

# field -> (type, required). Types: a Python type, [type] for a list, or "table" for anything keyed by name.
FIELDS = {
    "roadmap": {"title": (str, True), "question": (str, False), "language": (str, False), "baseline": (str, True),
                "current": (str, True), "average": (bool, False), "page_url": (str, False), "readings": ("table", False),
                "conditions": ("tables", False), "metrics": ("tables", True), "versions": ("tables", True),
                "references": ("tables", False), "comparisons": ("tables", False), "sweeps": ("tables", False),
                "voids": ("tables", False)},
    "readings": {"path": (str, True), "repeats": (int, False)},
    "conditions": {"id": (str, True), "label": (str, False), "about": (str, False), "retired": (bool, False)},
    "metrics": {"key": (str, True), "label": (str, False), "unit": (str, False), "better": (str, True), "digits": (int, False),
                "noise": ("number or table", False), "scale": ("number", False), "from": (str, False), "path": (str, False),
                "headline": (bool, False), "about": (str, False), "retired": (bool, False)},
    "versions": {"id": (str, True), "from": ([str], False), "adds": ([str], False), "removes": ([str], False),
                 "status": (str, False), "run": (str, False), "date": (date, False), "rejudged": (date, False), "provisional": (str, False), "idea": (str, False),
                 "criterion": (str, False), "finding": (str, False), "accepted": (str, False), "note": (str, False), "commit": (str, False),
                 "media": ("media", False)},
    "references": {"id": (str, True), "label": (str, True), "run": (str, False), "about": (str, False)},
    "comparisons": {"label": (str, True), "with": (str, True), "without": (str, True), "about": (str, False)},
    "sweeps": {"id": (str, True), "label": (str, True), "axis": (str, True), "values": ("numbers", True), "run": (str, True),
               "versions": ([str], True), "log": (bool, False), "about": (str, False)},
    "voids": {"date": (date, True), "reason": (str, True), "versions": ([str], False), "runs": ([str], False),
              "conditions": ([str], False), "metrics": ([str], False)},
    "issues": {"id": (str, True), "title": (str, True), "state": (str, False), "symptom": (str, True), "guess": (str, False),
               "next": (str, False), "fix": (str, False), "found": (date, True), "resolved": (date, False),
               "versions": ([str], False)},
    "decisions": {"id": (str, True), "question": (str, False), "recommend": (str, False), "decision": (str, False),
                  "why": (str, False), "by": (str, False), "quote": (str, False), "date": (date, True),
                  "replaces": ([str], False), "versions": ([str], False)},
    "findings": {"id": (str, True), "text": (str, True), "evidence": ([str], False), "date": (date, True),
                 "replaces": ([str], False), "versions": ([str], False)},
    "permissions": {"what": (str, True), "limits": (str, False), "date": (date, True), "until": (date, False), "quote": (str, False)},
}
FILES = {"roadmap": None, "issues": ("issues",), "record": ("decisions", "findings", "permissions")}


class RecordError(Exception):
    """One or more problems in the hand-written files. `problems` lists them all."""

    def __init__(self, problems):
        super().__init__("\n".join(problems))
        self.problems = problems


def find_folder(start: Path) -> Path:
    """The research folder: `start` itself, or research/ in `start` or a folder above it."""
    for base in (start, *start.parents):
        for folder in (base, base / "research"):
            if (folder / "roadmap.toml").is_file():
                return folder
    raise RecordError([f"No roadmap.toml found in {start} or above. Run `init` first."])


def _fits(value, kind) -> bool:
    if kind is date:
        return isinstance(value, date) and not isinstance(value, datetime)
    if kind == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)
    if kind == "numbers":   # text is allowed for folder names such as "1e-3"
        return isinstance(value, list) and len(value) > 0 and all(_fits(v, "number") or isinstance(v, str) and _is_number(v) for v in value)
    if kind == "number or table":
        return _fits(value, "number") or isinstance(value, dict) and len(value) > 0 and all(_fits(v, "number") for v in value.values())
    if kind == "table":
        return isinstance(value, dict)
    if kind == "tables":
        return isinstance(value, list) and all(isinstance(v, dict) for v in value)
    if kind == "media":
        return isinstance(value, list) and all(isinstance(v, str) or isinstance(v, dict) and "file" in v and v.keys() <= {"file", "label"} and all(isinstance(x, str) for x in v.values()) for v in value)
    if isinstance(kind, list):
        return isinstance(value, list) and all(isinstance(v, kind[0]) for v in value)
    return isinstance(value, kind) and not (kind is int and isinstance(value, bool))


def _is_number(text: str) -> bool:
    try:
        return math.isfinite(float(text))
    except ValueError:
        return False


def _describe(kind) -> str:
    if isinstance(kind, list):
        return "a list of strings"
    names = {date: "a date such as 2026-01-31 (no quotes)", str: "a string", int: "a whole number", bool: "true or false",
             "numbers": "a list of numbers", "tables": "a list, written with double brackets as in [[versions]]", "table": "a table",
             "media": "a list of file paths, or of {file, label} tables"}
    return names.get(kind, f"a {kind}")


def _check_fields(entry: dict, section: str, where: str, problems: list):
    fields = FIELDS[section]
    for key, value in entry.items():
        if key not in fields:
            near = difflib.get_close_matches(key, fields, 1)
            problems.append(f"{where}: unknown field '{key}'" + (f", did you mean '{near[0]}'?" if near else ""))
        elif not _fits(value, fields[key][0]):
            problems.append(f"{where}: '{key}' must be {_describe(fields[key][0])}")
    problems += [f"{where}: '{key}' is missing" for key, (_, required) in fields.items() if required and key not in entry]


def _index(entries: list, section: str, file: str, key: str, problems: list) -> dict:
    index = {}
    for number, entry in enumerate(entries, 1):
        name = entry.get(key)
        where = f"{file}: {section} '{name}'" if isinstance(name, str) else f"{file}: {section} number {number}"
        _check_fields(entry, section, where, problems)
        if isinstance(name, str):
            if name in index:
                problems.append(f"{where}: this {key} is used twice")
            index[name] = entry
    return index


class Records:
    """The checked content of a research folder, with lookups by id and the relations derived from it."""

    def __init__(self, folder: Path):
        self.folder, self.root = folder, folder.parent
        data, problems = {}, []
        for name in FILES:
            path = folder / f"{name}.toml"
            try:
                data[name] = tomllib.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
            except (tomllib.TOMLDecodeError, UnicodeDecodeError) as error:
                raise RecordError([f"{name}.toml: {error}"]) from None
        self.roadmap = data["roadmap"]
        _check_fields(self.roadmap, "roadmap", "roadmap.toml", problems)
        for name in ("issues", "record"):
            for key, value in data[name].items():
                if key not in FILES[name]:
                    problems.append(f"{name}.toml: unknown section '{key}'")
                elif not _fits(value, "tables"):
                    problems.append(f"{name}.toml: '{key}' must be a list, written with double brackets as in [[{key}]]")
        if problems:   # the lookups below need the basic shape to be right
            raise RecordError(problems)

        rows = lambda key: self.roadmap.get(key, [])
        self.conditions = _index(rows("conditions"), "conditions", "roadmap.toml", "id", problems)
        self.metrics = _index(rows("metrics"), "metrics", "roadmap.toml", "key", problems)
        self.versions = _index(rows("versions"), "versions", "roadmap.toml", "id", problems)
        self.references = _index(rows("references"), "references", "roadmap.toml", "id", problems)
        self.sweeps = _index(rows("sweeps"), "sweeps", "roadmap.toml", "id", problems)
        self.comparisons, self.voids = rows("comparisons"), rows("voids")
        self.issues = _index(data["issues"].get("issues", []), "issues", "issues.toml", "id", problems)
        self.decisions = _index(data["record"].get("decisions", []), "decisions", "record.toml", "id", problems)
        self.findings = _index(data["record"].get("findings", []), "findings", "record.toml", "id", problems)
        self.permissions = data["record"].get("permissions", [])
        for section, entries, file in (("comparisons", self.comparisons, "roadmap.toml"), ("voids", self.voids, "roadmap.toml"),
                                       ("permissions", self.permissions, "record.toml")):
            for number, entry in enumerate(entries, 1):
                _check_fields(entry, section, f"{file}: {section} number {number}", problems)
        if "readings" in self.roadmap:
            _check_fields(self.roadmap["readings"], "readings", "roadmap.toml: [readings]", problems)
        if problems:
            raise RecordError(problems)
        self._check_meaning(problems)
        if problems:
            raise RecordError(problems)
        self.conditions, self.metrics = ({k: v for k, v in group.items() if not v.get("retired")} for group in (self.conditions, self.metrics))
        self.replaced = {old: entry["id"] for group in (self.decisions, self.findings) for entry in group.values()
                         if entry.get("decision") or entry.get("text") for old in entry.get("replaces", [])}

    # ---- relations ----

    def parents(self, vid: str) -> list:
        return self.versions[vid].get("from", [])

    def ancestors(self, vid: str) -> set:
        seen, stack = set(), list(self.parents(vid))
        while stack:
            step = stack.pop()
            if step not in seen:
                seen.add(step)
                stack += self.parents(step)
        return seen

    def main_path(self, vid: str | None = None) -> list:
        """From the starting version to `vid` (default: the current version), following the first parent."""
        path = [vid or self.roadmap["current"]]
        while self.parents(path[-1]):
            path.append(self.parents(path[-1])[0])
        return path[::-1]

    def recipe(self, vid: str) -> tuple[str, list, list]:
        """What a version consists of: its starting version, the changes added since, and the parts of the start that were taken out."""
        start = self.main_path(vid)[0]
        original, now = self.changes(start), self.changes(vid)
        return self.name(start), [part for part in now if part not in original], [part for part in original if part not in now]

    def changes(self, vid: str) -> list:
        """All parts of a version, in the order they were added."""
        parts = []
        for step in self.main_path(vid):
            parts = [p for p in parts if p not in self.versions[step].get("removes", [])] + self.versions[step].get("adds", [])
        return parts

    def name(self, vid: str) -> str:
        """The change that defines a version, such as '+ warm restart' or '− dropout'."""
        if vid in self.references:
            return self.references[vid]["label"]
        version = self.versions[vid]
        if not self.parents(vid):
            return " + ".join(version.get("adds", [])) or vid
        return " ".join([*(f"+ {a}" for a in version.get("adds", [])), *(f"− {r}" for r in version.get("removes", []))]) or vid

    def state(self, vid: str) -> str:
        """The status to show. An adopted version that the current one no longer builds on is 'superseded'."""
        if vid == self.roadmap["current"]:
            return "current"
        if vid == self.main_path()[0] or not self.parents(vid) and "status" not in self.versions[vid]:
            return "start"
        status = self.versions[vid].get("status", "planned")
        return "superseded" if status == "adopted" and vid not in self.ancestors(self.roadmap["current"]) else status

    def shared(self, key: str) -> bool:
        """The metric is measured once per run, not once per condition."""
        metric = self.metrics[key]
        return len(self.conditions) > 1 and "{condition}" not in metric.get("path", self.roadmap.get("readings", {}).get("path", "")) + metric.get("from", "")

    def label(self, condition: str) -> str:
        return self.conditions[condition].get("label", condition)

    # ---- checks across entries ----

    def _check_meaning(self, problems: list):
        add, versions = problems.append, self.versions
        known = versions.keys() | self.references.keys()
        for key in ("baseline", "current"):
            if self.roadmap[key] not in versions:
                add(f"roadmap.toml: {key} = '{self.roadmap[key]}' is not a version id")
        if self.roadmap.get("language", "en") not in ("en", "zh"):
            add("roadmap.toml: language must be 'en' or 'zh'")
        owner = {}
        for kind in ("versions", "references", "sweeps", "issues", "decisions", "findings"):
            for name in getattr(self, kind):
                if owner.setdefault(name, kind) != kind:
                    add(f"'{name}' is the id of an entry in {owner[name]} and of one in {kind}, ids must differ")
        if all(m.get("retired") for m in self.metrics.values()):
            add("roadmap.toml: at least one metric is needed")
        if "*" in self.conditions:
            add("roadmap.toml: '*' cannot be the id of a condition")
        self._check_paths(problems)
        for key, metric in self.metrics.items():
            if metric.get("digits", 0) < 0:
                add(f"roadmap.toml: metrics '{key}': digits cannot be negative")
            if metric["better"] not in ("lower", "higher"):
                add(f"roadmap.toml: metrics '{key}': better must be 'lower' or 'higher'")
            if isinstance(metric.get("noise"), dict):
                for condition in metric["noise"].keys() - self.conditions.keys():
                    add(f"roadmap.toml: metrics '{key}': noise names an unknown condition '{condition}'")
        self._check_versions(problems)
        for number, entry in enumerate(self.comparisons, 1):
            for key in ("with", "without"):
                if entry[key] not in known:
                    add(f"roadmap.toml: comparisons number {number}: '{entry[key]}' is not a version or reference id")
        for sid, sweep in self.sweeps.items():
            if sweep.get("log") and min(map(float, sweep["values"])) <= 0:
                add(f"roadmap.toml: sweeps '{sid}': log = true needs values above zero")
            for vid in sweep["versions"]:
                if vid not in known:
                    add(f"roadmap.toml: sweeps '{sid}': '{vid}' is not a version or reference id")
            if len(set(sweep["versions"]) - {self.roadmap["baseline"], self.roadmap["current"]}) > 2:
                add(f"roadmap.toml: sweeps '{sid}': at most two versions besides the baseline and the current one, or the lines cannot be told apart")
        for number, void in enumerate(self.voids, 1):
            scopes = {"versions": known, "conditions": self.conditions, "metrics": self.metrics}
            if not any(void.get(key) for key in (*scopes, "runs")):
                add(f"roadmap.toml: voids number {number}: name the versions, runs, conditions or metrics it covers")
            for key, allowed in scopes.items():
                problems += [f"roadmap.toml: voids number {number}: unknown {key[:-1]} '{name}'" for name in void.get(key, []) if name not in allowed]
        self._check_record(problems, known)

    def _check_paths(self, problems: list):
        """Every pattern may only use the placeholders that can be filled, and must use those that tell results apart."""
        has = {"{condition}"} if self.conditions else set()
        default = self.roadmap.get("readings", {}).get("path")
        patterns = [("[readings]: path", default, {"{run}"} | has, {"{run}"})]
        if default and has and "{condition}" not in default:   # then the fields must tell the conditions apart
            problems += [f"roadmap.toml: metrics '{k}': {{condition}} must be in the path of [readings] or in from" for k, m in self.metrics.items()
                         if "path" not in m and "{condition}" not in m.get("from", "")]
        patterns += [(f"metrics '{k}': path", m.get("path"), {"{run}"} | has, {"{run}"}) for k, m in self.metrics.items()]
        patterns += [(f"metrics '{k}': from", m.get("from"), has, set()) for k, m in self.metrics.items()]
        patterns += [(f"sweeps '{k}': run", s["run"], {"{run}", "{value}"}, {"{run}", "{value}"}) for k, s in self.sweeps.items()]
        patterns += [(f"versions '{k}': media", item if isinstance(item, str) else item["file"], has, set()) for k, v in self.versions.items() for item in v.get("media", [])]
        for where, pattern, allowed, needed in patterns:
            if pattern is not None:
                found = set(re.findall(r"\{[^{}]*\}", pattern))
                problems += [f"roadmap.toml: {where}: {name} cannot be filled in" for name in sorted(found - allowed)]
                problems += [f"roadmap.toml: {where} must contain {name}" for name in sorted(needed - found)]

    def _check_versions(self, problems: list):
        add = problems.append
        for vid, version in self.versions.items():
            where = f"roadmap.toml: versions '{vid}'"
            missing = [p for p in version.get("from", []) if p not in self.versions]
            problems += [f"{where}: '{p}' in from is not a version id" for p in missing]
            if version.get("status", "planned") not in STATUSES:
                add(f"{where}: status must be one of {', '.join(STATUSES)}")
            if version.get("accepted") and version.get("status") != "adopted":
                add(f"{where}: accepted is for adopted versions, move it to note")
            if version.get("from") and not version.get("adds") and not version.get("removes"):
                add(f"{where}: say what changed with adds or removes")
        if problems:
            return
        for vid in self.versions:
            if vid in self.ancestors(vid):
                add(f"roadmap.toml: versions '{vid}' leads back to itself through from")
                return
        for vid, version in self.versions.items():
            before = self.changes(version["from"][0]) if version.get("from") else []
            problems += [f"roadmap.toml: versions '{vid}' removes '{part}', which is not part of what it builds on" for part in version.get("removes", []) if part not in before]
        if self.roadmap["current"] in self.versions:
            path = self.main_path()
            for vid, version in self.versions.items():
                if version.get("status") in JUDGED and vid != path[0] and not version.get("finding"):
                    add(f"roadmap.toml: versions '{vid}': a version that is {version['status']} needs a finding, one or two sentences on what the results showed")
            if len(path) > 1 and self.versions[path[-1]].get("status") != "adopted":
                add(f"roadmap.toml: the current version '{path[-1]}' must have status 'adopted'")

    def _check_record(self, problems: list, known: set):
        add = problems.append
        for iid, issue in self.issues.items():
            if issue.get("state", "open") not in ISSUE_STATES:
                add(f"issues.toml: issues '{iid}': state must be one of {', '.join(ISSUE_STATES)}")
            if ("resolved" in issue) != ("fix" in issue):
                add(f"issues.toml: issues '{iid}': a resolved issue needs both a resolved date and a fix")
        for did, decision in self.decisions.items():
            where = f"record.toml: decisions '{did}'"
            if not decision.get("decision") and not decision.get("question"):
                add(f"{where}: give the decision, or a question if it is still open")
            if decision.get("decision") and decision.get("by") not in ("user", "agent"):
                add(f"{where}: by must be 'user' or 'agent'")
        for group, file, section in ((self.issues, "issues.toml", "issues"), (self.decisions, "record.toml", "decisions"),
                                     (self.findings, "record.toml", "findings")):
            for eid, entry in group.items():
                problems += [f"{file}: {section} '{eid}': '{vid}' is not a version or reference id" for vid in entry.get("versions", []) if vid not in known]
        entries = self.decisions | self.findings
        for eid, entry in entries.items():
            problems += [f"record.toml: '{eid}' replaces '{old}', which is not another decision or finding" for old in entry.get("replaces", []) if old not in entries or old == eid]


def fill(pattern: str, **values) -> str:
    """Put values in place of {run}, {condition} or {value}."""
    for name, value in values.items():
        pattern = pattern.replace("{" + name + "}", str(value))
    return pattern
