# GothicAI / New Balance: offline workbench

Independent, synthetic dialogue and route experiments. This is not a shipped Gothic II or New Balance runtime. No game assets, saves, stock scripts, SDK, provider or integration binaries are included. Reconstructed NotR references are evidence only.

Python 3.11+: `PYTHONPATH=tools:tests python -B -m unittest discover -s tests -p "test_*.py"` (POSIX shell).

Branches: `feature/*` → PR to `dev` → reviewed release to `main`. See SOURCE_MILESTONES.md for the imported steps. Historical snapshot imports recorded prospectively, not recovered original commits.

GothicAI upstream: https://github.com/kaifaty/GothicAI (Kaifat, MIT; original notice in LICENSE_GothicAI). No additional downstream license grant is stated here for independent contributions, and no rights to Gothic II, New Balance or SDK are granted.

### Мастерские: совет, проба и заслуженный доступ (офлайн)
`python -B tools/nb_player_step_bench.py --workshop-access` открывает две
самостоятельные области, город и ферму. Харад/Боспер и Беннет/Ходжес отвечают
на разные вопросы. Бесплатный совет не обязан переходить в платную пробу.
Два пути в каждой области жизнеспособны, но рабочее место одно. Сырьё
расходуется на пробу, проверенный образец даёт одно конкретное право
вернуться к своему наставнику после отдельного предъявления. Непроверенный
результат можно переделать без новой платы; единственная смена наставника
освобождает место, но не возвращает затраченное сырьё. Другая область не
получает ни права, ни затраты автоматически. Это авторская симуляция,
не канон, не вступление в гильдию, не игровая экономика и не сейв NB.
