"""Offline player choices with isolated reversible checkpoints; never a game save."""
from dataclasses import dataclass
from nb_promise_reactions import PromiseBench, ROLES, OUTCOMES
from nb_scene_slice import Scope


@dataclass(frozen=True)
class Option:
    key: str
    label: str


def opt(key, label):
    return Option(key, label)


CONTRACTS = ('jack', 'nefarius')
PEER = {'jack': 'brian', 'nefarius': 'saturas'}
NAME = {'jack': 'Джек', 'brian': 'Брайан', 'nefarius': 'Нефариус', 'saturas': 'Сатурас'}
LABEL = {'jack': 'Маяк и порт: смена Джека', 'nefarius': 'Яркендар: фрагменты для Нефариуса'}


@dataclass(frozen=True)
class Observation:
    issuer: str
    observer: str
    outcome: str


class Run:
    """One chapter fixture; its transcript contains only accepted authored choices."""

    def __init__(self, contract):
        if contract not in CONTRACTS:
            raise ValueError('unknown contract')
        self.contract = self.actor = contract
        self.transcript = []
        self.status = 'none'
        self.pending = False
        self.carry = None
        self.observed = None
        self.local_note = None

    def branches(self):
        if self.actor == self.contract:
            if self.status == 'none':
                return [opt('accept', 'Я берусь за это'), opt('decline', 'Не давать обещания')]
            if self.status == 'declined':
                return [opt('reopen', 'Заново поднять вопрос, ничего не обещая')]
            if self.status != 'pending':
                return []
            items = [opt('visit', f'Пойти к собеседнику: {NAME[PEER[self.contract]]}')]
            if self.observed is not None:
                items.append(opt('report', 'Рассказать только то, что наблюдал'))
            if self.contract == 'nefarius' and self.carry is not None:
                items.append(opt('handoff', 'Передать фрагменты и увидеть, что их приняли'))
            items.append(opt('cancel', 'Сказать лично, что дальше не берусь'))
            return items

        items = [opt('return', f'Вернуться без разговора к заказчику: {NAME[self.contract]}')]
        if self.observed is not None or self.carry is not None:
            return items
        if not self.pending:
            label = ('Спросить, готов ли он добровольно сменить Джека'
                     if self.contract == 'jack' else 'Попросить проверить, есть ли подготовленный комплект')
            items.insert(0, opt('request', label))
        else:
            labels = (('Услышать добровольное согласие', 'Услышать, что Брайан отказался')
                      if self.contract == 'jack' else
                      ('Увидеть, что Сатурас передал комплект', 'Увидеть, что комплект недоступен'))
            items[0:0] = [opt('observe_ok', labels[0]), opt('observe_no', labels[1])]
        return items

    def choose(self, key):
        if type(key) is not str or key not in {o.key for o in self.branches()}:
            return False
        self.transcript.append(key)
        self.local_note = None
        if key in ('accept', 'decline', 'reopen', 'cancel'):
            self.status = dict(accept='pending', decline='declined', reopen='none', cancel='withdrawn')[key]
        elif key == 'visit':
            self.actor = PEER[self.contract]
        elif key == 'return':
            self.actor = self.contract
            self.pending = False
        elif key == 'request':
            self.pending = True
        elif key in ('observe_ok', 'observe_no'):
            self.pending = False
            if self.contract == 'nefarius' and key == 'observe_ok':
                self.carry = Observation(self.contract, self.actor, 'parts_seen_in_hand')
            else:
                self.observed = Observation(self.contract, self.actor, OUTCOMES[self.contract][key == 'observe_no'])
        elif key == 'handoff':
            if self.carry != Observation(self.contract, 'saturas', 'parts_seen_in_hand'):
                raise AssertionError('handoff without the same authored provenance')
            self.carry = None
            self.status = 'kept'
        elif key == 'report':
            if (self.observed.issuer, self.observed.observer) != (self.contract, PEER[self.contract]):
                raise AssertionError('unexpected provenance')
            if self.contract == 'nefarius':
                # Unavailable in one visit does not prove loss or close the agreement.
                self.observed = None
                self.local_note = 'Сейчас у Сатураса комплекта нет. Договор остаётся в силе: можно проверить снова или отказаться.'
            else:
                self.status = 'kept' if self.observed.outcome == OUTCOMES[self.contract][0] else 'not_fulfilled'
        return True

    def text(self):
        if self.actor != self.contract:
            if self.pending:
                return 'Ты задал вопрос, но ответа ещё нет.'
            if self.carry:
                return 'Фрагменты у тебя. Нефариус пока не видел передачи.'
            if self.observed:
                return 'Ответ услышан. Заказчик не узнает его, пока ты сам не расскажешь.'
            return 'Можно спросить лично или уйти, не делая вывода.'
        if self.local_note:
            return self.local_note
        if self.status == 'withdrawn':
            if self.carry:
                return 'Понял, больше не жду. Ни передачи фрагментов, ни начала ритуала не было.'
            return 'Понял, больше не жду. Это отмена договорённости, а не доказательство провала.'
        if self.status == 'not_fulfilled':
            return 'Брайан сам отказался. Ищи другого капитана; отплытие не подтверждено.'
        if self.status == 'kept' and self.contract == 'jack':
            return 'Согласие Брайана теперь известно Джеку. Можно обсудить капитана; отплытие не подтверждено.'
        if self.carry:
            return 'Я ещё не принял фрагменты. Наличие у тебя не означает передачу.'
        # Use the existing role's own authored response, not an omniscient network.
        authority = object()
        host = PromiseBench(authority)
        assert host.load(1, authority=authority)
        chapter, zone = ROLES[self.contract][:2]
        scene = host.observe(Scope(1,1,1,self.contract), zone, chapter, authority=authority)
        if self.status != 'none':
            assert host.choice(scene, self.status != 'declined', authority=authority)
        if self.status == 'kept':
            scene = host.observe(Scope(1,2,2,self.contract), zone, chapter, authority=authority)
            assert host.record(scene, OUTCOMES[self.contract][0], authority=authority)
        return host.ask(scene)['text']

    def checkpoint(self):
        trace = tuple(self.transcript)
        # A question with no observed answer is not durable. It cannot be resolved after load.
        if self.pending:
            assert trace[-1] == 'request'
            trace = trace[:-1]
        return (self.contract, trace)

    @classmethod
    def resume(cls, contract, checkpoint):
        if type(checkpoint) is not tuple or len(checkpoint) != 2 or checkpoint[0] != contract:
            raise ValueError('checkpoint belongs to another contract')
        trace = checkpoint[1]
        if type(trace) is not tuple:
            raise ValueError('invalid checkpoint')
        run = cls(contract)
        for key in trace:
            if not run.choose(key):
                raise ValueError('invalid choice at checkpoint')
        if run.pending:
            raise ValueError('unresolved requests are not checkpointed')
        return run


