"""Opt-in context policy for a trusted scene adapter; no game or provider authority."""
from dataclasses import dataclass, replace
from nb_scene_slice import (Group, Lane, VISIBLE, context_slice, choose_lane,
                            Fact, KEY, Slice, MAX_NODES)

@dataclass(frozen=True)
class SpeechRule:
    # Must be authored/selected by the trusted adapter, never accepted from speech or a model.
    required: tuple[str, ...]
    supplementary: tuple[str, ...] = ()


def scoped_context(scope, observed_scope, hints, facts, *, rule=None):
    """Prune topical speech; non-speech lanes retain unchanged bounded review.

    An absent rule leaves legacy behavior. A broken authored rule fails closed,
    not as a saving. Facts still have to pass the legacy scope and size limits.
    """
    base = context_slice(scope, observed_scope, hints, facts)
    if rule is None or choose_lane(hints) != Lane.SPEECH:
        return base
    if type(rule) is not SpeechRule or type(rule.required) is not tuple or type(rule.supplementary) is not tuple:
        raise ValueError('invalid_speech_rule')
    keys = rule.required + rule.supplementary
    if (not rule.required or len(keys) > MAX_NODES
            or any(type(k) is not str or not KEY.fullmatch(k) for k in keys)
            or len(keys) != len(set(keys))):
        raise ValueError('invalid_speech_rule')
    required = frozenset(rule.required)
    rank = {key: i for i,key in enumerate(keys)}
    # All source nodes already went through the existing graph validation.
    matched = tuple(replace(f, priority=rank[f.id], links=()) for f in facts
                    if type(f) is Fact and f.scope==scope and f.id in rank and f.group in VISIBLE)
    answer = context_slice(scope, observed_scope, hints, matched)
    if not required <= {f.id for f in answer.speech}:
        return Slice(Lane.SPEECH, (), (), False)
    return answer
