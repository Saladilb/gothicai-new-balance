"""Jharkendar: alternative conversations after a refusal from Quarhodron."""
import argparse
import json

from nb_scene_slice import Scope

SEATS={'threshold':'adanos_exterior','saturas':'water_mages_camp','myxir':'water_mages_camp',
       'quarhodron':'quarhodron_tomb'}
PATHS=('rumor','pause','claim_only','refused','historian','threshold','reload')
FLAGS=dict(native_verified=False,engine_changed=False,grants_access=False,
           transfers_item=False,quest_progress_changed=False)

class Preparation:
    def __init__(self,observer):
        if observer is None:
            raise ValueError('fixture observer required')
        self._observer=observer
        self._epoch=0
        self._reset()

    def _reset(self):
        self._world=self._serial=0
        self._turn=self._attempt=self._spirit=None
        self._seen=set()
        self._brief=self._introduced=self._wording=self._reroute=False

    def load(self,epoch,*,observer):
        if observer is not self._observer or type(epoch) is not int or not self._epoch<epoch<=2**63-1:
            return False
        self._epoch=epoch
        self._reset()
        return True

    def observe(self,scope,place,chapter,*,observer):
        if (observer is not self._observer or type(scope) is not Scope or not scope.valid()
                or scope.actor not in SEATS or SEATS[scope.actor]!=place or type(chapter) is not int
                or chapter!=2 or scope.branch_epoch!=self._epoch or scope.scene<=self._serial
                or scope.world_epoch<self._world):
            return False
        self._turn,self._world,self._serial=scope,scope.world_epoch,scope.scene
        self._attempt=self._spirit=None
        return True

    def note(self,scope,fact,*,observer):
        if observer is not self._observer or scope is None or scope is not self._turn or type(fact) is not str:
            return False
        owner={'blocked_threshold':'threshold','spirit_present':'quarhodron','reply_refused':'quarhodron'}
        if owner.get(fact)!=scope.actor:
            return False
        if fact=='spirit_present':
            if self._spirit is scope:
                return False
            self._spirit=scope
            return True
        if fact in self._seen:
            return False
        if fact=='reply_refused' and (self._attempt is not scope or self._spirit is not scope):
            return False
        self._seen.add(fact)
        return True

    def talk(self,scope,choice=None,*,player_words=''):
        def row(code,line,*options):
            return dict(FLAGS,actor=scope.actor if type(scope) is Scope else None,
                        code=code,text=line,options=options)
        if scope is None or scope is not self._turn:
            return row('stale','Сейчас здесь этого разговора нет.')
        if scope.actor=='threshold':
            if 'blocked_threshold' in self._seen:
                return row('threshold_seen','Проход закрыт. Имена и причины из одного этого не следуют.', 'report_threshold')
            return row('unchecked_threshold','Из пересказа не понять, что было у прохода.', 'inspect_if_available')
        if scope.actor=='saturas':
            if choice=='review_threshold' and self._brief and 'reply_refused' in self._seen:
                self._reroute=True
                return row('review_source','Вернёмся к тому, что ты действительно видел у прохода. Остальное пока гипотеза.', 'question_incantation')
            if choice=='question_incantation' and self._reroute:
                return row('not_verified_cause','Закрытый проход и причина, по которой его закрыли, — разные вещи. Не станем подменять одно другим.', 'stop_or_revisit_mage')
            if choice=='report_threshold' and 'blocked_threshold' in self._seen:
                self._brief=True
                return row('referral','Само закрытие ничего не объясняет. Миксир изучал древние записи; передай ему, что видел.', 'share_brief_at_camp')
            if self._brief and 'reply_refused' in self._seen:
                return row('source_available','Если хочешь, сверим, что было у прохода.', 'review_threshold','stop')
            return row('seek_firsthand','Что ты видел сам? По одним слухам о Вороне я Миксира тревожить не стану.',
                       'report_threshold' if 'blocked_threshold' in self._seen else 'check_threshold')
        if scope.actor=='myxir':
            if choice=='share_brief_at_camp' and self._brief:
                self._introduced=True
                return row('quarhodron_lead','У Куарходрона можно было бы спросить об этом. Но разговор с ним ещё не состоялся.', 'ask_why_quarhodron')
            if choice=='ask_why_quarhodron' and self._introduced:
                return row('historical_reason','О Хардимоне мы пока строим догадки. О Куарходроне есть записи; начни с того, что они могут объяснить.', 'review_ancient_roles')
            if choice=='review_ancient_roles' and self._introduced and 'reply_refused' in self._seen:
                self._wording=True
                return row('study_wording','В старых текстах речь о занятиях и обязанностях. Если не понял вопрос, уточни, о роли или о чине тебя спросили.', 'ask_about_question_wording')
            if self._introduced:
                return row('prepared_topics','Могу поговорить о Строителях и о том, почему нас интересует Куарходрон.',
                           'review_ancient_roles' if 'reply_refused' in self._seen else 'ask_why_quarhodron')
            return row('general_study','Я изучаю язык Строителей. О поручении Сатураса пока ничего не слышал.',
                       'share_brief_at_camp' if self._brief else 'discuss_builders')
        if self._spirit is not scope:
            return row('no_observed_speaker','Собеседник здесь ещё не наблюдался.', 'check_local_scene')
        if choice=='defer':
            self._attempt=None
            return row('no_guess','Не знаешь — не выдавай догадку за ответ. На этом пока остановимся.', 'study_or_revisit')
        if choice=='attempt' and 'reply_refused' not in self._seen:
            self._attempt=scope
            return row('question_attempted','Я выслушаю твой ответ. Но ещё не считай, что получил мою помощь.', 'await_observed_reply')
        if choice=='ask_about_question_wording' and self._wording and 'reply_refused' in self._seen:
            return row('clarified_question','Спрашиваю, кто исполнял эту обязанность. Но отвечать должен ты, а не тот, кто тебя наставлял.', 'defer','stop')
        if 'reply_refused' in self._seen:
            if self._wording:
                return row('return_with_question','У тебя остался вопрос о том, что я спросил? Слушаю.', 'ask_about_question_wording','defer')
            return row('refusal_observed','Я помощи не обещал. Прежде разберись с моими вопросами.', 'consult_myxir','review_threshold_with_saturas')
        return row('question_offer','Если хочешь моей помощи, сперва ответь на вопросы.', 'attempt','defer')


