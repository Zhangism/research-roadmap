# Changelog

## 1.1.0

- **Installation.** An agent installs the skill from one prompt. It follows `SETUP.md`, copies only the files needed for use and tests the copy. The plugin files are gone, because they installed the whole repository.
- **Language.** The records, the digest and the page follow the language of the request and can be changed later. Reminders for the agent stay in English.
- **Nights.** "I am going to sleep, plan the experiments yourself" counts as a permission with fixed limits, and there are rules for choosing experiments.
- **New field `accepted`.** It says why an adopted version stays although it loses somewhere. Before, any note silenced the reminder.
- **Page.** The details of a version compare it with the one it was built on. Provisional verdicts are marked at the top and in the details, and a loss under one condition is marked whatever condition is shown.

Change in existing records: where a `note` says why an adopted version stays, move it to `accepted`.

## 1.0.1

- The mark for a version that got worse under a condition is drawn, because some fonts showed it as a minus sign.
- Names and numbers on the map stay readable when the whole route is shown.
- Pictures in the side-by-side view carry the name of their version, and its table shows the units.
- New READMEs.

## 1.0.0

First release: the skill with its rules, the script that reads the results and builds the digest and the page, and a worked example.
