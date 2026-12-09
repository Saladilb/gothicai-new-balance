"""Interactive join of three existing chapter-one fixtures; never a native action."""
from types import SimpleNamespace as Choice
from nb_ch1_road_network import FARM, ROAD, GATE, FARM_WORK, RoadNetwork
from nb_cavalorn_vatras_letter import CAV, PATH, VAT, Courier
from nb_city_aide_route import AIDE, MARKER, SQUARE, MARKET, QUAY, CityAide

TITLE = 'Глава 1: от дороги Кавалорна до пристани Хориниса'
ACTORS = {'journey':'Дорога к Хоринису'}
PLACES = {SQUARE:('square','Площадь'), MARKET:('market','Рынок'),
          QUAY:('quay','Пристань'), AIDE:('aide','Помощник Ватраса'), MARKER:('marker','Указатель')}
OPS = {'take_sealed':'Получить письмо', 'deliver':'Передать только письмо',
       'deliver_plus_waymark':'Передать письмо и отдельно сообщить своё наблюдение',
       'file_late':'Передать просроченное письмо в архив', 'farm':'Попросить проверить помощь на ферме',
       'lift':'Помочь убрать упавший указатель'}

def require(value):
    if not value:
        raise RuntimeError('Chapter-one fixture rejected a guarded transition')
    return value


