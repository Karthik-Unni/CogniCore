import itertools
import json
import logging

import pytest

from cognicore.memory.memory_types import Memory, MemoryType
from cognicore.relationships.manager import RelationshipManager
from cognicore.secrets.secret_system import DisclosureReason, SecretSystem

CANARY = "canary-7f3a: I embezzled the town gold"
CALM = {"fear": 0.0, "suspicion": 0.0}


def make_secret(secrecy_level=0.8, exposed_to=()):
    return Memory(
        agent_id="alden",
        memory_type=MemoryType.SECRET,
        content=CANARY,
        timestamp=1.0,
        metadata={"secrecy_level": secrecy_level, "exposed_to": list(exposed_to)},
    )


def decide(secret, trust, friendship=0.0, emotions=CALM):
    args = (secret, "elena", trust, friendship, emotions)
    reason = SecretSystem._own_secret_decision(*args)
    assert SecretSystem.should_reveal_own_secret(*args) is (reason is DisclosureReason.ALLOWED)
    return reason


@pytest.mark.parametrize(
    ("secrecy_level", "friendship", "emotions", "required_trust"),
    [
        (0.8, 0.0, CALM, 0.8 * 0.9),
        (0.5, 1.0, CALM, 0.5 * 0.9 - 0.15),
        (0.5, 0.0, {"fear": 1.0, "suspicion": 1.0}, 0.5 * 0.9 + (0.2 + 0.1)),
        (0.0, 0.0, CALM, 0.2),  # the lowest threshold there is
        (1.0, 0.0, {"fear": 1.0, "suspicion": 1.0}, 0.95),  # and the highest
    ],
)
def test_trust_equal_to_the_threshold_is_enough(
    secrecy_level, friendship, emotions, required_trust
):
    secret = make_secret(secrecy_level)
    assert decide(secret, required_trust, friendship, emotions) is DisclosureReason.ALLOWED
    just_below = required_trust - 1e-9
    assert decide(secret, just_below, friendship, emotions) is DisclosureReason.INSUFFICIENT_TRUST


def test_a_missing_relationship_is_insufficient_trust():
    relation = RelationshipManager("alden").get_relationship("elena")
    reason = decide(make_secret(0.0), relation["trust"], relation["friendship"])
    assert reason is DisclosureReason.INSUFFICIENT_TRUST


def test_a_repeated_disclosure_is_refused_whatever_the_trust():
    secret = make_secret(exposed_to=["elena"])
    assert decide(secret, 1.0, 1.0) is DisclosureReason.ALREADY_DISCLOSED
    assert decide(secret, 0.0) is DisclosureReason.ALREADY_DISCLOSED
    # Someone else knowing it changes nothing.
    assert decide(make_secret(exposed_to=["mira"]), 1.0) is DisclosureReason.ALLOWED


def previous_rule(secret, target_agent_id, target_trust, target_friendship, agent_emotions):
    """should_reveal_own_secret as it was before it had reasons."""
    if target_agent_id in secret.metadata.get("exposed_to", []):
        return False
    required_trust = secret.metadata.get("secrecy_level", 0.5) * 0.9
    required_trust += (agent_emotions.get("fear", 0.0) * 0.2) + (
        agent_emotions.get("suspicion", 0.0) * 0.1
    )
    required_trust -= target_friendship * 0.15
    required_trust = max(0.2, min(0.95, required_trust))
    return target_trust >= required_trust


def test_the_boolean_answers_have_not_changed():
    steps = [0.0, 0.25, 0.5, 0.75, 1.0]
    answers = set()
    for level, trust, friendship, fear, exposed in itertools.product(
        steps, [n / 20 for n in range(21)], [-1.0, *steps], steps, [(), ("elena",)]
    ):
        secret = make_secret(level, exposed)
        emotions = {"fear": fear, "suspicion": 1 - fear}
        args = (secret, "elena", trust, friendship, emotions)
        answer = SecretSystem.should_reveal_own_secret(*args)
        assert answer is previous_rule(*args)
        answers.add(answer)
    assert answers == {True, False}


def test_reasons_never_contain_the_secret(caplog):
    caplog.set_level(logging.DEBUG)
    reasons = [
        decide(make_secret(), 1.0),
        decide(make_secret(), 0.0),
        decide(make_secret(exposed_to=["elena"]), 1.0),
    ]
    assert json.loads(json.dumps(reasons)) == [
        "allowed",
        "insufficient_trust",
        "already_disclosed",
    ]
    shown = json.dumps(reasons) + repr(reasons) + "".join(map(str, reasons)) + caplog.text
    assert "canary" not in shown
    assert "Secret disclosure threshold satisfied" in caplog.text
