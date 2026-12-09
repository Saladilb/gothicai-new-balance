"""One step-by-step player interface across independent existing offline hosts."""
from dataclasses import dataclass
import argparse

from nb_ledger_handoff_choice import LedgerHandoff, ITEM, Receipt, SEATS as LEDGER_SEATS
from nb_talbin_engrom_account import HunterAccount, SEATS as HUNTER_SEATS
from nb_scene_slice import Scope

LABELS={
    'show':'Показать книгу, не отдавая её','select_transfer':'Выбрать передачу этому человеку',
    'keep':'Оставить книгу у себя','receipt':'Дождаться подтверждения вручения в стенде',
    'ask_why_keep_it':'Спросить Ханну, зачем ей книга','ask_why_it_matters':'Спросить Торбена, что для него значит запись',
    'ask_last_seen':'Спросить, что Тальбин видел сам','leave_open':'Не делать вывода',
    'check_engrom':'Перейти к отдельной сцене встречи с Энгромом','check_direct_reaction':'Вернуться к сцене Энгрома и уточнить его реакцию',
    'offer_help':'Предложить помощь','back_off':'Отойти и не ждать ответа',
    'wait_for_response':'Дождаться наблюдаемого ответа в стенде',
    'report_sighting':'Сообщить только о личной встрече','report_reaction':'Лично сообщить о слышанном отказе',
    'ask_talbin_plans':'Спросить, что сам Тальбин намерен делать',
    'back':'Вернуться к выбору слота',
}

def must(ok,label):
    if not ok:
        raise RuntimeError(label)

@dataclass(frozen=True)
class Option:
    key:str
    label:str


class LedgerSlot:
    def __init__(self):
        self.obs=object()
        self.host=LedgerHandoff(self.obs)
        must(self.host.load(1,observer=self.obs),'ledger fixture load')
        self.serial=0
        self.actor='hanna'
        self.ticket=None
        self.enter(self.actor)
        must(self.host.observe_existing_book(self.scope,ITEM,observer=self.obs),'initial observed ledger')
        self.refresh()

    def enter(self,actor):
        self.actor=actor; self.serial+=1
        self.scope=Scope(1,self.serial,self.serial,actor)
        must(self.host.observe(self.scope,LEDGER_SEATS[actor],1,observer=self.obs),'ledger bind')
        self.ticket=None
        self.refresh()

    def refresh(self,key=None):
        self.row=self.host.talk(self.scope,key)

    def options(self):
        actions=[Option(k,LABELS[k]) for k in self.row['options'] if k in
                 {'show','select_transfer','keep','ask_why_keep_it','ask_why_it_matters'}]
        if self.ticket is not None and self.row['code']=='pending':
            actions.append(Option('receipt',LABELS['receipt']))
        other='у Торбена' if self.actor=='hanna' else 'у Ханны'
        actions.append(Option('visit_other','Перейти к сцене '+other))
        return actions

    def choose(self,key):
        if key=='visit_other':
            self.enter('thorben' if self.actor=='hanna' else 'hanna')
        elif key=='select_transfer':
            self.ticket=self.host.select(self.scope)
            must(self.ticket is not None,'ledger action was unavailable in host')
            self.refresh()
        elif key=='receipt':
            t=self.ticket
            must(self.host.confirm(self.scope,Receipt(t,ITEM,'hero',self.actor,1,1),observer=self.obs),
                 'host rejected prepared fixture receipt')
            self.ticket=None
            self.refresh()
        else:
            self.refresh(key)
            if key=='keep':
                self.ticket=None

    def suspend(self):
        # The city's memory of the confirmed holder stays here, never in the valley.
        self.enter(self.actor)


