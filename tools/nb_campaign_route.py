"""Reproducible cross-chapter route through existing evidence-aware dialogue benches."""
import argparse
import json
from nb_scene_slice import Scope, Fact, Group
from nb_relevant_context import SpeechRule, scoped_context
from nb_city_choices import CityBench, ROLES as CITY
from nb_water_circle import WaterCircle, ROLES as WATER
from nb_late_world_response_cards import CampaignBench

SOURCE = ('https://github.com/VaanaCZ/gothic-2-addon-scripts/blob/'
          'd78aec9d5364c45b204f6f72edb56ea6b6399acb/_work/Data/Scripts/Content/Story/Dialoge/')
SOURCE_FILES = {
    'harad': 'DIA_VLK_412_Harad.d#L119-L260',
    'andre': 'DIA_MIL_311_Andre.d#L1129-L1195',
    'vatras': 'DIA_VLK_439_Vatras.d#L853-L884',
    'lares': 'DIA_VLK_449_Lares.d#L1822-L1855',
    'nefarius': 'DIA_Addon_KDW_1402_Nefarius_NW.d#L351-L422',
    'saturas': 'DIA_Addon_KDW_1400_Saturas_NW.d#L520-L598',
}

SCENARIOS = ('observed', 'no-letter', 'reload', 'no-island-proof')
OFFLINE = dict(game_actions=False, native_verified=False, quest_progress_changed=False)

class Route:
    def __init__(self, *, focused_speech=False):
        self._focused_speech = focused_speech is True
        self._authority = object()
        self._city = CityBench(self._authority)
        self._water = WaterCircle(self._authority)
        self._cards = CampaignBench(fixture_observer=self._authority)
        self._epoch = self._serial = self._world = 0
        self._zone = None
        self._active = None
        self.load()

    def load(self):
        self._epoch += 1
        self._world += 1
        self._zone = self._active = None
        self._cards.invalidate(authority=self._authority)
        self._city.load(self._epoch, authority=self._authority)
        self._water.load(self._epoch, authority=self._authority)

    def visit(self, bench, actor, chapter, evidence=()):
        zones = CITY if bench == 'city' else WATER
        component = {'city': self._city, 'water': self._water, 'cards': self._cards}[bench]
        if bench == 'cards':
            card = self._cards.cards[actor]
            zone, source = card.zone, card.roots
        else:
            zone = zones[actor][1]
            source = 'NotR 2.7 EN, не установленный NB: ' + (SOURCE + SOURCE_FILES[actor] if actor in SOURCE_FILES else 'ссылки в README исходного раздела')
        if zone != self._zone:
            self._world += 1
            self._zone = zone
        self._serial += 1
        scope = Scope(self._epoch, self._world, self._serial, actor)
        args = (scope, zone)
        if bench == 'city':
            args += (chapter, frozenset(evidence))
        elif bench == 'cards':
            args += (chapter, self._serial, frozenset(evidence))
        token = component.observe(*args, authority=self._authority)
        if token is None:
            self._active = None
            raise ValueError('invalid fixture observation')
        admitted = ({key: component.note(token, key, authority=self._authority) for key in evidence}
                    if bench == 'water' else {key: True for key in evidence})
        self._active = (component, token)
        return self._active, dict(chapter=chapter, save_epoch=self._epoch, world_epoch=self._world,
                                  actor_id=actor, evidence=admitted, source=source)

    def ask(self, turn, line):
        if turn is None or turn is not self._active:
            return dict(OFFLINE, result='stale_route', facts=[])
        component, token = turn
        reply = component.ask(token, line)
        if not self._focused_speech:
            return reply
        return _focus_observed_reply(component, token, reply)

