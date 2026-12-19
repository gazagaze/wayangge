from darkcode.agent.budget import Budget


def test_budget_turns():
    b = Budget(max_turns=2, max_tool_calls=10)
    assert b.exhausted() is None
    b.turns = 2
    assert b.exhausted() == "max_turns"


def test_budget_tool_calls():
    b = Budget(max_turns=100, max_tool_calls=2)
    b.tool_calls = 2
    assert b.exhausted() == "max_tool_calls"
