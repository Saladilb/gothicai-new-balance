# GothicAI / New Balance: offline workbench

Independent, synthetic dialogue and route experiments. This is not a shipped Gothic II or New Balance runtime. No game assets, saves, stock scripts, SDK, provider or integration binaries are included. Reconstructed NotR references are evidence only.

Python 3.11+: `PYTHONPATH=tools:tests python -B -m unittest discover -s tests -p "test_*.py"` (POSIX shell).

Branches: `feature/*` → PR to `dev` → reviewed release to `main`. See SOURCE_MILESTONES.md for the imported steps. Historical snapshot imports recorded prospectively, not recovered original commits.

GothicAI upstream: https://github.com/kaifaty/GothicAI (Kaifat, MIT; original notice in LICENSE_GothicAI). No additional downstream license grant is stated here for independent contributions, and no rights to Gothic II, New Balance or SDK are granted.

### Глава 5: кандидат, причал, прибытие

`python -B tools/nb_player_step_bench.py --voyage-journey` — Джек с условием у
Брайана или Йорген с отдельным разрешением у Пирокара, согласие и выбор не
сливаются. У Гириона можно сверить команду, присутствие капитана и корабль,
отозвать устаревший результат или отдельно наблюдать уже состоявшееся
прибытие. Нет кнопки отплытия, изменения сохранения или доказательства
совместимости с установленным New Balance. Персонажи и условия происходят из
помеченных в `nb_voyage_transition.py` реконструкций NotR; меню и реплики
Брайана/Пирокара — учебная постановка, не оригинальные игровые реплики.
