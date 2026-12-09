"""Conservative Russian text entry to the existing common offline dialogue wire."""
import argparse
import json
import re
import sys

from nb_city_masters_account import Account, Visit
from nb_bennet_release import Release, Scope
from nb_ru_dialogue_route import _normalize, classify, POLITE
from nb_scene_dialogue_wire import RecordingStub, dialogue, scenario

QUESTION = re.compile(r'^(?:а\s+)?(?:что|как|где|когда|кто|знаешь|знаете|слышал|слышала|слышали|понятно|известно|правда|разве)\b|\bли\b')
REPORTED = re.compile(r'\b(?:сказа\w+|говори\w+|рассказа\w+|переда\w+|по словам|слух\w*|якобы|будто)\b')
UNCERTAIN = re.compile(r'\b(?:кажется|вроде|наверное|похоже|возможно|может быть|не уверен\w*|сомневаюсь)\b|\.\.|…')
NEGATIVE = re.compile(r'\b(?:не|нет|ни|никто|ничего|никогда|никак)\b')
MIXED = re.compile(r'[;:/]|[.!?]\s+\S|\b(?:но|зато|либо|или|а еще)\b')
FOREIGN = re.compile(r'\b(?:доспех\w*|гильди\w*|вступлени\w*|сброс\w*|приказ\w*|награда|повышени\w*|ритуал\w*|оправ\w*|дракон\w*|око)\b')
PAYMENT = re.compile(r'\b(?:долг\w*|расчет\w*|оплат\w*|заплати\w*|расплати\w*|уплати\w*|погаси\w*|вернул[аи]?\s+деньги)\b')
HELP = re.compile(r'\b(?:помог\w*|помощ\w*|беннет\w*|освобод\w*|выручи\w*|выпусти\w*|вытащи\w*|хаген\w*)\b')
PAY_ANCHOR = re.compile(r'\b(?:маттео|гритт\w*|долг\w*|расчет\w*)\b')
HELP_ANCHOR = re.compile(r'\b(?:беннет\w*|хаген\w*|тюрьм\w*|из дела|с делом|освобод\w*|выйти|оправдан\w*)\b')
PRONOUN_TARGET = re.compile(r'\b(?:тебе|тебя|вам|вас)\b')
PAY_ROLES = ('matteo', 'gritta', 'harad', 'bosper')
CASE_ROLES = ('bennet_forge','bennet_jail','lee','hagen')
SELF_PAYMENT = re.compile(r'^я\s+(?:(?:уже|сам|сама|лично|сегодня)\s+){0,2}(?:заплатил[аи]?|оплатил[аи]?|расплатил(?:ся|ась)|погасил[аи]?|вернул[аи]?\s+деньги)\b')
SELF_HELP = re.compile(r'^я\s+(?:(?:уже|сам|сама|лично|сегодня)\s+){0,2}(?:помог(?:ла)?|выручил[аи]?|вытащил[аи]?)\b')


def local(route, text):
    return {'route':route, 'reply':None, 'text':text, 'engine_changed':False, 'native_verified':False}


def speech(scene, turn, text, stub, *, asr=None):
    if type(scene) is Account and type(turn) is Visit and type(turn.actor) is str and turn.actor in PAY_ROLES:
        stale = scene.talk(turn)['code'] == 'outside'
        topic, other, first_person, assertion = PAYMENT, HELP, SELF_PAYMENT, 'payment_claimed'
        anchor = PAY_ANCHOR
        prompt = 'Ты хочешь узнать, закрыт ли долг у Маттео?'
    elif type(scene) is Release and type(turn) is Scope and type(turn.actor) is str and turn.actor in CASE_ROLES:
        stale = scene.ask(turn)['result'] == 'stale'
        topic, other, first_person, assertion = HELP, PAYMENT, SELF_HELP, 'help_claimed'
        anchor = HELP_ANCHOR
        prompt = 'Ты о деле Беннета или о том, знает ли он, кто помог?'
    else:
        stale = True
    if stale:
        return local('stale','Сначала уточним, с кем ты сейчас разговариваешь.')
    try:
        hints, subtype = classify(text, asr)
    except ValueError:
        return local('uncertain','Не разобрал. Повтори одну мысль.')
    raw = _normalize(text)
    if subtype in ('asr_uncertain','asr_ambiguous_word') or raw is None:
        return local('uncertain','Не разобрал. Повтори одну мысль.')
    q = POLITE.sub('',raw)
    if '"' in q or subtype == 'quoted_or_reported' or REPORTED.search(q):
        return local('reported','Это чужие слова. Спроси, что собеседник знает сам.')
    if UNCERTAIN.search(q):
        return local('uncertain','Похоже, ты сам не уверен. Что именно хочешь проверить?')
    if NEGATIVE.search(q) or subtype == 'negated_or_withheld':
        return local('negative','Я не буду считать это подтверждением. Что именно ты хочешь узнать?')
    if any(h in hints for h in ('approach','world_action','promise')) or FOREIGN.search(q) or other.search(q):
        return local('other_topic',prompt)
    relative = turn.actor in ('bennet_forge','bennet_jail') and PRONOUN_TARGET.search(q)
    if not topic.search(q) or not (anchor.search(q) or relative) or MIXED.search(q) or q.count('?') > 1:
        return local('clarify',prompt)
    if q.endswith('?') or QUESTION.search(q):
        claim, route = 'none', 'question'
    elif first_person.search(q):
        claim, route = assertion, 'claim'
    else:
        return local('clarify',prompt)
    result = dialogue(scene,turn,stub,claim=claim)
    if result is None:
        return local('unavailable','Эта реплика сейчас недоступна.')
    return {'route':route, 'reply':result, 'text':result['text'], 'engine_changed':False, 'native_verified':False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--scene', choices=('masters','bennet'), required=True)
    parser.add_argument('--state', choices=('claim','unshared','confirmed','reload'), default='claim')
    parser.add_argument('--say', help='одна реплика; если не указано, читаем одну строку stdin')
    parser.add_argument('--wire', action='store_true', help='вывод только точных байтов запроса')
    args = parser.parse_args()
    words = args.say if args.say is not None else sys.stdin.readline(502).rstrip('\n')
    stub = RecordingStub()
    result = speech(*scenario(args.scene,args.state),words,stub)
    if args.wire:
        for body in stub.payloads:
            sys.stdout.buffer.write(body)
    else:
        result['stub_requests'] = len(stub.payloads)
        print(json.dumps(result,ensure_ascii=False))


if __name__ == '__main__':
    main()
