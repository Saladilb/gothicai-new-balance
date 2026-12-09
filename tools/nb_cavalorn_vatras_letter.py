"""Private first-chapter courier fixture; not a mod flag, dialogue matcher or live NPC ID."""
from dataclasses import dataclass

from nb_ch1_road_network import RoadNetwork

CAV = ('fixture_road_camp', 'fixture_cavalorn')
PATH = ('fixture_path', 'fixture_waymark')
VAT = ('fixture_city_square', 'fixture_vatras')
CITY_HELP = ('fixture_city_helper', 'fixture_road_aide')
NEXT = {CAV: {PATH}, PATH: {CAV, VAT}, VAT: {PATH}, CITY_HELP: {VAT}}
WINDOW = 9    # bounded fixture events; not a real wall clock


@dataclass(frozen=True)
class Snapshot:
    world: str
    branch: str
    player: str
    place: tuple[str, str]
    rev: int


@dataclass(frozen=True)
class Offer:
    anchor: Snapshot
    context: str
    terms: str = "Передай письмо лично Ватрасу, не распечатывая. Если опоздаешь, лучше уточнить у меня."


@dataclass(frozen=True)
class Letter:
    origin: str
    recipient: str
    sent: int
    due: int
    issue: int


@dataclass(frozen=True)
class MoveTicket:
    anchor: Snapshot
    action: str
    at: int
    letter: Letter | None


@dataclass(frozen=True)
class Turn:
    cue: str
    line: str


@dataclass(frozen=True)
class Outcome:
    archive: int = 0
    received: int = 0
    road_help_open: bool = False
    requires_physical_handoff: bool = False


