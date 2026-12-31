# Setup

For the agent that installs, updates or repairs research-roadmap. The **skill folder** holds the rules and the script. The **records** are in the `research/` folder of each project and are not touched when the skill is replaced.

## 1. Choose the folder

| Environment | For all projects | For one project |
| --- | --- | --- |
| Claude Code | `~/.claude/skills/research-roadmap/` | `.claude/skills/research-roadmap/` |
| Codex and other agents that read `.agents/skills` | `~/.agents/skills/research-roadmap/` | `.agents/skills/research-roadmap/` |
| Any other agent | The skill folder named in its documentation | The same |

Install for all projects unless the user names one. If the home folder does not outlast the session, as in many cloud sessions, install into the project and commit the folder there, so that the next session has it.

You need access to the files of the project and Python 3.11 or later. A Python outside the environment of the project will do as well. If either is missing, stop and say what is needed. Do not install Python without asking.

Look for an earlier copy and update it where it is. Remove a second copy only if the same agent reads both, for example one that was installed as a plugin. The version is under `metadata` in `SKILL.md`. A copy without it is older than 1.1.0. Note the version before you replace the copy. If its rules were changed by hand, keep those lines, update the rest and tell the user.

## 2. Copy the skill

Clone the repository into a temporary folder and copy `skills/research-roadmap/` from it without changes: `SKILL.md`, `references/`, `scripts/` and `assets/`. Nothing else is needed to use the skill. Leave out the READMEs, the license, the example, the tests and this file.

If you cannot clone, download https://github.com/Zhangism/research-roadmap/archive/refs/heads/main.zip. Do not copy the files by hand from web pages.

## 3. Test the copy

Let the installed script read one number in a small project.

1. Create an empty temporary folder. In it, write `{"error": 0.5}` as UTF-8 to `outputs/baseline/main/seed0/metrics.json`.
2. Run these commands there. Give the full path of the skill folder. If Python has another name, such as `python3` or `py -3`, use that one, here and later.

```bash
python <skill folder>/scripts/roadmap.py init --title Test
python <skill folder>/scripts/roadmap.py build
python <skill folder>/scripts/roadmap.py show baseline
```

The test has passed if the last line shows `Error (Main dataset): 0.500` and `research/` contains `digest.md`, `readings.json` and `roadmap.html`. Delete the test folder.

Many environments find a new skill only in the next session. If yours does not list it yet, go on with the installed `SKILL.md` and tell the user.

If something fails, find the cause and test again. Do not report an installation that has not passed.

## 4. Go on with the project

If the user also asked for a roadmap, follow `references/setup.md` in the installed copy. If `research/roadmap.toml` exists already, change only what `CHANGELOG.md` asks for since the earlier version, then run `build`. Existing records keep their language unless the user asks for another one.

New records and their page take the language of the user's request. The user can change it at any time, and `references/setup.md` says how.

## 5. Report

Delete the clone or the download. Say where the skill is installed, which version it is, what became of an earlier copy and that the test passed, then what was set up in the project. For a later update the user can send the same prompt again.
