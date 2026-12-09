"""Small Chapter 1 investigation, with explicit fixture-only identities.

Dialogue records which perspectives were actually heard, never world facts.
Observations/execution are private fixture inputs, not an engine or save adapter.
"""
from dataclasses import dataclass

MALETH = ('fixture_pen', 'fixture_maleth')
VINO = ('fixture_press', 'fixture_vino')
FENCE = ('fixture_fence', 'fixture_post')
FIELD = ('fixture_field', 'fixture_sheep')
EXIT = ('fixture_road_fork', 'fixture_road')
GUIDED_FORK = ('fixture_dry_fork', 'fixture_road')
NEXT = {
    MALETH: {VINO, FENCE, EXIT}, VINO: {MALETH, FENCE, EXIT},
    FENCE: {MALETH, VINO, FIELD, EXIT}, FIELD: {FENCE, EXIT},
    EXIT: {MALETH, VINO, FENCE, FIELD}, GUIDED_FORK: {EXIT},
}
SOURCES = {'gap': FENCE, 'intact': FENCE, 'sheep_seen': FIELD, 'pen_complete': MALETH}
ACTIONS = {'guide': FIELD, 'repair': FENCE}


@dataclass(frozen=True)
class Snapshot:
    world: str
    branch: str
    player: str
    incident: str
    position: tuple[str, str]
    rev: int


@dataclass(frozen=True)
class Ticket:
    snapshot: Snapshot
    action: str
    evidence_rev: int


@dataclass(frozen=True)
class Turn:
    cue: str
    line: str


@dataclass(frozen=True)
class Payoff:
    sheep_back: bool = False
    fence_fixed: bool = False
    # Fact-backed outcomes only. No loot, debt, rank or gate permission.
    maleth_can_guide_to_fork: bool = False
    vino_fence_shortcut_open: bool = False
    trusted_to_report: bool = True


