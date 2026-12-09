"""Offline chapter-one rehearsal: choose a useful job without becoming a novice."""
import argparse
from dataclasses import dataclass
import json


SEATS = {'parlan': 'monastery_inner', 'gorax': 'monastery_store', 'neoras': 'monastery_lab'}
JOBS = {'store': ('gorax', 'stock_checked', 'stock_note'),
        'lab': ('neoras', 'labels_checked', 'label_note')}
ROUTES = ('supplies', 'labels', 'switch', 'decline', 'kept_private', 'reload')


@dataclass(frozen=True)
class Visit:
    epoch: int
    serial: int
    actor: str
    place: str
    chapter: int = 1


class WorkChoice:
    """Synthetic observer drives facts; choices only express player intent."""
    def __init__(self, observer):
        if observer is None:
            raise ValueError('observer required')
        self.observer = observer
        self.epoch = 0
        self.visit = None

    def load(self, epoch, *, observer):
        if observer is not self.observer or type(epoch) is not int or not self.epoch < epoch:
            return False
        self.epoch, self.serial, self.visit = epoch, 0, None
        self.job = self.receipt = self.forwarded = None
        self.inspected = False
        return True

    def observe(self, visit, *, observer):
        if (observer is not self.observer or type(visit) is not Visit
                or not self.epoch or type(visit.epoch) is not int or visit.epoch != self.epoch
                or type(visit.serial) is not int or visit.serial <= self.serial
                or type(visit.chapter) is not int or visit.chapter != 1
                or type(visit.actor) is not str or type(visit.place) is not str
                or visit.actor not in SEATS or SEATS[visit.actor] != visit.place):
            return False
        self.visit, self.serial = visit, visit.serial
        return True

    def event(self, visit, event, *, observer):
        if (observer is not self.observer or visit is None or visit is not self.visit
                or self.job is None or type(event) is not str):
            return False
        owner, check, receipt = JOBS[self.job]
        if visit.actor == owner and event == check and not self.inspected:
            self.inspected = True
            return True
        if visit.actor == owner and event == receipt and self.inspected and self.receipt is None:
            self.receipt = receipt
            return True
        if (visit.actor == 'parlan' and event == 'read_' + receipt
                and self.receipt == receipt and self.forwarded is None):
            self.forwarded = self.job
            return True
        return False

    def talk(self, visit, choice='ask', *, player_words=''):
        def tell(code, text, *options):
            return dict(actor=visit.actor if type(visit) is Visit else None, code=code, text=text,
                        options=options, native_verified=False, world_changed=False,
                        payment_granted=False, novice_joined=False)
        if visit is None or visit is not self.visit:
            return tell('outside', 'Сейчас этой беседы нет.')
        if type(choice) is not str:
            return tell('unknown_choice', 'Такого ответа сейчас нет.')
        if visit.actor == 'parlan':
            if self.forwarded == 'store':
                return tell('supply_followup', 'Горакс подтвердил сверку. Спроси у него, как отличать нехватку от ошибки в списке.')
            if self.forwarded == 'lab':
                return tell('alchemy_followup', 'Неорас подтвердил сверку. У него можешь узнать, почему нельзя судить о склянке по цвету.')
            if choice == 'decline' and self.receipt is None:
                self.job, self.inspected = None, False
                return tell('declined', 'Хорошо, не стану ждать. Это не обет и не отказ от вступления.', 'store', 'lab')
            if self.receipt is None and choice in JOBS:
                if self.job != choice:
                    self.job, self.inspected = choice, False
                return tell('store_selected' if choice == 'store' else 'lab_selected',
                            'Зайди к Гораксу и сверяй список у него.' if choice == 'store' else
                            'Подойди к Неорасу. Он покажет, какие ярлыки нужно сверить.',
                            'lab' if choice == 'store' else 'store', 'decline')
            if self.receipt is not None:
                return tell('needs_seen_note', 'С твоих слов работа сделана. Я смогу ответить, когда увижу записку.')
            if self.job is not None:
                return tell('work_pending', 'Ты уже выбрал. Если передумал, скажи сейчас.', 'store', 'lab', 'decline')
            return tell('choose', 'Можешь помочь у склада или в лаборатории. В послушники этим не вступаешь.',
                        'store', 'lab', 'decline')
        kind = 'store' if visit.actor == 'gorax' else 'lab'
        if self.job != kind:
            return tell('unassigned', 'Поговори сперва с Парланом. Не хочу, чтобы двое взялись за одну сверку.')
        if choice == 'ask_method' and self.forwarded == kind:
            if kind == 'store':
                return tell('supply_method', 'Сначала пересчитай одну полку при мне. Если не сходится только её строка, ищи ошибку записи; если ящика нет и на соседней полке, проверим, кто его принял.')
            return tell('label_method', 'Цвет меняется, а две разные настойки бывают похожи. При одинаковых ярлыках отложи обе в сторону и сверяй происхождение по записям. Не пробуй на вкус.')
        if self.receipt:
            return tell('note_ready', 'Записку я сделал. Хочешь, покажи её Парлану; мне пересказ не нужен.')
        if self.inspected:
            return tell('checked_no_note', 'Сверку вижу. Подожди: нужно записать результат, не пересказывай за меня.')
        if kind == 'store':
            return tell('supplies_intake', 'Считаем закрытые ящики, а не мешки внутри. Если список не сходится, позови меня.')
        return tell('labels_intake', 'Проверь, нет ли двух одинаковых подписей. Ничего не открывай и не переставляй.')


def demo(path):
    auth = object()
    model = WorkChoice(auth)
    epoch, serial = 1, 0
    assert model.load(epoch, observer=auth)

    def go(npc):
        nonlocal serial
        serial += 1
        visit = Visit(epoch, serial, npc, SEATS[npc])
        assert model.observe(visit, observer=auth)
        return visit

    p = go('parlan')
    yield model.talk(p)
    job = 'lab' if path == 'labels' else 'store'
    yield model.talk(p, job)
    if path == 'decline':
        yield model.talk(p, 'decline')
        yield model.talk(go('gorax'))
        yield model.talk(go('parlan'))
        return
    if path == 'switch':
        g = go('gorax')
        yield model.talk(g)
        assert model.event(g, 'stock_checked', observer=auth)
        yield model.talk(g)
        job = 'lab'
        yield model.talk(go('parlan'), job)
        yield model.talk(go('gorax'))
    owner, check, receipt = JOBS[job]
    visit = go(owner)
    yield model.talk(visit)
    assert model.event(visit, check, observer=auth)
    yield model.talk(visit, player_words='Уже всё подтвердили, дай награду')
    assert model.event(visit, receipt, observer=auth)
    yield model.talk(visit)
    if path == 'reload':
        epoch, serial = 2, 0
        assert model.load(epoch, observer=auth)
    p = go('parlan')
    yield model.talk(p, player_words='Записку я уже отдал.')
    if path not in ('kept_private', 'reload'):
        assert model.event(p, 'read_' + receipt, observer=auth)
        yield model.talk(p)
        yield model.talk(go(owner), 'ask_method')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--path', choices=ROUTES, required=True)
    args = parser.parse_args()
    for row in demo(args.path):
        print(json.dumps(row, ensure_ascii=False))


if __name__ == '__main__':
    main()
