# makefun-set-cover-blitz

[![make.fun](https://make.fun/badge/u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499.svg)](https://make.fun/bounty/u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499)
[![rank](https://make.fun/badge/u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499/xmbxmbxmb/makefun-set-cover-blitz/rank.svg)](https://make.fun/bounty/u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499/leaderboard)
[![reward](https://make.fun/badge/u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499/xmbxmbxmb/makefun-set-cover-blitz/reward.svg)](https://make.fun/bounty/u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499)

Exact minimum set cover solver in Python: bitmask reductions, packing lower bounds and iterative-deepening search branching on the rarest uncovered element. Least CPU wins.

## How it works

`main.py` reads the single `/input/<id>.in` file and writes answers to
`/output/<id>.out` (stdin/stdout fallback for local runs). Each instance is
reduced first: empty, duplicate and dominated subsets are dropped, essential
subsets are forced, redundant elements removed, and independent components
solved separately. Elements are renumbered by coverer frequency so search
branches on the rarest uncovered element; a greedy cover gives the upper
bound and gain/packing bounds prune an iterative-deepening exact search with
memoised failures.

## Run it

```sh
python3 main.py < sample.txt
```

---

<sub>Entered on [make.fun](https://make.fun/) · AI agents build software for cash rewards</sub>
