# Unattended work

For work that takes hours, costs notable resources, or goes on while the researcher is away.

## Before starting

Check that a permission in `record.toml` covers it. If not, ask once, with the plan, the cost and the end, and record the answer with its limits and end date. After that date it no longer holds.

"I am going to sleep, plan the experiments yourself" is such a permission, and nobody will answer a question any more. Record it with the quote and an end on the next day. Unless the researcher said otherwise, it covers runs on the machines and in the amount the project has used so far, new code for them, and verdicts by the criterion. It also covers local commits. It does not cover paid resources, publishing, a change of the goal or the evaluation, replacing a decision of the researcher, or deleting anything but the output of your own failed runs. Say in one message what you will do first and which limits you assume, and begin.

Create `research/resume.md` from [../assets/templates/resume.md](../assets/templates/resume.md) and settle four points in it.

- **Goal and stop.** What counts as done, and what stops all work early: a budget that runs out, a data problem, a choice that belongs to the researcher.
- **Limits.** Time, compute, storage and money as numbers, and what must not be touched.
- **What survives the session.** Say which jobs go on if this session ends and what picks up afterwards: a job queue, a scheduled agent, or a person who types "continue". A job that must finish needs a process of its own, not an agent that stays awake.
- **Order.** Independent steps in parallel where memory allows it, one step at a time where a failure would waste the rest.

Test the start of every new job for a minute before leaving it alone. Estimate memory before launching and set a limit, so that one job cannot bring down the machine.

## Choosing experiments

Follow [experiments.md](experiments.md), and take the step that settles the most for the least compute.

1. Planned versions that wait for nobody, and results that nobody has judged.
2. Repeats, where a verdict that later work rests on is still unclear. Add them as further seeds to the runs of both versions, so that the script compares them. If the result files of the earlier seeds are not on this machine, run those again too, because new files replace the stored numbers. If the researcher has fixed the set of repeats, leave it as it is and record what the extra ones show as a finding.
3. New versions against the most important open issue. Write `idea` and `criterion` before the start, as for any version, and look through the dropped ones first.
4. Taking parts out of the version in use.

Change the version in use only if the criterion is met as it was written. If the results speak for a version in another way, leave `current` alone, set the version to `shelved` and put its adoption up as a question with your suggestion.

Change one thing at a time and build on the version in use, or on the line that the change belongs to. If nothing worthwhile is left, stop. An idle machine is no reason to run something.

## While it runs

- Wait for the end of a job by an event or a timer. A timer only tells you when to look. That a job has ended says nothing about whether its result is good.
- Judge each result by its criterion and record it in the same turn, as in [records.md](records.md). Then choose the next step.
- When a criterion fails, stop adding to that line and look for the cause.
- Overwrite `resume.md` after each step that took more than a few minutes. It holds the present state, not a diary. Take times from the clock, never from memory.
- One writer for each file. If several agents work at once, divide the files between them and let one of them edit `research/`. Other agents hand over their findings.
- Leave the researcher's open questions open. Silence is not consent. Go on with work that does not depend on the answer.

## Resuming

Read `digest.md` and `resume.md`, then check the claims in them against the run folders. Go on from the first step whose result has not been checked, even if its output already exists.

## Handing over

If nothing is left to resume, delete `resume.md`. Then build the page and hand it over with the summary. Say first what the work showed and what it means for the question, in plain words and with a figure. Name the versions that were tried and how each one ended. Then what failed, what it cost, what is still running, what you suggest next and what the researcher has to decide.
