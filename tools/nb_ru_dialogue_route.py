"""Conservative Russian routing hints. No authority, mutation, or NPC text."""
import re
import unicodedata

MAX_UTTERANCE = 500
QUOTES = str.maketrans({'«':'"', '»':'"', '“':'"', '”':'"', '„':'"', '‟':'"', "'":'"', '‘':'"', '’':'"'})
RUSSIAN = re.compile(r"[а-я]")
OBLIGATION = re.compile(
    r"\b(?:обеща(?:ю|ешь|ет|ем|ете|ют|л(?:а|и)?|ть|ние(?:м|й)?|ния|нию)|"
    r"кляну(?:сь|ться)|покля(?:нусь|лся|лась|лись)|"
    r"(?:даю|дал(?:а|и)?|держу|сдержу|сдержал(?:а|и)?)\s+(?:(?:тебе|вам|слово\s+чести)\s+)?слово|"
    r"(?:я\s+)?(?:верну|возвращу)\s+(?:(?:тебе|вам|обратно)\s+)?(?:ее|его|это|плащ|одежду|мантию|доспехи))\b"
)
MOVEMENT = re.compile(
    r"\b(?:подой(?:ди(?:те)?|ти|дешь|дет|ду|дем)|подош(?:ел|ла|ли)|"
    r"подходи(?:те|шь|ть|л(?:а|и)?)?|"
    r"иди(?:те)?|пойде(?:м|шь|те|т)|пошли|идешь|идете|шел|шла|"
    r"следуй(?:те)?|отой(?:ди(?:те)?|ти|дешь)|"
    r"встань(?:те)?|сядь(?:те)?|подвинь(?:ся|тесь)|проводи(?:те)?|отведи(?:те)?)\b"
)
WORLD = re.compile(
    r"\b(?:дай(?:те)?|отдай(?:те)?|одолжи(?:те)?|займи(?:те)?|"
    r"передай(?:те)?|верни(?:те)?|покажи(?:те)?|принеси(?:те)?|"
    r"возьми(?:те)?|открой(?:те)?|закрой(?:те)?|положи(?:те)?|"
    r"подними(?:те)?|надень(?:те)?|сними(?:те)?|уступи(?:те)?|"
    r"(?:можешь|можете|сможешь|не мог бы|не могла бы)\s+(?:мне\s+)?"
    r"(?:помочь|дать|одолжить|отдать|показать|открыть|закрыть|принести))\b"
)
REPORTED = re.compile(r"\b(?:сказа(?:л|ла|ли)|говори(?:л|ла|ли|т)|попроси(?:л|ла|ли)|услыша(?:л|ла|ли)|чужая реплика)\b")
CHAT = re.compile(
    r"(?:привет|здравствуй(?:те)?|здорово|добрый (?:день|вечер)|доброе утро|"
    r"как (?:у тебя |у вас )?дела|как (?:ты|вы)|что нового|"
    r"кто (?:ты|вы)|как тебя зовут|спасибо(?: тебе)?|благодарю|"
    r"что за жетон на стойке|что это за место|где я|"
    r"как (?:пройти к|открыть) [а-я]+(?: [а-я]+){0,3})[!?.,… ]*\Z"
)


def route_hints(text):
    """Recognize only bounded fragments; unknown and indirect quotes require clarification."""
    if type(text) is not str or not 1 <= len(text) <= MAX_UTTERANCE:
        return ()
    if any(unicodedata.category(c).startswith("C") for c in text):
        return ()
    t = unicodedata.normalize("NFC", text).casefold().replace("ё","е").translate(QUOTES)
    t = " ".join(t.split())
    if not RUSSIAN.search(t) or re.search(r"[a-z<>]", t) or t.count('"') % 2:
        return ()
    parts = t.split('"')
    outside = " ".join(parts[::2]).strip()
    if any(OBLIGATION.search(q) or MOVEMENT.search(q) or WORLD.search(q) for q in parts[1::2]):
        # A reported command is not the player's command. Mixed explicit/quoted
        # intents are also unsafe to interpret automatically.
        return ()
    hints = []
    if MOVEMENT.search(outside):
        hints.append("approach")
    if WORLD.search(outside):
        hints.append("world_action")
    if OBLIGATION.search(outside):
        hints.append("promise")
    if hints:
        return () if REPORTED.search(outside) else tuple(hints)
    # A short greeting or explicit benign question can use a bounded speech
    # context. Unknown text is not treated as an action, or even sent to a model.
    return ("speech",) if len(parts) == 1 and CHAT.fullmatch(outside) else ()

