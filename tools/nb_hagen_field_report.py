"""Upper city: distinguish an authenticated dispatch from supplementary oral reporting."""
import argparse
import json

from nb_scene_slice import Scope

FLAGS = dict(native_verified=False, changes_inventory=False, issues_permission=False,
             advances_quest=False, sends_reinforcements=False)
ZONE = 'upper_city_paladin_hall'
PATHS = ('oral_only', 'dossier_only', 'letter_held', 'show_and_ask', 'show_and_report',
         'show_and_hold', 'chapter_two', 'inactive_mission', 'reload')


class FieldReport:
    def __init__(self, observer):
        if observer is None:
            raise ValueError('observer required')
        self._observer = observer
        self._epoch = 0
        self._clear()

    def _clear(self):
        self._scene = self._world = 0
        self._seat = None
        self._eligible = self._holds = self._shown = self._saw_siege = False

    def load(self, epoch, *, observer):
        if observer is not self._observer or type(epoch) is not int or not self._epoch < epoch <= 2**63-1:
            return False
        self._epoch = epoch
        self._clear()
        return True

    def enter(self, scope, zone, chapter, *, observer):
        if observer is not self._observer:
            return False
        self._seat = None
        if (type(scope) is not Scope or not scope.valid() or scope.actor != 'hagen'
                or zone != ZONE or type(chapter) is not int or chapter not in (2, 3)
                or scope.branch_epoch != self._epoch or scope.scene <= self._scene
                or scope.world_epoch < self._world):
            return False
        self._scene, self._world = scope.scene, scope.world_epoch
        self._seat = scope
        self._chapter = chapter
        self._eligible = self._holds = self._shown = self._saw_siege = False
        return True

    def snapshot(self, scope, *, mission_running, sealed_dispatch_in_inventory, saw_siege, observer):
        if (observer is not self._observer or scope is None or scope is not self._seat
                or any(type(v) is not bool for v in (mission_running, sealed_dispatch_in_inventory, saw_siege))):
            return False
        self._eligible = self._chapter == 3 and mission_running
        self._holds = sealed_dispatch_in_inventory
        self._shown &= self._eligible and self._holds
        self._saw_siege = saw_siege
        return True

    def talk(self, scope, choice=None, *, words=''):
        def row(code, text, *choices):
            return dict(FLAGS, code=code, text=text, choices=choices, source_kind='reconstructed_notr_not_live_nb')
        if scope is None or scope is not self._seat:
            return row('stale', 'Сейчас этого разговора нет.')
        if choice == 'leave':
            self._seat = None
            return row('left', 'Разговор окончен.')
        if choice == 'show_dispatch' and self._eligible and self._holds and not self._shown:
            self._shown = True
            return row('dispatch_shown', 'Письмо Гаронда я увидел. А теперь скажи, что видел сам, если есть что добавить.',
                       *self._choices())
        if self._shown:
            if choice == 'ask_priorities':
                return row('separate_questions', 'Положение людей и остаток руды — разные вопросы. Если чего-то не видел, скажи прямо.',
                           *self._choices())
            if choice == 'report_siege' and self._saw_siege:
                return row('siege_context', 'Запомнил: ты сам видел осаду замка. Из этого одного не следует, сколько руды осталось.',
                           'ask_priorities', 'leave')
            if choice == 'hold_oral_report':
                return row('oral_held', 'Хорошо. Не будем выдавать догадку за доклад. К вопросу вернёмся, когда будет что добавить.',
                           'ask_priorities', 'leave')
            return row('supplement_optional', 'На письмо я посмотрел. Устное уточнение — отдельно.', *self._choices())
        if choice == 'ask_standard':
            return row('seek_garond', 'За сведения об экспедиции отвечает Гаронд. С твоих слов я новых людей туда не пошлю.',
                       'explain_personal_observation', 'leave')
        if choice == 'explain_personal_observation':
            return row('oral_not_dispatch', 'Слова об осаде могут помочь разобраться. Но это не донесение Гаронда.',
                       *self._choices())
        return row('no_dispatch_presented', 'О положении экспедиции мне нужно донесение Гаронда.',
                   *self._choices())

    def _choices(self):
        if self._shown:
            return ('ask_priorities', *(('report_siege',) if self._saw_siege else ()), 'hold_oral_report', 'leave')
        return ('ask_standard', 'explain_personal_observation',
                *(('show_dispatch',) if self._eligible and self._holds else ()), 'leave')


def demo(path):
    obs = object()
    b = FieldReport(obs)

    def bind(epoch, chapter, holding, mission=True, saw=True):
        assert b.load(epoch, observer=obs)
        s = Scope(epoch, 1, 1, 'hagen')
        assert b.enter(s, ZONE, chapter, observer=obs)
        assert b.snapshot(s, mission_running=mission, sealed_dispatch_in_inventory=holding,
                          saw_siege=saw, observer=obs)
        return s

    if path == 'dossier_only':
        from nb_mines_report import demo as mines_demo
        prior = mines_demo('resolved')[-1]
        assert prior['result'] == 'discuss_letter' and not prior['letter_granted']
        s = bind(1, 3, False)
        return [b.talk(s, 'show_dispatch', words='Гаронд обещал письмо.')]
    if path == 'oral_only':
        s = bind(1, 3, False)
        return [b.talk(s, 'ask_standard'), b.talk(s, 'explain_personal_observation',
                                                words='Я видел осаду и у меня точно письмо.')]
    s = bind(1, 2 if path == 'chapter_two' else 3, True,
             mission=path != 'inactive_mission', saw=path != 'show_and_hold')
    if path == 'letter_held':
        return [b.talk(s, 'explain_personal_observation'), b.talk(s)]
    rows = [b.talk(s, 'show_dispatch')]
    extra = {'show_and_ask': 'ask_priorities', 'show_and_report': 'report_siege',
             'show_and_hold': 'hold_oral_report'}
    if path in extra:
        rows.append(b.talk(s, extra[path]))
    if path == 'reload':
        current = bind(2, 3, False)
        rows.extend((b.talk(s, 'report_siege'), b.talk(current, 'report_siege')))
    return rows


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--path', choices=PATHS, required=True)
    for result in demo(parser.parse_args().path):
        print(json.dumps(result, ensure_ascii=False))
