# GothicAI / New Balance: offline workbench

Independent, synthetic dialogue and route experiments. This is not a shipped Gothic II or New Balance runtime. No game assets, saves, stock scripts, SDK, provider or integration binaries are included. Reconstructed NotR references are evidence only.

Python 3.11+: `PYTHONPATH=tools:tests python -B -m unittest discover -s tests -p "test_*.py"` (POSIX shell).

Branches: `feature/*` → PR to `dev` → reviewed release to `main`. See SOURCE_MILESTONES.md for the imported steps. Historical snapshot imports recorded prospectively, not recovered original commits.

GothicAI upstream: https://github.com/kaifaty/GothicAI (Kaifat, MIT; original notice in LICENSE_GothicAI). No additional downstream license grant is stated here for independent contributions, and no rights to Gothic II, New Balance or SDK are granted.

### Развилка с телегами на ферме Акила (офлайн)

`python -B tools/nb_player_step_bench.py --farm-carts` добавляет необязательный сюжет к общему пошаговому меню. Акил ждёт муку, Эгилл может осмотреть и закрепить колесо, Эним предложит чужую телегу на один рейс. Ремонт расходует единственную доску; заём сохраняет доску, но телегу нужно вернуть отдельным ходом. Возврат до поездки позволяет передумать и выбрать ремонт. Отказ не создаёт обязательств. Акил не видит личный возврат, Эгилл не знает о займе, чужой слот не наследует состояние.

Это вымышленный сценарий, инвентарь и позиции синтетические, имена персонажей не подтверждают наличие этой сцены в New Balance. В игре ничего не изменяется; существующие сценарии меню доступны как раньше.