# These explicit spellings are review-only. Do not repair words by edit distance:
# in particular "подайте" might mean hand something over, not "подойди".
ACTION_FORMS = re.compile(
    r"\b(?:приблиз(?:ься|ьтесь|иться)|приближаться|подойд(?:ите|ешь|ет)|"
    r"подойти|подходить|подходи(?:те)?|отойд(?:ите|и|ешь)|"
    r"отойди(?:те)?|шагни(?:те)?|подойди(?:те)?|"
    r"(?:подой|по|под|по-дой)[- ]+ди(?:те)?|"
    r"встань(?:те)?|останови(?:сь|тесь)|постой(?:те)?|"
    r"подожди(?:те)?|перейди(?:те)?|перейти|"
    r"отдавать|передавать|надевать|показать|покажешь|"
    r"дать|дашь|дадите|одолжить|одолжишь|одолжите|"
    r"принести|принесешь|приоткрой(?:те)?)\b"
)
AMBIGUOUS_ASR = re.compile(r"\b(?:подай(?:те)?|падай(?:те)?|подай[\s-]+те)\b")
OBLIGATION_FORMS = re.compile(
    r"\b(?:обеща(?:нии|ниях)|"
    r"я\s+(?:(?:тебе|вам)\s+)?(?:обязуюсь|берусь)\s+вернуть|"
    r"(?:я\s+)?(?:верну|возвращу)\s+(?:позже|завтра|потом|обязательно)\b|"
    r"(?:держать|сдержать|сдержишь|сдержите|держишь)\s+(?:свое\s+|данное\s+)?слово|"
    r"(?:о|об)\s+(?:нашем|своем|твоем|вашем)\s+(?:уговоре|обещании)|"
    r"договорились\s*,?\s*(?:что|верну|вернешь|вернете))\b"
)
INQUIRY = re.compile(
    r"^(?:(?:ну|слушай|слушайте)[, ]+)?(?:"
    r"(?:куда|зачем|когда|почему|где)\b|"
    r"(?:ты|вы)\s+(?:уже|все еще|почему|куда|когда|зачем)\b|"
    r"(?:помнишь|помните)\b|(?:что|о чем)\s+(?:ты|мы|вы)\s+(?:обещал|договорил))"
)
# Whole-line explicit ability questions, separate from ordinary polite requests.
APPROACH_ABILITY = re.compile(
    r"(?:можно (?:тебе|вам) подойти(?: ко мне| сюда)?|"
    r"подойди(?: ко мне| сюда)?)\?")
WITHHOLD = re.compile(
    r"\bне\s+(?:надо|нужно|подходи(?:те)?|подходить|иди(?:те)?|отходи(?:те)?|"
    r"передавай(?:те)?|отдавай(?:те)?|открывай(?:те)?|обещаю|обещал(?:а|и)?|"
    r"верну|сдержу|сдержишь|возвращай(?:те)?|возьму)\b"
)
POLITE_REQUEST = re.compile(
    r"^(?:(?:ты |вы )?мож(?:ешь|ете)|не мог(?:ли|ла)? бы|будь(?:те)? добр(?:ы|а)?)[, ]+"
)
ACTION_REQUEST = re.compile(
    r"\b(?:подойди(?:те)?|подойдите|приблизь(?:ся|тесь)|шагни(?:те)?|"
    r"(?:(?:подой|по|под|по-дой)[- ]+ди)(?:те)?|"
    r"дай(?:те)?|отдай(?:те)?|покажи(?:те)?|покажешь|передай(?:те)?|"
    r"одолжи(?:те|шь)?|открой(?:те)?|закрой(?:те)?|"
    r"принеси(?:те)?|дашь|дадите|проводи(?:те)?|постой(?:те)?|иди(?:те)?)\b"
)
POLITE = re.compile(r"^(?:(?:ну|слушай|слушайте|извини|извините|пожалуйста)[, ]+){1,2}")
CHAT_MORE = re.compile(
    r"(?:ну[, ]+)?(?:как поживаешь|как поживаете|как жизнь|рад тебя видеть|"
    r"рад вас видеть|добрый вечер вам|большое спасибо|расскажи о себе|"
    r"что тут происходит|зачем здесь этот жетон|для чего жетон на стойке)[!?.,… ]*\Z"
)