def must(ok):
    if not ok:
        raise RuntimeError('invalid synthetic scene trace')


def demo(path):
    auth=object(); b=Preparation(auth); must(b.load(1,observer=auth))
    counter=0
    def go(actor,epoch=1):
        nonlocal counter
        counter+=1
        sc=Scope(epoch,counter,counter,actor)
        must(b.observe(sc,SEATS[actor],2,observer=auth))
        return sc
    t=go('threshold')
    if path!='rumor':
        must(b.note(t,'blocked_threshold',observer=auth))
    rows=[b.talk(t)]
    rows.append(b.talk(go('saturas'),'report_threshold',player_words='Я всё видел.'))
    rows.append(b.talk(go('myxir'),'share_brief_at_camp',player_words='Сатурас послал меня.'))
    if path=='rumor':
        return rows
    q=go('quarhodron')
    must(b.note(q,'spirit_present',observer=auth))
    rows.append(b.talk(q,'defer' if path=='pause' else 'attempt'))
    if path in ('pause','claim_only'):
        if path=='claim_only':
            rows.append(b.talk(q,player_words='Он мне отказал.'))
        return rows
    must(b.note(q,'reply_refused',observer=auth))
    rows.append(b.talk(q))
    if path=='historian':
        rows.append(b.talk(go('myxir'),'review_ancient_roles'))
        q=go('quarhodron')
        must(b.note(q,'spirit_present',observer=auth))
        rows.append(b.talk(q,'ask_about_question_wording'))
    if path=='threshold':
        s=go('saturas')
        rows.extend((b.talk(s,'review_threshold'),b.talk(s,'question_incantation')))
    if path=='reload':
        must(b.load(2,observer=auth))
        rows.extend((b.talk(q),b.talk(go('myxir',2),'review_ancient_roles')))
    return rows


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--path',choices=PATHS,required=True)
    for result in demo(parser.parse_args().path):
        print(json.dumps(result,ensure_ascii=False))
