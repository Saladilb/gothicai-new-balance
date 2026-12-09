from dataclasses import replace
from pathlib import Path
import re
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from nb_scene_slice import (
    Fact, Group, Lane, Scope, MAX_NODES, MAX_SPEECH_BYTES, choose_lane, compact, context_slice,
)

SCENE = Scope(4, 17, 91, "XARDAS")


def mock_scene():
    facts = [
        Fact(SCENE, "who", Group.PERSONA, "Ксардас говорит коротко и не любит лишних объяснений."),
        Fact(SCENE, "here", Group.LOCAL, "Игрок рядом с пентаграммой.", links=("seal",)),
        Fact(SCENE, "ask", Group.TURN, "Игрок только что поздоровался."),
        Fact(SCENE, "route", Group.ACTION, "Сверить позицию, режим диалога, доступный путь.", links=("here",)),
        Fact(SCENE, "seal", Group.OBLIGATION, "Ксардас не хочет, чтобы другие узнали о его роли.", links=("who",)),
    ]
    for i in range(50):
        scope = SCENE if i < 10 else replace(SCENE, scene=SCENE.scene + 1 + i)
        facts.append(Fact(scope, f"extra{i:02}", Group.LOCAL,
                          f"Постороннее наблюдение {i}: дождь, дорога, склад и товары неподалёку.", i + 10))
    return facts


def fake_full(catalog):
    return [{"id": f.id, "text": f.text} for f in catalog]


def counts(rows):
    raw = compact(rows)
    return len(raw), len(re.findall(r"\w+|[^\w\s]", raw.decode("utf-8")))


class SliceTests(unittest.TestCase):
    def plan(self, hints, facts=None, scope=SCENE):
        return context_slice(SCENE, scope, hints, mock_scene() if facts is None else facts)

    def test_speech_has_nearby_roots_and_no_private_path(self):
        plan = self.plan(["speech"])
        self.assertEqual(plan.lane, Lane.SPEECH)
        self.assertEqual([x["id"] for x in plan.model_payload()], ["ask", "here", "who", "extra00"])
        self.assertTrue(plan.complete)
        self.assertEqual(plan.validation_ids, ())
        self.assertNotIn("seal", compact(plan.model_payload()).decode())

    def test_actions_and_obligations_have_own_trusted_packet_no_model_payload(self):
        for hints, lane, ids in (
            (["speech", "approach"], Lane.ACTION, ("route", "here")),
            (["world_action"], Lane.ACTION, ("route", "here")),
            (["promise"], Lane.OBLIGATION, ("seal", "who")),
        ):
            with self.subTest(hints=hints):
                plan = self.plan(hints)
                self.assertEqual(plan.lane, lane)
                self.assertEqual(plan.validation_ids, ids)
                self.assertEqual(plan.model_payload(), [])
        # The visible action dependency itself points at a private obligation.
        # Mark the trusted plan incomplete rather than projecting the private fact.
        self.assertFalse(self.plan(["approach"]).complete)
        self.assertTrue(self.plan(["promise"]).complete)

    def test_uncertain_compound_and_arbitrary_intent_do_not_fall_through(self):
        for hints in ([], ["approach", "promise"], ["идёт"], "speech", [{"result": "started"}]):
            with self.subTest(hints=hints):
                p = self.plan(hints)
                self.assertEqual((p.lane, p.model_payload(), p.validation_ids),
                                 (Lane.UNCERTAIN, [], ()))
        self.assertEqual(choose_lane(["speech", "approach"]), Lane.ACTION)

    def test_scene_world_actor_branch_every_dimension(self):
        for scope in (replace(SCENE, world_epoch=18), replace(SCENE, branch_epoch=3),
                      replace(SCENE, scene=92), replace(SCENE, actor="VATERS"),
                      replace(SCENE, branch_epoch=True)):
            with self.subTest(scope=scope), self.assertRaisesRegex(ValueError, "stale"):
                self.plan(["speech"], scope=scope)
        other = replace(SCENE, actor="VATERS")
        p = self.plan(["speech"], [Fact(other, "forbidden_identity", Group.LOCAL, "нерелевантно")])
        self.assertFalse(p.complete)
        self.assertEqual(p.model_payload(), [])

    def test_deterministic_order_cycles_missing_links_and_bounded_size(self):
        facts = mock_scene()
        self.assertEqual(self.plan(["speech"], facts), self.plan(["speech"], list(reversed(facts))))
        p = self.plan(["approach"], [Fact(SCENE, "cycle", Group.ACTION, "x", links=("cycle",))])
        self.assertEqual(p.validation_ids, ("cycle",))
        self.assertTrue(p.complete)
        p = self.plan(["approach"], [Fact(SCENE, "cycle", Group.ACTION, "x", links=("missing",))])
        self.assertFalse(p.complete)
        self.assertEqual(p.model_payload(), [])
        with self.assertRaises(ValueError):
            self.plan(["speech"], [facts[0]] * (MAX_NODES + 1))
        with self.assertRaises(ValueError):
            self.plan(["speech"], [facts[0], facts[0]])
        p = self.plan(["speech"], [Fact(SCENE, f"x{i}", Group.LOCAL, "д" * 380) for i in range(5)])
        self.assertLessEqual(len(compact(p.model_payload())), MAX_SPEECH_BYTES)

    def test_count_baseline_and_actual_model_eligible_payload(self):
        facts = mock_scene()
        full_count = counts(fake_full(facts))
        for hints in (["speech"], ["approach"], ["promise"]):
            self.assertLess(counts(self.plan(hints, facts).model_payload())[0], full_count[0])


if __name__ == "__main__":
    unittest.main()