class Workbench:
    def __init__(self):
        self.runs = {c: Run(c) for c in CONTRACTS}
        self.saves = {}
        self.active = None

    def options(self):
        if self.active is None:
            return tuple(opt(c, LABEL[c]) for c in CONTRACTS)
        run = self.runs[self.active]
        result = list(run.branches())
        result.extend((opt('save_a', 'Поставить контрольную точку А'),
                       opt('save_b', 'Поставить контрольную точку Б')))
        for key, label in (('a','А'), ('b','Б')):
            if (self.active, key) in self.saves:
                result.append(opt('load_'+key, f'Загрузить контрольную точку {label} этой истории'))
        result.append(opt('home', 'Выйти в меню историй без передачи знаний'))
        return tuple(result)

    def message(self):
        if self.active is None:
            return 'Две независимые истории. Контрольные точки существуют только в этом запуске; игра и сохранения не меняются.'
        run = self.runs[self.active]
        return f'{NAME[run.actor]}: {run.text()}'

    def choose(self, key):
        if type(key) is not str or key not in {o.key for o in self.options()}:
            return False
        if self.active is None:
            self.active = key
            return True
        run = self.runs[self.active]
        if key.startswith('save_'):
            self.saves[self.active, key[-1]] = run.checkpoint()
        elif key.startswith('load_'):
            self.runs[self.active] = Run.resume(self.active, self.saves[self.active, key[-1]])
        elif key == 'home':
            self.runs[self.active] = Run.resume(self.active, run.checkpoint())
            self.active = None
        else:
            return run.choose(key)
        return True


def play():
    bench = Workbench()
    while True:
        print('\n' + bench.message())
        choices = bench.options()
        for i, option in enumerate(choices, 1):
            print(f'{i}. {option.label}')
        try:
            raw = input('Номер варианта, q — выйти: ').strip()
        except EOFError:
            break
        if raw == 'q':
            break
        numbers = {str(i): opt.key for i,opt in enumerate(choices,1)}
        if raw not in numbers or not bench.choose(numbers[raw]):
            print('Этот ход сейчас недоступен.')


if __name__ == '__main__':
    play()
