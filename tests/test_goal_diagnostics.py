from cognicore.goals.goal_types import Goal, diagnose_goal_conditions


def test_diagnose_nested_existing_paths():
    goal = Goal(
        id="test",
        description="Test goal",
        conditions={"world.flags.urgency": 0.5},
        completion={"agent.status.ready": True},
    )

    result = diagnose_goal_conditions(
        goal,
        {"flags": {"urgency": 2}},
        {"status": {"ready": True}},
    )

    assert result == []


def test_diagnose_missing_final_key():
    goal = Goal(
        id="test",
        description="Test goal",
        conditions={"world.flags.urgency": 0.5},
    )

    result = diagnose_goal_conditions(goal, {"flags": {}}, {})

    assert result == [{"path": "world.flags.urgency", "reason": "missing_key"}]


def test_diagnose_missing_intermediate_key():
    goal = Goal(
        id="test",
        description="Test goal",
        conditions={"world.flags.urgency": 0.5},
    )

    result = diagnose_goal_conditions(goal, {}, {})

    assert result == [{"path": "world.flags.urgency", "reason": "missing_key"}]


def test_explicit_none_is_not_missing():
    goal = Goal(
        id="test",
        description="Test goal",
        conditions={"world.flags.value": 0.5},
    )

    result = diagnose_goal_conditions(
        goal,
        {"flags": {"value": None}},
        {},
    )

    assert result == []


def test_diagnostics_do_not_mutate_goal():
    goal = Goal(
        id="test",
        description="Test goal",
        conditions={"world.missing": 0.5},
        completion={"world.done": True},
    )

    original_priority = goal.current_priority
    original_completed = goal.is_completed

    diagnose_goal_conditions(goal, {}, {})

    assert goal.current_priority == original_priority
    assert goal.is_completed == original_completed


def test_diagnostics_do_not_reorder_active_goals():
    first = Goal(
        id="first",
        description="First goal",
        conditions={"world.missing_first": 0.5},
    )
    second = Goal(
        id="second",
        description="Second goal",
        conditions={"world.missing_second": 0.5},
    )
    third = Goal(
        id="third",
        description="Third goal",
        conditions={"world.missing_third": 0.5},
    )

    active_goals = [first, second, third]
    original_order = active_goals.copy()

    for goal in active_goals:
        diagnose_goal_conditions(goal, {}, {})

    assert active_goals == original_order
    assert all(current is original for current, original in zip(active_goals, original_order))
