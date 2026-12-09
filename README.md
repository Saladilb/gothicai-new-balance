# GothicAI / New Balance: offline workbench

Independent, synthetic dialogue and route experiments. This is not a shipped Gothic II or New Balance runtime. No game assets, saves, stock scripts, SDK, provider or integration binaries are included. Reconstructed NotR references are evidence only.

Python 3.11+: `PYTHONPATH=tools:tests python -B -m unittest discover -s tests -p "test_*.py"` (POSIX shell).

Branches: `feature/*` → PR to `dev` → reviewed release to `main`. See SOURCE_MILESTONES.md for the imported steps. Historical snapshot imports recorded prospectively, not recovered original commits.

GothicAI upstream: https://github.com/kaifaty/GothicAI (Kaifat, MIT; original notice in LICENSE_GothicAI). No additional downstream license grant is stated here for independent contributions, and no rights to Gothic II, New Balance or SDK are granted.

### Связанный путь первой главы (офлайн)

`python -B tools/nb_player_step_bench.py --chapter-one`: в одном слоте пройти от выбора Кавалорна до ворот, Ватраса и пристани. Письмо не заменяет проверку стражи; поручение можно не брать. Обычный рынок доступен всегда после входа. Дополнительный путь требует лично увидеть указатель, отдельно показать письмо с сообщением Ватрасу, встретить помощника и подтвердить устранение преграды. Одни слова или отменённый ход ничего не подтверждают, выход в меню отменяет неподтверждённый ход и не передаёт знания соседним слотам.

Композиция использует существующие стенды `nb_cavalorn_vatras_letter`, `nb_ch1_road_network` и `nb_city_aide_route`. Это модель выбора с вымышленной дорожной помощью, не утверждение о маршруте, ресурсах или действиях в живом New Balance. Игровой сохранённый мир не меняется.
