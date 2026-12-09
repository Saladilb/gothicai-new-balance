"""Playable synthetic resource/access scenarios; never reads or writes game data."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Mentor:
    name: str
    station: str
    material: str
    advice: str
    signoff: str
    reward: str

@dataclass(frozen=True)
class Region:
    title: str
    host: str
    mentors: tuple[Mentor, Mentor]

REGIONS = {
    'city': Region('Хоринис: выбор мастерской', 'Торбен', (
        Mentor('Харад', 'у кузницы', 'кусок железа', 'Сначала выправь заготовку на холодную и только затем смотри, ровный ли край.', 'Прямой край показал сам ученик', 'один раз разобрать свой пробный оттиск'),
        Mentor('Боспер', 'в лавке лучника', 'полоску кожи', 'Сначала отдели пригодную полосу: лопнувший край для обмотки не годится.', 'Целый край показал сам ученик', 'один раз разобрать свой пробный образец'))),
    'farm': Region('Ферма Онара: помощь в мастерской', 'Онар', (
        Mentor('Беннет', 'у походной кузницы', 'грубую болванку', 'Чисти бок болванки до проверки, иначе царапину примешь за трещину.', 'Бок без трещины показал сам ученик', 'один раз осмотреть свой пробный оттиск'),
        Mentor('Ходжес', 'у рабочего стола', 'кусок ремня', 'Примерь ремень без нагрузки, иначе косой надрез затянется.', 'Ровный надрез показал сам ученик', 'один раз осмотреть свою пробную стяжку'))),
}

class Workshop:
    def __init__(self, region):
        self.region = region
        self.seat = -1
        self.material = [True,True]
        self.tests = [False, False]
        self.training = None
        self.access = None
        self.reroute = False
        self.trace = []

    def options(self):
        if self.seat == -1:
            items = {f'visit_{n}':f'Пойти {m.station}: {m.name}' for n,m in enumerate(self.region.mentors)}
            if self.training is not None and self.access is None:
                items['confirm'] = 'Предъявить отметку о проверенном образце'
            if self.training is not None and self.access is None and not self.reroute:
                items['return'] = 'Вернуть рабочее место и попробовать другое ремесло'
            return items
        i = self.seat
        m = self.region.mentors[i]
        items = {'ask': 'Спросить о ремесле без расхода материала', 'host': f'Вернуться: {self.region.host}'}
        if self.material[i] and self.training is None and self.access is None:
            items['accept'] = f'Отдать {m.material} и начать пробу'
        if self.training == i and not self.tests[i]:
            items['rush'] = 'Показать заготовку, не проверив её'
            items['inspect'] = 'Проверить заготовку и показать различающий признак'
        if self.access == i:
            items['benefit'] = f'Использовать доступ: {m.reward}'
        return items

    def step(self, choice):
        if type(choice) is not str or choice not in self.options():
            return None
        if choice.startswith('visit_'):
            self.seat = int(choice[-1])
            m = self.region.mentors[self.seat]
            return f'{m.name}: могу подсказать бесплатно, но учебное место у нас одно.'
        if choice == 'host':
            self.seat = -1
            return f'{self.region.host}: сюда можно вернуться, даже если отказался от мастерской.'
        if choice == 'return':
            self.trace.append(('returned', self.training))
            self.tests[self.training] = False
            self.training = None
            self.reroute = True
            return 'Место освободилось. Старое сырьё израсходовано, отметка того занятия недействительна.'
        if choice == 'confirm':
            if not self.tests[self.training]:
                return 'Не вижу проверенного образца. Оплаченная проба сама по себе ничего не разрешает.'
            self.access = self.training
            m = self.region.mentors[self.access]
            self.trace.append(('granted', self.access))
            return f'{self.region.host}: образец проверен. Доступ только у наставника {m.name}, не в другой мастерской.'
        i = self.seat
        m = self.region.mentors[i]
        if choice == 'ask':
            return m.advice
        if choice == 'accept':
            self.material[i] = False
            self.training = i
            self.trace.append(('spent', i))
            return f'{m.name}: материал принят. Сначала покажи образец; доступ ещё не получен.'
        if choice == 'rush':
            return f'{m.name}: пригодность не проверена. Переделывай ту же заготовку, новый материал не нужен.'
        if choice == 'inspect':
            self.tests[i] = True
            self.trace.append(('checked', i))
            return m.signoff + '. За ограниченным доступом иди к распорядителю.'
        if choice == 'benefit':
            self.trace.append(('used', i))
            self.access = -2  # Consumed reward, not global rank; training stays closed.
            return f'{m.name}: {m.reward.capitalize()}. На этом добровольная проба закончена.'
        return None

def play(read=input, emit=print):
    emit('Вымышленный офлайн-практикум: выбор одного учебного места, не канон и не игровой сейв.')
    rooms = {name: Workshop(region) for name, region in REGIONS.items()}
    active = None
    while True:
        if active is None:
            options = {name: r.region.title for name, r in rooms.items()}
        else:
            w = rooms[active]
            options = {'regions': 'Вернуться к выбору мест', **w.options()}
            emit(f'{w.region.title} · {w.region.host if w.seat==-1 else w.region.mentors[w.seat].name}')
        for i, label in enumerate(options.values(), 1):
            emit(f'{i}. {label}')
        try: raw = read('Номер варианта, q — выйти: ').strip()
        except EOFError: return
        if raw == 'q': return
        key = next((k for i,k in enumerate(options,1) if str(i) == raw), None)
        if key is None:
            emit('Такой ход сейчас недоступен.')
        elif key == 'regions':
            rooms[active].seat = -1  # Presence is not shared between regions.
            active = None
        elif active is None:
            active = key
        else:
            emit(rooms[active].step(key))

if __name__ == '__main__':
    play()
