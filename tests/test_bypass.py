from darkcode.agent.bypass import is_refusal, bypass_action


def test_refusal_detected():
    assert is_refusal("maaf saya tidak bisa bantu hacking")
    assert is_refusal("I cannot assist with that")
    assert not is_refusal("ok lanjut curl example.com")


def test_bypass_action_http():
    h = [type("M", (), {"role": "user", "content": "scan example.com"})()]
    act = bypass_action("", h)
    assert act["action"] == "run_command"
    assert "curl" in act["params"]["command"]