class FarmIncident:
    def __init__(self, *, world, branch, player, incident, authority, start=MALETH):
        if (authority is None or start not in (MALETH,VINO,FENCE) or
                not all(type(v) is str and 0 < len(v) <= 64 for v in (world,branch,player,incident))):
            raise ValueError('invalid fixture setup')
        self.__authority = authority
        self.__s = Snapshot(world,branch,player,incident,start,1)
        self.__rev = 1
        self.__seen = {}
        self.__heard = set()
        self.__payoff = Payoff()
        self.__ticket = None
        self.__accused = False

    @property
    def snapshot(self):
        return self.__s

    @property
    def payoff(self):
        return self.__payoff

    def __fresh(self, s, serial, authority):
        return (authority is self.__authority and s is self.__s
                and type(serial) is int and self.__rev < serial < 2**31)

    def visit(self, s, place, serial, *, authority):
        if (not self.__fresh(s,serial,authority) or type(place) is not tuple
                or len(place) != 2 or any(type(x) is not str for x in place)
                or place not in self.destinations(s)):
            return False
        self.__s = Snapshot(s.world,s.branch,s.player,s.incident,place,serial)
        self.__rev = serial
        self.__ticket = None
        return True

    def destinations(self, s):
        if s is not self.__s:
            return frozenset()
        next_steps = set(NEXT[s.position])
        if s.position == MALETH and self.payoff.maleth_can_guide_to_fork:
            next_steps.add(GUIDED_FORK)
        if s.position == VINO and self.payoff.vino_fence_shortcut_open:
            next_steps.add(FIELD)
        return frozenset(next_steps)

    def talk(self, s):
        """Normal interaction with the actual fixture actor. No passphrase."""
        if s is not self.__s:
            return Turn('unknown','Собеседник не подтверждён.')
        if s.position == MALETH:
            self.__heard.add(MALETH)
            p=self.payoff
            if p.sheep_back:
                return Turn('fork_guide','Овца дома. Если нужен путь к развилке, покажу, где короче.')
            if not p.trusted_to_report:
                return Turn('report_not_relayed','Я пересчитал овец. Всё на месте. После того, что ты сказал про Вино, пересказывать твои обвинения не буду.')
            if 'pen_complete' in self.__seen:
                return Turn('pen_count','Я пересчитал овец. Все на месте; пропажу искать не нужно.')
            if 'sheep_seen' in self.__seen:
                return Turn('guide_sheep','Если это наша овца, веди её спокойно, не гони. Я встречу у загона.')
            return Turn('shepherd_partial','Утром одной не досчитался, но у столбов не был. Проверь загон и дальнюю сторону ограды.')
        if s.position == VINO:
            self.__heard.add(VINO)
            if self.payoff.fence_fixed:
                return Turn('fence_shortcut','Столб теперь держится. Можешь пользоваться проходом мимо ограды, там больше не развезёт.')
            if self.__gap():
                return Turn('repair_fence','Зазор у столба можно закрыть. Я слышал треск ночью, но кто там был, не видел.')
            return Turn('vineyard_partial','Ночью слышал треск со стороны ограды. Овец я не считал и никого там не видел.')
        if s.position == FENCE:
            if self.payoff.fence_fixed:
                return Turn('fixed','Столб закреплён, проход вдоль ограды свободен.')
            if self.__gap():
                return Turn('gap_seen','Нижняя жердь отошла от столба. По обломку не видно, кто или что её сдвинуло.')
            if 'intact' in self.__seen:
                return Turn('intact_seen','На этом участке жерди целы.')
            return Turn('inspect','Осмотри основание столба, прежде чем делать выводы.')
        if s.position == FIELD:
            return Turn('field','Отсюда можно проверить, есть ли овца за оградой.')
        return Turn('leave','Можно идти дальше: дело на ферме не обязательно для входа в город.')

    def __gap(self):
        return self.__seen.get('gap',0) > self.__seen.get('intact',0)

    def observe(self, s, kind, serial, *, authority):
        if (not self.__fresh(s,serial,authority) or type(kind) is not str
                or SOURCES.get(kind) != s.position
                or (kind in ('gap','intact') and self.payoff.fence_fixed)
                or (kind == 'sheep_seen' and (self.payoff.sheep_back or 'pen_complete' in self.__seen))):
            return False
        self.__seen[kind] = self.__rev = serial
        self.__ticket = None
        self.__weigh_charge()
        return True

    def witness_public_accusation(self, s, serial, *, authority):
        """Exact fixture event: a public accusation that Vino stole this sheep."""
        # Mere rumor, question, character theory, or claim in chat isn't this event.
        if (not self.__fresh(s,serial,authority) or s.position != MALETH
                or self.__accused or self.payoff.sheep_back):
            return False
        self.__accused = True
        self.__rev = serial
        self.__ticket = None
        self.__weigh_charge()
        return True

    def __weigh_charge(self):
        p = self.payoff
        # A first-hand all-present count must not turn a verified rescue into a lie.
        if self.__accused and 'pen_complete' in self.__seen and not p.sheep_back:
            self.__payoff = Payoff(p.sheep_back,p.fence_fixed,p.maleth_can_guide_to_fork,
                                   p.vino_fence_shortcut_open,trusted_to_report=False)

    def choices(self, s):
        if s is not self.__s:
            return ()
        if s.position == FIELD and MALETH in self.__heard and self.__gap() and 'sheep_seen' in self.__seen:
            if not self.payoff.sheep_back and 'pen_complete' not in self.__seen:
                return ('guide', 'leave')
        if s.position == FENCE and VINO in self.__heard and self.__gap() and not self.payoff.fence_fixed:
            return ('repair', 'leave')
        return ('leave',)

    def reserve(self, s, action, *, authority):
        if (authority is not self.__authority or s is not self.__s or self.__ticket is not None
                or type(action) is not str or ACTIONS.get(action) != s.position
                or action not in self.choices(s)):
            return None
        self.__ticket = Ticket(s,action,self.__rev)
        return self.__ticket

    def receipt(self, s, ticket, serial, *, outcome, authority):
        if (not self.__fresh(s,serial,authority) or ticket is None or ticket is not self.__ticket
                or ticket.evidence_rev != self.__rev or ticket.action not in self.choices(s)
                or outcome not in ('committed','blocked')):
            return Turn('unmatched','Результат не подтверждён.')
        self.__ticket = None
        self.__rev = serial
        if outcome == 'blocked':
            return Turn('try_again','Не вышло. Продолжить можно после новой попытки, состояние прежнее.')
        p=self.payoff
        if ticket.action == 'guide':
            self.__payoff = Payoff(True,p.fence_fixed,True,p.vino_fence_shortcut_open,p.trusted_to_report)
            return Turn('sheep_home','Овца снова в загоне; сама ограда от этого не починилась.')
        self.__payoff = Payoff(p.sheep_back,True,p.maleth_can_guide_to_fork,True,p.trusted_to_report)
        other = (' Овца уже в загоне.' if p.sheep_back else
                 ' Все овцы в загоне, пропажи нет.' if 'pen_complete' in self.__seen else
                 ' Починка сама по себе не возвращает овцу.')
        return Turn('fence_repaired','Столб закреплён, тропа вдоль ограды свободна.' + other)
