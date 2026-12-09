"""Invented Akil-farm transport rehearsal; not a native quest or game adapter."""
from dataclasses import dataclass, replace

ACTORS = {'akil': 'Акил', 'egill': 'Эгилл', 'ehnim': 'Эним'}
TITLE = 'Ферма Акила: чинить телегу или взять взаймы'


@dataclass(frozen=True)
class CartState:
    """Only stand simulation changes this state."""
    boards: int = 1
    checked: bool = False
    repaired: bool = False
    borrowed: bool = False
    delivered: bool = False
    returned: bool = False
    plan: str = ''


class FarmCartSlot:
    """Independent step-menu slot. Alternate routes change what can happen next."""

    def __init__(self):
        self.actor = 'akil'
        self.state = CartState()
        self.refresh()

    def refresh(self):
        s = self.state
        if self.actor == 'akil':
            if s.delivered:
                line = ('Мука здесь. Доска ушла на ремонт, зато теперь снова есть своя телега.'
                        if s.repaired else
                        'Мука здесь, и доска осталась. О возврате чужой телеги спроси Энима.')
            elif s.borrowed:
                line = 'Ты привёл чужую телегу. Загрузи муку; после рейса отвези телегу обратно.'
            elif s.repaired:
                line = 'Ты привёл нашу телегу, колесо держится. Можешь сделать рейс.'
            elif s.plan == 'declined':
                line = 'Занимайся своим делом. Если передумаешь, мука всё ещё ждёт.'
            else:
                line = 'Мука ждёт. Можно узнать, починим ли свою телегу или одолжит ли Эним свою. Решай сам.'
        elif self.actor == 'egill':
            if s.repaired:
                line = 'Колесо нашей телеги закреплено. Второй доски не нужно.'
            elif s.checked:
                line = 'Ось цела. Для ремонта хватило бы одной доски.'
            else:
                line = 'По одному скрипу не скажу, что сломано. Сначала посмотрим ось.'
        else:
            if s.returned:
                line = 'Телега у меня, как и договаривались. Больше ничего не должен.'
            elif s.borrowed:
                line = 'Ты взял мою телегу на один рейс. Возврат приму сам.'
            else:
                line = 'Я свою телегу ещё не давал. Одолжу на один рейс с личным возвратом.'
        self.row = dict(text=line, native_verified=False, engine_changed=False)

    def options(self):
        from nb_player_step_bench import Option
        s = self.state
        opts = []
        if self.actor == 'akil':
            if not s.delivered and (s.repaired or s.borrowed):
                opts.append(Option('run_delivery', 'Сделать рейс и оставить муку у Акила'))
            if not s.delivered and not (s.repaired or s.borrowed) and s.plan != 'declined':
                opts.append(Option('decline_cart_work', 'Отказаться от дела без обещания'))
            opts.extend((Option('visit_egill', 'К Эгиллу у сломанной телеги'),
                         Option('visit_ehnim', 'К Эниму у чужой телеги')))
        elif self.actor == 'egill':
            if not s.checked and not s.delivered:
                opts.append(Option('check_axle', 'Осмотреть ось вместе с Эгиллом'))
            if s.checked and s.boards and not (s.borrowed or s.repaired or s.delivered):
                opts.append(Option('use_board', 'Отдать одну доску и закрепить колесо'))
            opts.append(Option('visit_akil', 'К Акилу на склад'))
        else:
            if s.borrowed and not s.returned:
                opts.append(Option('bring_cart_back', 'Лично вернуть телегу Эниму'))
            elif not (s.borrowed or s.repaired or s.delivered):
                opts.append(Option('borrow_cart', 'Взять телегу на один рейс с возвратом'))
            opts.append(Option('visit_akil', 'К Акилу на склад'))
        return opts

    def choose(self, key):
        if type(key) is not str or key not in {option.key for option in self.options()}:
            return False
        if key.startswith('visit_'):
            self.actor = key[6:]
        elif key == 'check_axle':
            self.state = replace(self.state, checked=True)
        elif key == 'use_board':
            self.state = replace(self.state, boards=0, repaired=True, plan='repair')
        elif key == 'borrow_cart':
            self.state = replace(self.state, borrowed=True, returned=False, plan='borrow')
        elif key == 'bring_cart_back':
            self.state = (replace(self.state, returned=True) if self.state.delivered else
                          replace(self.state, borrowed=False, returned=False, plan=''))
        elif key == 'run_delivery':
            self.state = replace(self.state, delivered=True)
        elif key == 'decline_cart_work':
            self.state = replace(self.state, plan='declined')
        self.refresh()
        return True

    def suspend(self):
        # Leaving this menu does not fulfill the return or leak the case to another slot.
        self.actor = 'akil'
        self.refresh()
