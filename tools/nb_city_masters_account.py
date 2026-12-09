"""Ch. 1 proposed offline conversations about Matteo's already-existing debt."""
import argparse
from dataclasses import dataclass
import json

SEATS = {'matteo': 'shop', 'gritta': 'thorben_house', 'harad': 'smithy', 'bosper': 'bowyer'}
PAYERS = ('hero', 'gritta')
CHOICES = ('ask', 'offer_help', 'decline')
ROUTES = ('offer', 'decline', 'hero_paid', 'gritta_paid', 'unshared', 'reload')


@dataclass(frozen=True)
class Visit:
    save: str
    epoch: int
    serial: int
    actor: str
    place: str
    chapter: int


class Account:
    def __init__(self, observer):
        if observer is None:
            raise ValueError("fixture observer required")
        self._observer = observer
        self._epoch = 0
        self._save = ''
        self._current = None
        self._serial = 0
        self._payment = None
        self._news = {}

    def load(self, save, epoch, *, observer):
        if observer is not self._observer or not isinstance(save, str) or not save or type(epoch) is not int or epoch <= self._epoch:
            return False
        self._save, self._epoch, self._serial = save, epoch, 0
        self._current, self._payment, self._news = None, None, {}
        return True

    def observe(self, visit, *, observer):
        if (observer is not self._observer or not self._save or not isinstance(visit, Visit)
                or (visit.save, visit.epoch) != (self._save, self._epoch)
                or type(visit.chapter) is not int or visit.chapter != 1
                or type(visit.actor) is not str or visit.actor not in SEATS or SEATS[visit.actor] != visit.place
                or type(visit.serial) is not int or visit.serial <= self._serial):
            return False
        self._current, self._serial = visit, visit.serial
        return True

    def payment(self, visit, payer, *, observer):
        # Observe Matteo accepting payment, never collect or change currency.
        if (observer is not self._observer or visit is None or visit is not self._current
                or visit.actor != 'matteo' or payer not in PAYERS or self._payment is not None):
            return False
        self._payment = payer
        return True

    def heard_matteo(self, visit, speaker, *, observer):
        # Exact observation of one fact being told to one local receiver, not broadcast.
        if (observer is not self._observer or visit is None or visit is not self._current
                or speaker != 'matteo' or visit.actor not in ('gritta','harad','bosper')
                or self._payment is None or visit.actor in self._news):
            return False
        # The masters hear only settlement, not who paid or Gritta's account.
        self._news[visit.actor] = self._payment if visit.actor == 'gritta' else 'settled'
        return True

    def talk(self, visit, choice='ask', player_words=''):
        # Neither text nor a menu selection is a payment, promise or witness.
        def say(code, line, *topics):
            return {'actor': visit.actor if type(visit) is Visit and type(visit.actor) is str else None, 'code': code, 'text': line, 'topics': topics,
                    'world_changed': False, 'native_verified': False, 'new_approval': False}

        if visit is None or visit is not self._current:
            return say('outside', 'Сейчас этой беседы нет.')
        if choice not in CHOICES or (choice != 'ask' and visit.actor != 'gritta'):
            return say('unknown_choice', 'Это не то, о чём мы сейчас говорим.')
        npc = visit.actor
        news = self._news.get(npc)
        if npc == 'matteo':
            if self._payment:
                return say('accepted', 'Расчёт я принял. К этому долгу больше не возвращаемся.', 'обычные дела лавки')
            return say('account_open', 'Меня интересует расчёт за товар. Кто заплатит, выяснится, когда увижу деньги.', 'условия расчёта')
        if npc == 'gritta':
            if news == 'hero':
                return say('thanks', 'Маттео сказал, что ты заплатил за меня. Вот за это спасибо, не за одни слова.', 'поговорить о помощи')
            if news == 'gritta':
                return say('own_payment', 'Теперь, когда он подтвердил расчёт, я и сама хочу забыть об этих швах.', 'поговорить о товаре')
            if choice == 'offer_help':
                return say('offer_only', 'Ты за меня заплатишь? Что ж, поговорим, когда Маттео примет деньги.', 'оставить предложение', 'спросить о товаре')
            if choice == 'decline':
                return say('not_involved', 'Понимаю. Но про швы я своего мнения не переменю.', 'обычная беседа')
            return say('dispute', 'Он говорит о деньгах, а я о ткани и швах. Спроси его и об этом.', 'предложить помощь', 'не вмешиваться')
        if npc == 'harad':
            if news:
                return say('harad_heard', 'Маттео сказал, что дело улажено. Это одно. За мою работу ручаться пока рано.', 'что Харад ценит в работнике', 'отдельные условия Харада')
            return say('harad_local', 'Дел Маттео я за него не веду. Хочешь знать про мою работу — спрашивай.', 'что Харад ценит в работнике')
        if news:
            return say('bosper_heard', 'Маттео отозвался о тебе хорошо. А ремесло-то ты моё видел? Про шкуры могу рассказать сам.', 'о ремесле', 'чему Боспер может научить')
        return say('bosper_local', 'Я делаю луки и торгую мехом. Если пришёл узнать о работе, давай про неё.', 'о ремесле')


def require(ok):
    if not ok:
        raise RuntimeError('invalid synthetic scene trace')

def demo(route):
    auth = object()
    a = Account(auth)
    require(a.load('bench', 1, observer=auth))
    epoch, serial = 1, 0

    def go(actor):
        nonlocal serial
        serial += 1
        v = Visit('bench', epoch, serial, actor, SEATS[actor], 1)
        require(a.observe(v, observer=auth))
        return v

    rows = [a.talk(go('matteo')), a.talk(go('gritta'), 'decline' if route == 'decline' else 'offer_help')]
    if route in ('hero_paid','gritta_paid','unshared','reload'):
        v = go('matteo')
        require(a.payment(v, 'gritta' if route == 'gritta_paid' else 'hero', observer=auth))
        rows.append(a.talk(v))
        if route == 'reload':
            epoch, serial = 2, 0
            require(a.load('bench', epoch, observer=auth))
    for actor in ('gritta','harad','bosper'):
        v = go(actor)
        if route in ('hero_paid', 'gritta_paid'):
            require(a.heard_matteo(v, 'matteo', observer=auth))
        rows.append(a.talk(v, player_words='Точно заплатил!'))
    return rows


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--path', choices=ROUTES, required=True)
    for row in demo(p.parse_args().path):
        print(json.dumps(row, ensure_ascii=False))
