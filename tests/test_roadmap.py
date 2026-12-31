"""Tests for the roadmap script. Run with `python -m unittest discover tests`. Needs nothing beyond Python."""

import json
import random
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SKILL = REPO / "skills" / "research-roadmap"
sys.path.insert(0, str(SKILL / "scripts"))

import digest  # noqa: E402
import layout  # noqa: E402
import page  # noqa: E402
import records  # noqa: E402
from readings import ALL, Readings, deviation  # noqa: E402

LABELS = json.loads((SKILL / "assets" / "labels.json").read_text(encoding="utf-8"))
HEAD = '''
title = "Test"
baseline = "base"
current = "good"
[readings]
path = "outputs/{run}/{condition}/seed*/metrics.json"
[[conditions]]
id = "a"
[[conditions]]
id = "b"
[[metrics]]
key = "error"
better = "lower"
'''
VERSIONS = '''
[[versions]]
id = "base"
adds = ["Base"]
[[versions]]
id = "good"
from = ["base"]
adds = ["Good part"]
status = "adopted"
finding = "It helps."
'''


class Project:
    """A throwaway project with run outputs."""

    def __init__(self, roadmap=HEAD + VERSIONS, issues="", record=""):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        (self.root / "research").mkdir()
        for name, text in (("roadmap", roadmap), ("issues", issues), ("record", record)):
            self.write(f"research/{name}.toml", text)

    def write(self, path, text):
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")

    def run(self, name, condition, *values, key="error"):
        for seed, value in enumerate(values):
            self.write(f"outputs/{name}/{condition}/seed{seed}/metrics.json", json.dumps({key: value}))

    def records(self):
        return records.Records(self.root / "research")

    def readings(self):
        return Readings(self.records())

    def script(self, *arguments):
        return subprocess.run([sys.executable, str(SKILL / "scripts" / "roadmap.py"), "--project", str(self.root), *arguments],
                              capture_output=True, text=True, encoding="utf-8")


class RecordChecks(unittest.TestCase):
    def problems(self, **files):
        with self.assertRaises(records.RecordError) as caught:
            Project(**files).records()
        return "\n".join(caught.exception.problems)

    def test_misspelled_field_gets_a_suggestion(self):
        self.assertIn("unknown field 'statu', did you mean 'status'?", self.problems(roadmap=(HEAD + VERSIONS).replace("status", "statu")))

    def test_all_problems_are_reported_at_once(self):
        text = self.problems(roadmap=HEAD + VERSIONS + '[[versions]]\nid = "x"\nfrom = ["nowhere"]\n[[versions]]\nid = "x"\nadds = 3\n')
        self.assertIn("used twice", text)
        self.assertIn("'adds' must be a list of strings", text)

    def test_relations_must_exist(self):
        self.assertIn("'nowhere' in from is not a version id", self.problems(roadmap=HEAD + VERSIONS + '[[versions]]\nid = "x"\nadds = ["X"]\nfrom = ["nowhere"]\n'))
        self.assertIn("'nowhere' is not a version", self.problems(issues='[[issues]]\nid = "i"\ntitle = "t"\nsymptom = "s"\nfound = 2026-01-01\nversions = ["nowhere"]\n'))
        self.assertIn("replaces 'nothing'", self.problems(record='[[findings]]\nid = "f"\ntext = "t"\ndate = 2026-01-01\nreplaces = ["nothing"]\n'))

    def test_a_loop_is_found(self):
        self.assertIn("leads back to itself", self.problems(roadmap=(HEAD + VERSIONS).replace('id = "base"\n', 'id = "base"\nfrom = ["good"]\n')))

    def test_a_verdict_needs_a_finding(self):
        self.assertIn("needs a finding", self.problems(roadmap=(HEAD + VERSIONS).replace('finding = "It helps."\n', "")))

    def test_accepted_is_for_adopted_versions(self):
        self.assertIn("move it to note", self.problems(roadmap=HEAD + VERSIONS + '[[versions]]\nid = "x"\nfrom = ["base"]\nadds = ["X"]\nstatus = "rejected"\nfinding = "f"\naccepted = "a"\n'))

    def test_the_version_in_use_must_be_adopted(self):
        self.assertIn("must have status 'adopted'", self.problems(roadmap=(HEAD + VERSIONS).replace('"adopted"', '"shelved"')))

    def test_only_present_changes_can_be_removed(self):
        self.assertIn("not part of what it builds on", self.problems(roadmap=(HEAD + VERSIONS).replace('adds = ["Good part"]', 'removes = ["Other part"]')))

    def test_paths_can_be_filled_in(self):
        for old, new, text in (("{condition}/", "", "{condition} must be in the path of [readings] or in from"), ("{run}", "{runs}", "{runs} cannot be filled in"),
                               ("{run}/", "", "path must contain {run}")):
            self.assertIn(text, self.problems(roadmap=HEAD.replace(old, new) + VERSIONS))

    def test_input_that_cannot_work_is_named(self):
        for old, new, text in (('better = "lower"', 'better = "lower"\nnoise = nan', "'noise' must be"), ('better = "lower"', 'better = "lower"\ndigits = -1', "digits cannot"),
                               ('id = "a"', 'id = "*"', "cannot be the id"), ('adds = ["Base"]', 'removes = ["Base"]', "not part of what it builds on")):
            self.assertIn(text, self.problems(roadmap=(HEAD + VERSIONS).replace(old, new, 1)))
        self.assertIn("double brackets", self.problems(issues="[issues]\nid = \"i\"\n"))
        self.assertIn("ids must differ", self.problems(issues='[[issues]]\nid = "good"\ntitle = "t"\nsymptom = "s"\nfound = 2026-01-01\n'))

    def test_a_decision_says_who_made_it(self):
        self.assertIn("by must be 'user' or 'agent'", self.problems(record='[[decisions]]\nid = "d"\ndate = 2026-01-01\ndecision = "Yes."\n'))

    def test_syntax_errors_name_the_file(self):
        self.assertIn("issues.toml", self.problems(issues="[[issues"))


