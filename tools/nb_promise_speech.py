"""Read-only Russian speech lane for three existing obligation scenes."""
import argparse
import json
import re
from nb_scene_slice import Scope
from nb_ru_dialogue_route import classify, _normalize, POLITE
from nb_promise_reactions import PromiseBench, ROLES, OUTCOMES, META

# Refuse negative or reported clauses before a contextual match.
NEGATED = re.compile(r'\b(?:не\s+(?:спрашиваю|интересуюсь|хочу|прошу|обещ\w+|давал\w*)|ничего\s+не)\b')
REPORTED = re.compile(r'\b(?:сказа\w+|говори\w+|уверя\w+|пересказ\w+|он обещ\w+|она обещ\w+|ему обещ\w+|ей обещ\w+)\b')
TOPIC = r'(?:мо(?:е|ем|его|им)\s+обещани(?:е|и|я|ем)|наш(?:е|ем|его|им|ей)\s+(?:обещани(?:е|и|я|ем)|договор(?:енности|е|а)|уговор(?:е|а|ом))|обещани(?:е|и|я|ем)|договоренн(?:ость|ости)|уговор(?:е|а)?)'
GENERIC_QUERY = re.compile(
    r'(?:'
    r'(?:что\s+(?:там\s+)?(?:с|насчет|по поводу)|как\s+там\s+с|напомни(?:шь|те)?(?:\s+мне)?\s+о)\s+' + TOPIC +
    r'|(?:о чем|на чем|на каком уговоре|до чего)\s+(?:мы\s+)?договорились'
    r'|что\s+(?:же\s+)?я\s+(?:тебе\s+|вам\s+)?обещал(?:а)?'
    r'|помнишь(?: ли)?\s*,?\s*(?:о чем мы договорились|что я (?:тебе )?обещал(?:а)?)'
    r'|(?:наш\s+уговор|наша\s+договоренность)\s+(?:все\s+)?еще\s+в\s+силе'
    r')\Z'
)
# Route questions about the specific local undertaking, without making them authority.
ACTOR_QUERY = {
    'nefarius': re.compile(r'(?:как|что)\s+(?:там\s+)?(?:с|со|насчет)\s+(?:моей\s+)?(?:передачей\s+фрагментов|доставкой\s+фрагментов|фрагментами(?:\s+кольца)?)$'),
    'jack': re.compile(r'(?:как|что)\s+(?:там\s+)?(?:с|со|насчет)\s+(?:сменой\s+на\s+маяке|сменщиком(?:\s+маяка)?|брайаном)$'),
    'pedro_irdorath': re.compile(r'(?:как|что)\s+(?:там\s+)?(?:с|со|насчет)\s+(?:сопровождением(?:\s+к\s+кораблю)?|нашим\s+путем\s+к\s+кораблю)$'),
}

def reply(bench, scene, text, *, asr=None):
    """Return a local status only; all mutations require separate API authority."""
    try:
        hints, subtype = classify(text, asr)
    except ValueError:
        subtype, hints = 'invalid_asr_envelope', ()
    t = _normalize(text)
    if subtype in ('asr_uncertain', 'invalid_asr_envelope', 'asr_ambiguous_word'):
        return dict(META, route='ask_repeat', subtype=subtype, facts=[],
                    text='Не разобрал. Повтори вопрос коротко.')
    if t is None or '"' in t or REPORTED.search(t) or NEGATED.search(t) or subtype in (
            'negated_or_withheld', 'quoted_or_reported'):
        return dict(META, route='no_local_status', subtype=subtype, facts=[], text=None)
    if any(h in hints for h in ('approach','world_action')):
        return dict(META, route='fallback', subtype=subtype, facts=[], text=None)
    q = POLITE.sub('', t).rstrip('?!.,… ')
    actor_pattern = ACTOR_QUERY.get(scene.actor) if type(scene) is Scope else None
    if GENERIC_QUERY.fullmatch(q) or (actor_pattern and actor_pattern.fullmatch(q)):
        data = bench.ask(scene)
        if data['state'] == 'stale':
            return dict(data, route='stale', subtype=subtype)
        return dict(data, route='local_status', subtype=subtype)
    return dict(META, route='fallback', subtype=subtype, facts=[], text=None)

DEMO = {
    'nefarius': 'Что там с фрагментами кольца?',
    'jack': 'Ну, как там со сменщиком маяка?',
    'pedro_irdorath': 'Слушай, как там с сопровождением к кораблю?',
}

def dialogue_matrix():
    results = []
    for actor, (chapter, zone, name, *_rest) in ROLES.items():
        auth = object()
        bench = PromiseBench(auth)
        bench.load(1, authority=auth)
        first = bench.observe(Scope(1,1,1,actor),zone,chapter,authority=auth)
        bench.choice(first,True,authority=auth)
        current = bench.observe(Scope(1,2,2,actor),zone,chapter,authority=auth)
        cases = (
            ('generic', 'Пожалуйста, напомни мне о нашем уговоре.', None),
            ('local', DEMO[actor], None),
            ('quoted', 'Джек сказал: «Я обещал».', None),
            ('denied', 'Я ему ничего не обещал.', None),
            ('negative_question', 'Не спрашиваю, о чём мы договорились.', None),
            ('claim', 'Я уже всё отдал, обещание выполнил.', None),
            ('unrelated', 'Дай мне плащ, пожалуйста.', None),
            ('conflict', 'О чём мы договорились?', {'confidence':'high','alternatives':['Я не обещал.']}),
            ('matching_transcript', 'Помнишь, что я тебе обещал?', {'confidence':'high','alternatives':['Помнишь, что я тебе обещал?']}),
        )
        for case,text,model in cases:
            results.append(dict(npc=name, input=text, case=case, **reply(bench,current,text,asr=model)))
        assert bench.ask(current)['state']=='pending'
        assert bench.record(current, OUTCOMES[actor][0], authority=auth)
        results.append(dict(npc=name,input=DEMO[actor],case='observed',
                            **reply(bench,current,DEMO[actor])))
    return results

if __name__ == '__main__':
    argparse.ArgumentParser(description=__doc__).parse_args()
    print(json.dumps(dialogue_matrix(),ensure_ascii=False))