class HunterSlot:
    def __init__(self):
        self.obs=object()
        self.host=HunterAccount(self.obs)
        must(self.host.load(1,observer=self.obs),'hunter fixture load')
        self.serial=0
        self.actor='talbin'
        self.enter(self.actor)
        must(self.host.note(self.scope,'camp_absence',observer=self.obs),'initial observed camp')
        self.refresh()

    def enter(self,actor):
        self.actor=actor; self.serial+=1
        self.scope=Scope(1,self.serial,self.serial,actor)
        must(self.host.observe(self.scope,HUNTER_SEATS[actor],4,observer=self.obs),'hunter bind')
        if actor=='engrom':
            must(self.host.note(self.scope,'contact_observed',observer=self.obs),'prepared observed contact')
        self.refresh()

    def refresh(self,key=None):
        self.row=self.host.talk(self.scope,key)

    def options(self):
        menu={k for k in self.row['options']}
        if self.actor=='talbin':
            return [Option(k,LABELS[k]) for k in self.row['options'] if k in
                    {'ask_last_seen','leave_open','check_engrom','check_direct_reaction',
                     'report_sighting','report_reaction','ask_talbin_plans'}]
        actions=[Option(k,LABELS[k]) for k in self.row['options'] if k in
                 {'offer_help','back_off','wait_for_response'}]
        if menu & {'withdraw','report_sighting','report_reaction','offer_help','wait_for_response'}:
            actions.append(Option('return_camp','Вернуться к Тальбину и пока ничего не рассказывать'))
        return actions

    def choose(self,key):
        if key in {'check_engrom','check_direct_reaction'}:
            self.enter('engrom')
        elif key=='return_camp':
            self.enter('talbin')
        elif key=='wait_for_response':
            must(self.host.note(self.scope,'help_refused',observer=self.obs),'host rejected prepared reply observation')
            self.refresh()
        else:
            self.refresh(key)

    def suspend(self):
        # Drop the current direct-contact intent on return to the menu.
        self.enter('talbin')


HOME=(Option('ledger','Хоринис: кому отдать книгу Лемара'),
      Option('hunters','Долина: что рассказать Тальбину об Энгроме'))
ACTOR={'hanna':'Ханна','thorben':'Торбен','talbin':'Тальбин','engrom':'Энгром'}

class Menu:
    def __init__(self, *, regional=False):
        self.slots={'ledger':LedgerSlot(),'hunters':HunterSlot()}
        self.turn_revision=0
        self.home=HOME
        self.labels=dict(ACTOR)
        if regional:
            from nb_regional_player_slots import REGIONS, ACTORS
            for key, title, slot in REGIONS:
                self.slots[key]=slot()
                self.home=(*self.home, Option(key,title))
            self.labels.update(ACTORS)
        self.active=None

    def options(self):
        if self.active is None:
            return self.home
        return (*self.slots[self.active].options(),Option('back',LABELS['back']))

    def message(self):
        if self.active is None:
            if len(self.home)>len(HOME):
                return ('Выбери одну из четырёх независимых сцен в трёх регионах. '
                        'Предметы, допуски и знания не переходят в другой слот. '
                        'Можно выйти в меню посреди разговора.')
            return ('Выбери независимый слот. В Хоринисе проверяем владельца книги, в Долине — '
                    'свидетельство. Факты, предметы и незавершённые решения между ними не передаются.')
        slot=self.slots[self.active]
        return f'{self.labels[slot.actor]}: {slot.row["text"]}'

    def choose(self,key):
        allowed={o.key for o in self.options()}
        if type(key) is not str or key not in allowed:
            return False
        if key=='back':
            self.slots[self.active].suspend()
            self.active=None
        elif self.active is None:
            self.active=key
        else:
            self.slots[self.active].choose(key)
        self.turn_revision+=1
        return True

    def input(self,line):
        v=line.strip()
        choices=self.options()
        if v in tuple(str(i) for i in range(1,len(choices)+1)):
            v=choices[int(v)-1].key
        if self.choose(v):
            return True
        if self.active in {'pirates','recon'}:
            from nb_regional_player_speech import resolve, apply
            return apply(self,resolve(self,v))
        return False


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--regional', action='store_true',
                        help='добавить пошаговые сцены Яркендара и разведки Долины')
    options=parser.parse_args()
    menu=Menu(regional=options.regional)
    if options.regional:
        print('В диалогах пиратов и разведки можно написать короткую просьбу. '
              'Проверку наблюдений выбирай отдельной кнопкой по номеру.')
    while True:
        print('\n'+menu.message())
        for number,option in enumerate(menu.options(),1):
            print(f'{number}. {option.label}')
        try:
            prompt='Номер или короткая просьба' if menu.active in {'pirates','recon'} else 'Номер варианта'
            choice=input(f'{prompt}, q — выйти: ')
        except EOFError:
            break
        if choice.strip()=='q':
            break
        if not menu.input(choice):
            print('Этот ход сейчас недоступен. Выбери один из вариантов выше.')


if __name__=='__main__':
    main()
