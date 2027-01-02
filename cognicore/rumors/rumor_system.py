import logging
import math
import random
from typing import Dict, List, Literal

from pydantic import ConfigDict, Field, JsonValue, field_validator, model_validator

from cognicore.contracts import Contract, Identifier, SignedUnit, Text, Unit

logger = logging.getLogger("cognicore.rumors")


class RumorCredibilityPolicy(Contract):
    """Configuration for first-time rumor acceptance.

    Modes:
    - ``"default"`` (legacy default): preserves the existing trust-only policy,
      including the early low-trust rejection rule (``source_trust < -0.3`` and
      ``rng.random() < 0.8``) and acceptance chance
      ``clamp(0.7 + 0.25 * source_trust, 0.1, 0.99)``.
    - ``"fidelity_aware"`` (explicit opt-in): combines bounded source trust and
      rumor fidelity via a convex weighted average without the legacy ``-0.3``
      discontinuity::

          t = (clamp(source_trust, -1.0, 1.0) + 1.0) / 2.0
          f = clamp(rumor.fidelity, 0.0, 1.0)
          p_raw = trust_weight * t + fidelity_weight * f
          p = clamp(p_raw, min_probability, max_probability)

    Weights must be finite, non-negative, bounded in ``[0, 1]``, and sum to
    ``1.0`` (within ``1e-9``). Existing rumor updates continue to use the
    legacy rule (higher fidelity or ``source_trust > 0.5``) in both modes.
    """

    model_config = ConfigDict(extra="forbid", allow_inf_nan=False, frozen=True)

    mode: Literal["default", "fidelity_aware"] = "default"
    trust_weight: Unit = 0.4
    fidelity_weight: Unit = 0.6
    min_probability: Unit = 0.05
    max_probability: Unit = 0.95

    @field_validator(
        "trust_weight", "fidelity_weight", "min_probability", "max_probability", mode="before"
    )
    @classmethod
    def _reject_bool_numbers(cls, value):
        if isinstance(value, bool):
            raise ValueError("policy numeric fields must not be booleans")
        return value

    @model_validator(mode="after")
    def _validate_policy(self):
        if not math.isclose(
            self.trust_weight + self.fidelity_weight, 1.0, rel_tol=0.0, abs_tol=1e-9
        ):
            raise ValueError("trust_weight and fidelity_weight must sum to 1.0")
        if self.min_probability > self.max_probability:
            raise ValueError("min_probability must be less than or equal to max_probability")
        return self


class RumorDecision(Contract):
    """Private evaluation record for a rumor acceptance decision.

    Omits rumor content, ``raw_fact``, and private character knowledge so unit
    tests and internal diagnostics cannot leak underlying facts.
    """

    model_config = ConfigDict(extra="forbid", allow_inf_nan=False, frozen=True)

    rumor_id: Identifier
    source_agent_id: str
    policy_mode: Literal["default", "fidelity_aware"]
    outcome: Literal[
        "accepted",
        "rejected_low_trust",
        "rejected_probability",
        "updated_existing",
        "retained_existing",
    ]
    accepted: bool
    bounded_trust: SignedUnit
    bounded_fidelity: Unit
    accept_probability: Unit | None
    random_draw: Unit | None
    trust_weight: Unit | None = None
    fidelity_weight: Unit | None = None


class Rumor(Contract):
    """
    Data model for a rumor traveling through the social grid.
    """

    id: Identifier
    origin_agent_id: Identifier
    about_agent_id: Identifier
    content: Text
    fidelity: Unit = 1.0  # 1.0 is original accuracy, degrades with mutation
    timestamp: float = Field(ge=0)
    spread_count: int = Field(default=0, ge=0)
    raw_fact: Dict[str, JsonValue] = Field(default_factory=dict)  # The actual underlying true data

    def mutate(self, speaker_honesty: float, speaker_suspicion: float, rng=None) -> "Rumor":
        """
        Mutates rumor text based on the speaker's personality and emotional states.
        """
        rng = rng or random
        # If speaker is highly honest and not suspicious, rumor stays pristine
        if speaker_honesty > 0.8 and speaker_suspicion < 0.3:
            return self.model_copy(deep=True, update={"spread_count": self.spread_count + 1})

        new_content = self.content
        new_fidelity = self.fidelity

        # Text mutations (rule-based transformations)
        mutations = [
            (r"\bwas seen\b", "was seen acting suspiciously"),
            (r"\bat late night\b", "sneaking around at midnight"),
            (r"\bargued with\b", "threatened to kill"),
            (r"\bhas a weapon\b", "has a blood-stained weapon"),
            (r"\blied about\b", "is covering up"),
            (r"\btalking to\b", "conspiring in secret with"),
        ]

        mutated = False
        # If dishonesty or suspicion is high, apply text modifications
        if speaker_honesty < 0.4 or speaker_suspicion > 0.6:
            import re

            for pattern, replacement in mutations:
                if re.search(pattern, new_content, re.IGNORECASE):
                    new_content = re.sub(pattern, replacement, new_content, flags=re.IGNORECASE)
                    mutated = True

            # If no regex matched, append a suspicious suffix
            if not mutated and rng.random() < 0.5:
                suffixes = [
                    " and they seemed very guilty.",
                    " and I'm sure they are hiding something.",
                    " - it looked like a cover-up!",
                    " under very strange circumstances.",
                ]
                new_content += rng.choice(suffixes)
                mutated = True

            # Degrade fidelity if mutated
            if mutated:
                new_fidelity = max(0.1, self.fidelity - rng.uniform(0.1, 0.3))

        return Rumor(
            id=self.id,
            origin_agent_id=self.origin_agent_id,
            about_agent_id=self.about_agent_id,
            content=new_content[:8000],
            fidelity=new_fidelity,
            timestamp=self.timestamp,
            spread_count=self.spread_count + 1,
            raw_fact=self.raw_fact,
        )