class Relations(unittest.TestCase):
    def test_changes_follow_the_first_parent_and_respect_removals(self):
        extra = '[[versions]]\nid = "next"\nfrom = ["good", "side"]\nadds = ["New part"]\nremoves = ["Good part"]\n[[versions]]\nid = "side"\nfrom = ["base"]\nadds = ["Side"]\n'
        r = Project(HEAD + VERSIONS + extra).records()
        self.assertEqual(r.changes("next"), ["Base", "New part"])
        self.assertEqual(r.name("next"), "+ New part − Good part")

    def test_a_part_of_the_start_can_be_replaced(self):
        text = (HEAD + VERSIONS).replace('adds = ["Base"]', 'adds = ["Base", "Old input"]').replace('adds = ["Good part"]', 'adds = ["Good part"]\nremoves = ["Old input"]')
        r = Project(text).records()
        self.assertEqual(r.recipe("good"), ("Base + Old input", ["Good part"], ["Old input"]))
        self.assertEqual(digest.recipe(r, "good"), "Base + Old input + Good part − Old input")

    def test_adopted_versions_off_the_path_are_superseded(self):
        extra = '[[versions]]\nid = "old"\nfrom = ["base"]\nadds = ["Old"]\nstatus = "adopted"\nfinding = "Good at the time."\n'
        r = Project(HEAD + VERSIONS + extra).records()
        self.assertEqual([r.state(v) for v in ("base", "good", "old")], ["start", "current", "superseded"])


class Layout(unittest.TestCase):
    def test_lines_never_pass_through_a_version(self):
        draw = random.Random(0)
        for _ in range(120):
            entries, count = [], draw.randint(2, 45)
            for i in range(1, count):
                parents = [] if draw.random() < 0.06 else draw.sample([f"v{j}" for j in range(i)], k=min(i, draw.choice((1, 1, 1, 2, 3))))
                entries.append(f'[[versions]]\nid = "v{i}"\nadds = ["Part {i}"]\nstatus = "adopted"\nfinding = "f"\n' + (f"from = {json.dumps(parents)}\n" if parents else ""))
            draw.shuffle(entries)
            head = HEAD.replace('"base"', '"v0"').replace('"good"', f'"v{draw.randrange(count)}"')
            r = Project(head + '[[versions]]\nid = "v0"\nadds = ["Start"]\n' + "".join(entries)).records()
            place, edges = layout.layout(r)
            self.assertEqual((len(set(place.values())), place.keys()), (count, r.versions.keys()), "every version has a place of its own")
            self.assertEqual(len({place[v][1] for v in r.main_path()}), 1, "the main path is straight")
            self.assertEqual(sorted((p, c) for p, c, _ in edges), sorted((p, c) for c in r.versions for p in r.parents(c)), "every relation is drawn")
            runs = {}
            for parent, child, lane in edges:
                self.assertLess(place[parent][0], place[child][0], "time runs to the right")
                for column in range(place[parent][0] + 1, place[child][0]):
                    self.assertNotIn((column, lane), place.values())
                    for other in runs.setdefault((column, lane), []):
                        self.assertTrue(other[0] == parent or other[1] == child, "lines on one track share an end")
                    runs[column, lane].append((parent, child))


