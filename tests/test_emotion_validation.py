from decimal import Decimal

import pytest

from cognicore.emotions.engine import EmotionEngine


def test_invalid_emotion():
    engine = EmotionEngine()

    with pytest.raises(ValueError):
        engine.update_emotion("anger", float("nan"))


def test_invalid_batch():
    engine = EmotionEngine()
    original = engine.get_state()

    with pytest.raises(ValueError):
        engine.update_batch({"happiness": 0.2, "anger": float("nan")})

    assert engine.get_state() == original


@pytest.mark.parametrize("amount", [float("inf"), float("-inf")])
def test_infinite_amounts(amount):
    engine = EmotionEngine()
    original = engine.get_state()

    with pytest.raises(ValueError):
        engine.update_emotion("anger", amount)

    assert engine.get_state() == original


@pytest.mark.parametrize("ticks", [-1, float("nan"), float("inf"), float("-inf")])
def test_invalid_ticks(ticks):
    engine = EmotionEngine()
    engine.update_emotion("anger", 0.5)
    original = engine.get_state()

    with pytest.raises(ValueError):
        engine.tick(ticks)

    assert engine.get_state() == original


def test_zero_ticks():
    engine = EmotionEngine()
    engine.update_emotion("anger", 0.5)
    original = engine.get_state()

    engine.tick(0)

    assert engine.get_state() == original


def test_valid_decay():
    engine = EmotionEngine()
    engine.update_emotion("anger", 0.5)

    engine.tick(2)

    assert engine.get_state()["anger"] == pytest.approx(0.3)


def test_unsupported_numeric_batch_preserves_state():
    engine = EmotionEngine()
    original = engine.get_state()

    with pytest.raises(TypeError):
        engine.update_batch(
            {
                "happiness": 0.2,
                "anger": Decimal("0.1"),
            }
        )

    assert engine.get_state() == original
