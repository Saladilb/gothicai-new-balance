"""Onar's farm after Sylvio left: local workload, not loyalty or orders."""
import argparse
import json

from nb_scene_slice import Scope

SEATS={'lee':'onar_farm_house','farm_yard':'onar_farm_yard'}
PATHS=('unconfirmed','respect','offer','yard_only','heard_only','share','reload')
FLAGS=dict(native_verified=False,engine_changed=False,grants_access=False,
           changes_assignment=False,reward_granted=False)

class FarmWork:
    def __init__(self,observer):
        if observer is None:
            raise ValueError('fixture observer required')
        self._observer=observer
        self._epoch=0
        self._reset()

    def _reset(self):
        self._serial=self._world=0
        self._turn=None
        self._departed=self._local_work=self._shared=False

    def load(self,epoch,*,observer):
        if observer is not self._observer or type(epoch) is not int or not self._epoch<epoch<=2**63-1:
            return False
        self._epoch=epoch
        self._reset()
        return True

    def observe(self,scope,place,chapter,*,observer):
        if (observer is not self._observer or type(scope) is not Scope or not scope.valid()
                or scope.actor not in SEATS or SEATS[scope.actor]!=place or type(chapter) is not int
                or chapter!=4 or scope.branch_epoch!=self._epoch or scope.scene<=self._serial
                or scope.world_epoch<self._world):
            return False
        self._turn,self._world,self._serial=scope,scope.world_epoch,scope.scene
        return True

    def note(self,scope,event,*,observer):
        if observer is not self._observer or scope is None or scope is not self._turn or type(event) is not str:
            return False
        if scope.actor=='lee' and event=='sylvio_group_left' and not self._departed:
            self._departed=True
            return True
        if scope.actor=='farm_yard' and event=='existing_work_observed' and self._departed and not self._local_work:
            self._local_work=True
            return True
        return False

    def talk(self,scope,choice=None,*,player_words=''):
        def row(code,line,*options):
            return dict(FLAGS,actor=scope.actor if type(scope) is Scope else None,
                        code=code,text=line,options=options)
        if scope is None or scope is not self._turn:
            return row('stale','Сейчас здесь этого разговора нет.')
        if scope.actor=='farm_yard':
            if self._local_work:
                return row('work_seen','Во дворе видна работа, за которую взялись оставшиеся. Что они об этом думают, по одному взгляду не скажешь.',
                           'report_work_example','keep_observation')
            return row('work_not_seen','Никто в этой сцене ещё не подтвердил, кто занимается работой во дворе.',
                       'look_if_available','leave')
        if not self._departed:
            if choice=='ask_about_departure':
                return row('seek_departure_evidence','Прежде чем делать вывод о Сильвио, проверь, что его люди действительно ушли.',
                           'leave')
            return row('departure_unconfirmed','Сначала выясни, кто действительно ушёл. По слуху я не стану назначать виноватых.',
                       'ask_about_departure')
        if choice=='take_over':
            return row('keep_my_responsibility','Нет, я сам разберусь с людьми. Вмешиваться и распоряжаться за меня не надо.',
                       'ask_about_quiet','leave')
        if choice=='ask_about_quiet':
            return row('peace_not_less_work','С Сильвио стало тише, но работы не убавилось. Не путай тишину с довольством тех, кто остался.',
                       'check_local_work','leave')
        if choice=='report_work_example' and self._local_work:
            self._shared=True
        if self._shared:
            if choice=='ask_workload_detail':
                return row('one_example_not_survey','Этот пример я услышал. Он не говорит за всех и ничего не меняет в назначениях.',
                           'leave')
            return row('local_example_heard','Понял: ты видел работу здесь. Теперь можно отдельно уточнить, что именно было на людях.',
                       'ask_workload_detail','leave')
        if choice=='keep_observation' and self._local_work:
            return row('kept_private','Если нечего добавлять, я не буду строить догадки. Разберусь сам.', 'ask_about_quiet','leave')
        opts=('ask_about_quiet','take_over','leave')
        if self._local_work:
            opts+=('report_work_example','keep_observation')
        return row('farm_after_sylvio','После ухода Сильвио спокойнее. Но люди не обязаны быть довольны тем, что работы на всех стало больше.',
                   *opts)


def must(ok,label):
    if not ok:
        raise RuntimeError(label)


def demo(path):
    obs=object(); b=FarmWork(obs); must(b.load(1,observer=obs),'start')
    i=0
    def go(actor,epoch=1):
        nonlocal i
        i+=1; s=Scope(epoch,i,i,actor)
        must(b.observe(s,SEATS[actor],4,observer=obs),'scene bind')
        return s
    h=go('lee')
    if path=='unconfirmed':
        return [b.talk(h,'report_work_example',player_words='Тут все недовольны, Сильвио ушёл.')]
    must(b.note(h,'sylvio_group_left',observer=obs),'departure')
    rows=[b.talk(h)]
    if path=='respect':
        rows.append(b.talk(h,'ask_about_quiet'))
        return rows
    if path=='offer':
        rows.extend((b.talk(h,'take_over'),b.talk(h,'ask_about_quiet')))
        return rows
    rows.append(b.talk(h,'ask_about_quiet'))
    y=go('farm_yard')
    if path!='heard_only':
        must(b.note(y,'existing_work_observed',observer=obs),'observed yard work')
    rows.append(b.talk(y))
    h=go('lee')
    if path=='yard_only':
        rows.append(b.talk(h,'keep_observation'))
    elif path=='heard_only':
        rows.append(b.talk(h,'report_work_example',player_words='Мне сказали, что во дворе работы вдвое больше.'))
    else:
        rows.extend((b.talk(h,'report_work_example'),b.talk(h,'ask_workload_detail')))
    if path=='reload':
        must(b.load(2,observer=obs),'reload')
        rows.extend((b.talk(h),b.talk(go('lee',2),'ask_workload_detail')))
    return rows


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--path',choices=PATHS,required=True)
    for result in demo(parser.parse_args().path):
        print(json.dumps(result,ensure_ascii=False))