def evaluate_rumor_acceptance(
    rumor: Rumor,
    source_agent_id: str,
    source_trust: float,
    *,
    policy: RumorCredibilityPolicy | None = None,
    existing_rumor: Rumor | None = None,
    rng=None,
) -> RumorDecision:
    """Evaluate whether a rumor should be accepted or updated under a policy.

    The default policy preserves legacy trust-only behavior, probability bounds,
    low-trust early rejection, existing rumor updates, and RNG draw order. The
    opt-in ``"fidelity_aware"`` policy uses the documented convex weighted
    average of normalized bounded trust and bounded fidelity with a single RNG
    draw for first-time acceptance.
    """
    if isinstance(source_trust, bool) or not isinstance(source_trust, (int, float)):
        raise ValueError("source_trust must be a finite number")
    trust_value = float(source_trust)
    if not math.isfinite(trust_value):
        raise ValueError("source_trust must be a finite number")

    active_policy = policy if policy is not None else RumorCredibilityPolicy()
    if not isinstance(active_policy, RumorCredibilityPolicy):
        raise TypeError("policy must be a RumorCredibilityPolicy")

    active_rng = rng if rng is not None else random
    bounded_trust = max(-1.0, min(1.0, trust_value))
    bounded_fidelity = max(0.0, min(1.0, float(rumor.fidelity)))
    is_fidelity_aware = active_policy.mode == "fidelity_aware"
    trust_weight = active_policy.trust_weight if is_fidelity_aware else None
    fidelity_weight = active_policy.fidelity_weight if is_fidelity_aware else None

    # Legacy low-trust early rejection applies only to the default policy.
    if not is_fidelity_aware and trust_value < -0.3:
        low_trust_draw = active_rng.random()
        if low_trust_draw < 0.8:
            return RumorDecision(
                rumor_id=rumor.id,
                source_agent_id=source_agent_id,
                policy_mode=active_policy.mode,
                outcome="rejected_low_trust",
                accepted=False,
                bounded_trust=bounded_trust,
                bounded_fidelity=bounded_fidelity,
                accept_probability=None,
                random_draw=low_trust_draw,
            )

    # Existing rumor updates preserve the legacy rule in both modes.
    if existing_rumor is not None:
        should_update = rumor.fidelity > existing_rumor.fidelity or trust_value > 0.5
        return RumorDecision(
            rumor_id=rumor.id,
            source_agent_id=source_agent_id,
            policy_mode=active_policy.mode,
            outcome="updated_existing" if should_update else "retained_existing",
            accepted=should_update,
            bounded_trust=bounded_trust,
            bounded_fidelity=bounded_fidelity,
            accept_probability=None,
            random_draw=None,
            trust_weight=trust_weight,
            fidelity_weight=fidelity_weight,
        )

    if is_fidelity_aware:
        normalized_trust = (bounded_trust + 1.0) / 2.0
        raw_probability = (
            active_policy.trust_weight * normalized_trust
            + active_policy.fidelity_weight * bounded_fidelity
        )
        accept_chance = max(
            active_policy.min_probability,
            min(active_policy.max_probability, raw_probability),
        )
    else:
        accept_chance = 0.7 + (trust_value * 0.25)
        accept_chance = max(0.1, min(0.99, accept_chance))

    draw = active_rng.random()
    accepted = draw <= accept_chance
    return RumorDecision(
        rumor_id=rumor.id,
        source_agent_id=source_agent_id,
        policy_mode=active_policy.mode,
        outcome="accepted" if accepted else "rejected_probability",
        accepted=accepted,
        bounded_trust=bounded_trust,
        bounded_fidelity=bounded_fidelity,
        accept_probability=accept_chance,
        random_draw=draw,
        trust_weight=trust_weight,
        fidelity_weight=fidelity_weight,
    )


class RumorTracker:
    """
    Tracks and filters rumors learned by an individual NPC.
    """

    def __init__(self, agent_id: str, policy: RumorCredibilityPolicy | None = None):
        if policy is not None and not isinstance(policy, RumorCredibilityPolicy):
            raise TypeError("policy must be a RumorCredibilityPolicy")
        self.agent_id = agent_id
        self.policy = policy if policy is not None else RumorCredibilityPolicy()
        # rumor_id -> Rumor
        self.known_rumors: Dict[str, Rumor] = {}
        self._last_decision: RumorDecision | None = None

    def hear_rumor(self, rumor: Rumor, source_agent_id: str, source_trust: float, rng=None) -> bool:
        """
        Receives a rumor from a source.
        Decides if it is believed based on trust in the source and rumor fidelity.
        Returns: True if accepted, False otherwise.
        """
        existing = self.known_rumors.get(rumor.id)
        decision = evaluate_rumor_acceptance(
            rumor,
            source_agent_id,
            source_trust,
            policy=self.policy,
            existing_rumor=existing,
            rng=rng,
        )
        self._last_decision = decision

        if decision.outcome == "rejected_low_trust":
            logger.debug(f"{self.agent_id} rejected rumor from {source_agent_id} due to low trust.")
            return False

        if decision.accepted:
            self.known_rumors[rumor.id] = rumor.model_copy(deep=True)
            if decision.outcome == "accepted":
                logger.debug("Rumor accepted")
            return True

        return False

    def get_last_decision(self) -> RumorDecision | None:
        """Returns private metadata for the most recent rumor decision."""
        return self._last_decision

    def get_rumors_to_share(self) -> List[Rumor]:
        return [r.model_copy(deep=True) for r in self.known_rumors.values()]
