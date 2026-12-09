# GothicAI / New Balance: offline workbench

Independent, synthetic dialogue and route experiments. This is not a shipped Gothic II or New Balance runtime. No game assets, saves, stock scripts, SDK, provider or integration binaries are included. Reconstructed NotR references are evidence only.

Python 3.11+: `PYTHONPATH=tools:tests python -B -m unittest discover -s tests -p "test_*.py"` (POSIX shell).

Branches: `feature/*` → PR to `dev` → reviewed release to `main`. See SOURCE_MILESTONES.md for the imported steps. Historical snapshot imports recorded prospectively, not recovered original commits.

GothicAI upstream: https://github.com/kaifaty/GothicAI (Kaifat, MIT; original notice in LICENSE_GothicAI). No additional downstream license grant is stated here for independent contributions, and no rights to Gothic II, New Balance or SDK are granted.

### Распределение груза без списка имён — авторская развилка

`python -B tools/nb_player_step_bench.py --harbor-allocation` — одна
ограниченная партия и три разных ответа Маттео, Бальтрама и Лареса. Осмотр,
личное сообщение и подтверждение передачи разделены. Прилавок, помощь
соседям и платная переборка имеют разные получатели, остатки и цену. Можно
не передавать груз. Это не канон, инвентарь или сейв New Balance.

### Причал → Мартин → Андре (офлайн)
В `--harbor-allocation` можно после любой развилки перейти к отдельным припасам
Мартина. Завершённая сортировка с Бальтрамом даёт знакомый метод, но не результат
чужой проверки: примените его **на складе Мартина**, иначе пройдите обычный
пересчёт и сверку пломб. Мартин сам сверяет ведомость; его рекомендацию ещё нужно
получить и предъявить Андре. Это открывает только разговор о вступлении, не приём
в ополчение. Груз, состояние разговора и рекомендация принадлежат разным
действиям одного офлайн-сеанса; ни реальные игровые объекты, ни сейвы не читаются.
Ветка требует `feature/offline-harbor-allocation` (`f43c460`).
