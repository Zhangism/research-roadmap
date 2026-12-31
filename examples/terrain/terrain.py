"""Rebuild a height map from 150 noisy samples, with one function per idea tried.

    python terrain.py              run every version, condition and seed (a few seconds)
    python terrain.py combined     run one version

Results go to outputs/<run>/<condition>/seed<k>/metrics.json, pictures of seed 0 to research/media/. Needs NumPy."""

import json
import os
import struct
import sys
import zlib
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np

ROOT = Path(__file__).parent
SEEDS, SAMPLES, NOISE = 5, 150, 0.05
SWEEP = (50, 100, 150, 300)
SIDE = 80
AXIS = (np.arange(SIDE) + 0.5) / SIDE
GRID = np.stack(np.meshgrid(AXIS, AXIS), -1).reshape(-1, 2)
SCALES = np.geomspace(0.04, 0.6, 8)
JUMP, NEIGHBOURS, SMALLEST = 0.9, 6, 12


# ---- terrain ----

def hills(p):
    x, y = p.T
    return (0.6 * np.sin(2 * np.pi * (x + 0.15 * y)) + 0.9 * np.exp(-((x - 0.7) ** 2 / 0.02 + (y - 0.35) ** 2 / 0.12))
            - 0.5 * np.exp(-((x - 0.25) ** 2 / 0.015 + (y - 0.7) ** 2 / 0.09)) + 0.35 * np.cos(4.4 * np.pi * x) * np.exp(-(y - 0.5) ** 2 / 0.3))


def edge(p):
    """Signed distance to the cliff along y, positive on the plateau."""
    return p[:, 1] - (0.45 + 0.16 * np.sin(5 * p[:, 0]))


TERRAIN = {"hills": hills, "cliffs": lambda p: 0.45 * hills(p) + 1.6 * (edge(p) > 0)}


# ---- building blocks ----

def distances(a, b):
    return np.sqrt(((a[:, None] - b[None]) ** 2).sum(-1))


def kernel(a, b, scale, rough):
    d = distances(a / scale, b / scale)
    return (1 + 5 ** 0.5 * d + 5 * d ** 2 / 3) * np.exp(-(5 ** 0.5) * d) if rough else np.exp(-0.5 * d ** 2)


def gaussian_process(p, z, query, scales=((0.15, 0.15),), rough=False, noise=NOISE):
    """Posterior mean, with the length scales that make the samples most likely."""
    best, mean, power = None, z.mean(), z.var() + 1e-9
    for scale in scales:
        factor = np.linalg.cholesky(kernel(p, p, np.array(scale), rough) + (noise ** 2 / power + 1e-8) * np.eye(len(p)))
        weights = np.linalg.solve(factor.T, np.linalg.solve(factor, z - mean))
        likelihood = -0.5 * (z - mean) @ weights / power - np.log(np.diag(factor)).sum()
        if best is None or likelihood > best[0]:
            best = likelihood, weights, np.array(scale)
    return mean + kernel(query, p, best[2], rough) @ best[1]


ONE_SCALE = [(s, s) for s in SCALES]
TWO_SCALES = [(a, b) for a in SCALES for b in SCALES]


def split_at_jumps(p, z):
    """Region label per sample: neighbours belong together unless their heights differ by more than JUMP."""
    d = distances(p, p)
    joined = np.zeros((len(p), len(p)), bool)
    for i, near in enumerate(d.argsort(1)[:, 1:NEIGHBOURS + 1]):
        near = near[np.abs(z[near] - z[i]) < JUMP]
        joined[i, near] = joined[near, i] = True
    label = np.arange(len(p))
    while True:
        new = np.minimum(label, np.where(joined, label, len(p)).min(1))
        if (new == label).all():
            break
        label = new
    large = [k for k in np.unique(label) if (label == k).sum() >= SMALLEST] or [label[0]]
    keep = np.flatnonzero(np.isin(label, large))
    return label[keep[d[:, keep].argmin(1)]]


def split_by_height(p, z):
    """Region label per sample from two clusters of heights."""
    centre = np.array([z.min(), z.max()])
    for _ in range(20):
        label = np.abs(z[:, None] - centre).argmin(1)
        centre = np.array([z[label == k].mean() for k in (0, 1)])
    return label


def nearest_region(p, label, query):
    return label[distances(query, p).argmin(1)]


def smooth_region(p, label, query):
    """Region of each query from a Gaussian process on the labels, which draws a smooth border."""
    names = np.unique(label)
    if len(names) == 1:
        return np.full(len(query), names[0])
    score = [gaussian_process(p, np.where(label == k, 1.0, -1.0), query, ONE_SCALE, noise=0.1) for k in names]
    return names[np.argmax(score, 0)]


