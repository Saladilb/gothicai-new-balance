# GothicAI / New Balance: offline workbench

Independent, synthetic dialogue and route experiments. This is not a shipped Gothic II or New Balance runtime. No game assets, saves, stock scripts, SDK, provider or integration binaries are included. Reconstructed NotR references are evidence only.

Python 3.11+: `PYTHONPATH=tools:tests python -B -m unittest discover -s tests -p "test_*.py"` (POSIX shell).

Branches: `feature/*` → PR to `dev` → reviewed release to `main`. See SOURCE_MILESTONES.md for the imported steps. Historical snapshot imports recorded prospectively, not recovered original commits.

GothicAI upstream: https://github.com/kaifaty/GothicAI (Kaifat, MIT; original notice in LICENSE_GothicAI). No additional downstream license grant is stated here for independent contributions, and no rights to Gothic II, New Balance or SDK are granted.

## Discover offline player choices

Chapter 1, monastery (proposed side work, no novice admission or in-game changes):
Use `python -B tools/nb_player_step_bench.py --monastery`, then choose «Монастырь».
Travel, check, wait for a written record and optionally show it to Parlan as separate menu actions.
Unflagged play is unchanged.
`python -B tools/nb_monastery_work_choice.py --help` still lists the six scripted scenarios.
Start with `--path supplies` and `--path switch` to compare what the three NPCs
say before and after a verified note. See SOURCE_MILESTONES.md for the evidence boundary.
