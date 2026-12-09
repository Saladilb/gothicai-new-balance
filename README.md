# GothicAI / New Balance: offline workbench

Independent, synthetic dialogue and route experiments. This is not a shipped Gothic II or New Balance runtime. No game assets, saves, stock scripts, SDK, provider or integration binaries are included. Reconstructed NotR references are evidence only.

Python 3.11+: `PYTHONPATH=tools:tests python -B -m unittest discover -s tests -p "test_*.py"` (POSIX shell).

Branches: `feature/*` → PR to `dev` → reviewed release to `main`. See SOURCE_MILESTONES.md for the imported steps. Historical snapshot imports recorded prospectively, not recovered original commits.

GothicAI upstream: https://github.com/kaifaty/GothicAI (Kaifat, MIT; original notice in LICENSE_GothicAI). No additional downstream license grant is stated here for independent contributions, and no rights to Gothic II, New Balance or SDK are granted.

### Глава 4: решение Тальбина

`python -B tools/nb_player_step_bench.py --hunter-journey` открывает учебный
маршрут через общее меню. Личная встреча с Энгромом и его отдельный ответ не
равнозначны; можно отступить, пересказать только увиденное или вовсе ничего
не передавать. Решение Тальбина остаться или идти независимо от рассказа.
Согласие, присутствие у начала пути, начало перехода и прибытие проверяются
раздельно. Эта связка и переход синтетические, не проверенный квест New Balance,
не гарантия безопасности перевала и не изменение сохранения.