def _focus_observed_reply(component, token, reply):
    '''Project already scope-validated facts returned by this in-process bench only.'''
    if isinstance(component, CityBench) and reply.get('response') not in ('clarify','unobserved'):
        scope = token.scope
        roles = {'local.role': Group.PERSONA, 'local.reply': Group.LOCAL}
        critical = 'local.reply'
    elif isinstance(component, WaterCircle) and reply.get('result') == 'next_step':
        scope = token
        critical = f'local.{scope.actor}.conversation'
        roles = {f'local.{scope.actor}.role': Group.PERSONA, critical: Group.LOCAL}
    elif isinstance(component, CampaignBench) and reply.get('result') in {
            'explain_without_promise','next_existing_conversation'}:
        scope = token.scope
        critical = f'relevant.{scope.actor}'
        roles = {f'persona.{scope.actor}': Group.PERSONA, f'local.{scope.actor}': Group.LOCAL,
                 critical: Group.LOCAL}
    else:
        return reply
    # The required fact must be the same observation backing the scene's actual
    # answer. A different value under the same ID cannot authorize that answer.
    rows = reply.get('facts')
    if type(rows) is not list:
        rows = []
    matches = [r for r in rows if type(r) is dict and r.get('id') == critical]
    if len(matches) == 1 and type(reply.get('text')) is str and matches[0].get('text') == reply['text']:
        facts = tuple(Fact(scope,r['id'],roles[r['id']],r['text']) for r in rows
                      if type(r) is dict and set(r)=={'id','text'} and type(r['id']) is str
                      and r['id'] in roles)
        try:
            chosen = scoped_context(scope,scope,('speech',),facts,rule=SpeechRule((critical,)))
        except ValueError:
            chosen = None
        if chosen is not None and chosen.complete:
            return dict(reply, facts=chosen.model_payload())
    return dict(OFFLINE,result='focused_context_unavailable',facts=[],
                actor=reply.get('actor','NPC'),zone=reply.get('zone','unknown'),
                text='Не могу подтвердить нужное для ответа наблюдение. Уточним его сначала.')


def campaign(scenario, question=None, *, focused_speech=False):
    if scenario not in SCENARIOS:
        raise ValueError('unknown scenario')
    route, rows = Route(focused_speech=focused_speech), []
    def scene(stage, bench, actor, chapter, evidence=(), line='Чем ты можешь помочь?'):
        turn, meta = route.visit(bench, actor, chapter, evidence)
        rows.append({'stage': stage, **route.ask(turn, line if question is None else question), **meta})

    scene('first_workshop', 'city', 'harad', 1, ('harad_orc_task',), 'Есть другой путь?')
    scene('city_service', 'city', 'andre', 1, (), 'Есть другой путь?')
    scene('vatras_letter', 'water', 'vatras', 2, ('vatras_issued_letter',))
    scene('water_guide', 'water', 'lares', 2, ('lares_ornament_ready',))
    scene('water_ritual', 'water', 'nefarius', 2, ('nefarius_finished_ritual',))
    if scenario == 'reload':
        route.load()
    scene('letter_before_presentation', 'water', 'saturas', 2)
    scene('water_receiver', 'water', 'saturas', 2, (
        ('saturas_observed_ritual',) if scenario == 'no-letter'
        else ('saturas_observed_ritual', 'saturas_saw_letter')))
    scene('fire_ritual', 'cards', 'pyrokar', 3, ('ritual_seen_complete',))
    scene('castle_report', 'cards', 'garond', 4, ('garond_dragon_report_seen',), 'Я хочу доложить.')
    scene('captain', 'cards', 'jack', 5, ('jack_handoff_observed',), 'Мне нужен капитан.')
    proof = scenario != 'no-island-proof'
    scene('island_clue', 'cards', 'pedro_irdorath', 6, ('pedro_ship_arrival_observed',) if proof else (),
          'Что ты видел на острове?')
    scene('island_departure', 'cards', 'girion_irdorath', 6, ('girion_island_outcome_observed',) if proof else (),
          'Можем отплывать?')
    return rows

if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--scenario', choices=SCENARIOS, default='observed')
    p.add_argument('--question', default=None)
    p.add_argument('--json', action='store_true')
    p.add_argument('--focused-speech', action='store_true', help='Trusted in-process context selection; offline only')
    a = p.parse_args()
    rows = campaign(a.scenario, a.question, focused_speech=a.focused_speech)
    if a.json:
        print(json.dumps(rows, ensure_ascii=False))
    else:
        for r in rows:
            print(f"{r['chapter']} | {r['actor']} | {r['zone']} | {r['text']}")