class ReadingResults(unittest.TestCase):
    def test_repeats_give_mean_and_spread(self):
        p = Project()
        p.run("base", "a", 1.0, 3.0)
        cell = p.readings().cell("base", "a", "error")
        self.assertEqual((cell["mean"], cell["n"], cell["sd"]), (2.0, 2, deviation([1.0, 3.0])))

    def test_nested_fields_scale_and_other_formats(self):
        for name, text in (("m.json", '{"x": {"list": [0.1, 0.25]}}'), ("m.jsonl", '{"y": 1}\n{"x": {"list": [0, 0.25]}}\n')):
            p = Project(HEAD.replace("seed*/metrics.json", name) + 'from = "x.list.1"\nscale = 100\n' + VERSIONS)
            p.write(f"outputs/base/a/{name}", text)
            self.assertEqual(p.readings().cell("base", "a", "error")["mean"], 25)
        p = Project(HEAD.replace("seed*/metrics.json", "log.csv") + VERSIONS)
        p.write("outputs/base/a/log.csv", "step,error\n1,0.9\n2,0.5\n")
        self.assertEqual(p.readings().cell("base", "a", "error")["mean"], 0.5)

    def test_null_is_not_measured_and_other_text_is_reported(self):
        p = Project()
        p.run("base", "a", None)
        p.run("base", "b", "oops")
        r = p.readings()
        self.assertIsNone(r.cell("base", "a", "error"))
        self.assertEqual(r.notes(), ["1 result file: no finite number at 'error', first outputs/base/b/seed0/metrics.json"])

    def test_numbers_survive_the_deletion_of_the_run(self):
        p = Project()
        p.run("good", "a", 0.5, 0.7)
        p.readings().save()
        for file in (p.root / "outputs").rglob("*.json"):
            file.unlink()
        r = p.readings()
        self.assertAlmostEqual(r.cell("good", "a", "error")["mean"], 0.6)
        r.save()
        self.assertAlmostEqual(p.readings().cell("good", "a", "error")["mean"], 0.6)

    def test_changed_results_are_reported(self):
        p = Project()
        p.run("good", "a", 0.5)
        p.readings().save()
        p.run("good", "a", 0.4)
        self.assertEqual(p.readings().changes(), ["outputs/good/a/seed0/metrics.json: error was 0.5, now 0.4"])

    def test_a_repeated_run_replaces_the_old_one(self):
        p = Project()
        p.run("good", "a", *[9.0] * 5)
        p.readings().save()
        shutil.rmtree(p.root / "outputs")
        p.run("good", "a", 1.0, 1.0)
        r = p.readings()
        self.assertEqual(r.cell("good", "a", "error")["mean"], 1.0)
        self.assertIn("3 stored files no longer count", r.changes()[-1])
        r.save()
        self.assertEqual(p.readings().cell("good", "a", "error")["n"], 2)

    def test_repeating_one_condition_drops_the_old_others(self):
        p = Project(HEAD + VERSIONS + '[[versions]]\nid = "trial"\nfrom = ["good"]\nadds = ["T"]\nstatus = "running"\ncriterion = "c"\n')
        for condition in "ab":
            p.run("trial", condition, 9.0)
        p.readings().save()
        shutil.rmtree(p.root / "outputs")
        self.assertNotIn("results are", "".join(digest.attention(p.records(), p.readings(), date.today())), "deleted results are not complete")
        p.run("trial", "a", 1.0)
        self.assertIsNone(p.readings().cell("trial", "b", "error"))

    def test_deleting_some_repeats_keeps_their_numbers(self):
        p = Project()
        p.run("good", "a", 1.0, 2.0, 3.0)
        p.readings().save()
        (p.root / "outputs/good/a/seed2/metrics.json").unlink()
        self.assertEqual(p.readings().cell("good", "a", "error")["n"], 3)

    def test_stored_numbers_outlive_changes_to_the_records(self):
        p = Project(HEAD.replace('better =', 'from = "x"\nbetter =') + VERSIONS)
        p.run("base", "a", 1.0, key="x")
        p.readings().save()
        shutil.rmtree(p.root / "outputs")
        p.write("research/roadmap.toml", (HEAD + VERSIONS).replace('key = "error"', 'key = "loss"\nfrom = "y"'))
        self.assertIsNone(p.readings().cell("base", "a", "loss"), "a number read from another field is not used")
        p.readings().save()
        p.write("research/roadmap.toml", (HEAD + VERSIONS).replace('key = "error"', 'key = "loss"\nfrom = "x"'))
        self.assertEqual(p.readings().cell("base", "a", "loss")["mean"], 1.0)

    def test_a_damaged_file_keeps_its_last_reading(self):
        p = Project()
        p.run("base", "a", 1.0)
        p.readings().save()
        p.write("outputs/base/a/seed0/metrics.json", '{"err')
        r = p.readings()
        self.assertEqual(r.cell("base", "a", "error")["mean"], 1.0)
        self.assertIn("cannot be read", r.notes()[0])

    def test_one_file_may_hold_all_conditions(self):
        p = Project(HEAD.replace("{condition}/seed*/metrics.json", "seed*/result.txt").replace("better =", 'from = "{condition}_error"\nbetter =') + VERSIONS)
        p.write("outputs/base/seed0/result.txt", "epochs 60\na_error: 0.25\nb_error: 0.5\n")
        self.assertEqual(p.readings().cell("base", "b", "error")["mean"], 0.5)
        self.assertEqual(p.readings().cell("base", "a", "error")["mean"], 0.25)

    def test_a_number_shared_by_all_conditions_counts_once(self):
        p = Project(HEAD + 'noise = 0.1\npath = "outputs/{run}/speed.json"\n' + VERSIONS)
        p.write("outputs/base/speed.json", '{"error": 1.0}')
        p.write("outputs/good/speed.json", '{"error": 0.92}')
        self.assertEqual({p.readings().compare("good", "base", c, "error")["verdict"] for c in ("a", "b", ALL)}, {"unclear"})

    def test_repeats_and_progress(self):
        p = Project(HEAD.replace('better =', 'path = "outputs/{run}/{condition}/seed*/geo.json"\nbetter =').replace("[[conditions]]", "repeats = 3\n[[conditions]]", 1) + VERSIONS)
        for condition in "ab":
            p.write(f"outputs/good/{condition}/seed0/geo.json", '{"error": 1}')
        self.assertEqual((p.readings().ready("good", "a"), p.readings().progress("good")), (False, (2, 6)))

    def test_average_needs_every_condition(self):
        p = Project()
        p.run("base", "a", 1.0)
        self.assertIsNone(p.readings().cell("base", ALL, "error"))
        p.run("base", "b", 3.0)
        self.assertEqual(p.readings().cell("base", ALL, "error")["mean"], 2.0)

    def verdict(self, good, base, head=HEAD, condition="a"):
        p = Project(head + VERSIONS)
        for name, values in (("good", good), ("base", base)):
            p.run(name, condition, *values)
        return p.readings().compare("good", "base", condition, "error")

    def test_differences_that_may_be_chance_are_unclear(self):
        self.assertEqual(self.verdict([1.0, 1.4, 0.9], [1.1, 1.0, 1.3])["verdict"], "unclear")
        self.assertEqual(self.verdict([0.5, 0.6, 0.55], [1.1, 1.0, 1.3])["verdict"], "better")
        self.assertEqual(self.verdict([1.0, 2.0, 3.0], [1.1, 2.1, 3.12])["verdict"], "better", "matching repeats are compared pair by pair")
        self.assertEqual(self.verdict([0.999], [1.0, 1.1, 0.9])["verdict"], "unclear", "one single run against repeats uses their spread")

    def test_without_variation_only_the_direction_is_known(self):
        for good, base in (([0.9], [1.0]), ([0.5] * 3, [0.5001] * 3)):
            self.assertEqual(self.verdict(good, base)["margin"], None)

    def test_declared_noise_comes_first(self):
        head = HEAD + "noise = { a = 0.3, b = 0.1 }\n"
        self.assertEqual([self.verdict([1.2], [1.0], head, c)["verdict"] for c in "ab"], ["unclear", "worse"])
        self.assertEqual(self.verdict([1.0, 1.4, 0.9], [1.1, 1.0, 1.3], HEAD + "noise = { b = 0.01 }\n")["verdict"], "unclear", "conditions without noise use the repeats")

    def test_void_results_leave_every_comparison(self):
        void = '[[voids]]\ndate = 2026-01-02\nreason = "Wrong labels."\nruns = ["go*"]\nconditions = ["a"]\n'
        p = Project(HEAD + VERSIONS + void)
        for name in ("base", "good"):
            p.run(name, "a", 1.0)
            p.run(name, "b", 2.0)
        r = p.readings()
        self.assertEqual(r.cell("good", "a", "error")["void"], 0)
        self.assertNotIn("void", r.cell("good", "b", "error"))
        self.assertIsNone(r.compare("good", "base", "a", "error"))
        self.assertIsNone(r.cell("good", ALL, "error"))

    def test_no_conditions(self):
        text = re.sub(r"\[\[conditions\]\]\nid = \"\w\"\n", "", HEAD).replace("{condition}/", "")
        p = Project(text + VERSIONS)
        p.write("outputs/base/seed0/metrics.json", '{"error": 4}')
        self.assertEqual(p.readings().cell("base", ALL, "error")["mean"], 4)

    @unittest.skipUnless(shutil.which("node"), "needs Node")
    def test_the_page_compares_like_the_script(self):
        draw, cases = random.Random(1), []
        for _ in range(150):
            runs = [{str(i): draw.gauss(1, 0.2) for i in range(draw.randint(1, 6))} for _ in range(4)]
            noise = draw.choice((None, None, 0.1, {"a": 0.1, "b": 0.3}, {"a": 0.1}))
            text = "" if noise is None else "noise = " + (str(noise) if isinstance(noise, float) else "{ " + ", ".join(f"{k} = {v}" for k, v in noise.items()) + " }") + "\n"
            p = Project(HEAD + text + VERSIONS)
            for (name, condition), values in zip((("good", "a"), ("good", "b"), ("base", "a"), ("base", "b")), runs):
                p.run(name, condition, *values.values())
            cases.append({"as": [{"v": v} for v in runs[:2]], "bs": [{"v": v} for v in runs[2:]], "metric": {"noise": noise, "better": "lower"}, "expected": p.readings().compare("good", "base", ALL, "error")})
        code = (SKILL / "assets" / "compare.js").read_text(encoding="utf-8") + """
            const cases = JSON.parse(require("fs").readFileSync(0, "utf8"));
            console.log(JSON.stringify(cases.map(c => compareCells(c.as, c.bs, ["a", "b"], c.metric))));"""
        done = subprocess.run(["node", "-e", code], input=json.dumps(cases), capture_output=True, text=True, encoding="utf-8")
        for case, got in zip(cases, json.loads(done.stdout), strict=True):
            self.assertEqual(got["verdict"], case["expected"]["verdict"])
            self.assertAlmostEqual(got["change"], case["expected"]["change"])
            self.assertAlmostEqual(got["margin"] or 0, case["expected"]["margin"] or 0)