class ChapterOneJourney:
    actor = 'journey'
    def __init__(self):
        self._authority = object()
        self.road = RoadNetwork(world='ch1-offline',branch='journey',player='hero',
                                authority=self._authority,start=FARM)
        self.courier = Courier(road=self.road,authority=self._authority)
        self.stage, self.serial = 'cavalorn', 1
        self.letter_decided = self.saw = self.worked = False
        self.pending = None
        self.city = None
        self._say('Кавалорн предлагает добровольное поручение. Оно не даёт пропуск в город.')

    def _say(self,text):
        self.row = {'text':text}

    def _tick(self):
        self.serial += 1
        return self.serial

    def options(self):
        if self.pending:
            items = [('confirm','Наблюдать отдельное подтверждение в стенде'),('cancel','Отменить выбранный ход')]
        elif self.stage == 'cavalorn':
            items = [] if self.letter_decided else [('accept','Согласиться взять письмо'),('decline','Отказаться от поручения')]
            items += [(k,v) for k,v in OPS.items() if k in self.courier.input_choices(self.courier.snapshot)]
            if self.letter_decided and 'take_sealed' not in self.courier.input_choices(self.courier.snapshot):
                items += [('go_road','Выйти на дорогу к ферме')]
        elif self.stage == 'road':
            items = ([] if self.saw else [('observe','Осмотреть упавший указатель лично')])+[('go_farm','Идти к ферме')]
        elif self.stage == 'farm':
            items = [] if self.worked else [('farm_work','Помочь на ферме и проверить результат')]
            items += [('go_gate','Идти к воротам')]
        elif self.stage == 'gate':
            items = [('visit_vatras','Войти на площадь и подойти к Ватрасу')] if self.road.admitted else (
                    [('farm',OPS['farm'])] if self.worked else [('return_farm','Вернуться и помочь на ферме')])
        elif self.stage == 'vatras':
            items = [(k,v) for k,v in OPS.items() if k in self.courier.input_choices(self.courier.snapshot)]
            items += [('report','Отдельно рассказать, что видел на дороге'),('enter_city','Завершить разговор и выбрать путь к пристани')]
        else:
            c=self.city.cursor
            items=[(PLACES[x][0],f'Идти: {PLACES[x][1]}') for x in self.city.options(c)]
            code=self.city.talk(c).code
            if c.place==AIDE and MARKER not in self.city.options(c):
                items.append(('confirm_aide','Поговорить с помощником лично'))
            if c.place==MARKER:
                if code=='inspect':
                    items.append(('inspect_marker','Осмотреть преграду вместе с помощником'))
                if code=='needs_lift':
                    items.append(('lift',OPS['lift']))
        return [Choice(key=k,label=v) for k,v in items]

    def choose(self,key):
        if key not in {x.key for x in self.options()}:
            return False
        a=self._authority
        if key=='cancel':
            self.pending=None
            self._say('Ход отменён; ничего не передано и не подтверждено.')
        elif key in OPS:
            self.pending=key
            self._say(OPS[key]+': сначала требуется наблюдение результата.')
        elif key=='confirm':
            op,self.pending=self.pending,None
            if op=='farm':
                s=self.road.scope
                order=require(self.road.reserve_check(s,'farm',authority=a))
                result=self.road.check_receipt(s,order,self._tick(),admitted=True,authority=a)
                require(result.code=='gate_admitted')
                self._say(result.line)
            elif op=='lift':
                c=self.city.cursor
                order=require(self.city.reserve_lift(c,authority=a))
                result=self.city.lift_receipt(c,order,self._tick(),status='committed',authority=a)
                require(result.code=='lifted')
                self._say(result.line)
            else:
                s=self.courier.snapshot
                ticket=require(self.courier.reserve(s,op,authority=a))
                result=self.courier.receipt(s,ticket,self._tick(),outcome='committed',authority=a)
                self._say(result.line)
        elif key in ('accept','decline'):
            s=self.courier.snapshot
            offer=require(self.courier.discuss_terms(s))
            accepted=self.courier.accept(s,offer,agree=key=='accept')
            require(accepted==(key=='accept'))
            self.letter_decided=True
            self._say(self.courier.talk(s).line if accepted else 'Поручение отклонено. Обычный путь к городу остаётся.')
        elif key=='go_road':
            require(self.courier.visit(self.courier.snapshot,PATH,self._tick(),authority=a))
            self.stage='road'
            self._say(self.courier.talk(self.courier.snapshot).line)
        elif key=='observe':
            require(self.courier.observe_waymark(self.courier.snapshot,self._tick(),authority=a))
            self.saw=True
            self._say('Ты лично увидел упавший указатель. Это ещё не сообщение Ватрасу.')
        elif key in ('go_farm','return_farm'):
            if key=='return_farm':
                require(self.road.visit(self.road.scope,ROAD,self._tick(),authority=a))
                require(self.road.visit(self.road.scope,FARM,self._tick(),authority=a))
            self.stage='farm'
            self._say('Помощь на ферме и письмо Кавалорна — разные дела.')
        elif key=='farm_work':
            require(self.road.observe(self.road.scope,FARM_WORK,self._tick(),authority=a))
            self.worked=True
            self._say('Помощь на ферме подтверждена стендом; решение у ворот ещё впереди.')
        elif key=='go_gate':
            require(self.road.visit(self.road.scope,ROAD,self._tick(),authority=a))
            require(self.road.visit(self.road.scope,GATE,self._tick(),authority=a))
            self.stage='gate'
            self._say('Стражник не считает письмо пропуском. Нужна отдельная проверка помощи на ферме.')
        elif key=='visit_vatras':
            require(self.courier.visit(self.courier.snapshot,VAT,self._tick(),authority=a))
            self.stage='vatras'
            self._say(self.courier.talk(self.courier.snapshot).line)
        elif key=='report':
            self._say(self.courier.report_waymark(self.courier.snapshot).line)
        elif key=='enter_city':
            self.city=CityAide(courier=self.courier,authority=a)
            self.stage='city'
            self._city_text()
        else:
            c=self.city.cursor
            serial=self._tick()
            if key=='confirm_aide':
                require(self.city.confirm_aide(c,serial,authority=a))
            elif key=='inspect_marker':
                require(self.city.observe_marker(c,serial,source='firsthand',fallen=True,authority=a))
            else:
                p=next(x for x in self.city.options(c) if PLACES[x][0]==key)
                require(self.city.travel(c,p,serial,authority=a))
            self._city_text()
        return True

    def _city_text(self):
        self._say(self.city.talk(self.city.cursor).line)

    def suspend(self):
        if self.pending:
            self.pending=None
            self._say('Незавершённый выбор отменён при выходе в меню.')
