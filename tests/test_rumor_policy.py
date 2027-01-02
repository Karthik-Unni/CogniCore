"""Deterministic unit tests for the opt-in fidelity-aware rumor credibility policy."""

from __future__ import annotations

import copy
import random

import pytest
from pydantic import ValidationError

from cognicore.rumors.rumor_system import (
    Rumor,
    RumorCredibilityPolicy,
    RumorDecision,
    RumorTracker,
    evaluate_rumor_acceptance,
)


class ScriptedRng:
    """Deterministic RNG recording every random() draw in order."""

    def __init__(self, draws: list[float]):
        self._draws = list(draws)
        self.calls = 0

    def random(self) -> float:
        if self.calls >= len(self._draws):
            raise AssertionError("Unexpected extra RNG draw")
        value = self._draws[self.calls]
        self.calls += 1
        return value


def _make_rumor(
    rumor_id: str = "rumor_1",
    *,
    fidelity: float = 0.8,
    content: str = "Marcus met someone at the gate.",
    raw_fact: dict | None = None,
) -> Rumor:
    return Rumor(
        id=rumor_id,
        origin_agent_id="origin_npc",
        about_agent_id="target_npc",
        content=content,
        fidelity=fidelity,
        timestamp=1.0,
        raw_fact=raw_fact
        if raw_fact is not None
        else {"secret_code": "TOP-SECRET-VALUE", "nested": ["vault_key"]},
    )


class TestPolicyValidation:
    def test_defaults_and_immutability(self) -> None:
        policy = RumorCredibilityPolicy()
        assert policy.mode == "default"
        assert policy.trust_weight == pytest.approx(0.4)
        assert policy.fidelity_weight == pytest.approx(0.6)
        assert policy.min_probability == pytest.approx(0.05)
        assert policy.max_probability == pytest.approx(0.95)
        with pytest.raises(ValidationError):
            policy.trust_weight = 0.5  # type: ignore[misc]

    @pytest.mark.parametrize(
        "kwargs",
        [
            {"mode": "invalid"},
            {"trust_weight": float("nan"), "fidelity_weight": 0.5},
            {"trust_weight": float("inf"), "fidelity_weight": 0.0},
            {"trust_weight": float("-inf"), "fidelity_weight": 1.0},
            {"min_probability": float("nan")},
            {"max_probability": float("inf")},
            {"trust_weight": -0.1, "fidelity_weight": 1.1},
            {"trust_weight": 1.2, "fidelity_weight": -0.2},
            {"trust_weight": 0.5, "fidelity_weight": 0.4},
            {"trust_weight": 0.7, "fidelity_weight": 0.7},
            {"min_probability": -0.01},
            {"max_probability": 1.01},
            {"min_probability": 0.8, "max_probability": 0.2},
            {"trust_weight": True, "fidelity_weight": 0.0},
            {"fidelity_weight": False, "trust_weight": 1.0},
            {"min_probability": False},
            {"max_probability": True},
            {"unknown_option": 123},
        ],
    )
    def test_invalid_policy_configuration_rejected(self, kwargs: dict) -> None:
        with pytest.raises(ValidationError):
            RumorCredibilityPolicy(**kwargs)

    @pytest.mark.parametrize("bad_trust", [float("nan"), float("inf"), float("-inf"), True, "0.5"])
    def test_invalid_source_trust_rejected(self, bad_trust: object) -> None:
        with pytest.raises(ValueError, match="finite number"):
            evaluate_rumor_acceptance(_make_rumor(), "speaker", bad_trust, rng=ScriptedRng([0.5]))

    def test_invalid_policy_type_rejected(self) -> None:
        with pytest.raises(TypeError, match="RumorCredibilityPolicy"):
            RumorTracker("listener", policy={"mode": "fidelity_aware"})  # type: ignore[arg-type]
        with pytest.raises(TypeError, match="RumorCredibilityPolicy"):
            evaluate_rumor_acceptance(
                _make_rumor(),
                "speaker",
                0.2,
                policy="fidelity_aware",
                rng=ScriptedRng([0.5]),  # type: ignore[arg-type]
            )


