"""Two existing chapter-three offline fixtures joined through a fresh forge sighting."""
from dataclasses import dataclass

from nb_bennet_release import Release, SEATS as RELEASE_SEATS
from nb_eye_ritual import Ritual, SEATS as RITUAL_SEATS
from nb_scene_slice import Scope

TITLE = 'Глава 3: дело Беннета и оправа Ока'
ACTORS = {'ch3_lee': 'Ли', 'ch3_bennet_jail': 'Беннет (тюрьма)', 'ch3_hagen': 'Хаген',
          'ch3_bennet_forge': 'Беннет (кузница)', 'ch3_smith': 'Беннет (оправа)'}


@dataclass(frozen=True)
class Choice:
    key: str
    label: str


def require(value):
    if not value:
        raise RuntimeError('Bennet fixture rejected a guarded transition')
    return value


class BennetJourney:
    def __init__(self):
        self._authority = object()
        self.release = Release(self._authority)
        self.ritual = Ritual(self._authority)
        require(self.release.load(1, authority=self._authority))
        require(self.ritual.load(1, authority=self._authority))
        self.serial = 0
        self.journal = self.presented = self.clearance = self.notified = False
        self.returned = self.attributed = self.inspected = self.repaired = False
        self._visit('lee')

    def _seat(self, host, seats, actor):
        self.serial += 1
        return require(host.observe(Scope(1, self.serial, self.serial, actor),
                                    seats[actor][1], 3, authority=self._authority))

    def _visit(self, stage):
        self.stage, self.actor = stage, 'ch3_' + stage
        if stage == 'smith':
            self.scope = self._seat(self.ritual, RITUAL_SEATS, 'bennet')
            self._say(self.ritual.ask(self.scope, 'Что делать с Оком?')['text'])
        else:
            self.scope = self._seat(self.release, RELEASE_SEATS, stage)
            self._read_release()

    def _say(self, text):
        self.row = {'text': text}

    def _read_release(self, **kwargs):
        self._say(self.release.ask(self.scope, **kwargs)['text'])

    def options(self):
        items = []
        if self.stage == 'lee':
            if not self.clearance:
                items.extend([('jail', 'Навестить Беннета в тюрьме'), ('hagen', 'Пойти к Хагену с тем, что известно'),
                              ('pause', 'Не обещать Ли, что дело решится')])
            else:
                if not self.notified:
                    items.append(('tell_lee', 'Отдельно показать Ли подтверждённое решение'))
                items.append(('forge', 'Пойти к кузнице и проверить возвращение Беннета'))
        elif self.stage == 'bennet_jail':
            if not self.journal:
                items.append(('observe_journal', 'Сверить наличие дневника в учебном стенде'))
            items.extend([('hagen', 'Отдельно обратиться к Хагену'), ('lee', 'Уйти, ничего не обещая')])
        elif self.stage == 'hagen':
            if self.presented and not self.clearance:
                items.append(('decision', 'Наблюдать решение Хагена: дело прекращено'))
            elif self.journal and not self.presented:
                items.append(('present', 'Предъявить проверенный дневник Хагену'))
            if self.clearance:
                items.extend([('lee', 'Найти Ли, не считая его уже осведомлённым'),
                              ('forge', 'Проверить кузницу, пока не сообщая Ли')])
            else:
                items.extend([('pause', 'Отложить разговор, не делая вывода'), ('lee', 'Вернуться к Ли без решения'),
                              ('jail', 'Снова проверить сведения у тюрьмы')])
        elif self.stage == 'bennet_forge':
            if not self.returned:
                items.append(('see_return', 'Лично увидеть Беннета у кузницы'))
            if self.returned and self.presented and not self.attributed:
                items.append(('attribute', 'Уточнить у Беннета, известно ли ему о твоей помощи'))
            if self.returned:
                items.append(('smith', 'Отдельно спросить об осмотре оправы Ока'))
            items.append(('lee', 'Вернуться к Ли'))
        elif self.stage == 'smith':
            if not self.inspected:
                items.append(('inspect', 'Отдельно осмотреть с Беннетом повреждённую оправу'))
            elif not self.repaired:
                items.append(('repair', 'Наблюдать завершение ремонта оправы'))
            items.append(('forge', 'Вернуться к разговору у кузницы'))
        return [Choice(*pair) for pair in items]

    def choose(self, key):
        if key not in {option.key for option in self.options()}:
            return False
        if key in {'jail', 'hagen', 'lee', 'forge', 'smith'}:
            self._visit({'jail': 'bennet_jail', 'forge': 'bennet_forge'}.get(key, key))
        elif key == 'pause':
            self._read_release(hold=True)
        elif key == 'observe_journal':
            self.journal = True
            self._say('Дневник доступен в этом вымышленном сценарии. Хаген его ещё не видел.')
        elif key == 'inspect':
            self.inspected = True
            self._say('Беннет осмотрел оправу. Пока ремонта не было, а сила Ока не восстановлена.')
        elif key == 'repair':
            require(self.ritual.note(self.scope, 'bennet_seen_repair', authority=self._authority))
            self.repaired = True
            self._say(self.ritual.ask(self.scope, 'Что делать с Оком?')['text'])
        else:
            attr, event = {
                'present': ('presented', 'journal_presented'),
                'decision': ('clearance', 'clearance_observed'),
                'tell_lee': ('notified', 'lee_received_news'),
                'see_return': ('returned', 'return_observed'),
                'attribute': ('attributed', 'your_help_recognized'),
            }[key]
            require(self.release.note(self.scope, event, authority=self._authority))
            setattr(self, attr, True)
            self._read_release()
        return True

    def suspend(self):
        # Workshop intentions do not make evidence; visiting the actor again is safe.
        self._visit(self.stage)