class Language(unittest.TestCase):
    def test_the_digest_follows_the_language_of_the_project(self):
        p = Project(HEAD.replace('title = "', 'language = "zh"\nquestion = "能否更好"\ntitle = "', 1) + VERSIONS + '[[versions]]\nid = "next"\nfrom = ["good"]\nadds = ["新部件"]\nstatus = "running"\ncriterion = "更好就采用"\n',
                    record='[[decisions]]\nid = "ask"\ndate = 2026-01-03\nquestion = "是否继续"\nversions = ["next"]\n[[permissions]]\nwhat = "夜间实验"\nlimits = "一晚"\ndate = 2026-01-01\n')
        for name, value in (("base", 1.0), ("good", 0.5), ("next", 0.2)):
            p.run(name, "a", value)
        text = digest.digest(p.records(), p.readings(), LABELS["zh"], date.today(), "更新于 x")
        for key in ("lastEntry", "waitsFor", "settle", "permissions", "limits", "concerns", "betterThan", "spreadUnknown", "question", "criterion"):
            self.assertNotIn(LABELS["en"][key].split("{")[0].strip() + " ", text.replace(":", " "), key)
            self.assertIn(LABELS["zh"][key].split("{")[0].strip(), text, key)
        self.assertIn("比 good 好 0.300，波动未知", text)
        self.assertNotRegex(text, r"[\u4e00-\u9fff] ?[(:;,]|[):;,] ?[\u4e00-\u9fff]", "full-width punctuation in Chinese")


