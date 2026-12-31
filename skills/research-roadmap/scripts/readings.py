"""Read numbers from result files, keep them in readings.json, and compare versions with regard to chance."""

import csv
import fnmatch
import glob
import json
import math
import re
from pathlib import Path

from records import Records, fill

ALL = "*"   # the average over all conditions, and the only condition of projects that declare none


def _parse(path: Path):
    """The object that holds the results: a JSON document, the last row of a table, or `name: value` lines."""
    text = path.read_text(encoding="utf-8")
    if path.suffix in (".csv", ".tsv"):
        rows = list(csv.DictReader(text.splitlines(), delimiter="\t" if path.suffix == ".tsv" else ","))
        return rows[-1] if rows else {}
    if path.suffix == ".jsonl":
        lines = [line for line in text.split("\n") if line.strip()]
        return json.loads(lines[-1]) if lines else {}
    if path.suffix in (".txt", ".log"):
        pairs = [re.split("[:=]", line, maxsplit=1) for line in text.split("\n") if ":" in line or "=" in line]
        return {name.strip(): value.split()[0] for name, value in pairs if value.strip()}
    return json.loads(text)


def _number(record, field: str, parts: list):
    """The number at `field`, or by stepping through `parts`. None if written down as not measured, KeyError if absent, ValueError if no number."""
    if isinstance(record, dict) and field in record:
        record = record[field]
    else:
        for part in parts:
            if isinstance(record, dict) and part in record:
                record = record[part]
            elif isinstance(record, list) and part.isdigit() and int(part) < len(record):
                record = record[int(part)]
            else:
                raise KeyError(field)
    if record is None or record == "":
        return None
    value = math.nan if isinstance(record, (dict, list, bool)) else float(record)
    if not math.isfinite(value):
        raise ValueError(field)
    return value


def _matcher(pattern: str) -> re.Pattern:
    """The same meaning as glob, for paths whose files may be gone. Every wildcard is a group, so that repeats can be told apart."""
    parts = re.split(r"(\*\*/|\*\*|\*|\?|\[[^\]]+\])", pattern)
    wild = {"**/": "((?:.*/)?)", "**": "(.*)", "*": "([^/]*)", "?": "([^/])"}
    group = lambda p: re.escape(p[1]) if len(p) == 3 else f"([{'^' if p[1] == '!' else ''}{re.escape(p[2 if p[1] == '!' else 1:-1]).replace(chr(92) + '-', '-')}])"
    return re.compile("".join(wild.get(p) or (group(p) if p.startswith("[") else re.escape(p)) for p in parts))


def _critical(freedom: int) -> float:
    """Student's t for a two-sided 95% interval."""
    table = (12.71, 4.30, 3.18, 2.78, 2.57, 2.45, 2.36, 2.31, 2.26, 2.23)
    return table[freedom - 1] if freedom <= len(table) else 1.96 + 2.5 / freedom


def deviation(values) -> float | None:
    values = list(values)
    if len(values) < 2:
        return None
    mean = sum(values) / len(values)
    return math.sqrt(sum((v - mean) ** 2 for v in values) / (len(values) - 1))


def chance(a: dict, b: dict) -> float | None:
    """Half the 95% interval of the difference of two means. `a` and `b` map repeats to values.

    Repeats with the same names, such as the same seeds, are compared pair by pair. Repeats that do not vary at all say nothing about chance."""
    if a.keys() == b.keys() and len(a) > 1:
        spread = deviation(a[k] - b[k] for k in a)
        if spread > 1e-12:
            return spread / math.sqrt(len(a)) * _critical(len(a) - 1)
    freedom = len(a) + len(b) - 2
    pooled = sum((len(x) - 1) * deviation(x.values()) ** 2 for x in (a, b) if len(x) > 1) / max(freedom, 1)
    return math.sqrt(pooled * (1 / len(a) + 1 / len(b))) * _critical(freedom) if pooled > 1e-24 else None


