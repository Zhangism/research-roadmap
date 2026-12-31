# Working on this repository

This repository holds one skill, `skills/research-roadmap/`. It is not a research project, and nothing from a particular project belongs here. The example under `examples/` is self-made and computes its own numbers.

## Code

Only `skills/research-roadmap/` is installed. It must work without the rest of the repository. [SETUP.md](SETUP.md) tells the installing agent how to copy and test it.

| Path in `skills/research-roadmap/` | Job |
| --- | --- |
| `scripts/records.py` | Load the three TOML files, check them, derive names and relations. `FIELDS` is the only definition of the format |
| `scripts/readings.py` | Read numbers from result files, keep them, tell differences from chance |
| `scripts/digest.py` | The digest, and the list of things left to settle |
| `scripts/layout.py` | Place the versions on the map: columns, tracks and the runs of the lines |
| `scripts/page.py` | Assemble the page |
| `scripts/roadmap.py` | Command line |
| `assets/page.{html,css,js}` | The page. Plain CSS and JavaScript without a build step |
| `assets/compare.js` | The comparison of `readings.py` for the page. A test keeps the two equal |
| `assets/labels.json` | All words of the interface, in English and Chinese |

## Rules

- Python 3.11 standard library only. The page loads nothing from outside.
- The skill text states what must hold and trusts the agent with the rest. Leave out model names, tool tricks, retry counts and limits that better agents will not need. Say each thing in one place.
- A new field or command needs a case that the existing ones cannot express. Remove one when nobody uses it.
- Everything shown to the researcher is derived from the records and the result files. Nothing on the page is typed into the template.
- After a change run `python -m unittest discover tests` and rebuild the example with `python ../../skills/research-roadmap/scripts/roadmap.py build` in `examples/terrain/`. For changes to the page, look at it on a wide and on a narrow screen, light and dark.
- Keep both READMEs in step, and renew the pictures in `docs/assets/` when the page looks different. The Chinese ones show the example with translated names. The version number in the `metadata` of `SKILL.md` changes with every release, together with `CHANGELOG.md`.
