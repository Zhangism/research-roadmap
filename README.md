# Research Roadmap

English | [简体中文](README.zh-CN.md)

An agent skill that keeps track of a research project in its own repository. It records which version of the method is in use, what was tried on the way and why it was kept or dropped. The numbers come from your run outputs, and everything ends up on one page.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/route-dark.png">
  <img src="docs/assets/route-light.png" alt="The route of a small example project as a map from left to right. A thick line runs from the starting version to the one in use. Two lines of work run side by side and meet in one version. Rejected, shelved and planned attempts branch off where they were tried, each with its error.">
</picture>

The picture shows the [example project](examples/terrain/). Clone the repository and open `examples/terrain/research/roadmap.html` in a browser to try the page.

## Installation

| Environment | What to do |
| --- | --- |
| Claude Code | `/plugin install research-roadmap --marketplace Zhangism/research-roadmap` |
| Codex and other agents that read `.agents/skills` | Copy `skills/research-roadmap/` to `~/.agents/skills/`, or to `.agents/skills/` in one project |

The script needs Python 3.11 or later and no other packages.

Then open your research project and ask the agent, for example:

```text
Set up a research roadmap for this project. Look at the README, the notes and
the run folders first, then ask me what is missing.
```

## How it works

You talk to the agent. The agent keeps three text files, and a script turns them and your result files into the rest.

| File in `research/` | Content | Written by |
| --- | --- | --- |
| `roadmap.toml` | Versions of the method, metrics, conditions | the agent, or you |
| `issues.toml` | Problems, with symptom, guess, next step and fix | the agent, or you |
| `record.toml` | Decisions, findings and standing permissions | the agent, or you |
| `readings.json` | Every number, with the file it was read from | the script |
| `digest.md` | A few KB that an agent reads first in a new session | the script |
| `roadmap.html` | The page | the script |

A version is written down in a few lines:

```toml
[[versions]]
id = "combined"
from = ["gp-two-scales", "split-jumps"]
adds = ["Split at jumps"]
status = "adopted"
idea = "Bring both lines together. The split removes the reason why learned scales hurt on the cliffs."
criterion = "Adopt if the hills keep the gain of the separate scales and the cliffs the gain of the split."
finding = "Better than either line alone."
```

- **Numbers are read, not typed.** You say once where a run leaves its results, as JSON, JSONL, CSV or plain `name: value` lines. The numbers stay when the runs are deleted, and a changed result file is reported.
- **Chance is not progress.** A difference counts only if the repeats confirm it, seed by seed where the seeds match, or if it is larger than a noise level you set.
- **Verdicts need a reason.** The script refuses a rejected or adopted version without a finding. It also lists finished results that nobody has judged, and adopted changes that bring no clear gain or make something worse.
- **Mistakes stay visible.** New decisions replace old ones by name. Results that turn out to be invalid are struck out and leave every comparison, and the verdicts that rest on them come up again.
- **You decide.** Questions about the research wait at the top of the page with a suggestion. Bookkeeping is left to the agent.

## The page

`roadmap.html` is a single file without a server or outside resources. It works on a phone and in light and dark mode, in English or Chinese.

- **Results.** The version in use between the baseline and any references, such as an upper bound.
- **Route.** A map from the first version to the one in use. Every line of work has its own track, and tracks meet where a version builds on several. It is laid out automatically.
- **All versions.** A table with findings and numbers, to filter or rank.
- **Side by side.** Any two versions, with their pictures or videos.
- **Contributions and sweeps.** What each part adds, and how results change over a range.
- **Issues, decisions and findings.** Open ones first.

Sections without data do not appear.

## Rules for the agent

The skill also contains short rules, which the agent reads only when a request needs them.

| Rules | About |
| --- | --- |
| [Setup](skills/research-roadmap/references/setup.md) | Starting a project or taking over existing notes |
| [Records](skills/research-roadmap/references/records.md) | What to write when, and all fields |
| [Experiments](skills/research-roadmap/references/experiments.md) | Criteria, fair comparisons, careful conclusions |
| [Unattended work](skills/research-roadmap/references/unattended.md) | Permissions, limits, resuming and handing over |
| [Review](skills/research-roadmap/references/review.md) | Independent readers who try to prove a conclusion wrong |

You can change them in your copy. [Setup](skills/research-roadmap/references/setup.md#what-can-be-adapted) says what is safe to adapt.

## Limits

- It does not launch or log runs. Keep your training scripts and your experiment tracker.
- It cannot tell whether a result is right. A number can be traced to its file and still come from a faulty dataset.
- It is made for one project and a small group. There are no accounts and no locking beyond Git.

For papers, notes and research questions across projects, see [Research Desk](https://github.com/Zhangism/research-desk).

## Development

```bash
python -m unittest discover tests
```

[AGENTS.md](AGENTS.md) describes the code, and the [changelog](CHANGELOG.md) lists the releases.

## License

[MIT](LICENSE)
