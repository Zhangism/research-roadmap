# Research Roadmap

English | [简体中文](README.zh-CN.md)

[![Tests](https://github.com/Zhangism/research-roadmap/actions/workflows/test.yml/badge.svg)](https://github.com/Zhangism/research-roadmap/actions/workflows/test.yml)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3059cf)](#installation)
[![License: MIT](https://img.shields.io/badge/license-MIT-3059cf)](LICENSE)

An agent skill for keeping track of a research project. It records which version of the method is in use, what else was tried, and why each attempt was kept or dropped. Numbers are read from your result files, and the course of the project is shown on one page, the roadmap. After a break, or with another agent, the work can go on from there. The records are text files in the project's own repository.

[Route](#route) · [Results](#results) · [Records](#records) · [Example project](examples/terrain/)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/route-dark.webp">
  <img src="docs/assets/route-light.webp" alt="The route of the example project as a map from left to right. A thick line runs from the starting version to the one in use. Two lines of work run side by side and join in one version. Rejected, shelved and planned attempts branch off where they were tried. Finished versions show their error.">
</picture>

## Installation

Open your research project and send this prompt to your agent.

```text
Read SETUP.md at https://github.com/Zhangism/research-roadmap,
install and test research-roadmap,
then set up a roadmap for this project.
```

The agent chooses the place for its environment, copies only the files needed for use and tests the copy. Then it reads the README, the notes and the run folders of your project, and asks only for what is missing, such as the baseline or the metrics that count. It can turn existing notes and result tables into records.

The records and the page take the language of your prompt. To change it later, just tell the agent. The page's own labels are available in English and Chinese.

Any agent that can work on the files of your project will do, such as Claude Code or Codex. The skill needs Python 3.11 or later and no other packages. To update the skill, send the prompt again.

To see a page before installing, clone the repository and open `examples/terrain/research/roadmap.html` in a browser.

## Requests

| Your request | What the agent does |
| --- | --- |
| "Which directions are planned?" | Lists planned and running versions, each with its idea, its criterion and what it is waiting for |
| "What did we drop, and why?" | Lists the dropped versions with their numbers and reasons, and names those worth another try |
| "Show me the progress page." | Brings the roadmap up to date and opens it |
| "I'm going to sleep. Plan the experiments yourself and record them." | Chooses experiments from the plan and the open issues, judges and records each result, and has a summary for you in the morning |
| "The validation split was wrong." | Marks the affected results as invalid and lists every version that has to be judged again |
| "Switch the project to Chinese." | Translates the records and the page. Numbers and ids stay the same |

The skill has five short sets of rules: [setup](skills/research-roadmap/references/setup.md), [records](skills/research-roadmap/references/records.md), [experiments](skills/research-roadmap/references/experiments.md), [unattended work](skills/research-roadmap/references/unattended.md) and [review](skills/research-roadmap/references/review.md). The agent reads only those that a request needs. You can edit them to suit your project. The setup rules list [what is safe to change](skills/research-roadmap/references/setup.md#what-can-be-adapted).

## Route

The map above comes from the [example project](examples/terrain/), which rebuilds terrain from a few height samples. The number in each box is the average error in metres, and lower is better.

- **Versions.** Each step is one change to the method. On the page, click a step to read the idea, the criterion, the finding and the numbers.
- **Parallel lines.** Lines of work pursued at the same time run side by side and join in the version that combines them. The map is laid out automatically.
- **Reasons.** The agent writes down the criterion before it reads the results. If a version is adopted or dropped without a stated reason, the script reports an error.
- **Dropped attempts.** Rejected versions stay on the map with the reason, so nobody repeats them by accident. Shelved versions showed promise and can be picked up again later.

## Results

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/compare-dark.webp">
  <img src="docs/assets/compare-light.webp" alt="Screenshot of the page with two versions side by side. The maps rebuilt by the first version are broken into patches, those of the version in use are smooth with a clean cliff line. Below them the error of both versions on hills and cliffs, with the change.">
</picture>

- **Numbers from files.** Tell the agent once where your runs save their results. The script reads JSON, JSONL, CSV and TSV files, and `name: value` lines in `.txt` and `.log` files. Numbers it has read are kept when you delete the runs and replaced when you repeat them.
- **Real differences.** With repeated runs, a difference counts only if the repeats confirm it. Repeats with the same seeds are compared in pairs. You can also set a noise level yourself, and then only larger differences count.
- **Results per dataset.** A triangle on the map marks a version that got clearly worse on at least one dataset, even if its average improved.
- **Comparisons.** Put any two versions side by side with their pictures or videos. The page also shows what each part of the method contributes and how results change with a setting.

## Records

![Your runs write result files, and the agent keeps three text files with versions, issues and decisions. A script reads both, checks the records and compares the repeats. It writes digest.md, where the agent starts next time, and roadmap.html, where you review and decide. The agent writes your decisions back into the text files.](docs/assets/records.svg)

- **Text files.** The agent edits `roadmap.toml`, `issues.toml` and `record.toml`, and you can edit them too. The [example](examples/terrain/research/) shows what they look like.
- **Generated files.** The script writes `digest.md`, `roadmap.html` and `readings.json`. Commit them as well, because `readings.json` holds the numbers of deleted runs.
- **Handover.** `digest.md` sums up the current state in a few pages, so that any agent can continue in a new session.
- **Corrections.** Invalid results are struck out and no longer used in comparisons. The versions judged by them are listed for review until each one is settled. A new decision names the one it replaces.
- **Your decisions.** Questions that need your judgment are shown near the top of the page, each with a suggestion. The agent takes care of the everyday records.

## Other tools

Keep using your own training scripts and experiment tracker. The skill works from the result files they write, and the agent launches experiments only when you ask for it.

[Research Desk](https://github.com/Zhangism/research-desk) manages papers, notes and research questions. Both skills work on their own.

## Contributing

Bug reports and ideas are welcome in the [issues](https://github.com/Zhangism/research-roadmap/issues). [AGENTS.md](AGENTS.md) describes the code for people and agents who want to change it. The tests run with `python -m unittest discover tests`, and the [changelog](CHANGELOG.md) lists the releases.

## Disclaimer

This skill counts a difference as progress only if repeated runs confirm it. By that standard, its own benefit is unclear. The sample is one author with one career, there is no control group, and a second seed is not available.

If your route ends in a breakthrough, the credit is yours. If it ends in a long row of rejected versions, at least they are neatly arranged.

## License

[MIT](LICENSE). Free for personal and commercial use.