class Rounding(unittest.TestCase):
    def test_ties_go_away_from_zero_as_on_the_page(self):
        self.assertEqual([digest.show(v, {"digits": d}) for v, d in ((62.5, 0), (62.25, 1), (-0.125, 2), (0.1, 3), (1e6, 0))], ["63", "62.3", "-0.13", "0.100", "1000000"])


class Digest(unittest.TestCase):
    TODAY = date(2026, 3, 1)

    def items(self, project):
        return "\n".join(digest.attention(project.records(), project.readings(), self.TODAY))

    def text(self, project):
        return digest.digest(project.records(), project.readings(), LABELS["en"], self.TODAY, "Updated now")

    def test_finished_runs_ask_for_a_finding(self):
        p = Project(HEAD + VERSIONS + '[[versions]]\nid = "trial"\nfrom = ["good"]\nadds = ["Trial"]\nstatus = "running"\n')
        self.assertIn("trial: write the criterion", self.items(p))
        p.run("trial", "a", 1.0)
        self.assertIn("trial: results are in for a, judge whether to go on", self.items(p))
        p.run("trial", "b", 1.0)
        self.assertIn("trial: results are complete", self.items(p))
        self.assertIn("error (a) 1.000", self.text(p))

    def test_doubtful_adoptions_are_flagged_until_explained(self):
        for good, text in ((1.0, "not clearly better than base"), (1.5, "worse than base on error (a), error (b)")):
            for reason, silent in (("", False), ('note = "Try it with more data."\n', False), ('accepted = "Simpler."\n', True), ('provisional = "Runs are missing."\n', True)):
                p = Project(HEAD + VERSIONS + reason)
                for condition in "ab":
                    p.run("base", condition, 1.0, 1.1, 1.05)
                    p.run("good", condition, good, good + 0.1, good + 0.05)
                self.assertEqual(text in self.items(p), not silent)

    def test_verdicts_on_void_results_come_back_until_judged_again(self):
        void = '[[voids]]\ndate = 2026-01-02\nreason = "r"\nconditions = ["b"]\nversions = ["base"]\n'
        for text, flagged in (("", True), ("date = 2026-01-02\n", True), ("date = 2026-01-03\n", False), ("rejudged = 2026-01-02\n", False), ('provisional = "b is missing"\n', False)):
            p = Project(HEAD + VERSIONS + text + void)
            for name in ("base", "good"):
                for condition in "ab":
                    p.run(name, condition, 1.0)
            self.assertEqual("good: judged adopted with results that are now void" in self.items(p), flagged, "also if only the parent is void")

    def test_a_retired_condition_keeps_its_void(self):
        void = '[[voids]]\ndate = 2026-01-02\nreason = "r"\nconditions = ["b"]\n'
        p = Project(HEAD.replace('id = "b"', 'id = "b"\nretired = true') + VERSIONS + void)
        for condition in "ab":
            p.run("good", condition, 1.0)
        self.assertEqual(p.readings().scopes(), ["a"])
        self.assertNotIn("void", self.items(p))

    def test_a_fresh_start_has_nothing_to_settle(self):
        p = Project((HEAD + VERSIONS).replace('current = "good"', 'current = "base"').replace('status = "adopted"', 'status = "shelved"'))
        p.run("base", "a", 1.0)
        self.assertNotIn("base:", self.items(p))

    def test_silent_mistakes_are_reported(self):
        p = Project(HEAD + VERSIONS + '[[voids]]\ndate = 2026-01-02\nreason = "r"\nruns = ["typo*"]\n')
        self.assertIn("no result file was found", self.items(p))
        self.assertIn("void number 1 covers no reading", self.items(p))
        p.run("base", "a", 1.0)
        self.assertIn("good: judged adopted without any reading", self.items(p))

    def test_open_questions_and_valid_permissions_are_shown(self):
        p = Project(record='[[decisions]]\nid = "q"\ndate = 2026-02-01\nquestion = "Which split?"\nrecommend = "The second."\n'
                           '[[permissions]]\nwhat = "Run at night."\ndate = 2026-02-01\nuntil = 2026-04-01\n'
                           '[[permissions]]\nwhat = "Use the cluster."\ndate = 2026-01-01\nuntil = 2026-02-01\n')
        text = self.text(p)
        self.assertIn("Which split? Suggested: The second.", text)
        self.assertIn("- Run at night.", text)
        self.assertNotIn("- Use the cluster.", text)
        self.assertIn("permission 'Use the cluster.' ended", text)

    def test_the_length_is_limited(self):
        issue = '[[issues]]\nid = "i{0}"\ntitle = "Title {0}"\nsymptom = "s"\nnext = "{1}"\nfound = 2026-02-20\n'
        decision = '[[decisions]]\nid = "d"\ndate = 2026-02-01\ndecision = "Keep it."\nby = "agent"\n'
        text = self.text(Project(issues="".join(issue.format(n, "step " * 50) for n in range(60)), record=decision))
        self.assertLessEqual(len(text), digest.LIMIT)
        self.assertIn("`d`", text, "details give way before entries do")
        text = self.text(Project(issues="".join(issue.format(n, "") for n in range(900))))
        self.assertLessEqual(len(text), digest.LIMIT)
        self.assertIn("Cut here.", text)