class Courier:
    def __init__(self, *, road, authority):
        if type(road) is not RoadNetwork or authority is None:
            raise ValueError('fixture authority or road network missing')
        self.__road, self.__authority = road, authority
        s = road.scope
        self.__snapshot = Snapshot(s.world,s.branch,s.player,CAV,1)
        self.__rev = 1
        self.__offer = None
        self.__accepted = False
        self.__letter = None
        self.__ticket = None
        self.__issue = 0
        self.__waymark = None
        self.__address = Outcome()

    @property
    def snapshot(self):
        return self.__snapshot

    @property
    def outcome(self):
        return self.__address

    def __live(self,s,a):
        return s is self.snapshot and a is self.__authority

    def __fresh(self,s,serial,a):
        return self.__live(s,a) and type(serial) is int and self.__rev < serial < 2**31

    def __late(self):
        return self.__letter is not None and self.__rev > self.__letter.due

    def __admission(self,s):
        proof=self.__road.admission(self.__authority)
        return (proof if proof is not None
                and (proof[0].world,proof[0].branch,proof[0].player) == (s.world,s.branch,s.player)
                else None)

    def city_access(self, authority):
        """Current fixture square after a genuine gate receipt; no data from chat."""
        s = self.snapshot
        proof = self.__admission(s) if self.__live(s,authority) and s.place == VAT else None
        if proof is not None:
            firsthand = self.__waymark if self.outcome.road_help_open else None
            return (s, proof, firsthand)
        return None

    def visit(self,s,place,serial,*,authority):
        if (not self.__fresh(s,serial,authority) or type(place) is not tuple
                or len(place) != 2 or any(type(x) is not str for x in place)):
            return False
        destinations=set(NEXT[s.place])
        if s.place == VAT and self.outcome.road_help_open:
            destinations.add(CITY_HELP)
        admission=self.__admission(s)
        if (place not in destinations or (place == VAT and (admission is None or admission[2] >= serial))):
            return False
        self.__rev = serial
        self.__snapshot = Snapshot(s.world,s.branch,s.player,place,serial)
        self.__offer = None
        # A spoken agreement can be made anew; never counts as carrying the document.
        self.__accepted = False
        self.__ticket = None
        return True

    def observe_waymark(self,s,serial,*,authority):
        """Firsthand fixture sighting of the fallen sign, not an NPC retelling."""
        if not self.__fresh(s,serial,authority) or s.place != PATH:
            return False
        self.__waymark = self.__rev = serial
        self.__ticket = None
        return True

    def talk(self,s):
        if s is not self.snapshot:
            return Turn('unknown','Собеседник не подтверждён.')
        if s.place == CAV:
            if self.outcome.received or self.outcome.archive:
                return Turn('done','Ватрас получил письмо. Второе не понадобится.')
            if self.__letter:
                return (Turn('update_if_late','Если срок вышел, принеси старое письмо. Сверю, что ещё важно сообщить.')
                        if self.__late() else Turn('carrying','Письмо у тебя. Передай его Ватрасу нераспечатанным.'))
            if self.__accepted:
                return Turn('pending_handoff','Договорились. Возьми письмо, прежде чем пойдёшь к городу.')
            if self.__waymark is not None:
                return Turn('compare_road','Ты сам видел упавший указатель. У меня другие дорожные сведения; их нужно донести Ватрасу.')
            return Turn('volunteer','Идёшь в город? Если тебе по пути, могу попросить об одном деле для Ватраса.')
        if s.place == PATH:
            return Turn('inspect','Проверь, что стало с указателем у дороги.')
        if s.place == CITY_HELP:
            return Turn('aid','Ватрас прислал меня к указателю. Покажи, что именно ты видел.')
        if self.outcome.received or self.outcome.archive:
            return (Turn('help','Письмо и твоё наблюдение приняты. Помощник ждёт у выхода; покажешь ему дорогу.')
                    if self.outcome.road_help_open else Turn('filed','Письмо на месте. Больше от тебя ничего не требуется.'))
        if self.outcome.requires_physical_handoff:
            return Turn('verify_here','Сначала увижу письмо у себя в руках. Устное «уже передал» не закроет просьбу.')
        if self.__letter is None:
            return Turn('no_letter','Если поручения не брал, просто скажи, что наблюдал сам.')
        if self.__late():
            return Turn('late_options','Срок вышел. Могу принять письмо в архив или можешь вернуть его Кавалорну на уточнение.')
        return Turn('deliver','Покажи запечатанное письмо. Если видел что-то на дороге сам, скажи отдельно.')

    def discuss_terms(self,s):
        if (s is not self.snapshot or s.place != CAV or self.__letter is not None
                or self.__accepted or self.outcome.received or self.outcome.archive):
            return None
        if self.__offer is None:
            self.__offer = Offer(s, 'firsthand_waymark' if self.__waymark is not None else 'voluntary_errand')
        return self.__offer

    def accept(self,s,offer,*,agree):
        # Separate explicit selection; callback receives the actual presented offer.
        if (s is not self.snapshot or offer is None or offer is not self.__offer
                or offer.anchor is not s or type(agree) is not bool):
            return False
        self.__offer = None
        self.__accepted = agree
        return agree

    def report_waymark(self,s):
        if s is not self.snapshot or s.place != VAT:
            return Turn('not_here','Не здесь.')
        if self.__waymark is None:
            return Turn('withhold','Указатель я сам не видел, поэтому не стану о нём утверждать.')
        return Turn('firsthand','По дороге своими глазами видел упавший указатель.')
        # No origin of journey, source of road knowledge other than direct sight,
        # or third-party secret can be expressed by the fixture output.

    def input_choices(self,s):
        if s is not self.snapshot:
            return ()
        if s.place == CAV and self.__accepted and self.__letter is None:
            return ('take_sealed',)
        if s.place == CAV and self.__late():
            return ('refresh',)
        if s.place == VAT and self.__letter is not None and self.__admission(s):
            if self.__late():
                return ('file_late',)
            return ('deliver', 'deliver_plus_waymark') if self.__waymark is not None else ('deliver',)
        return ()

    def reserve(self,s,action,*,authority):
        if (not self.__live(s,authority) or self.__ticket is not None or type(action) is not str
                or action not in self.input_choices(s)):
            return None
        self.__ticket = MoveTicket(s,action,self.__rev,self.__letter)
        return self.__ticket

    def receipt(self,s,ticket,serial,*,outcome,authority):
        if (not self.__fresh(s,serial,authority) or ticket is None or ticket is not self.__ticket
                or ticket.anchor is not s or ticket.at != self.__rev or ticket.letter is not self.__letter
                or ticket.action not in self.input_choices(s) or type(outcome) is not str
                or outcome not in ('committed','blocked')):
            return Turn('unmatched','Передача не подтверждена.')
        self.__ticket = None
        self.__rev = serial
        if (ticket.action in ('deliver','deliver_plus_waymark') and serial > ticket.letter.due):
            return Turn('expired','Срок вышел до передачи. Письмо всё ещё у тебя.')
        if outcome != 'committed':
            return Turn('blocked','Письмо не передано. Состояние не изменилось.')
        if ticket.action in ('take_sealed','refresh'):
            self.__issue += 1
            self.__letter = Letter('fixture_cavalorn','fixture_vatras',serial,serial+WINDOW,self.__issue)
            self.__accepted = False
            return Turn('in_custody','Теперь у тебя запечатанное письмо для Ватраса.')
        self.__letter = None
        if ticket.action == 'file_late':
            self.__address = Outcome(archive=1)
            return Turn('archived','Ватрас принял просроченное письмо в архив. Выезда по нему не будет.')
        help_open = ticket.action == 'deliver_plus_waymark'
        self.__address = Outcome(received=1,road_help_open=help_open)
        return (Turn('help_open','Письмо передано. Ватрас направит помощника к указателю.')
                if help_open else Turn('delivered','Письмо передано, поручение выполнено.'))

    def witness_false_delivery_claim(self,s,serial,*,vatras_heard,player_still_carries,authority):
        """Narrow current-address reaction to corroborated false completion, never gossip."""
        if (not self.__fresh(s,serial,authority) or s.place != VAT or self.__letter is None
                or not self.__admission(s) or vatras_heard is not True or player_still_carries is not True
                or self.outcome.requires_physical_handoff):
            return False
        self.__rev = serial
        self.__ticket = None
        self.__address = Outcome(requires_physical_handoff=True)
        return True
