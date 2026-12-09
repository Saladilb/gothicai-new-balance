"""An authored join of Harbor and CityBench, confined to a synthetic chapter-one session."""
from dataclasses import dataclass

from nb_city_choices import CityBench, ROLES
from nb_harbor_allocation import Harbor
from nb_scene_slice import Scope


@dataclass(frozen=True)
class Letter:
    session: object


class HarborHandoff(Harbor):
    def __init__(self):
        super().__init__()
        self._session = object()
        self._bench = CityBench(self._session)
        if not self._bench.load(1, authority=self._session):
            raise RuntimeError("could not bind synthetic run")
        self._site = None
        self._serial = 0
        self._discussed = False
        self._count = self._covers = self._reconciled = False
        self._letter = None
        self._presented = False

    def _lines(self):
        self._serial += 1
        shown = set()
        if self._site == 'martin':
            if self._discussed:
                shown.add('martin_crates_known')
            if self._reconciled:
                shown.add('martin_crates_resolved')
        elif self._presented:
            shown.add('andre_recommendation_seen')
        actor = self._site
        handle = self._bench.observe(Scope(1, 1, self._serial, actor), ROLES[actor][1], 1,
                                     frozenset(shown), authority=self._session)
        if handle is None:
            raise RuntimeError('invalid local handoff scope')
        return self._bench.ask(handle, 'Есть другой путь?')['text']

    def _learned_sort(self):
        # Only completed host effect, never the prepared plan, conversation or stock count by itself.
        return self.result == 'baltram' and self.processed_stock == 2 and self.work_fee == 1

    def options(self):
        if self._site is None:
            opts = super().options()
            if self.actor is None:
                opts.update(martin='Пойти к Мартину: его отдельное дело о припасах',
                            andre='Пойти к Андре: спросить о вступлении')
            return opts
        opts = {'ask_route': 'Спросить, есть ли другой путь', 'quay': 'Вернуться к причалу'}
        if self._site == 'martin':
            if not self._discussed:
                opts['terms'] = 'Спросить, в чём именно дело с припасами Мартина'
            elif not self._reconciled:
                if self._learned_sort() and not (self._count or self._covers):
                    opts['apply_sort'] = 'Повторить приём Бальтрама на других ящиках в присутствии Мартина'
                if not self._count:
                    opts['count'] = 'Пересчитать ящики Мартина на складе'
                if not self._covers:
                    opts['covers'] = 'Сверить целые и повреждённые пломбы по ведомости Мартина'
                if self._count and self._covers:
                    opts['reconcile'] = 'Попросить Мартина лично сверить найденное с ведомостью'
            elif self._letter is None:
                opts['collect'] = 'Получить рекомендацию лично у Мартина'
        elif self._letter is not None and not self._presented:
            opts['present'] = 'Лично предъявить рекомендацию Андре'
        return opts

    def select(self, key):
        if type(key) is not str or key not in self.options():
            return 'Этот выбор сейчас недоступен.'
        if key in ('martin', 'andre'):
            self._site = key
            return self._lines()
        if key == 'quay':
            self._site = None
            return 'Ты вернулся к причалу. Старые сведения никому не переданы автоматически.'
        if self._site is None:
            return super().select(key)
        if key == 'terms':
            self._discussed = True
            return self._lines()
        if key == 'count':
            self._count = True
            return 'Пересчитаны ящики в отдельной партии Мартина. Пломбы пока не сверены этим действием.'
        if key == 'covers':
            self._covers = True
            return 'Пломбы сверены с ведомостью Мартина. Общий счёт ящиков это действие не устанавливает.'
        if key == 'apply_sort':
            self._count = self._covers = True
            return ('Ты применил знакомый приём на ящиках Мартина: сам сверил счёт и пломбы здесь. '
                    'Корзины с причала не являются доказательством; вывод всё ещё проверяет сам Мартин.')
        if key == 'reconcile':
            self._reconciled = True
            return self._lines()
        if key == 'collect':
            self._letter = Letter(self._session)
            return 'Мартин лично вручил рекомендацию. Пока не покажешь, Андре её не видел.'
        if key == 'present':
            if self._letter.session is not self._session:
                return 'Письмо не относится к этому прохождению.'
            self._presented = True
        return self._lines()
