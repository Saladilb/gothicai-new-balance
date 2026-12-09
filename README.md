# GothicAI / New Balance: offline workbench

Independent, synthetic dialogue and route experiments. This is not a shipped Gothic II or New Balance runtime. No game assets, saves, stock scripts, SDK, provider or integration binaries are included. Reconstructed NotR references are evidence only.

Python 3.11+: `PYTHONPATH=tools:tests python -B -m unittest discover -s tests -p "test_*.py"` (POSIX shell).

Branches: `feature/*` → PR to `dev` → reviewed release to `main`. See SOURCE_MILESTONES.md for the imported steps. Historical snapshot imports recorded prospectively, not recovered original commits.

GothicAI upstream: https://github.com/kaifaty/GothicAI (Kaifat, MIT; original notice in LICENSE_GothicAI). No additional downstream license grant is stated here for independent contributions, and no rights to Gothic II, New Balance or SDK are granted.

### Сверка показаний у Ирдората (вымышленная офлайн-сцена)

Запуск: `python -B tools/nb_player_step_bench.py --crew-witnesses`.
Горн описывает движение пятна, Мильтен отделяет видимый проход от слепой зоны,
Лестер предлагает две проверки. Можно сохранить предупреждение целиком,
передумать или сузить его после обоих наблюдений. Правильное объяснение пятна
не доказывает, что весь проход пуст. Финал видит Лестер, но не другие слоты.
Ирдора́т и персонажи взяты как ориентир по оригинальной Gothic II; эта встреча,
реплики, позиции и результаты придуманы. Не проверка New Balance, не действие в игре.
