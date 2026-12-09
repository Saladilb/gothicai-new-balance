"""Private, read-only NPC dialogue plus synthetic, scope-bound scene receipts.

Aliases and gate rules are rehearsal fixtures, not canonical NB characters or quest data.
The trusted driver supplies all observations. No text can create an observation.
"""
from dataclasses import dataclass

FARM = ('fixture_farm', 'fixture_farm_steward')
ROAD = ('fixture_road', 'fixture_supply_carrier')
GATE = ('fixture_city_gate', 'fixture_gate_watch')
# Only the trusted driver moves a player through the rehearsed physical graph.
NEXT = {FARM: {ROAD}, ROAD: {FARM, GATE}, GATE: {ROAD}}
FARM_WORK = 'farm_work_seen'
ESCORT = 'escorted_to_gate'
SOURCE = {FARM_WORK: FARM, ESCORT: ROAD}
ROUTES = {'farm': FARM_WORK, 'escort': ESCORT}
WINDOW = 6


@dataclass(frozen=True)
class Scope:
    world: str
    branch: str
    player: str
    scene: str
    actor: str
    rev: int


@dataclass(frozen=True)
class Witness:
    scope: Scope
    kind: str
    at: int


@dataclass(frozen=True)
class Visit:
    # Private fixture ticket, distinct from an evidence claim.
    scope: Scope
    witness: Witness
    route: str


@dataclass(frozen=True)
class Turn:
    code: str
    line: str


class RoadNetwork:
    def __init__(self, *, world, branch, player, authority, start=FARM):
        if authority is None or start not in (FARM, ROAD) or not all(
                type(x) is str and 0 < len(x) <= 64 for x in (world, branch, player)):
            raise ValueError('invalid fixture setup')
        self.__authority = authority
        self.__scope = Scope(world, branch, player, *start, 1)
        self.__rev = 1
        self.__witness = {}
        self.__order = None
        self.__departed = None
        self.__spent = set()
        self.__admitted = False
        self.__admission = None

    @property
    def scope(self):
        return self.__scope

    @property
    def admitted(self):
        return self.__admitted

    def admission(self, authority):
        """Private record of actual fixture gate admission, not a proposal."""
        if authority is self.__authority:
            return self.__admission
        return None

    def __at(self, scope, authority):
        return authority is self.__authority and scope is self.scope

    def __fresh(self, serial):
        return type(serial) is int and self.__rev < serial < 2**31

    def visit(self, scope, place, serial, *, authority):
        if (not self.__at(scope, authority) or not self.__fresh(serial)
                or type(place) is not tuple or len(place) != 2 or any(type(x) is not str for x in place)
                or place not in NEXT[(scope.scene, scope.actor)]
                or self.__admitted):
            return False
        self.__departed = scope
        self.__scope = Scope(scope.world, scope.branch, scope.player, *place, serial)
        self.__rev = serial
        self.__order = None
        return True

    def observe(self, scope, kind, serial, *, authority):
        if (not self.__at(scope, authority) or not self.__fresh(serial)
                or type(kind) is not str or SOURCE.get(kind) != (scope.scene,scope.actor)
                or self.__admitted):
            return False
        prior = self.__witness.get(kind)
        if prior is not None and prior.scope is scope:
            return False
        self.__witness[kind] = Witness(scope, kind, serial)
        self.__spent.discard(kind)
        self.__rev = serial
        return True

    def __witness_for(self, route):
        w = self.__witness.get(ROUTES.get(route))
        if (w is None or w.kind in self.__spent or self.__rev - w.at > WINDOW
                or (w.scope.world, w.scope.branch, w.scope.player)
                    != (self.scope.world,self.scope.branch,self.scope.player)):
            return None
        # The carrier must have brought the player directly to this gate encounter.
        if route == 'escort' and self.__departed is not w.scope:
            return None
        return w

    def reply(self, scope, choice):
        """Returns a bounded in-world line only, never takes an action."""
        if scope is not self.scope:
            return Turn('unknown_speaker', 'Пока непонятно, кто перед тобой.')
        place = scope.scene, scope.actor
        if place == FARM:
            if self.__witness_for("farm") is not None:
                return Turn('farm_can_vouch','Работу я видел своими глазами. Если спросят у ворот, скажи, что помог на ферме.')
            return Turn('farm_offer_work','Могу дать работу на ферме. Если закончишь и я это увижу, смогу за тебя поручиться.')
        if place == ROAD:
            w = self.__witness.get(ESCORT)
            if w is not None and w.scope is scope and ESCORT not in self.__spent and self.__rev - w.at <= WINDOW:
                return Turn('carrier_witnessed','Ты дошёл со мной до ворот. Скажи часовому, что шёл вместе с обозом; он проверит.')
            return Turn('carrier_offer','Я веду обоз к городу. Можешь пойти с ним, но у ворот всё равно решает часовой.')
        if self.__admitted:
            return Turn('already_admitted','Я уже проверил тебя. Проходи.')
        if type(choice) is str and choice in ROUTES:
            w = self.__witness_for(choice)
            if w is None:
                return Turn('unverified','Подтверждения у меня нет. Вернись к тому, кто может поручиться, или действительно пройди с обозом.')
            return (Turn('check_farm','Работу на ферме подтвердили. Подожди, пока я закончу проверку.')
                    if choice == 'farm' else
                    Turn('check_escort','Возчик подтверждает, что ты дошёл с ним. Оставайся у обоза до конца проверки.'))
        return Turn('honest_options','Скажи, кто может поручиться, или подойди вместе с обозом. Без подтверждения не пропущу.')

    def reserve_check(self, scope, route, *, authority):
        if (not self.__at(scope,authority) or (scope.scene,scope.actor) != GATE
                or self.__order is not None or self.__admitted or type(route) is not str):
            return None
        w = self.__witness_for(route)
        if w is None:
            return None
        self.__order = Visit(scope,w,route)
        return self.__order

    def check_receipt(self, scope, order, serial, *, admitted, authority):
        if (not self.__at(scope,authority) or order is None or order is not self.__order
                or not self.__fresh(serial) or type(admitted) is not bool
                or self.__witness_for(order.route) is not order.witness):
            return Turn('unmatched_receipt','Вход не подтверждён.')
        self.__order = None
        self.__rev = serial
        # A matching, authenticated receipt has arrived even if its evidence is now too old.
        # Retire the ticket and record the time; otherwise an earlier serial can revive it.
        if serial - order.witness.at > WINDOW:
            return Turn('expired_receipt','Подтверждение уже устарело. Нужна другая свежая проверка.')
        self.__spent.add(order.witness.kind)
        if not admitted:
            return Turn('gate_declined','Не пропущу. Это подтверждение не даёт разрешения на вход.')
        self.__admitted = True
        self.__admission = (scope, order.route, serial)
        return Turn('gate_admitted','Проверку прошёл. Можешь войти.')
