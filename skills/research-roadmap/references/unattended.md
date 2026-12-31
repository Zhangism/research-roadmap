# Unattended work

For work that takes hours, costs notable resources, or goes on while the researcher is away.

## Before starting

Check that a permission in `record.toml` covers it. If not, ask once, with the plan, the cost and the end, and record the answer with its limits and end date. After that date it no longer holds.

Create `research/resume.md` from [../assets/templates/resume.md](../assets/templates/resume.md) and settle four points in it.

- **Goal and stop.** What counts as done, and what stops the work early: a criterion that fails, a budget that runs out, a data problem, a choice that belongs to the researcher.
- **Limits.** Time, compute, storage and money as numbers, and what must not be touched.
- **What survives the session.** Say which jobs go on if this session ends and what picks up afterwards: a job queue, a scheduled agent, or a person who types "continue". A job that must finish needs a process of its own, not an agent that stays awake.
- **Order.** Independent steps in parallel where memory allows it, one step at a time where a failure would waste the rest.

Test the start of every new job for a minute before leaving it alone. Estimate memory before launching and set a limit, so that one job cannot bring down the machine.

## While it runs

- Wait for the end of a job by an event or a timer. A timer only tells you when to look. That a job has ended says nothing about whether its result is good.
- Judge each result by its criterion and record it in the same turn, as in [records.md](records.md). Then choose the next step.
- When a criterion fails, stop adding to that line and look for the cause.
- Overwrite `resume.md` after each step. It holds the present state, not a diary. Take times from the clock, never from memory.
- One writer for each file. If several agents work at once, divide the files between them and let one of them edit `research/`. Other agents hand over their findings.
- Leave the researcher's open questions open. Silence is not consent. Go on with work that does not depend on the answer.

## Resuming

Read `digest.md` and `resume.md`, then check the claims in them against the run folders. Go on from the first step whose result has not been checked, even if its output already exists.

## Handing over

Say first what the work showed and what it means for the question, in plain words and with a figure. Then what failed, what it cost, what is still running, what you suggest next and what the researcher has to decide. Delete `resume.md` when nothing is left to resume.
