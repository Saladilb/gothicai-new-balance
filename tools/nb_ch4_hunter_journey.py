"""Interactive NotR-grounded hunter account plus an explicitly fictional passage fixture."""
from dataclasses import dataclass

from nb_scene_slice import Scope
from nb_talbin_engrom_account import HunterAccount, SEATS

TITLE = 'Глава 4: выяснить ответ Энгрома и решить, идти ли с Тальбином'
ACTORS = {'ch4_' + k: v for k, v in {'talbin':'Тальбин','engrom':'Энгром',
                                     'pass':'Наблюдение у перевала','far':'Тальбин за перевалом'}.items()}

@dataclass(frozen=True)
class Choice:
    key: str
    label: str

class HunterJourney:
    def __init__(self):
        self.observer = object()
        self.host = HunterAccount(self.observer)
        self._verify(self.host.load(1, observer=self.observer))
        self.serial = 0
        self.camp = self.sighting = self.response = self.offered = False
        self.account = 0
        self.consent = self.checked = self.started = self.arrived = False
        self._go('talbin')

    @staticmethod
    def _verify(ok):
        if not ok:
            raise RuntimeError('hunter fixture rejected guarded observation')

    def _say(self, line):
        self.row = {'text': line, 'native_verified': False, 'engine_changed': False}

    def _go(self, role):
        self.role, self.actor = role, 'ch4_' + role
        self.offered = False
        self.serial += 1
        if role in SEATS:
            self.scope = Scope(1, self.serial, self.serial, role)
            self._verify(self.host.observe(self.scope, SEATS[role], 4, observer=self.observer))
            self.row = self.host.talk(self.scope)
        else:
            self.scope = None
            if role == 'pass':
                self._say('Мы у перевала в учебной сцене. Согласие Тальбина не подтверждает состояние пути.')
            else:
                self._say('В этом стенде мы за перевалом. Как сложилась судьба Энгрома, из этого не следует.')

    def _observe(self, event):
        self._verify(self.host.note(self.scope, event, observer=self.observer))
        self.row = self.host.talk(self.scope)

    def options(self):
        out = []
        if self.role == 'talbin':
            if not self.camp:
                out.append(('camp', 'Отдельно проверить, есть ли Энгром у костра'))
            else:
                out.extend((('last', 'Спросить только о том, что видел Тальбин'),
                            ('engrom', 'Перейти к месту возможной встречи с Энгромом')))
                if self.sighting and not self.account:
                    out.append(('sighting', 'Рассказать только о личной встрече'))
                if self.response and self.account < 2:
                    out.append(('response', 'Передать услышанный отказ, не объясняя его причин'))
                if not self.started:
                    out.extend((('stay', 'Предложить пока остаться, не обещать безопасный путь'),
                                ('plan', 'Спросить самого Тальбина, хочет ли он идти вместе')))
                if self.consent:
                    out.append(('pass', 'Отдельно подойти к перевалу с Тальбином'))
        elif self.role == 'engrom':
            if not self.sighting:
                out.append(('see', 'Сверить присутствие Энгрома в этой сцене'))
            else:
                out.append(('backoff', 'Отойти; не приписывать Энгрому ответ'))
                if not self.response:
                    if not self.offered:
                        out.append(('offer', 'Предложить помощь и оставить решение Энгрому'))
                    else:
                        out.append(('hear', 'Дождаться наблюдаемого ответа Энгрома'))
            out.append(('talbin', 'Вернуться к Тальбину'))
        elif self.role == 'pass':
            if self.started:
                out.append(('arrive', 'Отдельно наблюдать прибытие обоих за перевал'))
            else:
                out.append(('return', 'Отложить переход и вернуться к костру'))
                out.append(('start', 'Наблюдать, как оба отправились') if self.checked else
                           ('check', 'Заново сверить, что оба сейчас у начала пути'))
        return [Choice(*x) for x in out]

    def choose(self, key):
        if key not in {o.key for o in self.options()}:
            return False
        if key == 'camp':
            self._observe('camp_absence')
            self.camp = True
        elif key == 'last':
            self.row = self.host.talk(self.scope, 'ask_last_seen')
        elif key in ('engrom','talbin','pass'):
            self._go(key)
            if key == 'engrom' and self.sighting:
                self._observe('contact_observed')
        elif key == 'see':
            self._observe('contact_observed')
            self.sighting = True
        elif key == 'offer':
            self.row = self.host.talk(self.scope, 'offer_help')
            self.offered = True
        elif key == 'hear':
            self._observe('help_refused')
            self.response, self.offered = True, False
        elif key == 'backoff':
            self.row = self.host.talk(self.scope, 'back_off')
            self.offered = False
        elif key in ('sighting', 'response'):
            self.account = 1 if key == 'sighting' else 2
            self.row = self.host.talk(self.scope, 'report_sighting' if key == 'sighting' else 'report_reaction')
        elif key == 'stay':
            self.consent = self.checked = False
            self._say('Останусь у костра. Передумать можно; путь мы безопасным не объявляли.')
        elif key == 'plan':
            self.consent = True
            context = {0: 'Об Энгроме я всё ещё ничего не знаю.',
                       1: 'Знаю о встрече с Энгромом, но не о его решении.',
                       2: 'Его отказ услышан; навязывать помощь не будем.'}[self.account]
            self._say(context + ' В этой учебной сцене я согласен идти с тобой. Пока что мы никуда не ушли.')
        elif key == 'return':
            self.checked = False
            self._go('talbin')
        elif key == 'check':
            self.checked = True
            self._say('Оба у начала пути. Это проверка присутствия, а не гарантия безопасного перехода.')
        elif key == 'start':
            self.started, self.checked = True, False
            self._say('Подтверждено только начало перехода. Прибытие не наблюдалось.')
        elif key == 'arrive':
            self.arrived = True
            self._go('far')
        return True

    def suspend(self):
        self.offered = self.checked = False
        if not self.started:
            self._go('talbin')
