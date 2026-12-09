"""Chapter four choice: hear Biff's price terms or take Oric's lead without him."""
import argparse
import json

from nb_scene_slice import Scope
from nb_valley_support import SEATS, Valley

ROUTES = ('recon', 'decline_biff', 'retry_recon')
LABELS = {
    'garond': 'вернуться к Гаронду',
    'oric': 'узнать у Орика о разведке',
    'biff': 'расспросить Биффа об условиях найма',
    'cipher': 'поговорить с Сайфером у болота',
}


def require(ok, stage):
    if not ok:
        raise RuntimeError(stage)


def decline_hire(host, turn):
    current = host.ask(turn)
    if current['result'] != 'paid_candidate' or current.get('actor') != 'Бифф':
        return None
    return {
        'player': 'Условия услышал. Нанимать не буду.',
        'biff': 'Как знаешь. Мы ни о чём не договорились. Если передумаешь, снова спроси об условиях.',
        'kind': 'authored_choice_acknowledgment_only',
    }


def play(route):
    if route not in ROUTES:
        raise ValueError('unknown route')
    auth = object()
    host = Valley(auth)
    require(host.load(1, authority=auth), 'load failed')
    serial = 0
    turn = None
    rows = []
    transitions = []

    def observe(actor):
        nonlocal serial, turn
        serial += 1
        turn = host.observe(Scope(1, serial, serial, actor), SEATS[actor][2], 4, authority=auth)
        require(turn is not None, 'fixture scene refused')

    def speak(stage):
        row = host.ask(turn)
        require(row['result'] != 'stale', 'no current actor')
        rows.append(dict(stage=stage, **row))
        return row

    def go(actor):
        require(host.follow(turn, actor), 'available local action unexpectedly refused')
        require(host.ask(turn)['result'] == 'stale', 'previous scene remained active')
        transitions.append(actor)
        observe(actor)

    def see(event):
        require(host.evidence(turn, event, authority=auth), 'fixture observation refused')

    observe('garond')
    start = speak('initial')
    refused = None
    if route == 'decline_biff':
        go('biff')
        speak('heard_request')
        see('hire_terms_observed')
        terms = speak('heard_terms')
        require(terms['result'] == 'paid_candidate', 'Biff did not discuss hire')
        # The player's explicit opt-out is local navigation only, not a game/native event.
        refused = decline_hire(host, turn)
        require(refused is not None, 'refusal did not resolve in the Biff scene')
        go('garond')
        require(speak('returned_after_refusal') == start, 'declining changed the old options')
    go('oric')
    if route == 'retry_recon':
        before = speak('missing_recon')
        require('cipher' not in before['options'], 'unsupported next step appeared')
        require(not host.follow(turn, 'cipher'), 'unverified step succeeded')
        require(host.ask(turn) == before, 'failed move consumed the turn')
    see('scout_report_read')
    speak('recon_seen')
    go('cipher')
    see('meeting_observed')
    final = speak('local_meeting')
    return dict(route=route, chapter=4, rows=rows, transitions=transitions,
                refusal=refused, next_step=final['options'], actor=final['actor'],
                outcome=final['result'], game_actions=False, native_verified=False,
                quest_progress_changed=False, hire_or_payment_simulated=False)


def render(trace):
    lines = ['Долина Рудников, глава 4. Синтетический офлайн стенд.']
    for row in trace['rows']:
        lines.append(f"{row['actor']}: {row['text']}")
        if row['stage'] == 'heard_terms':
            lines.append(f"Игрок: {trace['refusal']['player']}")
            lines.append(f"Бифф: {trace['refusal']['biff']}")
        if row['stage'] == 'missing_recon':
            lines.append('Попытка перейти к Сайферу до проверки разведки отклонена. Разговор с Ориком остался доступен.')
    lines.append('Дальше можно: ' + '; '.join(LABELS[s] for s in trace['next_step']))
    lines.append('Найм, оплата, бой и игровой прогресс не исполнялись.')
    return '\n'.join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description='Два пути к разговору с Сайфером без найма Биффа.')
    parser.add_argument('--path', choices=ROUTES, required=True)
    parser.add_argument('--json', action='store_true')
    ns = parser.parse_args(argv)
    trace = play(ns.path)
    print(json.dumps(trace, ensure_ascii=False) if ns.json else render(trace))


if __name__ == '__main__':
    main()
