"""Chapter 5: what a book, a local door and a delivered report each establish."""
import argparse
import json

from nb_scene_slice import Scope

SEATS={'reading':'monastery_reading','doorway':'monastery_shelf','pyrokar':'monastery_hall',
       'talamon':'monastery_cellar','vault':'monastery_vault'}
PATHS=('rumor','book_only','door_private','talamon_only','pyrokar_heard','vault_seen','reload')
FLAGS=dict(native_verified=False,engine_changed=False,grants_access=False,
           transfers_item=False,quest_progress_changed=False)

class LibraryEvidence:
    def __init__(self,observer):
        if observer is None:
            raise ValueError('fixture observer required')
        self._observer=observer
        self._epoch=0
        self._reset()

    def _reset(self):
        self._serial=self._world=0
        self._turn=None
        self._seen=set()
        self._read_to_pyrokar=self._told_talamon=self._told_about_vault=False

    def load(self,epoch,*,observer):
        if observer is not self._observer or type(epoch) is not int or not self._epoch<epoch<=2**63-1:
            return False
        self._epoch=epoch
        self._reset()
        return True

    def observe(self,scope,place,chapter,*,observer):
        if (observer is not self._observer or type(scope) is not Scope or not scope.valid()
                or scope.actor not in SEATS or SEATS[scope.actor]!=place or type(chapter) is not int
                or chapter!=5 or scope.branch_epoch!=self._epoch or scope.scene<=self._serial
                or scope.world_epoch<self._world):
            return False
        self._turn,self._serial,self._world=scope,scope.scene,scope.world_epoch
        return True

    def note(self,scope,fact,*,observer):
        owner={'line_read':'reading','door_seen':'doorway','report_delivered':'pyrokar','vault_seen':'vault'}
        if (observer is not self._observer or scope is None or scope is not self._turn
                or type(fact) is not str or owner.get(fact)!=scope.actor or fact in self._seen):
            return False
        if fact=='report_delivered' and not self._told_talamon:
            return False
        if fact=='vault_seen' and 'door_seen' not in self._seen:
            return False
        self._seen.add(fact)
        return True

    def talk(self,scope,choice=None,*,player_words=''):
        def row(code,line,*options):
            return dict(FLAGS,actor=scope.actor if type(scope) is Scope else None,
                        code=code,text=line,options=options)
        if scope is None or scope is not self._turn:
            return row('stale','Сейчас здесь этого разговора нет.')
        npc=scope.actor
        if npc=='reading':
            if 'line_read' in self._seen:
                return row('read_mention','В книге упомянута тайная библиотека. Что именно есть за стеной, строка не доказывает.',
                           'cite_read_line')
            return row('unread','Строка ещё не была прочитана.', 'read_if_available')
        if npc=='doorway':
            if 'door_seen' in self._seen:
                return row('door_observed','За шкафом замечена дверь. Снаружи не узнать, чем служит помещение.',
                           'report_door','keep_private')
            return row('door_unchecked','Пока нечего сообщить о находке.', 'verify_locally')
        if npc=='vault':
            return row('observed_vault','Подвал осмотрен. Само посещение не подтверждает, что это та самая библиотека.',
                       'report_vault') if 'vault_seen' in self._seen else row('vault_unchecked','Подвал не осмотрен.', 'stop')
        if npc=='pyrokar':
            if choice=='cite_read_line' and 'line_read' in self._seen:
                self._read_to_pyrokar=True
            if 'report_delivered' in self._seen:
                if choice=='compare_sources' and self._read_to_pyrokar:
                    return row('separate_reports','Таламон передал сообщение о двери. Совпадает ли это с тем, о чём говорит книга, я пока не знаю.',
                               'hold_conclusion')
                if choice=='ask_report_scope':
                    return row('door_report_scope','У меня есть только сообщение Таламона о двери. О содержимом он мне ничего не сказал.', 'hold_conclusion')
                return row('heard_talamon','Таламон сообщил о двери. Сейчас меня интересует, что из этого следует, а что мы лишь предполагаем.',
                           'compare_sources' if self._read_to_pyrokar else 'ask_report_scope')
            if self._read_to_pyrokar:
                return row('knows_book_mention','Библиотека под монастырём? Нет, по одной этой строке я не скажу, где она.',
                           'verify_local_observation')
            return row('pyrokar_no_source','У тебя есть что-нибудь, кроме пересказа? По слуху я не назову место.',
                       'cite_read_line' if 'line_read' in self._seen else 'seek_source')
        if choice=='report_door' and 'door_seen' in self._seen:
            self._told_talamon=True
        if choice=='report_vault' and self._told_talamon and 'vault_seen' in self._seen:
            self._told_about_vault=True
        if self._told_about_vault:
            if choice=='ask_inside':
                return row('inside_debrief','Про сам подвал услышал. Это не значит, что мы уже знаем назначение всех помещений.',
                           'hold_conclusion')
            return row('vault_reported','Теперь можно говорить о том, что было внутри, а не только о двери.', 'ask_inside')
        if self._told_talamon:
            if choice=='ask_door_detail':
                return row('door_detail','Ты указал дверь за шкафом. Где начинается подвал и что там внутри — всё ещё разные вопросы.',
                           'report_vault' if 'vault_seen' in self._seen else 'hold_conclusion')
            return row('talamon_door_report','За шкафом? Об этом стоит сказать Пирокару. Но сам подвал ты мне ещё не описывал.',
                       'ask_door_detail',* (('report_vault',) if 'vault_seen' in self._seen else ()))
        if choice=='keep_private':
            return row('not_shared','Ладно. Если будет что сообщить про подвал, вернёшься.', 'leave')
        return row('talamon_no_door','Я не могу судить по одному пересказу. Скажи, что увидел сам.',
                   'report_door' if 'door_seen' in self._seen else 'verify_locally')