def asr_guard(normalized, asr):
    """ASR metadata only reduces permission; even a 'high' label is not trusted."""
    if asr is None:
        return True
    if type(asr) is not dict or set(asr) != {"confidence", "alternatives"}:
        raise ValueError("invalid_asr_envelope")
    alternatives = asr["alternatives"]
    if (type(asr["confidence"]) is not str
            or asr["confidence"] not in {"high", "low", "unknown"}
            or type(alternatives) is not list or len(alternatives) > 2
            or any(type(a) is not str or not 1 <= len(a) <= MAX_UTTERANCE for a in alternatives)):
        raise ValueError("invalid_asr_envelope")
    # We cannot know which differing transcript is correct. Punctuation other than
    # a terminal full stop and outer whitespace may change speech act or quotation.
    return asr["confidence"] == "high" and all(
        _normalize(a) is not None
        and _normalize(a).rstrip(". ") == (normalized or "").rstrip(". ")
        for a in alternatives
    )


def _normalize(text):
    if (type(text) is not str or not 1 <= len(text) <= MAX_UTTERANCE
            or any(unicodedata.category(c).startswith("C") for c in text)):
        return None
    t = " ".join(unicodedata.normalize("NFC", text).casefold().replace("ё","е").translate(QUOTES).split())
    if not RUSSIAN.search(t) or re.search(r"[a-z<>`]", t) or t.count('"') % 2:
        return None
    return t


def classify(text, asr=None):
    """Return bounded lane hints and display subtype, never authorize a command."""
    t = _normalize(text)
    if not asr_guard(t, asr) or t is None:
        return (), "asr_uncertain" if asr is not None else "unclear"
    primary = route_hints(text)
    parts = t.split('"')
    outside = POLITE.sub("", " ".join(parts[::2]).strip())
    if AMBIGUOUS_ASR.search(outside):
        return (), "asr_ambiguous_word"
    direct = list(primary) if "speech" not in primary else []
    if (ACTION_FORMS.search(outside) and not re.fullmatch(r"как (?:пройти к|открыть) [а-я]+(?: [а-я]+){0,3}[!?.,… ]*",outside)
            and not any(h in {"approach", "world_action"} for h in direct)):
        direct.append("world_action")
    if OBLIGATION_FORMS.search(outside) and "promise" not in direct:
        direct.append("promise")
    if len(parts) != 1 and (direct or any(
        route_hints(quoted) or ACTION_FORMS.search(quoted) or OBLIGATION_FORMS.search(quoted)
        or AMBIGUOUS_ASR.search(quoted) for quoted in parts[1::2]
    )):
        return (), "quoted_or_reported"
    if direct:
        if REPORTED.search(outside):
            return (), "quoted_or_reported"
        if "promise" in direct and len(direct) > 1:
            return tuple(direct), "compound"
        if WITHHOLD.search(outside):
            return tuple(direct), "negated_or_withheld"
        if INQUIRY.search(outside) or APPROACH_ABILITY.fullmatch(outside):
            return tuple(direct), "obligation_query" if "promise" in direct else "action_query"
        if "promise" in direct and re.search(r"\b(?:что|когда|о чем|ли)\b.*\b(?:обеща\w+|договорил\w+)",outside):
            return tuple(direct), "obligation_query"
        if "promise" in direct:
            return tuple(direct), "obligation_mentioned"
        request_like = ACTION_REQUEST.search(outside) or POLITE_REQUEST.search(outside)
        return tuple(direct), "action_request_candidate" if request_like else "action_mentioned"
    # This additional speech grammar stays an exact whole utterance allowlist.
    return (("speech",), "speech") if primary or (len(parts) == 1 and CHAT_MORE.fullmatch(outside)) else ((), "unclear")
