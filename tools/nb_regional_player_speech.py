"""Small, scene-local language adapter; never observes evidence or calls a provider."""
from dataclasses import dataclass
import re

from nb_ru_dialogue_route import POLITE, _normalize, classify

# Whole-clause patterns are restricted to deliberately supported actions.
# No wildcard matches arbitrary words; there is no fuzzy name or numeric parsing here.
REQUEST = r'(?:я хочу |хочу |давай(?:те)? )?'
ASK = r'(?:спрос(?:ить|им)|расспрос(?:ить|им)|поговор(?:ить|им))'
NEGATIVE = re.compile(r'\b(?:не|нет|ни|никто|ничего|никогда|никак)\b')
UNCERTAIN = re.compile(r'\b(?:наверное|похоже|возможно|вроде|кажется|либо|или|но|зато)\b')
RULES = {
    'pirates': {
        'ask_samuel': (REQUEST + ASK + ' (?:у |с )?самуэл(?:я|ем)',
                       'можно поговорить с самуэлем'),
        'ask_for_lead': ('что (?:ты )?слышал(?: от фрэнсиса)?',
                         'о чем говорил фрэнсис',
                         REQUEST + 'узнать что ты слышал'),
        'show_ledger': (r'(?:я )?хочу показать (?:тебе )?(?:расчетную )?книгу',
                        r'давай покажу (?:тебе )?(?:расчетную )?книгу'),
        'keep_private': (r'(?:я )?оставлю (?:эту )?книгу у себя',),
        'ask_about_entries': ('что означают (?:эти )?(?:строки|записи)(?: в книге)?',
                              'что значат (?:эти )?(?:строки|записи)(?: в книге)?'),
        'ask_francis_about_ledger': (REQUEST + ASK + ' с фрэнсисом о книге',
                                     r'(?:я )?хочу спросить фрэнсиса о книге'),
        'drop_topic': ('сменим тему',),
    },
    'recon': {
        'biff': (REQUEST + ASK + ' (?:у |с )?бифф(?:а|ом)(?: об условиях)?',
                 r'(?:я )?хочу узнать условия биффа'),
        'oric': (REQUEST + ASK + ' (?:у |с )?орик(?:а|ом)(?: о разведке)?',),
        'cipher': (REQUEST + ASK + ' (?:у |с )?сайфер(?:а|ом)',),
        'garond': (REQUEST + r'верн(?:уться|емся) к гаронду',),
    },
}
PATTERNS = {slot: {key: tuple(re.compile(pattern) for pattern in forms)
                   for key, forms in actions.items()} for slot, actions in RULES.items()}


@dataclass(frozen=True)
class Decision:
    owner: object
    revision: int
    slot: str
    scene: object
    key: str


def resolve(menu, text):
    active = menu.active
    if active not in PATTERNS:
        return None
    raw = _normalize(text)
    if raw is None or '"' in raw or NEGATIVE.search(raw) or UNCERTAIN.search(raw):
        return None
    _, subtype = classify(text)
    if subtype in {'asr_ambiguous_word', 'negated_or_withheld', 'quoted_or_reported',
                   'compound', 'obligation_mentioned', 'obligation_query'}:
        return None
    if '…' in raw or '..' in raw or re.search(r'[?!.]{2,}$', raw):
        return None
    phrase = POLITE.sub('', raw).rstrip('?.!').strip()
    if any(c in phrase for c in '.!?,;:/') or raw.count('?') > 1:
        return None
    hits = {key for key, forms in PATTERNS[active].items() if any(form.fullmatch(phrase) for form in forms)}
    if len(hits) != 1:
        return None
    key, = hits
    if key not in {option.key for option in menu.options()}:
        return None
    return Decision(menu, menu.turn_revision, active, menu.slots[active].turn, key)


def apply(menu, decision):
    if (type(decision) is not Decision or decision.owner is not menu
            or decision.slot not in PATTERNS or decision.slot != menu.active
            or decision.revision != menu.turn_revision
            or decision.scene is not menu.slots[menu.active].turn
            or decision.key not in PATTERNS[menu.active]):
        return False
    return menu.choose(decision.key)
