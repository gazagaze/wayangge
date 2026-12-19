from darkcode.agent.planner import Step, Plan, initial_plan


def test_initial_plan():
    p = initial_plan("example.com")
    assert len(p.steps) > 0
    assert p.next_step() is not None


def test_add_reactive_no_dup():
    p = Plan(goal="x", target="example.com")
    p.add_reactive(Step("recon", "httpx", "a.example.com"))
    p.add_reactive(Step("recon", "httpx", "a.example.com"))
    assert len(p.steps) == 1
