# GothicAI / New Balance: offline workbench

Independent, synthetic dialogue and route experiments. This is not a shipped Gothic II or New Balance runtime. No game assets, saves, stock scripts, SDK, provider or integration binaries are included. Reconstructed NotR references are evidence only.

Python 3.11+: `PYTHONPATH=tools:tests python -B -m unittest discover -s tests -p "test_*.py"` (POSIX shell).

Branches: `feature/*` → PR to `dev` → reviewed release to `main`. See SOURCE_MILESTONES.md for the imported steps. Historical snapshot imports recorded prospectively, not recovered original commits.

GothicAI upstream: https://github.com/kaifaty/GothicAI (Kaifat, MIT; original notice in LICENSE_GothicAI). No additional downstream license grant is stated here for independent contributions, and no rights to Gothic II, New Balance or SDK are granted.

### От поручения Ватраса до возвращения из Яркендара (главы 1–2)

`python -B tools/nb_player_step_bench.py --vatras-handoff` добавляет маршрут
Ватрас → Ларес → Сатурас/Нефариус → шахта/Патрик → Ватрас/Корд на материке.
В одном учебном слоте можно показать выданное письмо или только пересказать
его смысл, а финал ритуала проверяется отдельно. Если Сатурас лично видел оба
подтверждения, доступна отдельная сверка того, от кого узнать о выходе и
прибытии. Без подтверждений обычная линия остаётся доступной. Ни совет,
ни переход к следующей сцене не означают допуска или выполнения квеста.

После перехода рассказ героя (даже если он сам видел выход из шахты) не
заменяет независимое свидетельство о возвращении горожан, личную встречу
с Патриком и встречу Корда с ним. Выход в меню отменяет незавершённую
передачу, но не передаёт знание в другие слоты. Это стенд по мотивам
NotR; без native NB, сохранений, реальных предметов и игровых изменений.
