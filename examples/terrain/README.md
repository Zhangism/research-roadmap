# Terrain from sparse samples

A small project that shows the records and the page. It rebuilds a height map from 150 noisy samples, first on smooth hills and then with a cliff in the way.

`terrain.py` contains every version that was tried. All numbers and pictures come from running it, and the findings describe them. The dates, the questions and who decided what are made up for the example.

```bash
pip install numpy
python terrain.py                                                      # a few seconds, writes outputs/
python ../../skills/research-roadmap/scripts/roadmap.py build          # reads outputs/, writes research/
```

`outputs/` is not part of the repository. The page still shows every number, because `research/readings.json` keeps them.
