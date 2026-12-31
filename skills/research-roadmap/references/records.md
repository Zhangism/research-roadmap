# The records

## What to write when

| Event | Entry |
| --- | --- |
| A change to the method is worth trying | A version with `status = "planned"`, `idea` and `criterion` |
| Its runs start | `status = "running"` |
| Its results are in | `finding`, the new status and `date`, in the same turn |
| The results look odd, or nobody can say which code they come from | The same, with `provisional` set to the reason, and an issue |
| It becomes the version in use | Also set `current` to its id. Nothing else says which version is in use. Then go through the planned versions: move `from` where the idea now belongs on the new one, and check the limits in their criteria |
| A run crashes or a setting was wrong | Nothing here. Delete the bad results and run again. If the fix changes a setting that a comparison depends on, both sides need it |
| Something looks wrong in the method, data or evaluation | An issue |
| Something was learned that is not a version, such as the cause of an error | A finding |
| A choice was made that later work depends on | A decision |
| Only the researcher can make the choice | A decision with `question` and `recommend`, and no `decision` yet. Name the versions that wait for it |
| Results turn out to be invalid | A void entry, see below |

A version is a change to the method. Another seed, a longer run or another dataset is not. Those are repeats, conditions or sweeps of the same version.

Ids must be unique across all entries. Texts are one or two sentences with the main point first. Call a version by its name, because "the version in use" is soon another one. Give a parameter value only where the entry is about it.

## roadmap.toml

Top level: `title`, `question`, `language` (`en` or `zh`), `baseline`, `current`, `average` (set `false` if a mean over conditions makes no sense), `page_url`.

**`[readings]`** says where runs leave their numbers.

- `path`: from the project root, such as `outputs/{run}/{condition}/seed*/metrics.json`. `*` matches repeats. In JSONL, CSV and TSV files the last row counts, in TXT and LOG files the last `name: value` line.
- `repeats`: how many repeats each condition should have. The page then shows progress.

Numbers are kept in `readings.json`. The stored numbers of deleted files still count, until the run gets new or changed files. Then it has been repeated, and only the files that exist count. `build` prints what changed.

**`[[conditions]]`**: `id`, `label`, `about`. Leave the section out if there is only one, and drop `{condition}` from the path. `retired = true` hides a condition that is no longer used and keeps its numbers. Metrics can be retired in the same way.

**`[[metrics]]`**: `key`, `label`, `unit`, `better` (`lower` or `higher`), `digits`, `about`, and

- `from`: the field in the result file if it is not `key`. Dots go into nested objects, as in `geometry.coverage`. If one file holds all conditions, write the name with `{condition}` in it, as in `{condition}_acc`.
- `path`: another result file for this metric only. Without `{condition}` it is one number for all conditions.
- `scale`: a factor for display, such as 100 for percent.
- `headline`: `true` for the two to four metrics that versions are judged by.
- `noise`: how far two readings can differ by chance, in display units. One number, or one per condition as `{ a = 0.01, b = 0.03 }`. Set it when runs are not repeated.

A difference counts if it is larger than `noise`. Without `noise` it counts if the 95% interval of the difference leaves out zero. Repeats with the same name, such as the same seed, are compared pair by pair. With single runs and no `noise`, only the direction is shown, and `show` says that the spread is unknown.

**`[[versions]]`**

- `id`: short and lasting. It is also the folder name for `{run}`, unless `run` gives another one. Set `run = ""` if there are no comparable results.
- `from`: the versions it builds on. The first one counts for the list of parts. With several, the lines meet on the map. Leave out for a start.
- `adds`, `removes`: the change in a few words. The name on the page is made from it. To replace a part, remove the old one and add the new one. `removes` must repeat a part exactly as it was added.
- `status`: `planned`, `running`, `adopted`, `shelved` (promising, and you can say when to try it again), `rejected` (no gain, or a loss that is not worth it), or `control` (made only to compare with).
- `idea`: what changes and why it should help. `criterion`: what result would lead to adoption. `finding`: what the results showed.
- `accepted`: why an adopted version stays although it loses somewhere or brings no clear gain. `check` asks for it.
- `note`: anything else, such as when to try again, or an earlier verdict that was overturned.
- `date`: the day of the verdict, until then the day it was planned. `rejudged`: the day it was judged again.
- `provisional`: why the verdict does not stand on firm ground yet, such as results that are void or cannot be reproduced. The map shows it. Remove it when the verdict is confirmed.
- `commit`: a commit that contains the code, so that a version can be found again after it was removed.
- `media`: pictures or videos, such as `[{ file = "research/media/{condition}-x.png", label = "Output" }]`. They are built into the page, so keep them small. Planned and running versions may name files that do not exist yet. Use the same labels in all versions, then two versions can be shown side by side.

**`[[references]]`**: rows that are not versions of the method, such as a published method or an upper bound that uses the truth. `id`, `label`, `run`, `about`.

**`[[comparisons]]`**: what one part contributes. `label`, `with`, `without`, `about`. Both must differ in that part only.

**`[[sweeps]]`**: results over a range. `id`, `label`, `axis`, `values`, `versions` (at most two besides the baseline and the current one), `about`, and `run` as a pattern such as `{run}-n{value}`. Write values as text, such as `"1e-3"`, if the folders are named that way. `log = true` spaces them by ratio.

**`[[voids]]`**: results that must not be used. `date`, `reason`, and what they cover: `versions`, `runs` (with `*`), `conditions`, `metrics`. A reading is void if it matches everything that is given. It stays visible, struck out, and leaves every comparison.

## Invalid results

1. Find out exactly what is wrong and what else was made with the same data or code, including metrics that use it. Ask if the researcher's words can mean two things. If nobody can answer, void what is affected in the likelier sense and say so, because a void can be taken back.
2. Enter the void. `build` lists every version whose verdict rests on it, also where only the version it was compared with is void. Look through findings, decisions and issues yourself.
3. Judge each version again with what is still valid. If the verdict holds, set `rejudged` and take out of the finding what no longer holds. If too little is left, keep the status and set `provisional`, also for the version in use. If it changes, put the old verdict into `note`.
4. Corrected data and a corrected metric are new ones. Give them a new `id` or `key` and let the reruns write to new folders, because a void also covers later results under the old names. Set `retired = true` on the old one when the new one is complete.

## issues.toml

**`[[issues]]`**: `id`, `title`, `state` (`open`, `queued`, `investigating`), `symptom`, `guess`, `next`, `versions`, `found`. When it is solved, add `resolved` and `fix`. Keep `next` to the one next step. What was tried on the way belongs in a finding or a version.

## record.toml

**`[[decisions]]`**: `id`, `date`, `question`, `recommend`, `decision`, `why`, `by` (`user` or `agent`), `quote`, `replaces`, `versions`.

**`[[findings]]`**: `id`, `date`, `text`, `evidence` (paths), `replaces`, `versions`.

**`[[permissions]]`**: `what`, `limits`, `date`, `until`, `quote`. What the researcher allows without asking each time. Give it an end if it was meant for a night or a week.

## Cleaning up

- Before you delete a version's code or runs, build once so that its numbers are stored, and put the last `commit` that contains it into the entry.
- Check decisions before you remove something from the method. If someone decided to have it, ask or record a new decision that replaces the old one.
- Close issues that nobody will work on, with the reason as `fix`.
- When the version in use has collected many parts, test taking some out. A version with `removes` that does no worse is progress.

## Finishing

When the method is settled, the page turns from a workspace into a history. Keep it, and keep the current state of the paper elsewhere. List the runs behind each table and figure of the paper, with the command that makes them. Whatever none of these needs can go, once the researcher agrees.