class TestDefaultPolicyCompatibility:
    def test_low_trust_early_rejection_and_draw_order(self) -> None:
        tracker = RumorTracker("listener")
        rumor = _make_rumor(fidelity=1.0)

        rng_reject = ScriptedRng([0.7999])
        assert tracker.hear_rumor(rumor, "speaker", -0.5, rng=rng_reject) is False
        assert rng_reject.calls == 1
        assert rumor.id not in tracker.known_rumors
        decision = tracker.get_last_decision()
        assert decision is not None
        assert decision.policy_mode == "default"
        assert decision.outcome == "rejected_low_trust"
        assert decision.accepted is False
        assert decision.accept_probability is None
        assert decision.random_draw == pytest.approx(0.7999)

        # Draw exactly 0.8 bypasses the < 0.8 rejection and consumes a second draw.
        rng_pass = ScriptedRng([0.8, 0.575])
        assert tracker.hear_rumor(rumor, "speaker", -0.5, rng=rng_pass) is True
        assert rng_pass.calls == 2
        assert rumor.id in tracker.known_rumors
        decision = tracker.get_last_decision()
        assert decision is not None
        assert decision.outcome == "accepted"
        assert decision.accept_probability == pytest.approx(0.575)
        assert decision.random_draw == pytest.approx(0.575)

    def test_threshold_minus_0_3_skips_low_trust_draw(self) -> None:
        rng = ScriptedRng([0.625])
        decision = evaluate_rumor_acceptance(_make_rumor(), "speaker", -0.3, rng=rng)
        assert rng.calls == 1
        assert decision.outcome == "accepted"
        assert decision.accept_probability == pytest.approx(0.625)

    def test_default_probability_bounds_and_raw_trust_compatibility(self) -> None:
        rng_low = ScriptedRng([0.1])
        low = evaluate_rumor_acceptance(_make_rumor(), "speaker", -3.0, rng=ScriptedRng([0.9, 0.1]))
        assert low.accept_probability == pytest.approx(0.1)
        assert low.bounded_trust == pytest.approx(-1.0)
        assert low.accepted is True

        # Raw trust > 1.0 preserves legacy clamp ceiling (0.99), while bounded_trust is 1.0.
        high = evaluate_rumor_acceptance(_make_rumor(), "speaker", 1.5, rng=ScriptedRng([0.99]))
        assert high.accept_probability == pytest.approx(0.99)
        assert high.bounded_trust == pytest.approx(1.0)
        assert high.accepted is True

        # Strictly above ceiling rejects without clamping errors.
        above = evaluate_rumor_acceptance(_make_rumor(), "speaker", 1.5, rng=ScriptedRng([0.9901]))
        assert above.outcome == "rejected_probability"
        assert above.accepted is False

        # Neutral trust uses 0.7 exactly.
        neutral = evaluate_rumor_acceptance(_make_rumor(), "speaker", 0.0, rng=rng_low)
        assert neutral.accept_probability == pytest.approx(0.7)
        assert neutral.trust_weight is None
        assert neutral.fidelity_weight is None

    def test_default_existing_rumor_update_rules_and_rng_order(self) -> None:
        tracker = RumorTracker("listener")
        base = _make_rumor("rumor_u", fidelity=0.5, content="initial")
        tracker.hear_rumor(base, "alice", 0.5, rng=ScriptedRng([0.0]))

        # Lower fidelity and non-high trust retains existing without drawing RNG.
        rng_none = ScriptedRng([])
        weaker = _make_rumor("rumor_u", fidelity=0.3, content="weaker")
        assert tracker.hear_rumor(weaker, "bob", 0.5, rng=rng_none) is False
        assert rng_none.calls == 0
        assert tracker.known_rumors["rumor_u"].content == "initial"
        assert tracker.get_last_decision().outcome == "retained_existing"  # type: ignore[union-attr]

        # Higher fidelity updates existing without drawing RNG.
        stronger = _make_rumor("rumor_u", fidelity=0.8, content="stronger")
        assert tracker.hear_rumor(stronger, "carol", 0.1, rng=rng_none) is True
        assert tracker.known_rumors["rumor_u"].content == "stronger"
        assert tracker.get_last_decision().outcome == "updated_existing"  # type: ignore[union-attr]

        # Source trust > 0.5 updates even when fidelity is lower.
        trusted_low = _make_rumor("rumor_u", fidelity=0.2, content="trusted-overwrite")
        assert tracker.hear_rumor(trusted_low, "dave", 0.51, rng=rng_none) is True
        assert tracker.known_rumors["rumor_u"].content == "trusted-overwrite"

        # Under default mode, trust < -0.3 still consumes 1 RNG draw before update check.
        rng_low = ScriptedRng([0.5])
        higher_from_distrusted = _make_rumor("rumor_u", fidelity=0.95, content="blocked")
        assert tracker.hear_rumor(higher_from_distrusted, "eve", -0.5, rng=rng_low) is False
        assert rng_low.calls == 1
        assert tracker.known_rumors["rumor_u"].content == "trusted-overwrite"
        assert tracker.get_last_decision().outcome == "rejected_low_trust"  # type: ignore[union-attr]


