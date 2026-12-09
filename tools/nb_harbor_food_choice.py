"""One fish in chapter two: choose Edda's kitchen or an unrelated tavern question."""
import argparse
import json

from nb_baltram_trade_choice import TradeConversation
from nb_ordinary_aid import OrdinaryAid
from nb_ordinary_aid import AIDS
from nb_scene_slice import Scope

FLAGS = dict(native_verified=False, game_actions=False, quest_progress_changed=False, live_purchase=False)
PATHS = ('cook', 'tavern', 'come_back', 'no_fish', 'retry')
EDDA = AIDS['edda']


class HarborFood:
    """Synthetic single-bag overlay. The player cannot record fixture observations."""

    def __init__(self, observer, *, fish_seen):
        if observer is None or type(fish_seen) is not bool:
            raise ValueError('explicit fixture scope required')
        self._observer = observer
        self._aid = OrdinaryAid(observer)
        self._tavern = TradeConversation(observer)
        self._aid.load(1, 'harbor-bag', authority=observer)
        self._tavern.load(1, observer=observer)
        self._fish, self._soup = int(fish_seen), 0
        self._turn = self._pending = None
        self._serial = 0

    def bag(self):
        return {'fish': self._fish, 'fish_soup': self._soup}

    def visit(self, actor):
        if actor not in ('edda', 'coragon'):
            raise ValueError('not a harbor food service')
        self._pending = None
        self._serial += 1
        self._turn = Scope(1, self._serial, self._serial, actor)
        if actor == 'edda':
            need(self._aid.observe(self._turn, EDDA.zone, authority=self._observer))
            if self._fish:
                need(self._aid.status(self._turn, authority=self._observer, event=EDDA.condition))
        else:
            # Close the previous Edda turn at both the composite and the inherited host.
            need(self._aid.observe(self._turn, 'khorinis_tavern', authority=self._observer) is None)
            need(self._tavern.observe(self._turn, 'khorinis_tavern', 2, observer=self._observer))
        return self._turn

    def inspect(self):
        if self._turn is None:
            return dict(FLAGS, text=None, result='no_scene', bag=self.bag(), next=[])
        if self._turn.actor == 'edda':
            row = self._aid.ask(self._turn)
            following = {
                'check_condition': ['ask_tavern'],
                'offer_possible': ['choose_cooking', 'ask_tavern'],
                'await_receipt': ['wait_for_receipt', 'ask_tavern'],
                'receipt_already_recorded': ['ask_tavern'],
            }[row['result']]
        else:
            row = self._tavern.talk(self._turn)
            following = ['ask_food', 'return_to_edda']
        return dict(row | FLAGS, bag=self.bag(), next=following)

    def choose_cooking(self, turn):
        if turn is None or turn is not self._turn or turn.actor != 'edda' or not self._fish:
            return None
        self._pending = self._aid.choose(turn, True, authority=self._observer)
        return self._pending

    def ask_tavern(self, turn):
        if turn is None or turn is not self._turn or turn.actor != 'coragon':
            return dict(FLAGS, result='wrong_scene', text=None, bag=self.bag(), next=[])
        row = self._tavern.talk(turn, 'ask_food')
        return dict(row | FLAGS, result=row['code'], bag=self.bag(), next=['return_to_edda'])

    def receipt(self, turn, grant, *, outgoing, incoming, observer):
        if (observer is not self._observer or turn is None or turn is not self._turn
                or turn.actor != 'edda' or grant is None or grant is not self._pending or not self._fish):
            return False
        if not self._aid.receipt(turn, grant, outgoing=outgoing, incoming=incoming, authority=observer):
            return False
        self._fish -= 1
        self._soup += 1
        self._pending = None
        return True


def need(ok):
    if not ok:
        raise RuntimeError('invalid fixture trace')


def play(path):
    if path not in PATHS:
        raise ValueError('unknown fixture path')
    obs = object()
    bench = HarborFood(obs, fish_seen=path != 'no_fish')
    t = bench.visit('edda')
    rows = [bench.inspect()]
    token = bench.choose_cooking(t) if path in ('cook', 'come_back', 'retry') else None
    if token is not None:
        rows.append(bench.inspect())
    if path in ('tavern', 'come_back', 'no_fish'):
        tavern = bench.visit('coragon')
        rows.append(bench.ask_tavern(tavern))
        if path != 'come_back':
            return rows
        need(not bench.receipt(t, token, outgoing=EDDA.costs, incoming=EDDA.yields, observer=obs))
        rows.append(dict(FLAGS, result='old_receipt_refused', text='Старое предложение закрыто; рыба на месте.',
                         bag=bench.bag(), next=['return_to_edda']))
        t = bench.visit('edda')
        rows.append(bench.inspect())
        token = bench.choose_cooking(t)
        rows.append(bench.inspect())
    if path == 'retry':
        need(not bench.receipt(t, token, outgoing=(), incoming=EDDA.yields, observer=obs))
        rows.append(dict(FLAGS, result='incomplete_receipt_refused', text='Не подтверждены обе стороны передачи.',
                         bag=bench.bag(), next=['wait_for_receipt', 'ask_tavern']))
    need(bench.receipt(t, token, outgoing=EDDA.costs, incoming=EDDA.yields, observer=obs))
    rows.append(bench.inspect())
    return rows


def main(argv=None):
    cli = argparse.ArgumentParser(description='Эдда и Корагон, независимые услуги в одном синтетическом снимке.')
    cli.add_argument('--path', choices=PATHS, required=True)
    cli.add_argument('--json', action='store_true')
    ns = cli.parse_args(argv)
    rows = play(ns.path)
    if ns.json:
        print(json.dumps(rows, ensure_ascii=False))
        return
    print('Хоринис, глава 2. Сумка и наблюдения только на офлайн стенде.')
    for row in rows:
        bag = row['bag']
        actor = {'coragon': 'Корагон', 'edda': 'Эдда'}.get(row.get('actor'), row.get('actor', 'Стенд'))
        print(f"{actor}: {row['text']} [рыба: {bag['fish']}; суп: {bag['fish_soup']}]")
    print('Игра, покупка и цены не проверялись.')


if __name__ == '__main__':
    main()