def must(ok):
    if not ok:
        raise RuntimeError('invalid synthetic scene trace')


def demo(path):
    obs=object(); b=LibraryEvidence(obs); must(b.load(1,observer=obs))
    serial=0
    def go(actor,epoch=1):
        nonlocal serial
        serial+=1
        s=Scope(epoch,serial,serial,actor)
        must(b.observe(s,SEATS[actor],5,observer=obs))
        return s
    book=go('reading')
    if path!='rumor':
        must(b.note(book,'line_read',observer=obs))
    rows=[b.talk(book)]
    p=go('pyrokar')
    rows.append(b.talk(p,'cite_read_line',player_words='О библиотеке все говорят.'))
    if path in ('rumor','book_only'):
        rows.append(b.talk(go('talamon'),'report_door',player_words='Дверь там точно есть.'))
        return rows
    d=go('doorway')
    must(b.note(d,'door_seen',observer=obs))
    rows.append(b.talk(d))
    t=go('talamon')
    if path=='door_private':
        rows.append(b.talk(t,'keep_private'))
    else:
        rows.extend((b.talk(t,'report_door'),b.talk(t,'ask_door_detail')))
    p=go('pyrokar')
    if path in ('pyrokar_heard','vault_seen','reload'):
        must(b.note(p,'report_delivered',observer=obs))
    rows.append(b.talk(p,'compare_sources'))
    if path=='vault_seen':
        v=go('vault')
        must(b.note(v,'vault_seen',observer=obs))
        rows.append(b.talk(v))
        t=go('talamon')
        rows.extend((b.talk(t,'report_vault'),b.talk(t,'ask_inside')))
    if path=='reload':
        must(b.load(2,observer=obs))
        rows.extend((b.talk(p),b.talk(go('pyrokar',2),'compare_sources')))
    return rows


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--path',choices=PATHS,required=True)
    for result in demo(parser.parse_args().path):
        print(json.dumps(result,ensure_ascii=False))
