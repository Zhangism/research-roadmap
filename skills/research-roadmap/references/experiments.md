# Experiments and evidence

## Before running

- **Say what it decides.** Name the question, what each outcome would mean and what happens next in each case. If every outcome leads to the same next step, do not run it.
- **Write the criterion** into the version and commit it before its results exist. For "is A better than B", name the metrics, the conditions and what may not get worse. Do not move it afterwards. If it turns out to be the wrong question, say so in the finding.
- **Take the cheapest run that can tell the explanations apart.** One decisive experiment is worth more than three supporting ones.
- **Try one condition first** and go on to the others only if it meets the criterion.
- **Start baselines and controls early.** Know soon how much of the result comes from the initialization, the pretrained part or the extra data. Reviewers will ask.

## Comparing fairly

- Change one thing. If a change drags others along, list them.
- Same data split, same starting point, same budget of updates and compute, same evaluation code. Two runs from different checkpoints or code versions do not show what a switch does.
- Use the same seeds and the same random inputs for all versions. Then small differences can be told from chance with few repeats.
- Choose settings and checkpoints on validation data only. Test data is for reporting. A variant made because of a test result is not evidence.
- The best of many tuning runs is chosen by its luck as well. Fix the setting and run it again before using the number.
- Repeat what is compared. If whole pipelines are compared, repeat whole pipelines, not only the last stage.
- Give a published method the inputs and tuning it needs, and check that your copy reproduces a number from its paper.

## Judging

- Look at the readings under every condition before the average. An average can hide that one condition got worse.
- Compare with the version it was built on, not only with the baseline. `show` prints both, with the number of repeats that agree.
- Against a fixed limit the mean alone is not enough. Look on which side the single repeats are.
- If one part of the criterion fails clearly, the criterion is not met. If it fails by less than the repeats can resolve, that is a matter of judgment. Tell the researcher what speaks for either side.
- Say no more than the comparison shows. It worked here, under these conditions, by this much. Why it worked is a guess until a control has ruled out the alternatives. "No clear difference" does not mean "equal".
- A crash, a wrong setting or a cancelled job is not a negative result. A finished run with a poor score is a valid one.
- When a result is surprising, suspect the evaluation and the data before the idea. Rebuild a known number with the same script first.
- If a version does not meet the criterion, find out which assumption failed before proposing the next change. More training or a larger model is rarely the answer to a question about the mechanism.

## Keeping the method simple

- A roadmap that rewards "one more change" makes methods grow. For each part, ask what happens without it, and record the answer as a comparison.
- Do not tune a rule by hand to one dataset. If a fix only helps where it was found, shelve it.
- The page marks comparisons and sweeps that were measured on an earlier version. Repeat those that a conclusion rests on.
