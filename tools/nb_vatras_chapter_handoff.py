"""One offline two-chapter route through the Water Ring and Jharkendar."""
from dataclasses import dataclass

from nb_jharkendar_return import ReturnBench, SEATS
from nb_scene_slice import Scope
from nb_water_circle import ROLES, WaterCircle

TITLE = 'Главы 1–2: от поручения Ватраса до возвращения из Яркендара'
ACTORS = {
    'vh_vatras_open': 'Ватрас (Хоринис)', 'vh_lares': 'Ларес (пристань)',
    'vh_saturas_letter': 'Сатурас (раскопки)', 'vh_nefarius': 'Нефариус',
    'vh_saturas_return': 'Сатурас (Яркендар)', 'vh_patrick_remote': 'Патрик (у шахты)',
    'vh_vatras': 'Ватрас (возвращение)', 'vh_patrick_home': 'Патрик (ферма)', 'vh_cord': 'Корд',
}
CIRCLE = {'vatras_open': 'vatras', 'lares': 'lares', 'saturas_letter': 'saturas', 'nefarius': 'nefarius'}


@dataclass(frozen=True)
class Choice:
    key: str
    label: str


def require(result):
    if not result:
        raise RuntimeError('Chapter handoff: offline host rejected observation')
    return result


class VatrasChapterHandoff:
    def __init__(self):
        self._authority = object()
        self._circle = WaterCircle(self._authority)
        self._home = ReturnBench(self._authority)
        require(self._circle.load(1, authority=self._authority))
        require(self._home.load(1, authority=self._authority))
        self._serial, self._world = 0, 1
        self._seen = set()
        self._pending = None
        self._visit('vatras_open')

    def _visit(self, stage):
        self.stage, self.actor = stage, 'vh_' + stage
        self._serial += 1
        if stage in CIRCLE:
            actor = CIRCLE[stage]
            self._host = self._circle
            self._scope = require(self._host.observe(Scope(1, self._world, self._serial, actor),
                                                     ROLES[actor][1], authority=self._authority))
        else:
            actor = 'saturas' if stage == 'saturas_return' else stage
            self._host = self._home
            self._scope = require(self._host.observe(Scope(1, self._world, self._serial, actor),
                                                     SEATS[actor][1], authority=self._authority))
        self._read()

    def _read(self):
        if self._host is self._circle:
            self.row = self._host.ask(self._scope, 'Чем ты можешь помочь?')
        else:
            self.row = self._host.ask(self._scope)

    def _notice(self, text, result):
        self._read()
        self.row = {**self.row, 'text': text, 'result': result, 'facts': []}

    def _note(self, event):
        require(self._host.note(self._scope, event, authority=self._authority))
        self._seen.add(event)
        self._read()

    def options(self):
        if self._pending is not None:
            return [Choice('confirm','Отдельно наблюдать результат в стенде'),
                    Choice('cancel','Отказаться от выбранного действия')]
        e = self._seen
        items = []
        def if_new(event, label):
            if event not in e:
                items.append((event, label))
        stage = self.stage
        if stage == 'vatras_open':
            if_new('vatras_issued_letter','Принять поручение: дождаться выдачи письма Ватраса')
            items.append(('lares','Идти к Ларесу, с письмом или без него'))
        elif stage == 'lares':
            if_new('lares_ornament_ready','Отдельно проверить готовность орнамента у Лареса')
            items.append(('vatras_open','Вернуться к Ватрасу'))
            items.append(('to_excavations','Наблюдать прибытие к раскопкам в стенде'))
        elif stage == 'saturas_letter':
            if 'vatras_issued_letter' in e:
                if_new('saturas_saw_letter','Показать Сатурасу именно письмо Ватраса')
            if_new('oral_retelling','Только пересказать слова Ватраса, не показывая письма')
            if 'nefarius_finished_ritual' in e:
                if_new('saturas_observed_ritual','Отдельно сверить у Сатураса, что ритуал закончился')
            items.append(('nefarius','Пойти к Нефариусу и проверить ритуал'))
            items.append(('skip_to_ch2','Перейти к сцене главы 2: отдельно наблюдать прибытие в Яркендар'))
        elif stage == 'nefarius':
            if_new('nefarius_finished_ritual','Отдельно наблюдать итог ритуала у Нефариуса')
            items.append(('saturas_letter','Вернуться к Сатурасу'))
        elif stage == 'saturas_return':
            if {'saturas_saw_letter', 'saturas_observed_ritual'}.issubset(e):
                if_new('joint_debrief','Сверить с Сатурасом, что он знает лично, прежде чем искать Патрика')
            if_new('raven_outcome_observed','Отдельно сверить свидетельство из храма')
            items.append(('patrick_remote','Идти к Патрику у шахты'))
        elif stage == 'patrick_remote':
            if_new('departure_observed','Отдельно наблюдать безопасный уход Патрика из шахты')
            items.append(('to_mainland','Отдельно наблюдать своё возвращение в Хоринис'))
            items.append(('saturas_return','Вернуться к Сатурасу'))
        elif stage == 'vatras':
            if 'hero_departure_account' not in e:
                items.append(('hero_departure_account','Рассказать Ватрасу только о том, что видел у шахты'))
            if_new('townspeople_home_observed','Получить независимое свидетельство о возвращении горожан')
            items.extend([('patrick_home','Проверить, приехал ли Патрик на ферму'), ('cord','Спросить Корда, что он видел сам')])
        elif stage == 'patrick_home':
            if_new('patrick_home_observed','Отдельно подтвердить личную встречу с Патриком на ферме')
            items.extend([('cord','Идти к Корду'),('vatras','Вернуться к Ватрасу')])
        elif stage == 'cord':
            if 'patrick_home_observed' in e:
                if_new('cord_saw_patrick','Отдельно наблюдать, как Корд встретил Патрика')
            items.extend([('patrick_home','Проверить ферму'),('vatras','Вернуться к Ватрасу')])
        return [Choice(*item) for item in items]

    def choose(self, key):
        if type(key) is not str or key not in {o.key for o in self.options()}:
            return False
        if key == 'cancel':
            self._pending = None
            self._notice('Ход отменён; ни передачи, ни подтверждения не произошло.', 'cancelled')
        elif key == 'confirm':
            event, self._pending = self._pending, None
            self._note(event)
        elif key in ('vatras_issued_letter', 'saturas_saw_letter'):
            self._pending = key
            self._notice('Решение выбрано. Факт появится только после отдельного подтверждения.', 'pending')
        elif key == 'oral_retelling':
            self._seen.add(key)
            self._notice('Сатурас услышал пересказ. Пересказ не заменяет показ письма.', 'hearsay')
        elif key == 'joint_debrief':
            self._seen.add(key)
            self._notice('Сатурас видит свою часть: письмо и ритуал. У Патрика ты можешь спросить о выходе из шахты; у Ватраса — о людях, которых видели дома. Не смешивай эти ответы.', 'separate_sources')
        elif key == 'hero_departure_account':
            self._seen.add(key)
            if 'departure_observed' in self._seen:
                line = 'Ватрас услышал, что Патрик ушёл из шахты. Где Патрик теперь, нужно проверить отдельно.'
            else:
                line = 'Ватрас услышал только то, что ты был у шахты. Уход Патрика ты не подтвердил.'
            self._notice(line, 'departure_account_only')
        elif key == 'to_excavations':
            self._world += 1
            self._visit('saturas_letter')
        elif key == 'skip_to_ch2':
            self._world += 1
            self._visit('saturas_return')
            if 'saturas_saw_letter' in self._seen and 'saturas_observed_ritual' in self._seen:
                line = 'Сатурас ранее видел письмо и сам сверил ритуал. Сейчас он может дать точную зацепку: начни у шахты с Патрика. Это не доказательство выхода и не допуск.'
                self._notice(line, 'specific_lead_only')
            elif 'saturas_saw_letter' in self._seen:
                line = 'Сатурас помнит предъявленное письмо, но ещё не сверил ритуал. Он советует сначала проверить сведения у шахты.'
                self._notice(line, 'letter_only_lead')
            else:
                line = 'Сатурас не видел письма. Он всё равно подскажет, где спросить о людях, но не станет подтверждать поручение.'
                self._notice(line, 'ordinary_lead')
        elif key == 'to_mainland':
            next_world = self._world + 1
            require(self._home.observe_arrival(self._scope, 'mainland', next_world, authority=self._authority))
            self._world = next_world
            self._visit('vatras')
        elif 'vh_' + key in ACTORS:
            self._visit(key)
        else:
            self._note(key)
        return True

    def suspend(self):
        if self._pending is not None:
            self._pending = None
            self._notice('Пауза: незавершённая передача отменена; подтверждённые наблюдения остались.', 'paused')
