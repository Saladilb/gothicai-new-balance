"""Replay two independent NotR-informed routes with synthetic observations, never game actions."""
import argparse
import json
from nb_raven_prepare_choice import Preparation, SEATS as PREP
from nb_jharkendar_return import ReturnBench, SEATS as HOME
from nb_scene_slice import Scope


def need(ok):
    if not ok:
        raise RuntimeError('invalid synthetic observation')


def run(route, outcome):
    obs = object()
    prep, home = Preparation(obs), ReturnBench(obs)
    epoch = world = 1
    serial = 0
    rows = []
    need(prep.load(epoch, observer=obs))
    need(home.load(epoch, authority=obs))

    def enter(actor, first):
        nonlocal serial
        serial += 1
        t = Scope(epoch, world, serial, actor)
        need(prep.observe(t, PREP[actor], 2, observer=obs) if first
             else home.observe(t, HOME[actor][1], authority=obs))
        return t

    def talk(t, key=None):
        r = prep.talk(t, key)
        rows.append(dict(r, stage='preparation'))
        return r

    def ask(t, q='Что с возвращением?'):
        r = home.ask(t, q)
        rows.append(dict(r, stage='return'))
        return r

    def note(t, event):
        need(prep.note(t, event, observer=obs))

    threshold = enter('threshold', True)
    note(threshold, 'blocked_threshold')
    talk(threshold)
    talk(enter('saturas', True), 'report_threshold')
    talk(enter('myxir', True), 'share_brief_at_camp')
    q = enter('quarhodron', True)
    note(q, 'spirit_present')
    need('attempt' in talk(q)['options'])
    talk(q, 'attempt')
    note(q, 'reply_refused')
    talk(q)

    if route == 'historian':
        m = enter('myxir', True)
        need('review_ancient_roles' in talk(m)['options'])
        talk(m, 'review_ancient_roles')
    else:
        s = enter('saturas', True)
        need('review_threshold' in talk(s)['options'])
        need('question_incantation' in talk(s, 'review_threshold')['options'])
        talk(s, 'question_incantation')
    q = enter('quarhodron', True)
    note(q, 'spirit_present')
    need(('ask_about_question_wording' in talk(q)['options']) == (route == 'historian'))
    if route == 'historian':
        talk(q, 'ask_about_question_wording')

    s = enter('saturas', False)
    ask(s, 'Куарходрон мне помог, все уже дома.')
    ask(s)
    if outcome != 'claim':
        need(home.note(s, 'raven_outcome_observed', authority=obs))
        ask(s)
    p = enter('patrick_remote', False)
    if outcome != 'claim':
        need(home.note(p, 'departure_observed', authority=obs))
    ask(p)
    if outcome == 'claim':
        return rows

    world = 2
    need(home.observe_arrival(p, 'mainland', world, authority=obs))
    need(home.ask(p)['result'] == 'stale')
    ask(enter('vatras', False))
    c = enter('cord', False)
    need(not home.note(c, 'cord_saw_patrick', authority=obs))
    ask(c)
    h = enter('patrick_home', False)
    need(home.note(h, 'patrick_home_observed', authority=obs))
    ask(h)
    c = enter('cord', False)
    need(home.note(c, 'cord_saw_patrick', authority=obs))
    ask(c)
    v = enter('vatras', False)
    need(ask(v)['result'] == 'needs_home_witness')
    if outcome == 'reload':
        epoch, world = 2, 1
        need(home.load(epoch, authority=obs))
        need(prep.load(epoch, observer=obs))
        need(home.ask(v)['result'] == 'stale')
        need(not home.observe_arrival(p, 'mainland', 2, authority=obs))
        need(prep.talk(q)['code'] == 'stale')
        ask(enter('saturas', False))
    return rows


def main():
    p = argparse.ArgumentParser(description='Яркендар: совет и проверенное возвращение, только офлайн.')
    p.add_argument('--route', choices=('historian', 'threshold'), required=True)
    p.add_argument('--outcome', choices=('claim', 'observed', 'reload'), required=True)
    p.add_argument('--json', action='store_true')
    a = p.parse_args()
    rows = run(a.route, a.outcome)
    if a.json:
        print(json.dumps(rows, ensure_ascii=False))
    else:
        names = {'threshold': 'У прохода', 'saturas': 'Сатурас',
                 'myxir': 'Миксир', 'quarhodron': 'Куарходрон'}
        for r in rows:
            print(f"{names.get(r['actor'], r['actor'])}: {r['text']}")


if __name__ == '__main__':
    main()
