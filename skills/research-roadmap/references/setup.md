# Setting up a project

## 1. Look first

Read the project's README, its agent instructions, its plans and notes, and a few run folders. Find out what the method is called, what it is compared with, which numbers a run writes and where. If there is an old set of records, see step 5.

## 2. Settle the basics

Take what the project already answers. Put what is missing into one message, with your suggestion for each point. If nobody can answer now, go on with your suggestions and list them at the end.

- **Question.** The research question in one sentence.
- **Baseline.** The version that changes are measured against.
- **Metrics.** Two to four headline metrics, and for each whether lower or higher is better.
- **Conditions.** The datasets or scenes a version must be judged on. If their mean says little, for example because the goal is about one of them, set `average = false` and put that one first. The page opens on it.
- **Split.** The numbers that decide what is adopted must come from validation data. If a run only reports test results, raise it now, before the next choice is made on them.
- **Language.** The language in which the researcher asked for the setup, or for the installation if both came together. Do not ask about it. Everything you write in `research/` uses it, including the names on the page, and so do the lines in `AGENTS.md`.

## 3. Create the folder

```bash
python <this skill>/scripts/roadmap.py init --title "..." --language en
```

`--language` sets the words of the page itself, which exist in `en` and `zh`. For any other language choose `en`. Fill in `roadmap.toml` with the baseline and what is known, and put the names and comments from the template into the project's language. [records.md](records.md) describes every field. Then run `build` and settle what it reports. Check two or three numbers on the page against the result files.

The script reads JSON, JSONL, CSV, TSV and text files with `name: value` lines. For anything else, add a small converter to the project's own scripts and let it run after each experiment.

Start small. One baseline, one metric and one planned version are enough on the first day. Add conditions, comparisons and sweeps when there is something to put in them.

## 4. Commit and tell other agents

`research/` belongs in the repository as a whole, including the generated files. Then a clone shows the state without the run outputs. Commit it the way the project handles commits, or locally on the current branch if there is no rule. If the run outputs are not in Git and this machine will be wiped, say so.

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
5. If the notes do not say what a version was built on, take the likeliest from names and numbers and ask. Leave out dates that nobody knows. If the code of old runs is not in the repository, one issue for all of them is enough. It does not make every old verdict provisional.
6. Ideas that were never tried become planned versions. Draft a criterion for each.
7. Show the researcher the finished route, with the criteria you drafted, and ask which verdicts they remember differently.

## Changing the language later

When the researcher asks for another language, set `language` (`en` for anything but Chinese) and translate all texts and names in the three files. `removes` must still repeat the part from `adds`. Ids, run names, numbers and paths stay. Quotes keep the original words. Then run `build`, compare the map with the one from before, and translate the lines in `AGENTS.md` if they are there. The project's own README and notes are not part of the records. New entries follow the new language.

## What can be adapted

| Can change | Stays the same |
| --- | --- |
| Metrics, conditions, headline choice, noise | Numbers are read from result files |
| Names, language, length of the text | A verdict comes with a finding |
| Which optional parts are used | Replaced and void entries stay visible |
| What the agent may do without asking | The researcher's words are not invented |

If the researcher wants to change something on the right, explain the effect and then do it.
