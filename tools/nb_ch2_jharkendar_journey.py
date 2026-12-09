"""Interactive NotR-informed workshop joining advice and separately observed homecoming."""
from dataclasses import dataclass
from nb_raven_prepare_choice import Preparation, SEATS as PREP
from nb_jharkendar_return import ReturnBench, SEATS as HOME
from nb_scene_slice import Scope

TITLE = 'Глава 2: Яркендар, совет и возвращение'
ACTORS = {'j2_' + k: v for k, v in dict(
    threshold='У прохода', saturas='Сатурас', myxir='Миксир', quarhodron='Куарходрон',
    account='Сатурас (возвращение)', patrick_remote='Патрик (шахта)', vatras='Ватрас',
    patrick_home='Патрик (ферма)', cord='Корд').items()}

@dataclass(frozen=True)
class Choice:
    key: str
    label: str

def require(ok):
    if not ok:
        raise RuntimeError('Jharkendar fixture rejected a guarded transition')
    return ok

class JharkendarJourney:
    def __init__(self):
        self._observer = object()
        self.prep = Preparation(self._observer)
        self.home = ReturnBench(self._observer)
        require(self.prep.load(1, observer=self._observer))
        require(self.home.load(1, authority=self._observer))
        self.serial = 0
        self.world = 1
        self.evidence = set()
        self._visit('threshold')

    def _visit(self, stage):
        self.stage, self.actor = stage, 'j2_' + stage
        actor = 'saturas' if stage == 'account' else stage
        self.serial += 1
        self.scope = Scope(1, self.world, self.serial, actor)
        if stage in PREP:
            require(self.prep.observe(self.scope, PREP[actor], 2, observer=self._observer))
            self._talk()
        else:
            require(self.home.observe(self.scope, HOME[actor][1], authority=self._observer))
            self.row = self.home.ask(self.scope)

    def _talk(self, key=None):
        self.row = self.prep.talk(self.scope, key)

    def options(self):
        e = self.evidence
        stage = self.stage
        rows = []
        if stage == 'threshold':
            if 'blocked_threshold' not in e:
                rows.append(('blocked_threshold','Лично проверить закрытый проход'))
            rows.append(('saturas','Поговорить с Сатурасом о том, что известно'))
        elif stage == 'saturas':
            if 'blocked_threshold' in e and 'report_threshold' not in e:
                rows.append(('report_threshold','Сообщить Сатурасу личное наблюдение'))
            if 'report_threshold' in e:
                rows.append(('myxir','Найти Миксира, чтобы самому передать поручение'))
            if 'reply_refused' in e and 'review_threshold' not in e:
                rows.append(('review_threshold','Вместе с Сатурасом сверить исходное наблюдение'))
            if 'review_threshold' in e:
                rows.append(('question_incantation','Отдельно спросить, известна ли причина закрытия'))
            rows.extend([('threshold','Вернуться к проходу'), ('account','Отдельно проверить, что известно о возвращении')])
        elif stage == 'myxir':
            if 'share_brief_at_camp' not in e:
                rows.append(('share_brief_at_camp','Рассказать Миксиру о поручении и наблюдении'))
            else:
                if 'reply_refused' in e and 'review_ancient_roles' not in e:
                    rows.append(('review_ancient_roles','Разобрать с Миксиром смысл старых ролей'))
                rows.append(('quarhodron','Пойти на место разговора с Куарходроном'))
            rows.append(('saturas','Вернуться к Сатурасу'))
        elif stage == 'quarhodron':
            allowed = self.row.get('options', ())
            if self._contact is not self.scope:
                rows.append(('spirit_present','Отдельно подтвердить, что собеседник появился'))
            else:
                rows.extend((k, v) for k, v in [
                    ('attempt','Попытаться ответить, не объявляя успех'),
                    ('defer','Не отвечать наугад'),
                    ('ask_about_question_wording','Попросить пояснить, о какой обязанности вопрос'),
                ] if k in allowed)
                if 'await_observed_reply' in allowed:
                    rows.append(('reply_refused','Наблюдать фактический отказ Куарходрона в этом сценарии'))
            rows.extend([('myxir','Вернуться к Миксиру'), ('saturas','Вернуться к Сатурасу без догадок')])
        elif stage == 'account':
            if 'raven_outcome_observed' not in e:
                rows.append(('raven_outcome_observed','Отдельно сверить подтверждённый итог из храма на стенде'))
            rows.extend([('patrick_remote','Поговорить с Патриком у шахты'), ('saturas','Вернуться к обсуждению прохода')])
        elif stage == 'patrick_remote':
            if 'departure_observed' not in e:
                rows.append(('departure_observed','Отдельно наблюдать безопасный выход из шахты'))
            rows.extend([('arrive','Наблюдать своё прибытие на материк, не считая остальных вернувшимися'),
                         ('account','Обратно к Сатурасу')])
        elif stage == 'vatras':
            if 'townspeople_home_observed' not in e:
                rows.append(('townspeople_home_observed','Отдельно сверить свидетельство о возвращении горожан'))
            rows.extend([('cord','Узнать, что известно самому Корду'), ('patrick_home','Проверить Патрика на ферме')])
        elif stage == 'cord':
            if 'patrick_home_observed' in e and 'cord_saw_patrick' not in e:
                rows.append(('cord_saw_patrick','Наблюдать личную встречу Корда с Патриком'))
            rows.extend([('patrick_home','Проверить самого Патрика'), ('vatras','Вернуться к Ватрасу')])
        elif stage == 'patrick_home':
            if 'patrick_home_observed' not in e:
                rows.append(('patrick_home_observed','Лично встретить Патрика на ферме в этом сценарии'))
            rows.extend([('cord','Поговорить с Кордом'), ('vatras','Вернуться к Ватрасу')])
        return [Choice(*row) for row in rows]

    _contact = None

    def choose(self, key):
        if type(key) is not str or key not in {o.key for o in self.options()}:
            return False
        if key == 'arrive':
            require(self.home.observe_arrival(self.scope, 'mainland', 2, authority=self._observer))
            self.world = 2
            self._visit('vatras')
        elif 'j2_' + key in ACTORS:
            self._visit(key)
        elif self.stage in PREP:
            if key in {'blocked_threshold','spirit_present','reply_refused'}:
                require(self.prep.note(self.scope, key, observer=self._observer))
                if key == 'spirit_present':
                    self._contact = self.scope
                self._talk()
            else:
                self._talk(key)
            self.evidence.add(key)
        else:
            require(self.home.note(self.scope, key, authority=self._observer))
            self.evidence.add(key)
            self.row = self.home.ask(self.scope)
        return True

    def suspend(self):
        # The accepted facts stay; an unobserved pending response does not.
        self._visit(self.stage)
