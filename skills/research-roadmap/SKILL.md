---
name: research-roadmap
description: Keeps track of a research project in its own repository. Records which version of the method is in use, what was tried and why it was kept or dropped, results read from run outputs, open issues and decisions, and builds a one-page roadmap from them. Use it when the user wants to start or resume a research project, asks where the project stands, what is planned, or what was tried or dropped, wants to plan, compare or judge an experiment, record a result, an issue or a decision, hand over experiments for the night, check a conclusion, or see or update the roadmap page, in any language. Do not use it for general coding, writing or literature questions that do not touch the state of a project.
license: MIT
compatibility: Python 3.11 or later, no other packages.
metadata:
  version: "1.1.0"
---

# Research roadmap

The state of a project lives in a `research/` folder in its repository. You edit three text files. A script checks them, reads the numbers from the run outputs, and writes a digest for you and a page for the researcher.

| File | Content | Written by |
| --- | --- | --- |
| `research/roadmap.toml` | Versions of the method, metrics, conditions, comparisons | you |
| `research/issues.toml` | Problems, with symptom, guess, next step and fix | you |
| `research/record.toml` | Decisions, findings, standing permissions | you |
| `research/readings.json`, `digest.md`, `roadmap.html` | Numbers, summary, page | the script |

Run the script inside the project, or name the project with `--project`.

```bash
python <this skill>/scripts/roadmap.py check           # what came in or went wrong, without writing
python <this skill>/scripts/roadmap.py build           # the same, then write readings, digest and page
python <this skill>/scripts/roadmap.py show [id ...]   # entries in full with all numbers, or a table of all versions
```

## Starting

If `research/roadmap.toml` exists, run `check` and read `research/digest.md`. The digest says what is in use, what was tried and how it ended, what is running, and what waits for the researcher. `check` adds results that came in since. Look up single entries with `show`. Do not read `roadmap.html`.

If it does not exist and the request needs it, follow [references/setup.md](references/setup.md).

## Choosing the rules

Read only what the request needs.

| Request | Rules |
| --- | --- |
| Where the project stands, what is planned, what was tried or dropped and why | None. Answer from the digest and `show`, and change nothing |
| See the page | None. See "The page" below |
| Set up a project, take over existing notes, change what is recorded or its language | [references/setup.md](references/setup.md) |
| Record a version, result, issue or decision, deal with wrong data or invalid results, clean up, finish a project | [references/records.md](references/records.md) |
| Plan, compare or judge experiments | [references/experiments.md](references/experiments.md) |
| Work for hours or overnight without the researcher, or resume such work | [references/unattended.md](references/unattended.md) |
| Get a second opinion on a plan or a conclusion | [references/review.md](references/review.md) |

## What always holds

- **Measured numbers come from result files.** Do not type them into the records. If a run leaves its numbers in a form the script cannot read, write a small script that converts them.
- **Criterion first, finding after.** Write what result would lead to adoption before reading the result. When it is in, write one or two sentences on what it showed and set the status in the same turn.
- **The criterion decides, not the wish.** If the researcher would like to adopt a version that does not meet it, say so with the reason, set the status that the results support, and offer to record adoption as their decision.
- **A difference counts only if the repeats confirm it.** `show` and the page say when it may be chance.
- **Nothing is quietly rewritten.** A new decision or finding names the one it replaces. When a verdict on a version changes, its `note` keeps the old one and the reason. Invalid results are marked void, not deleted. A verdict that lacks firm evidence is marked provisional.
- **The researcher decides** on the goal, the evaluation protocol, paid resources, publishing and deleting, unless a standing permission in `record.toml` covers it. Record `by = "user"` only for what they said about this very matter, with a quote.
- **Bookkeeping stays with you.** Settle what `check` lists yourself. Bring the researcher only questions about the research, each with a suggestion and a reason.
- **Plain words.** Names, findings and questions must make sense to someone who has not seen the code. Leave out run names and internal codes. Write in the language the records already use, and answer the researcher in theirs. [references/setup.md](references/setup.md) says how to change the language of a project.

## The page

`research/roadmap.html` is one file that opens in any browser. When the researcher wants to see it, build it and open it for them, or hand over the file if they are not at this machine. `roadmap.html#<id>` opens at a version, so link to the one you talk about. Say in a sentence or two what is new.

Rebuild it after a new finding, decision or change of status, not after every reading, and commit `research/` the way the project handles commits. If the project publishes it, `page_url` in `roadmap.toml` holds the address. Update the page at that address and do not create a second one. Publishing for the first time needs the researcher's consent.