class TestFidelityAwarePolicy:
    def test_equation_across_trust_and_fidelity_matrix(self) -> None:
        policy = RumorCredibilityPolicy(
            mode="fidelity_aware",
            trust_weight=0.4,
            fidelity_weight=0.6,
            min_probability=0.05,
            max_probability=0.95,
        )
        cases = [
            (1.0, 1.0, 0.95),  # raw 1.0 -> clamped to max_probability
            (0.8, 1.0, 0.95),  # raw 0.96 -> clamped to max_probability
            (1.0, 0.1, 0.46),  # trusted NPC spreading heavily distorted rumor
            (0.8, 0.1, 0.42),  # high trust, low fidelity
            (0.0, 0.5, 0.50),  # neutral trust, neutral fidelity
            (-0.8, 1.0, 0.64),  # low trust, high fidelity
            (-0.8, 0.1, 0.10),  # low trust, low fidelity
            (-1.0, 0.0, 0.05),  # raw 0.0 -> clamped to min_probability
            (2.0, 0.5, 0.70),  # trust clamped to +1.0
            (-2.0, 0.5, 0.30),  # trust clamped to -1.0
        ]
        for trust, fidelity, expected_prob in cases:
            rng_accept = ScriptedRng([expected_prob - 1e-9])
            accepted = evaluate_rumor_acceptance(
                _make_rumor(fidelity=fidelity),
                "speaker",
                trust,
                policy=policy,
                rng=rng_accept,
            )
            assert rng_accept.calls == 1
            assert accepted.policy_mode == "fidelity_aware"
            assert accepted.accept_probability == pytest.approx(expected_prob)
            assert accepted.accepted is True
            assert accepted.outcome == "accepted"
            assert accepted.trust_weight == pytest.approx(0.4)
            assert accepted.fidelity_weight == pytest.approx(0.6)

            rng_reject = ScriptedRng([expected_prob + 1e-9])
            rejected = evaluate_rumor_acceptance(
                _make_rumor(fidelity=fidelity),
                "speaker",
                trust,
                policy=policy,
                rng=rng_reject,
            )
            assert rng_reject.calls == 1
            assert rejected.accepted is False
            assert rejected.outcome == "rejected_probability"

        # Exact equality draw == accept_probability accepts (inclusive <= boundary).
        exact_rng = ScriptedRng([0.5])
        exact = evaluate_rumor_acceptance(
            _make_rumor(fidelity=0.5), "speaker", 0.0, policy=policy, rng=exact_rng
        )
        assert exact.accept_probability == 0.5
        assert exact.accepted is True

    def test_trusted_npc_distorted_rumor_rejected_at_boundary(self) -> None:
        policy = RumorCredibilityPolicy(mode="fidelity_aware")
        tracker = RumorTracker("listener", policy=policy)
        distorted = _make_rumor("rumor_distorted", fidelity=0.1)

        # Default policy accepts at draw 0.5 (prob 0.95); fidelity-aware rejects (prob 0.46).
        default_tracker = RumorTracker("listener_default")
        assert default_tracker.hear_rumor(distorted, "trusted", 1.0, rng=ScriptedRng([0.5])) is True

        rng_reject = ScriptedRng([0.4601])
        assert tracker.hear_rumor(distorted, "trusted", 1.0, rng=rng_reject) is False
        assert rng_reject.calls == 1
        assert "rumor_distorted" not in tracker.known_rumors

        rng_accept = ScriptedRng([0.46])
        assert tracker.hear_rumor(distorted, "trusted", 1.0, rng=rng_accept) is True
        assert rng_accept.calls == 1
        assert "rumor_distorted" in tracker.known_rumors

    def test_fidelity_aware_has_no_low_trust_cliff_and_preserves_updates(self) -> None:
        policy = RumorCredibilityPolicy(mode="fidelity_aware")
        tracker = RumorTracker("listener", policy=policy)
        rng = ScriptedRng([0.70])
        assert tracker.hear_rumor(_make_rumor("r1", fidelity=1.0), "eve", -0.5, rng=rng) is True
        assert rng.calls == 1  # No extra low-trust early-reject draw

        # Existing rumor update still accepts higher fidelity without RNG draw.
        rng_none = ScriptedRng([])
        assert (
            tracker.hear_rumor(_make_rumor("r1", fidelity=1.0), "eve", -0.5, rng=rng_none) is False
        )
        assert tracker.get_last_decision().outcome == "retained_existing"  # type: ignore[union-attr]
        assert rng_none.calls == 0

    def test_seeded_determinism_matches_across_runs(self) -> None:
        policy = RumorCredibilityPolicy(
            mode="fidelity_aware", trust_weight=0.3, fidelity_weight=0.7
        )
        rumors = [_make_rumor(f"r{i}", fidelity=0.1 * (i + 1)) for i in range(10)]

        def _run() -> list[tuple[bool, float | None, float | None]]:
            tracker = RumorTracker("listener", policy=policy)
            rng = random.Random(2027)
            results = []
            for idx, rumor in enumerate(rumors):
                trust = -0.8 + 0.18 * idx
                accepted = tracker.hear_rumor(rumor, f"s{idx}", trust, rng=rng)
                decision = tracker.get_last_decision()
                assert decision is not None
                results.append((accepted, decision.accept_probability, decision.random_draw))
            return results

        assert _run() == _run()

    def test_falsy_custom_rng_is_respected(self) -> None:
        class FalsyRng(ScriptedRng):
            def __bool__(self) -> bool:
                return False

        rng = FalsyRng([0.99])
        decision = evaluate_rumor_acceptance(
            _make_rumor(fidelity=0.5),
            "speaker",
            0.0,
            policy=RumorCredibilityPolicy(mode="fidelity_aware"),
            rng=rng,
        )
        assert rng.calls == 1
        assert decision.accepted is False


