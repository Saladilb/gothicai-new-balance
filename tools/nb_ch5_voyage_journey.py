"""Interactive offline voyage fixture, not a New Balance command adapter."""
from dataclasses import dataclass

from nb_scene_slice import Scope
from nb_voyage_transition import CONDITIONS, SEATS, Voyage

TITLE = 'Глава 5: выбрать капитана и сверить готовность корабля'
ACTORS = {'voyage_' + k: s[0] for k, s in SEATS.items()}
ACTORS.update(voyage_brian='Брайан', voyage_pyrokar='Пирокар')
CHECKS = ('captain_present', 'crew_checked', 'ship_checked')

@dataclass(frozen=True)
class Choice:
    key: str
    label: str

def require(ok):
    if not ok:
        raise RuntimeError("voyage fixture rejected its own guarded action")

class VoyageJourney:
    def __init__(self):
        self.authority = object()
        self.host = Voyage(self.authority)
        require(self.host.load(1, 'ch5-player-fixture', authority=self.authority))
        self.serial = 0
        self.support, self.terms, self.agreed = set(), set(), set()
        self.captain = None
        self._go('girion')

    def _go(self, role):
        self.role, self.actor = role, 'voyage_' + role
        self.checks, self.receipt = set(), None
        self.serial += 1
        if role in SEATS:
            self.scope = self.host.observe(Scope(1, self.serial, self.serial, role),
                                           *SEATS[role][1:3], authority=self.authority)
            require(self.scope is not None)
            self.row = self.host.ask(self.scope)
        else:
            self.scope = None
            self.row = {'text': ('О смене на маяке нужно договориться отдельно.' if role == 'brian'
                                 else 'Заявление игрока не решает вопрос ухода Йоргена.'),
                        'native_verified': False}

    def options(self):
        if self.role == 'girion_irdorath':
            return []
        actions = []
        if self.role in ('brian','pyrokar'):
            key = 'jack' if self.role == 'brian' else 'jorgen'
            if key not in self.support:
                actions.append(('resolve', 'Отдельно отметить подтверждённое решение в учебной сцене'))
        if self.role in CONDITIONS:
            if self.role in self.support and self.role not in self.terms:
                actions.append(('confirm_terms', 'Сверить условие именно с этим кандидатом'))
            if self.role in self.terms and self.role not in self.agreed:
                actions.append(('consent', 'Отдельно предложить вести корабль и услышать согласие'))
            if self.role in self.agreed:
                if self.role != self.captain:
                    actions.append(('select', 'Выбрать этого капитана'))
                actions.append(('withdraw', 'Не включать этого кандидата в рейс'))
        if self.role == 'girion' and self.captain:
            labels = ('Проверить, что выбранный капитан у борта',
                      'Сверить команду', 'Осмотреть корабль')
            actions.extend((k, label) for k, label in zip(CHECKS, labels) if k not in self.checks)
            if self.receipt:
                actions.extend([('negative', 'Перепроверить: капитана сейчас нет у борта'),
                                ('arrival', 'Отдельно наблюдать уже состоявшееся прибытие (офлайн)')])
        actions.extend((k, label) for k,label in (
            ('jack','Пойти к Джеку на маяк'), ('brian','Уточнить условие у Брайана'),
            ('jorgen','Пойти к Йоргену'), ('pyrokar','Уточнить разрешение у Пирокара'),
            ('girion','Вернуться к Гириону на причал')) if k != self.role)
        return [Choice(*pair) for pair in actions]

    def choose(self, key):
        if key not in {o.key for o in self.options()}:
            return False
        if key in ('jack','brian','jorgen','pyrokar','girion'):
            self._go(key)
            return True
        auth = self.authority
        if key == 'resolve':
            who = 'jack' if self.role == 'brian' else 'jorgen'
            self.support.add(who)
            self.row['text'] = 'Условие подтверждено на месте в этом стенде. Кандидат ещё не соглашался вести корабль.'
            return True
        if key == 'confirm_terms':
            require(self.host.terms(self.scope, CONDITIONS[self.role], authority=auth))
            self.terms.add(self.role)
        elif key == 'consent':
            require(self.host.consent(self.scope, True, authority=auth))
            self.agreed.add(self.role)
        elif key == 'select':
            require(self.host.select(self.scope, True, authority=auth))
            self.captain = self.role
        elif key == 'withdraw':
            require(self.host.consent(self.scope, False, authority=auth))
            self.agreed.remove(self.role)
            if self.captain == self.role:
                self.captain = None
        elif key == 'arrival':
            require(self.host.arrival(self.scope, self.receipt, 'irdorath_ship', self.serial+1, authority=auth))
            self._go('girion_irdorath')
            return True
        else:
            if key == 'negative':
                self.checks.discard('captain_present')
            else:
                self.checks.add(key)
            self.receipt = self.host.witness_quay(self.scope, self.captain, authority=auth,
                                                 **{k:k in self.checks for k in CHECKS})
        self.row = self.host.ask(self.scope)
        return True

    def suspend(self):
        self._go(self.role)
