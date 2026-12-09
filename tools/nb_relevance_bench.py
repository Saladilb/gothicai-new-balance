"""Measure compact UTF-8 bytes for speech facts, not LLM tokens or wall time."""
import json
from nb_scene_slice import Fact, Group, Scope, context_slice, compact
from nb_relevant_context import SpeechRule, scoped_context
from nb_missing_people import walkthrough as missing
from nb_campaign_route import campaign
from nb_promise_reactions import walkthrough as promises

def fixtures():
    greeting = [('persona',Group.PERSONA,'Ксардас отвечает коротко и не любит лишних вопросов.'),
                ('tower',Group.LOCAL,'Сейчас вы в башне Ксардаса.')]
    request = [('trial',Group.LOCAL,'Игрок просит альтернативу испытанию, а не автоматическое согласие мастера.'),
            ('help',Group.TURN,campaign('observed')[0]['text'])]
    report = next(x for x in missing('witness') if x['node']=='report')
    doc = next(x for x in missing('unpresented') if x['node']=='report')
    promise = next(x for x in promises() if x['actor']=='Педро' and x['state']=='pending')
    reload = next(x for x in campaign('reload') if x['stage']=='water_receiver')
    progress = [
        ('greeting','xardas',greeting,('persona',),True),
        ('request','harad',request,('trial','help'),True),
        ('witness','vatras',[('testimony',Group.LOCAL,report['text']),
                            ('not_returned',Group.TURN,'Сведений о возвращении остальных нет.')], ('testimony','not_returned'),True),
        ('document','vatras',[('document',Group.LOCAL,doc['text']),
                             ('present',Group.TURN,'Факт предъявления бумаги не наблюдался.')],('document','present'),True),
        ('promise','pedro', [('promise',Group.LOCAL,promise['text']),
                            ('arrival',Group.TURN,'Прибытие к кораблю ещё не подтверждено.')],('promise','arrival'),True),
        ('reload','saturas',[('recheck',Group.LOCAL,reload['text']),
                             ('epoch',Group.TURN,'Подтверждения предъявления в текущем сохранении нет.')],('recheck','epoch'),False),
        ('all_needed','girion',[('island',Group.LOCAL,'Исход на острове подтверждён.'),
                                ('captain',Group.TURN,'Решение об отплытии принимает капитан.')],('island','captain'),False),
    ]
    for i,(label, actor, seed, required, pad) in enumerate(progress,1):
        active=Scope(2,1,i,actor)
        old=Scope(1,1,i,actor)
        # This excess local context is synthetic; old context is excluded even from baseline.
        extra=[
            ('weather',Group.LOCAL,'У моря дует встречный ветер, в окне виднеются низкие тучи.'),
            ('route',Group.TURN,'Раньше герой расспрашивал о дороге, но ещё не выбрал, к кому идти.'),
            ('habits',Group.PERSONA,'Любит узнавать, с кем стоит иметь дело, но не раскрывает чужих секретов.'),
        ] if pad else []
        local=[Fact(active,key,group,text,j) for j,(key,group,text) in enumerate(seed+extra)]
        foreign=Fact(Scope(2,1,i,'other'),'leak',Group.LOCAL,'Чужое наблюдение не переносится.')
        stale=Fact(old,'stale',Group.TURN,'Подтверждение из прежнего сохранения не переходит.')
        protected=Fact(active,'private',Group.OBLIGATION,'Закрытый служебный статус обещания.')
        yield label,active,tuple(local+[foreign,stale,protected]),SpeechRule(required)

def render():
    rows=[]
    for label, scope, facts, rule in fixtures():
        baseline=context_slice(scope,scope,('speech',),facts)
        candidate=scoped_context(scope,scope,('speech',),facts,rule=rule)
        b,c=baseline.model_payload(),candidate.model_payload()
        ok = candidate.complete and set(rule.required) <= {x['id'] for x in c}
        rows.append(dict(scene=label,before_facts=len(b),after_facts=len(c),before_bytes=len(compact(b)),
                         after_bytes=len(compact(c)),critical_preserved=ok,required=rule.required,
                         before_ids=[x['id'] for x in b],after_ids=[x['id'] for x in c]))
    return rows

if __name__ == '__main__':
    rows=render()
    assert all(r['critical_preserved'] for r in rows)
    print(json.dumps(rows,ensure_ascii=False))
