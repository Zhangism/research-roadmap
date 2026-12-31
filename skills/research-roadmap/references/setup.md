# Setting up a project

## 1. Look first

Read the project's README, its agent instructions, its plans and notes, and a few run folders. Find out what the method is called, what it is compared with, which numbers a run writes and where. If there is an old set of records, see step 5.

## 2. Settle the basics

Take what the project already answers. Put what is missing into one message, with your suggestion for each point. If nobody can answer now, go on with your suggestions and list them at the end.

- **Question.** The research question in one sentence.
- **Baseline.** The version that changes are measured against.
- **Metrics.** Two to four headline metrics, and for each whether lower or higher is better.
- **Conditions.** The datasets or scenes a version must be judged on.
- **Split.** The numbers that decide what is adopted must come from validation data. If a run only reports test results, raise it now, before the next choice is made on them.
- **Language.** The language of the page, `en` or `zh`. Use the language of the conversation if nothing else is said. The text in the records can be in any language.

## 3. Create the folder

```bash
python <this skill>/scripts/roadmap.py init --title "..." --language en
```

Fill in `roadmap.toml` with the baseline and what is known. [records.md](records.md) describes every field. Then run `build` and settle what it reports. Check two or three numbers on the page against the result files.

The script reads JSON, JSONL, CSV, TSV and text files with `name: value` lines. For anything else, add a small converter to the project's own scripts and let it run after each experiment.

Start small. One baseline, one metric and one planned version are enough on the first day. Add conditions, comparisons and sweeps when there is something to put in them.

## 4. Commit and tell other agents

`research/` belongs in the repository as a whole, including the generated files. Then a clone shows the state without the run outputs. Commit it the way the project handles commits.

Suggest these lines for the project's `AGENTS.md`, and add them once the researcher agrees. If the project uses `CLAUDE.md`, one line with `@AGENTS.md` in it is enough.

```markdown
## Research records

The state of the research is in `research/`. Read `research/digest.md` before work that depends on it.
Record results, issues and decisions with the research-roadmap skill. Do not edit the generated files.
```

## 5. Taking over existing records

Notes, plans, spreadsheets, an experiment tracker or an older tool can be turned into versions. Leave the originals as they are.

1. List what was tried. Every change to the method that got a verdict becomes a version. Parameter tuning, crashed runs and debugging do not.
2. For each one find what it was built on, what changed, the result file, and the reason it was kept or dropped. Take the reason from the notes. If there is none, write that it is not recorded. Do not make one up. If there is a result but no verdict, judge it and say that the verdict is yours.
3. Point `run` at the folders that still exist. If only a table of old numbers is left, save it as one JSON file per run in the layout that `[readings]` expects, and say in `note` where the numbers came from.
4. Look at what the notes do not mention, such as a metric that got worse, and at differences between the runs that make a comparison unfair.
5. Show the researcher the finished route and ask which verdicts they remember differently.

## What can be adapted

| Can change | Stays the same |
| --- | --- |
| Metrics, conditions, headline choice, noise | Numbers are read from result files |
| Names, language, length of the text | A verdict comes with a finding |
| Which optional parts are used | Replaced and void entries stay visible |
| What the agent may do without asking | The researcher's words are not invented |

If the researcher wants to change something on the right, explain the effect and then do it.
