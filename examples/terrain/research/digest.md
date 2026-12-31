# Terrain from sparse samples

Updated 2026-12-31 16:52 UTC, last entry 2026-12-14

**Question** How well can a height map be rebuilt from 150 noisy point samples, with and without a cliff?

**In use** `smooth-border` = Nearest sample + Gaussian process + Separate scales for x and y + Split at jumps + Smooth border

## Waiting for you

- `sample-budget` May a version choose where its last 30 samples go, or must all versions use the same random samples? Suggested: Allow it, and report it apart from the versions that use random samples, because it changes what is given to the method. (Concerns: edge-samples)

## Results

| | `nearest` | `combined` | `smooth-border` | `true-regions` |
|---|---|---|---|---|
| RMSE (Hills), m ↓ | 0.108±0.008 | 0.030±0.003 | 0.030±0.003 | 0.030±0.003 |
| RMSE (Cliffs), m ↓ | 0.260±0.027 | 0.254±0.027 | 0.236±0.024 | 0.028±0.003 |
| RMSE away from the edge (Hills), m ↓ | 0.107±0.008 | 0.031±0.003 | 0.031±0.003 | 0.031±0.003 |
| RMSE away from the edge (Cliffs), m ↓ | 0.068±0.005 | 0.031±0.008 | 0.034±0.020 | 0.026±0.003 |

## Planned

- `edge-samples` + Samples along the edge (Planned, 0 of 10 results, waits for `sample-budget`) Criterion: Adopt if the error over the whole cliff map falls below 0.20 m and the hills stay the same.

## Open issues

- `edge-strip` The cliff edge is in the wrong place (Looking into it, 2026-12-09) Next: Spend some of the samples along the edge and compare.
- `threshold` The jump height is set by hand (Open, 2026-12-10) Next: Repeat the cliffs with a lower and a higher jump.

## Decisions and findings

- 2026-12-08 `local-split` Split where neighbours differ, not by height. Splitting by height also cuts terrain that has no cliff.
- 2026-12-02 `spread` A new set of samples moves the error on the cliffs by up to 0.03 m, much more than on the hills. Because all versions see the same five sets, small gains can still be told apart by comparing set by set.
- 2026-12-01 `metrics` Judge versions by the error over the whole map and by the error away from the cliff, with the same five sets of samples for all. The jump is so high that a few misplaced points hide everything else in a single number.

## All versions

- `nearest` Nearest sample (Start)
- `weighted` + Distance weighting (Shelved) A clear gain over the nearest sample, but a Gaussian process has less than half its error on the hills. Good enough where a Gaussian process is too slow.
- `gp` + Gaussian process (Adopted) Less than half the error on the hills, no clear change over the whole cliff map. Away from the cliff the surface ripples and gets worse than the nearest sample.
- `gp-rough` + Rougher kernel (Shelved) Less rippling on the cliffs, paid for with a higher error on the hills. Worth another try once no surface has to cross the cliff.
- `gp-learned` + Learned length scale (Rejected) Worse everywhere. The jump pushes the learned scale down, and the whole cliff map turns bumpy.
- `gp-two-scales` + Separate scales for x and y (Adopted) The best result on the hills. The cliffs get worse, for the same reason as with one learned scale.
- `split-height` + Split by height (Rejected) The ripples on the cliffs are gone. The hills are cut in two as well, and their error almost doubles.
- `split-jumps` + Split at jumps − Split by height (Adopted) Same gain on the cliffs, and the hills are whole again.
- `combined` + Split at jumps (Adopted) Better than either line alone. Away from the cliff the error is a fifth of what separate scales reach without the split, and the hills keep their gain.
- `combined-rough` + Rougher kernel (Rejected) No gain anywhere, and slightly worse away from the cliff.
- `smooth-border` + Smooth border (In use) The error over the cliff map drops in four of five sets of samples and never rises. What is left still sits along the edge.
- `one-scale` + Learned length scale − Separate scales for x and y (Control) Worse under both conditions, mostly on the hills. The separate scales are worth keeping.

## Resolved issues

- `ripples` The surface ripples near the cliff Fix: Splitting the samples at jumps, so that no surface has to cross the cliff.

## Sweeps

- `samples` Number of samples

Details: `roadmap.py show <id> ...` prints an entry in full, with every number and what it is compared with.
