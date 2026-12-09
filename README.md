# GothicAI / New Balance: offline workbench

Independent, synthetic dialogue and route experiments. This is not a shipped Gothic II or New Balance runtime. No game assets, saves, stock scripts, SDK, provider or integration binaries are included. Reconstructed NotR references are evidence only.

Python 3.11+: `PYTHONPATH=tools:tests python -B -m unittest discover -s tests -p "test_*.py"` (POSIX shell).

Branches: `feature/*` → PR to `dev` → reviewed release to `main`. See SOURCE_MILESTONES.md for the imported steps. Historical snapshot imports recorded prospectively, not recovered original commits.

GothicAI upstream: https://github.com/kaifaty/GothicAI (Kaifat, MIT; original notice in LICENSE_GothicAI). No additional downstream license grant is stated here for independent contributions, and no rights to Gothic II, New Balance or SDK are granted.
### Глава 3: дело Беннета и оправа Ока

`python -B tools/nb_player_step_bench.py --bennet-journey` открывает связанный шаговый
сюжет через Ли, тюрьму, Хагена и кузницу. Можно оставить дело открытым и продолжить позже.
Предъявление дневника не равно решению; Ли узнаёт подтверждение только после отдельного
сообщения. Беннета нужно отдельно увидеть в кузнице; признание помощи не требуется для
осмотра и ремонта. Даже ремонт не восстанавливает силу Ока. Всё это независимые наблюдения
стенда, не команды игры и не изменения сохранения.

Ориентир — закреплённые сцены «Ночи Ворона» в `nb_bennet_release.py` и `nb_eye_ritual.py`;
доступность дневника, порядок UI и реплики — учебная реконструкция, не утверждение о
действующем New Balance. В другие слоты доказательства не переносятся.
