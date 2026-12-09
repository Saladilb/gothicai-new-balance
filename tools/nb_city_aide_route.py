"""Private simulated city routes; no actual NB map, entity, game save, or execution."""
from dataclasses import dataclass, replace

from nb_cavalorn_vatras_letter import Courier

SQUARE = ('fixture_square', 'fixture_resident')
MARKET = ('fixture_market', 'fixture_merchant')
QUAY = ('fixture_quay', 'fixture_quay_watch')
AIDE = ('fixture_aide_post', 'fixture_vatras_aide')
MARKER = ('fixture_service_turn', 'fixture_waymark_site')
NEXT = {SQUARE: (MARKET,),MARKET: (SQUARE,QUAY),QUAY: (MARKET,),
        AIDE: (SQUARE,MARKER),MARKER: (AIDE,)}
FRESH_TICKS=5


@dataclass(frozen=True)
class Cursor:
    place: tuple[str,str]
    world: str
    branch: str
    player: str
    epoch: int
    serial: int


@dataclass(frozen=True)
class Order:
    cursor: Cursor
    observed: int


@dataclass(frozen=True)
class Checkpoint:
    # Private object; cannot be reconstructed from a user-facing projection.
    crossing_clear: bool
    took_action: bool


@dataclass(frozen=True)
class Reply:
    code: str
    line: str


class CityAide:
    def __init__(self, *, courier, authority):
        stamp = courier.city_access(authority) if type(courier) is Courier and authority is not None else None
        if stamp is None:
            raise ValueError('the accepted square and gate receipt are required')
        square, _, firsthand = stamp
        self.__courier, self.__stamp, self.__auth = courier, stamp, authority
        self.__firsthand = firsthand
        self.__cursor = Cursor(SQUARE,square.world,square.branch,square.player,1,square.rev)
        self.__serial = square.rev
        self.__clear = self.__fixed = False
        self.__seen = self.__guide = self.__order = None
        self.__checkpoint = None

    @property
    def cursor(self):
        return self.__cursor

    def __active(self,c):
        # If the outer courier has left the square or was rebound, stop this fixture chapter.
        stamp = self.__courier.city_access(self.__auth)
        return (c is self.cursor and stamp is not None
                and stamp[0] is self.__stamp[0] and stamp[1] is self.__stamp[1])

    def __fresh(self,c,serial,authority):
        return (authority is self.__auth and self.__active(c) and type(serial) is int
                and self.__serial < serial < 2**31)

    def options(self,c):
        if not self.__active(c):
            return ()
        regular = NEXT[c.place]
        if c.place == SQUARE and self.__firsthand is not None:
            return regular + (AIDE,)
        # State changes the graph only if current aid has corroborated the opening/reset state.
        if c.place == AIDE and self.__guide is None:
            return (SQUARE,)
        if (c.place == MARKER and self.__clear and self.__guide is not None
                and (self.__fixed or self.__seen is not None)):
            return regular + (QUAY,)
        return regular

    def travel(self,c,to,serial,*,authority):
        if (not self.__fresh(c,serial,authority) or type(to) is not tuple
                or len(to) != 2 or any(type(x) is not str for x in to)
                or to not in self.options(c) or ((c.place,to) in ((AIDE,MARKER),(MARKER,QUAY))
                and (self.__guide is None or serial-self.__guide>FRESH_TICKS))):
            return False
        if not (c.place == AIDE and to == MARKER):
            self.__guide = None
        self.__cursor = replace(c,place=to,serial=serial)
        self.__serial = serial
        self.__seen = self.__order = None
        return True

    def confirm_aide(self,c,serial,*,authority):
        """Driver personally observed the correct aide at the bound scene, not a quotation."""
        if (not self.__fresh(c,serial,authority) or c.place != AIDE or self.__firsthand is None):
            return False
        self.__serial = self.__guide = serial
        return True

    def observe_marker(self,c,serial,*,source,fallen,authority):
        if (not self.__fresh(c,serial,authority) or c.place != MARKER
                or self.__guide is None or serial-self.__guide>FRESH_TICKS
                or source != 'firsthand' or type(source) is not str
                or type(fallen) is not bool):
            return False
        self.__serial = serial
        self.__seen = (serial,fallen)
        self.__clear = not fallen
        self.__order = None
        return True

    def talk(self,c):
        if not self.__active(c):
            return Reply('stale','Сцена больше не подтверждена.')
        if c.place == AIDE:
            return (Reply('follow','Пойдём к повороту и посмотрим, что там теперь.')
                    if self.__guide is not None else Reply('need_aide','Дождись помощника у выхода. Слуха о дороге недостаточно.'))
        if c.place == MARKER:
            if self.__clear and (self.__fixed or self.__seen is not None):
                return Reply('clear','Теперь проход свободен. По нему можно срезать путь к пристани.')
            return (Reply('needs_lift','Указатель упал поперёк прохода. Его можно поднять вдвоём.')
                    if self.__seen is not None else Reply('inspect','Проверь, что стало с указателем.'))
        if c.place == QUAY:
            return Reply('reached_quay','Пристань. Отсюда можно вернуться через рынок.')
        return Reply('regular','К пристани можно пройти через рынок.')

    def reserve_lift(self,c,*,authority):
        if (authority is not self.__auth or not self.__active(c) or c.place != MARKER
                or self.__order is not None or not self.__seen or self.__seen[1] is not True
                or self.__guide is None or self.__serial-self.__guide>FRESH_TICKS):
            return None
        self.__order = Order(c,self.__seen[0])
        return self.__order

    def lift_receipt(self,c,ticket,serial,*,status,authority):
        if (not self.__fresh(c,serial,authority) or ticket is None or ticket is not self.__order
                or ticket.cursor is not c or self.__seen != (ticket.observed,True)
                or self.__guide is None or type(status) is not str
                or status not in ('blocked','committed')):
            return Reply('unmatched','Поднять указатель не удалось подтвердить.')
        self.__serial = serial
        self.__order = None
        if serial-self.__guide>FRESH_TICKS:
            return Reply('expired','Помощник больше не рядом. Вернись к нему и проверь место заново.')
        if status == 'blocked':
            return Reply('blocked','Указатель не сдвинулся; дорога ещё закрыта.')
        self.__clear = self.__fixed = True
        self.__seen = (serial,False)
        return Reply('lifted','Вы подняли указатель. Поворот к пристани открыт.')

    def checkpoint(self,c,*,authority):
        if authority is not self.__auth or not self.__active(c):
            return None
        self.__checkpoint=Checkpoint(self.__clear,self.__fixed)
        return self.__checkpoint

    def rollback(self,c,checkpoint,serial,*,authority):
        if (not self.__fresh(c,serial,authority) or checkpoint is None
                or checkpoint is not self.__checkpoint):
            return False
        self.__checkpoint = self.__seen = self.__guide = self.__order = None
        self.__cursor = replace(c,place=SQUARE,serial=serial,epoch=c.epoch+1)
        self.__serial = serial
        # Exact checkpoint restores the synthetic effect only, not a live actor or command.
        self.__clear,self.__fixed=checkpoint.crossing_clear,checkpoint.took_action
        return True
