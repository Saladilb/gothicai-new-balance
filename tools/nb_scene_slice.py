"""Bounded deterministic context slicing; never an action or receipt authorizer."""
from dataclasses import dataclass
from enum import Enum
import json
import re
import unicodedata

MAX_NODES = 256
MAX_TEXT = 384
MAX_EDGE_COUNT = 4
MAX_SPEECH_BYTES = 1100
MAX_KEYS = 8
KEY = re.compile(r"[a-zA-Z0-9_.:-]{1,80}\Z")


class Lane(Enum):
    SPEECH = "speech"
    ACTION = "action_review"
    OBLIGATION = "obligation_review"
    UNCERTAIN = "clarify"


class Group(Enum):
    PERSONA = "persona"
    LOCAL = "local"
    TURN = "recent_dialogue"
    ACTION = "action_preconditions"
    OBLIGATION = "private_obligation"


@dataclass(frozen=True)
class Scope:
    branch_epoch: int
    world_epoch: int
    scene: int
    actor: str

    def valid(self):
        return (all(type(v) is int and 0 < v <= 2**63 - 1
                    for v in (self.branch_epoch, self.world_epoch, self.scene))
                and type(self.actor) is str and KEY.fullmatch(self.actor) is not None)


@dataclass(frozen=True)
class Fact:
    scope: Scope
    id: str
    group: Group
    text: str
    # Lower number is a more recent or more useful fact, prepared by the world snapshot.
    priority: int = 0
    links: tuple = ()


VISIBLE = frozenset({Group.PERSONA, Group.LOCAL, Group.TURN})
PROTECTED = {Lane.ACTION: Group.ACTION, Lane.OBLIGATION: Group.OBLIGATION}
ROOTS = {Lane.SPEECH: VISIBLE, Lane.ACTION: frozenset({Group.ACTION}),
         Lane.OBLIGATION: frozenset({Group.OBLIGATION})}
LIMITS = {Group.PERSONA: 1, Group.LOCAL: 2, Group.TURN: 2,
          Group.ACTION: 4, Group.OBLIGATION: 4}


@dataclass(frozen=True)
class Slice:
    lane: Lane
    speech: tuple
    # These are references for separate trusted validation, never data supplied to speech/model.
    validation_ids: tuple
    complete: bool

    def model_payload(self):
        return [{"id": f.id, "text": f.text} for f in self.speech]


def compact(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), sort_keys=True).encode("utf-8")


def choose_lane(hints):
    """Untrusted semantics may make a route stricter, never elevate native permissions.

    An empty/unknown interpretation asks for clarification. An explicit compound
    obligation+action is kept out of speech and forwarded only as ambiguous.
    """
    if type(hints) not in (tuple, list) or not 1 <= len(hints) <= 3:
        return Lane.UNCERTAIN
    if any(type(h) is not str or h not in ("speech", "approach", "world_action", "promise") for h in hints):
        return Lane.UNCERTAIN
    move = any(h in ("approach", "world_action") for h in hints)
    oath = "promise" in hints
    if move and oath:
        return Lane.UNCERTAIN
    if move:
        return Lane.ACTION
    if oath:
        return Lane.OBLIGATION
    return Lane.SPEECH


def context_slice(scope, observed_scope, hints, facts):
    if (type(scope) is not Scope or type(observed_scope) is not Scope or not scope.valid()
            or not observed_scope.valid() or scope != observed_scope):
        raise ValueError("stale_or_wrong_scene")
    lane = choose_lane(hints)
    if lane == Lane.UNCERTAIN:
        return Slice(lane, (), (), False)
    if type(facts) not in (tuple, list) or len(facts) > MAX_NODES:
        raise ValueError("invalid_context_graph_size")
    nodes = {}
    for f in facts:
        if type(f) is not Fact or type(f.scope) is not Scope:
            raise ValueError("invalid_context_fact")
        if f.scope != scope:
            continue
        if (type(f.id) is not str or not KEY.fullmatch(f.id) or f.id in nodes
                or type(f.group) is not Group or type(f.priority) is not int or f.priority < 0
                or type(f.text) is not str or not 0 < len(f.text) <= MAX_TEXT
                or any(unicodedata.category(c).startswith("C") for c in f.text)
                or type(f.links) is not tuple or len(f.links) > MAX_EDGE_COUNT
                or any(type(link) is not str or not KEY.fullmatch(link) for link in f.links)):
            raise ValueError("invalid_context_fact")
        nodes[f.id] = f

    group_limit = dict(LIMITS)
    roots = sorted((f for f in nodes.values() if f.group in ROOTS[lane]),
                   key=lambda f: (f.priority, f.id))
    speech, refs, used = [], [], set()
    complete = bool(roots)
    todo = [(f, 0) for f in roots]
    for f, hops in todo:
        if f.id in used:
            continue
        if not group_limit[f.group] or len(used) >= MAX_KEYS:
            if lane != Lane.SPEECH:
                complete = False
            continue
        if lane == Lane.SPEECH:
            if len(compact([{"id": x.id, "text": x.text} for x in (*speech, f)])) > MAX_SPEECH_BYTES:
                continue
            speech.append(f)
        else:
            refs.append(f.id)
        used.add(f.id)
        group_limit[f.group] -= 1
        for key in f.links:
            target = nodes.get(key)
            allowed = VISIBLE if lane == Lane.SPEECH else VISIBLE | {PROTECTED[lane]}
            if hops < 1 and target and target.group in allowed:
                todo.append((target, hops + 1))
            elif lane != Lane.SPEECH and key not in used:
                complete = False
    return Slice(lane, tuple(speech), tuple(refs), complete and bool(used))
