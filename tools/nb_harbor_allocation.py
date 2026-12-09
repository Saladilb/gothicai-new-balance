"""Authored offline Gothic-inspired harbor allocation; no game I/O."""
from dataclasses import dataclass

ACTORS = {'matteo':'Маттео', 'baltram':'Бальтрам', 'lares':'Ларес'}
ASK = 'Раздать груз сейчас, не называя получателей?'

@dataclass(frozen=True)
class Plan:
    actor: str
    use: int
    text: str

class Harbor:
    def __init__(self):
        self.actor = None
        self.inspected = False
        self.aware = set()
        self.plan = None
        self.stock = 4
        self.ordinary_stock = 0
        self.processed_stock = 0
        self.distributed_stock = 0
        self.work_fee = 0
        self.result = None

    def visit(self, actor):
        if actor is not None and (type(actor) is not str or actor not in ACTORS):
            return False
        self.plan = None
        self.actor = actor
        return True

    def reply(self):
        if self.actor == 'matteo':
            if self.actor not in self.aware:
                return 'Нет. Сначала покажи общую ведомость и объясни, чем партии отличаются.'
            return 'Нет раздаче без отчёта. Я приму две целые корзины на рыночный прилавок по записи партии, без имён покупателей.'
        if self.actor == 'baltram':
            if self.actor not in self.aware:
                return 'Не сейчас. Я не продаю груз, пока не знаю, что сортировали.'
            return 'Да, но только в обмен на работу: беру одну целую корзину, а вторую вместе рассортируем по местам.'
        if self.actor == 'lares':
            if self.actor not in self.aware:
                return 'Да для целого груза. Но вслепую не понесу: сначала отдели испорченное.'
            return 'Да. Обе целые корзины могу передать соседям без списка, но с повреждёнными корзинами я не помогу.'
        return 'Сперва выбери, с кем говорить.'

    def select(self, key):
        if type(key) is not str or key not in self.options():
            return 'Этот выбор сейчас недоступен.'
        if key in ACTORS:
            self.visit(key)
            return self.reply()
        if key == 'back':
            self.visit(None)
            return 'Ты вернулся на причал. Неподтверждённый план отменён.'
        if key == 'ask':
            return ASK + '\n' + self.reply()
        if key == 'inspect':
            self.inspected = True
            return 'Отделены две целые корзины и две с повреждёнными крышками. Целые можно отдавать, остальные только перебрать.'
        if key == 'state':
            return (f'Осталось корзин: {self.stock}; на прилавок: {self.ordinary_stock}; '
                    f'разобрано и осталось здесь: {self.processed_stock}; выдано соседям: {self.distributed_stock}; плата за работу: {self.work_fee}.')
        if key == 'share':
            self.aware.add(self.actor)
            return ACTORS[self.actor] + ' теперь знает только результат осмотра груза. Остальным ты пока не рассказал.'
        if key == 'prepare':
            self.plan = {
                'matteo': Plan('matteo', 2, 'Две целые на прилавок, без расхода времени на переборку.'),
                'baltram': Plan('baltram', 1, 'Одна за работу, одна останется у тебя. На столе разберём две повреждённые.'),
                'lares': Plan('lares', 2, 'Две целые соседям без списка. Две повреждённые оставим на причале.'),
            }[self.actor]
            return self.plan.text + ' Пока груз не перемещён.'
        if key == 'cancel':
            self.plan = None
            return 'Ты оставил груз на причале.'
        return self.confirm(self.plan)

    def confirm(self, ticket):
        if (ticket is None or ticket is not self.plan or self.actor != ticket.actor
                or self.actor not in self.aware or not self.inspected or self.result is not None):
            return 'Передача не подтверждена.'
        self.plan = None
        self.result = ticket.actor
        self.stock -= ticket.use
        if ticket.actor == 'matteo':
            self.ordinary_stock = 2
            return 'Маттео записал партию, две целые теперь на прилавке. Никому вне лавки это не известно автоматически.'
        if ticket.actor == 'baltram':
            self.processed_stock = 2
            self.work_fee = 1
            return 'Бальтрам взял одну целую за работу; две перебраны и остались у тебя. Вторую целую ты не отдал.'
        self.distributed_stock = 2
        return 'Ларес раздал две целые соседям. Имена не записаны. Повреждённые остались здесь.'

    def options(self):
        if self.actor is None:
            cur = {a:'Пойти к ' + n for a,n in ACTORS.items()}
            if not self.inspected:
                cur['inspect'] = 'Осмотреть корзины'
            cur['state'] = 'Сверить, что осталось у причала'
            return cur
        cur = {'ask':ASK}
        if self.inspected and self.actor not in self.aware:
            cur['share'] = 'Лично сообщить результат осмотра'
        if self.actor in self.aware and self.result is None and self.plan is None:
            cur['prepare'] = 'Посмотреть условия передачи'
        if self.plan is not None:
            cur['confirm'] = 'Подтвердить именно этот обмен или передачу'
            cur['cancel'] = 'Отказаться, оставить груз'
        cur['back'] = 'Вернуться на причал'
        return cur

def play(read=input, emit=print):
    from nb_harbor_martin_handoff import HarborHandoff
    scene = HarborHandoff()
    emit('Вымышленная офлайн-сцена Готики. Не канон, не игровой инвентарь или сейв.')
    while True:
        choices = list(scene.options().items())
        for i,(_, title) in enumerate(choices, 1):
            emit(f'{i}. {title}')
        try:
            choice = read('Номер варианта, q — выйти: ').strip()
        except EOFError:
            break
        if choice == 'q':
            break
        if choice in {str(i) for i in range(1,len(choices)+1)}:
            emit(scene.select(choices[int(choice)-1][0]))
        else:
            emit('Этот ход сейчас недоступен.')

if __name__ == '__main__':
    play()