class Readings:
    """Every number the roadmap needs, from the result files that exist and from the store for those that are gone."""

    def __init__(self, records: Records):
        self.records, self.path = records, records.folder / "readings.json"
        self.stored = json.loads(self.path.read_text(encoding="utf-8"))["files"] if self.path.exists() else {}
        self.files, self.dropped, self.on_disk = {k: dict(v) for k, v in self.stored.items()}, set(), set()
        self._opened, self._broken, self._absent, self._lost, self._values, self._folder = {}, {}, {}, [], {}, {}
        for owner, run in self._runs():
            self._folder[owner] = run
            if run:
                self._load(owner, run)

    def _runs(self):
        for vid, version in self.records.versions.items():
            yield vid, version.get("run", vid)
        for rid, reference in self.records.references.items():
            yield rid, reference.get("run", rid)
        for sid, sweep in self.records.sweeps.items():
            for vid in sweep["versions"]:
                entry = self.records.versions.get(vid) or self.records.references[vid]
                for value in sweep["values"]:
                    yield (sid, vid, value), fill(sweep["run"], run=entry.get("run", vid), value=value)

    def scopes(self) -> list:
        """The conditions to judge by, or the single unnamed one."""
        return list(self.records.conditions) or [ALL]

    # ---- reading ----

    def _load(self, owner, run: str):
        """All numbers of one run. Stored numbers of missing files count as well, unless the run has new or changed files, so was repeated."""
        wanted, present = [], set()
        for condition in self.scopes():
            for key, metric in self.records.metrics.items():
                pattern = metric.get("path") or self.records.roadmap.get("readings", {}).get("path")
                if pattern:
                    pattern = Path(fill(pattern, run=glob.escape(run), condition=glob.escape(condition))).as_posix()
                    source = metric.get("from", key)
                    field, parts = fill(source, condition=condition), [fill(part, condition=condition) for part in source.split(".")]
                    paths = sorted(Path(p).as_posix() for p in glob.glob(pattern, root_dir=self.records.root, recursive=True))
                    wanted.append((condition, key, _matcher(pattern), field, {path: self._read(path, field, parts) for path in paths}))
                    present.update(paths)
        repeated = any(self._opened[p] is not None and (p not in self.stored or self._changed(p)) for p in present)
        if present:
            self.on_disk.add(owner)
        for condition, key, matches, field, values in wanted:
            for path in self.stored:
                if path not in present and matches.fullmatch(path):
                    if repeated:
                        self.dropped.add(path)
                    elif field in self.stored[path]:
                        values[path] = self.stored[path][field]
            self._values[owner, condition, key] = {"/".join(matches.fullmatch(p).groups()): v for p, v in values.items() if v is not None}

    def _changed(self, path: str) -> bool:
        old, new = self.stored[path], self.files[path]
        return any(field in old and not math.isclose(old[field], new[field], rel_tol=1e-9, abs_tol=1e-12) for field in new)

    def _read(self, path: str, field: str, parts: list):
        if path not in self._opened:
            try:
                self._opened[path] = _parse(self.records.root / path)
                self.files[path] = {}
            except (OSError, ValueError, csv.Error, RecursionError):
                self._opened[path] = None
        if self._opened[path] is None:   # damaged or half written: keep what was read before
            self._broken.setdefault("cannot be read", set()).add(path)
            return self.stored.get(path, {}).get(field)
        try:
            value = _number(self._opened[path], field, parts)
        except KeyError:
            self._absent.setdefault(field, set()).add(path)
            value = None
        except (ValueError, OverflowError):
            self._broken.setdefault(f"no finite number at '{field}'", set()).add(path)
            value = None
        if value is not None:
            self.files[path][field] = value
        elif field in self.stored.get(path, {}):
            self._lost.append(f"{path}: {field} was {self.stored[path][field]:g}, now there is none")
        return value

    def notes(self) -> list:
        """What went wrong while reading, one line per kind of problem. A field that only some files lack is no problem."""
        found = {field for fields in self.files.values() for field in fields}
        problems = self._broken | {f"no field '{field}'": paths for field, paths in self._absent.items() if field not in found}
        lines = [f"{len(paths)} result file{'s' * (len(paths) > 1)}: {problem}, first {min(paths)}" for problem, paths in problems.items()]
        return lines + ["no result file was found, check the path in [readings]"] * (not self.files and not problems)

    def changes(self) -> list:
        """What happened to the stored numbers since the last build."""
        fresh = [path for path in self.files if path not in self.stored and self.files[path]]
        lines = [f"{len(fresh)} new result file{'s' * (len(fresh) > 1)}, first {min(fresh)}"] if fresh else []
        for path in self.files.keys() & self.stored.keys():
            old, new = self.stored[path], self.files[path]
            lines += [f"{path}: {field} was {old[field]:g}, now {new[field]:g}" for field in new if field in old and not math.isclose(old[field], new[field], rel_tol=1e-9, abs_tol=1e-12)]
        lines += dict.fromkeys(self._lost)
        if self.dropped:
            lines.append(f"{len(self.dropped)} stored files no longer count, because their runs were repeated, first {min(self.dropped)}")
        return lines

    def gone(self) -> int:
        """Number of result files that exist only in the store."""
        return sum(path not in self.dropped and not (self.records.root / path).exists() for path in self.files)

    def save(self):
        body = {"about": "Written by roadmap.py from the result files named here. Do not edit.", "files": {p: self.files[p] for p in sorted(self.files) if self.files[p] and p not in self.dropped}}
        self.path.write_text(json.dumps(body, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")

    # ---- values as shown ----

    def _each(self, condition: str, key: str) -> list:
        """The conditions behind one: all of them for the average, but a number that all conditions share is only counted once."""
        if condition != ALL or not self.records.conditions:
            return [condition]
        return self.scopes()[:1] if self.records.shared(key) else self.scopes()

    def cell(self, owner, condition: str, key: str) -> dict | None:
        """{values, mean, sd, n} of one metric in display units, plus `void` if the reading was invalidated. None if absent."""
        each = self._each(condition, key)
        if each != [condition]:
            cells = [self.cell(owner, c, key) for c in each]
            if self.records.roadmap.get("average") is False or any(c is None or "void" in c for c in cells):
                return None
            return {"mean": sum(c["mean"] for c in cells) / len(cells), "n": min(c["n"] for c in cells)}
        scale = self.records.metrics[key].get("scale", 1)
        values = {repeat: value * scale for repeat, value in self._values.get((owner, condition, key), {}).items()}
        if not values:
            return None
        cell = {"values": values, "mean": sum(values.values()) / len(values), "sd": deviation(values.values()), "n": len(values)}
        voids = self.voids(owner, condition, key)
        return cell | ({"void": voids[0]} if voids else {})

    def voids(self, owner, condition: str, key: str) -> list:
        """Numbers of the void entries that cover a reading."""
        vid = owner[1] if isinstance(owner, tuple) else owner
        covers = lambda void, field, name: not void.get(field) or name in void[field]
        return [number for number, void in enumerate(self.records.voids)
                if covers(void, "versions", vid) and covers(void, "conditions", condition) and covers(void, "metrics", key)
                and (not void.get("runs") or any(fnmatch.fnmatchcase(self._folder[owner], p) for p in void["runs"]))]

    def compare(self, a, b, condition: str, key: str) -> dict | None:
        """{change, margin, verdict, pairs} of `a` against `b`. The verdict is better, worse, or unclear if the difference may be chance.

        A difference counts if it is larger than the margin: the declared noise, else half its 95% interval. Without either, `margin` is None
        and the verdict only gives the direction. `pairs` is (repeats in which `a` is better, all repeats) if the repeats match."""
        scopes = self._each(condition, key)
        cells = [(self.cell(a, c, key), self.cell(b, c, key)) for c in scopes]
        if len(scopes) > 1 and self.records.roadmap.get("average") is False or any(x is None or y is None or "void" in x or "void" in y for x, y in cells):
            return None
        metric, sign = self.records.metrics[key], 1 if self.records.metrics[key]["better"] == "lower" else -1
        noise = metric.get("noise")
        margins = [m if (m := noise.get(c) if isinstance(noise, dict) else noise) is not None else chance(x["values"], y["values"]) for c, (x, y) in zip(scopes, cells)]
        margin = None if None in margins else math.sqrt(sum(m ** 2 for m in margins)) / len(margins)
        change = sum(x["mean"] - y["mean"] for x, y in cells) / len(cells)
        verdict = "unclear" if abs(change) <= (margin or 0) * (1 + 1e-9) + 1e-12 else "better" if sign * change < 0 else "worse"
        matched = [sign * (x["values"][k] - y["values"][k]) < 0 for x, y in cells if x["values"].keys() == y["values"].keys() and len(x["values"]) > 1 for k in x["values"]]
        return {"change": change, "margin": margin, "verdict": verdict, "pairs": (sum(matched), len(matched)) if len(cells) == 1 and matched else None}

    def _repeats(self, key: str) -> int | None:
        """The declared number of repeats, for metrics that are measured in each of them."""
        section = self.records.roadmap.get("readings", {})
        return section.get("repeats") if "*" in (self.records.metrics[key].get("path") or section.get("path", "")) else None

    def ready(self, owner, condition: str) -> bool:
        """The run is there, and every headline metric has a valid reading with the declared number of repeats."""
        cells = {key: self.cell(owner, condition, key) for key in headline(self.records)}
        return owner in self.on_disk and all(c and "void" not in c and c["n"] >= (self._repeats(k) or 1) for k, c in cells.items())

    def progress(self, owner) -> tuple[int, int | None]:
        """Repeats found so far over all conditions, and the number expected if [readings] declares it. The slowest headline metric counts."""
        keys = [k for k in headline(self.records) if self._repeats(k)]
        if not keys:
            return max(sum(len(self._values.get((owner, c, k), {})) for c in self.scopes()) for k in headline(self.records)), None
        repeats = self._repeats(keys[0])
        return min(sum(min(len(self._values.get((owner, c, k), {})), repeats) for c in self.scopes()) for k in keys), repeats * len(self.scopes())


def headline(records: Records) -> list:
    """The metrics to judge by: those marked headline, or all of them."""
    return [key for key, metric in records.metrics.items() if metric.get("headline")] or list(records.metrics)