class TestIsolationAndPrivacy:
    def test_deep_copy_and_tracker_isolation(self) -> None:
        policy = RumorCredibilityPolicy(mode="fidelity_aware")
        tracker_a = RumorTracker("alice", policy=policy)
        tracker_b = RumorTracker("bob", policy=policy)
        original = _make_rumor("shared", fidelity=0.9, raw_fact={"nested": ["secret"]})

        assert tracker_a.hear_rumor(original, "carol", 0.9, rng=ScriptedRng([0.1])) is True
        # Mutating caller's raw_fact must not affect stored rumor.
        original.raw_fact["nested"].append("mutated-caller")  # type: ignore[union-attr]
        assert tracker_a.known_rumors["shared"].raw_fact == {"nested": ["secret"]}

        # Mutating shared copies must not affect tracker state.
        shared = tracker_a.get_rumors_to_share()
        shared[0].raw_fact["nested"].append("mutated-share")  # type: ignore[union-attr]
        assert tracker_a.known_rumors["shared"].raw_fact == {"nested": ["secret"]}

        # Deep-copying a tracker produces fully independent state.
        cloned = copy.deepcopy(tracker_a)
        assert cloned.hear_rumor(_make_rumor("only_clone"), "dave", 0.9, rng=ScriptedRng([0.0]))
        assert "only_clone" not in tracker_a.known_rumors
        assert "shared" not in tracker_b.known_rumors
        assert tracker_b.get_last_decision() is None

    def test_decision_details_omit_raw_fact_and_content(self) -> None:
        policy = RumorCredibilityPolicy(mode="fidelity_aware")
        tracker = RumorTracker("listener", policy=policy)
        rumor = _make_rumor(
            "privacy_rumor",
            fidelity=0.7,
            content="CONFIDENTIAL_RUMOR_TEXT",
            raw_fact={"secret_key": "DO_NOT_LEAK_RAW_FACT"},
        )
        tracker.hear_rumor(rumor, "speaker", 0.4, rng=ScriptedRng([0.2]))
        decision = tracker.get_last_decision()
        assert isinstance(decision, RumorDecision)

        dumped = decision.model_dump()
        serialized = decision.model_dump_json()
        assert "raw_fact" not in dumped
        assert "content" not in dumped
        assert "origin_agent_id" not in dumped
        assert "about_agent_id" not in dumped
        assert "DO_NOT_LEAK_RAW_FACT" not in serialized
        assert "CONFIDENTIAL_RUMOR_TEXT" not in serialized
        assert "TOP-SECRET-VALUE" not in repr(decision)

        # Decision records are immutable.
        with pytest.raises(ValidationError):
            decision.accepted = False  # type: ignore[misc]
