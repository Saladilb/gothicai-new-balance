# Imported offline milestones

These are verified source-archive snapshots imported now, not original Git commit timestamps. The identifier after each milestone hashes its accepted source manifest.

- Import audited GothicAI offline workbench — `6f22716260a3cba14f3db8beb0c7e6efa590bdf86708f60e1eda9a652e89e0be`

### Яркендар: два пути после отказа и отдельная проверка возвращения

- Миксир разбирает роли древних; становится доступен уточняющий вопрос Куарходрону.
- Сатурас помогает перепроверить увиденное у прохода; этот путь не открывает тот же вопрос.
- Совет не выдаёт доступа в храм и не подтверждает исход у Ворона. Патрик, Корд и Ватрас знают разные факты. Повторная загрузка отбрасывает старые наблюдения.

Проверка офлайн: `python -B tools/nb_jharkendar_two_routes.py --route historian --outcome observed`.
Можно выбрать `threshold` и исходы `claim`, `observed`, `reload`. Это связанная модель на основе «Ночи Ворона» с вымышленными наблюдениями, а не проверка установленного New Balance.