class Page(unittest.TestCase):
    def test_build_from_a_fresh_start(self):
        for language in ("en", "zh"):
            with tempfile.TemporaryDirectory() as folder:
                p = Project.__new__(Project)
                p.root = Path(folder)
                self.assertEqual(p.script("init", "--title", 'A "new" \\ project', "--language", language).returncode, 0)
                self.assertEqual(p.script("init").returncode, 1)
                done = p.script("build")
                self.assertEqual(done.returncode, 0, done.stderr)
                self.assertIn('A "new" \\ project', (p.root / "research" / "digest.md").read_text(encoding="utf-8"))

    def test_rebuilding_changes_nothing(self):
        p = Project()
        p.run("base", "a", 1.0)
        p.script("build")
        before = {f.name: f.read_bytes() for f in (p.root / "research").iterdir()}
        self.assertIn("up to date", p.script("build").stdout)
        self.assertEqual(before, {f.name: f.read_bytes() for f in (p.root / "research").iterdir()})

    def test_errors_leave_the_old_page_alone(self):
        p = Project()
        p.script("build")
        old = (p.root / "research" / "roadmap.html").read_bytes()
        p.write("research/roadmap.toml", (HEAD + VERSIONS).replace('"adopted"', '"adopt"'))
        done = p.script("build")
        self.assertEqual(done.returncode, 1)
        self.assertIn("status must be one of", done.stderr)
        self.assertEqual(old, (p.root / "research" / "roadmap.html").read_bytes())

    def test_text_cannot_break_out_of_the_data(self):
        p = Project((HEAD + VERSIONS).replace("Good part", "</script><script>alert(1)</script>{{style}}").replace('"Test"', '"<b>&"'))
        p.script("build")
        html = (p.root / "research" / "roadmap.html").read_text(encoding="utf-8")
        self.assertEqual(html.count("<script"), 2)
        self.assertIn("<title>&lt;b&gt;&amp;</title>", html)
        data = json.loads(re.search(r'id="data">(.*?)</script>', html, re.S)[1])
        self.assertEqual(data["versions"][1]["name"], "+ </script><script>alert(1)</script>{{style}}")

    def test_the_page_loads_nothing_from_outside(self):
        for name in ("page.html", "page.css", "page.js", "compare.js"):
            text = (SKILL / "assets" / name).read_text(encoding="utf-8").replace("http://www.w3.org/2000/svg", "")
            self.assertNotRegex(text, r"https?://|@import|\bfetch\(")

    def test_media_is_embedded_and_must_exist(self):
        p = Project((HEAD + VERSIONS) + 'media = ["pictures/{condition}.svg"]\n')
        self.assertIn("pictures/a.svg does not exist", p.script("build").stderr)
        for condition in "ab":
            p.write(f"pictures/{condition}.svg", "<svg/>")
        self.assertEqual(p.script("build").returncode, 0)
        self.assertEqual([m["condition"] for m in page._media(p.records(), "good")], ["a", "b"])

    def test_show(self):
        p = Project(HEAD + VERSIONS + '[[sweeps]]\nid = "size"\nlabel = "Size"\naxis = "Size"\nvalues = ["1e-3", 0.5]\nrun = "{run}-{value}"\nversions = ["base"]\n')
        p.run("base", "a", 2.0)
        p.run("good", "a", 1.0)
        p.run("base-1e-3", "a", 7.0)
        self.assertIn("error (a): 1.000 (better than base by 1.000, spread unknown)", p.script("show", "good").stdout)
        self.assertRegex(p.script("show").stdout, r"good +current +base +\+ Good part +1.000")
        self.assertRegex(p.script("show", "size").stdout, r"Base +7.000 +–")
        self.assertIn("no entry is called 'nothing'", p.script("show", "good", "nothing").stderr)

    def test_build_writes_even_if_the_reader_stops_early(self):
        many = "".join(f'[[versions]]\nid = "v{i}-{"x" * 1500}"\nfrom = ["base"]\nadds = ["P{i}"]\nstatus = "adopted"\nfinding = "f"\n' for i in range(60))   # more than a pipe holds
        p = Project(HEAD + VERSIONS + many)
        process = subprocess.Popen([sys.executable, str(SKILL / "scripts" / "roadmap.py"), "--project", str(p.root), "build"], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        process.stdout.readline()
        process.stdout.close()
        self.assertEqual((process.stderr.read(), process.wait()), (b"", 0))
        process.stderr.close()
        self.assertTrue((p.root / "research" / "roadmap.html").exists())

    def test_media_may_come_later(self):
        media = 'media = [{ file = "research/media/x.png", label = "Output" }]\n'
        planned = '[[versions]]\nid = "next"\nfrom = ["good"]\nadds = ["N"]\ncriterion = "c"\n' + media
        page.assemble(*(lambda p: (p.records(), p.readings()))(Project(HEAD + VERSIONS + planned)), LABELS["en"], "now")
        with self.assertRaises(records.RecordError):
            page.assemble(*(lambda p: (p.records(), p.readings()))(Project(HEAD + VERSIONS + media)), LABELS["en"], "now")

    def test_the_skill_folder_stays_clean(self):
        with tempfile.TemporaryDirectory() as folder:
            copy = shutil.copytree(SKILL, Path(folder) / "skill", ignore=shutil.ignore_patterns("__pycache__"))
            subprocess.run([sys.executable, str(copy / "scripts" / "roadmap.py"), "--project", folder, "init"], check=True, capture_output=True)
            self.assertFalse((copy / "scripts" / "__pycache__").exists())


class Shipped(unittest.TestCase):
    """The parts of the repository agree with each other."""

    def test_languages_have_the_same_labels(self):
        self.assertEqual(LABELS["en"].keys(), LABELS["zh"].keys())

    def test_every_field_is_documented(self):
        text = (SKILL / "references" / "records.md").read_text(encoding="utf-8")
        for section, fields in records.FIELDS.items():
            for field in fields:
                self.assertRegex(text, rf"`(\[+)?{field}(\]+)?`|`{field} = ", f"{section}.{field}")

    def test_the_skill_stands_alone(self):
        """What SETUP.md tells the agent to copy and to test."""
        for file in (SKILL / "SKILL.md", *(SKILL / "references").glob("*.md")):
            for link in re.findall(r"\]\(([^)#]+)\)", file.read_text(encoding="utf-8")):
                if not link.startswith("http"):
                    self.assertTrue((file.parent / link).resolve().is_relative_to(SKILL.resolve()), f"{file.name}: {link}")
        with tempfile.TemporaryDirectory() as folder:
            script = shutil.copytree(SKILL, Path(folder) / "installed", ignore=shutil.ignore_patterns("__pycache__")) / "scripts" / "roadmap.py"
            project = Path(folder) / "project"
            result = project / "outputs/baseline/main/seed0/metrics.json"
            result.parent.mkdir(parents=True)
            result.write_text('{"error": 0.5}')
            run = lambda *args: subprocess.run([sys.executable, str(script), "--project", str(project), *args], check=True, capture_output=True, text=True, encoding="utf-8").stdout
            run("init", "--title", "Test")
            run("build")
            self.assertEqual(run("show", "baseline").splitlines()[-1], "Error (Main dataset): 0.500")
            self.assertLessEqual({"digest.md", "readings.json", "roadmap.html"}, {f.name for f in (project / "research").iterdir()})

    def test_the_version_is_in_the_changelog(self):
        version = re.search(r'version: "([\d.]+)"', (SKILL / "SKILL.md").read_text(encoding="utf-8"))[1]
        self.assertEqual(re.search(r"^## (\S+)", (REPO / "CHANGELOG.md").read_text(encoding="utf-8"), re.M)[1], version)

    def test_links_in_the_skill_resolve(self):
        for file in (SKILL / "SKILL.md", *(SKILL / "references").glob("*.md"), *REPO.glob("*.md")):
            for link in re.findall(r"\]\(([^)#]+)\)", file.read_text(encoding="utf-8")):
                if not link.startswith("http"):
                    self.assertTrue((file.parent / link).exists(), f"{file.name}: {link}")

    def test_the_example_is_consistent_without_its_outputs(self):
        for folder in (REPO / "examples").iterdir():
            r = records.Records(folder / "research")
            readings = Readings(r)
            self.assertTrue(all(readings.cell(r.roadmap["current"], c, k) for c in readings.scopes() for k in r.metrics))


if __name__ == "__main__":
    unittest.main()
