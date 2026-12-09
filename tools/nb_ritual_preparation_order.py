"""One rehearsal of two preparation orders before the Sun Circle, never the rite."""
import argparse
import json

from nb_eye_ritual import Ritual, SEATS
from nb_scene_slice import Scope

ORDERS = ('forge_first', 'monastery_first')
QUESTION = 'Что дальше с ритуалом?'
ACTION_TEXT = {
    'select_forge': 'Сначала обсудим оправу с Беннетом.',
    'select_monastery': 'Сначала поговорим с Пирокаром.',
    'inspect_setting': 'Дать Беннету осмотреть оправу.',
    'prepare_invitation': 'Предложить Пирокару обсудить приглашение.',
    'show_book': 'Показать книгу Пирокару в этом разговоре.',
    'confirm_pyrokar': 'Спросить, согласен ли Пирокар участвовать.',
    'inspect_circle': 'У Круга проверить, что подготовлено.',
    'defer_remaining': 'Оставить остальное на потом.',
    'complete_deferred': 'Вернуться за отложенной частью подготовки.',
    'look_for_participants': 'Проверить присутствие участников отдельно.',
    'look_for_eye': 'Сначала сверить оправу и Око.',
}


def require(value):
    if not value:
        raise RuntimeError('invalid synthetic preparation trace')


def play(order, *, stop_at_first=False):
    if order not in ORDERS or type(stop_at_first) is not bool:
        raise ValueError('unknown preparation order')
    auth = object()
    b = Ritual(auth)
    require(b.load(1, authority=auth))
    rows = []
    serial = 0

    def go(actor):
        nonlocal serial
        serial += 1
        scope = Scope(1, serial, serial, actor)
        return b.observe(scope, SEATS[actor][1], 3, authority=auth)

    def ask(scope, stage):
        row = b.ask(scope, QUESTION)
        require(row['result'] != 'stale')
        rows.append(dict(row, stage=stage))
        return row

    def note(scope, event):
        require(b.note(scope, event, authority=auth))

    def action(action_id, row=None, *, option=None):
        require(option is None or option in row['options'])
        rows.append(dict(stage='selected_action', action=action_id, text=ACTION_TEXT[action_id]))

    def forge():
        visit = go('bennet')
        row = ask(visit, 'forge_before')
        action('inspect_setting', row, option='inspect_setting')
        note(visit, 'bennet_seen_repair')
        ask(visit, 'forge_repaired_not_rite')

    def monastery():
        visit = go('pyrokar')
        initial = ask(visit, 'monastery_before')
        action('prepare_invitation', initial, option='prepare_invitation')
        note(visit, 'pyrokar_opened_invitation')
        needs_book = ask(visit, 'monastery_needs_book')
        action('show_book', needs_book, option='show_book')
        note(visit, 'pyrokar_seen_book')
        discuss = ask(visit, 'monastery_can_discuss')
        action('confirm_pyrokar', discuss, option='confirm_pyrokar')
        note(visit, 'pyrokar_local_consent')
        ask(visit, 'monastery_consent_not_present')

    def circle(*, eye_state, stage):
        action('inspect_circle')
        visit = go('vatras_circle')
        if eye_state == 'newly_repaired':
            note(visit, 'circle_eye_observed')
        elif eye_state == 'missing':
            # Even with trusted observer identity, no repaired setting exists in this run yet.
            require(not b.note(visit, 'circle_eye_observed', authority=auth))
        require(not b.note(visit, 'circle_ritual_observed', authority=auth))
        row = ask(visit, stage)
        if 'check_eye' in row['options']:
            option_id = 'look_for_eye'
        elif 'check_arrival' in row['options']:
            option_id = 'look_for_participants'
        else:
            raise RuntimeError('unreviewed readiness state')
        rows.append(dict(stage='available_next', suggestion=option_id, text=ACTION_TEXT[option_id]))
        return row

    ask(go('vatras'), 'start')
    forge_first = order == 'forge_first'
    action('select_forge' if forge_first else 'select_monastery')
    (forge if forge_first else monastery)()
    first = circle(eye_state='newly_repaired' if forge_first else 'missing', stage='first_check')
    if stop_at_first:
        action('defer_remaining')
        final = first
    else:
        action('complete_deferred')
        (monastery if forge_first else forge)()
        # Eye must be observed only once in the old Ritual host. For forge-first the
        # same repaired object has already been checked; visiting does not recreate it.
        final = circle(eye_state='already_checked' if forge_first else 'newly_repaired', stage='second_check')
    return dict(order=order, stop_at_first=stop_at_first, rows=rows,
                first_options=first['options'], final_options=final['options'],
                ritual_completed=False, native_verified=False, game_actions=False,
                quest_progress_changed=False)


def main(argv=None):
    cli = argparse.ArgumentParser(description='Два проверяемых порядка подготовки Ока; обряд не проводится.')
    cli.add_argument('--path', choices=ORDERS, required=True)
    cli.add_argument('--stop-at-first', action='store_true')
    cli.add_argument('--json', action='store_true')
    ns = cli.parse_args(argv)
    result = play(ns.path, stop_at_first=ns.stop_at_first)
    if ns.json:
        print(json.dumps(result, ensure_ascii=False))
        return
    print('Глава 3. Офлайн-сцены подготовки, без ритуала и игровых команд.')
    for row in result['rows']:
        label = 'Доступный следующий шаг' if row['stage'] == 'available_next' else row.get('actor', 'Ход игрока')
        print(f"{label}: {row['text']}")


if __name__ == '__main__':
    main()