def per_region(p, z, query, label, region, **options):
    out = np.zeros(len(query))
    for k in np.unique(region):
        out[region == k] = gaussian_process(p[label == k], z[label == k], query[region == k], **options)
    return out


# ---- versions, one per run folder ----

def nearest(p, z, q):
    return z[distances(q, p).argmin(1)]


def weighted(p, z, q):
    w = 1 / (distances(q, p) ** 3 + 1e-9)
    return w @ z / w.sum(1)


def split(p, z, q, scales=((0.15, 0.15),), border=nearest_region, labels=split_at_jumps, **options):
    label = labels(p, z)
    return per_region(p, z, q, label, border(p, label, q), scales=scales, **options)


def true_regions(p, z, q):
    """Reference that is told on which side of the cliff each point lies. Uses the truth, so it is never a candidate."""
    return per_region(p, z, q, edge(p) > 0, edge(q) > 0, scales=TWO_SCALES)


VERSIONS = {
    "nearest": nearest,
    "weighted": weighted,
    "gp": gaussian_process,
    "gp-rough": lambda p, z, q: gaussian_process(p, z, q, rough=True),
    "gp-learned": lambda p, z, q: gaussian_process(p, z, q, ONE_SCALE),
    "gp-two-scales": lambda p, z, q: gaussian_process(p, z, q, TWO_SCALES),
    "split-height": lambda p, z, q: split(p, z, q, labels=split_by_height),
    "split-jumps": split,
    "combined": lambda p, z, q: split(p, z, q, TWO_SCALES),
    "combined-rough": lambda p, z, q: split(p, z, q, TWO_SCALES, rough=True),
    "smooth-border": lambda p, z, q: split(p, z, q, TWO_SCALES, smooth_region),
    "one-scale": lambda p, z, q: split(p, z, q, ONE_SCALE, smooth_region),
    "true-regions": true_regions,
}
SWEPT = ("nearest", "gp-two-scales", "smooth-border")


# ---- running ----

def picture(height, path):
    """Shaded relief as a small PNG."""
    z = height.reshape(SIDE, SIDE)[::-1]
    stops = np.array([[29, 58, 95], [42, 125, 128], [139, 178, 126], [233, 220, 176], [250, 246, 232]], float)
    level = np.clip((z + 1.0) / 3.2, 0, 1) * (len(stops) - 1)
    low = np.minimum(level.astype(int), len(stops) - 2)
    colour = stops[low] + (level - low)[..., None] * (stops[low + 1] - stops[low])
    down, right = np.gradient(z, 1 / SIDE)
    light = (-0.5 * right + 0.5 * down + 6) / np.sqrt(right ** 2 + down ** 2 + 36)
    rgb = np.clip(colour * (0.35 + 0.65 * light)[..., None], 0, 255).astype(np.uint8)
    rows = b"".join(b"\0" + row.tobytes() for row in rgb)
    chunk = lambda kind, body: struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", SIDE, SIDE, 8, 2, 0, 0, 0))
                     + chunk(b"IDAT", zlib.compress(rows, 9)) + chunk(b"IEND", b""))


def run(job):
    name, condition, seed, samples, swept = job
    rng = np.random.default_rng(seed)
    p = rng.random((samples, 2))
    z = TERRAIN[condition](p) + NOISE * rng.normal(size=samples)
    method = VERSIONS["gp-two-scales" if name == "true-regions" and condition == "hills" else name]   # the hills have one region
    guess, truth = method(p, z, GRID), TERRAIN[condition](GRID)
    error, away = np.abs(guess - truth), np.abs(edge(GRID)) > 0.08
    result = {"samples": samples, "rmse": float(np.sqrt((error ** 2).mean())), "rmse_away": float(np.sqrt((error[away] ** 2).mean())),
              "worst": float(np.quantile(error, 0.99))}
    folder = ROOT / "outputs" / (f"{name}-n{samples}" if swept else name) / condition / f"seed{seed}"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "metrics.json").write_text(json.dumps(result, indent=1) + "\n")
    if seed == 0 and not swept:
        picture(guess, ROOT / "research" / "media" / f"{condition}-{name}.png")


def main(names):
    jobs = [(n, c, s, SAMPLES, False) for n in names or VERSIONS for c in TERRAIN for s in range(SEEDS)]
    jobs += [(n, c, s, k, True) for n in SWEPT if not names or n in names for c in TERRAIN for s in range(SEEDS) for k in SWEEP]
    with ProcessPoolExecutor() as pool:
        for done, _ in enumerate(pool.map(run, jobs), 1):
            print(f"\r{done}/{len(jobs)}", end="", flush=True)
    print()


if __name__ == "__main__":
    main(sys.argv[1:])
