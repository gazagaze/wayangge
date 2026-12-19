from darkcode.agent.reflect import reflect
from darkcode.agent.planner import Step


def test_reflect_subdomain():
    step = Step("recon", "subfinder", "example.com")
    out = "api.example.com\nwww.example.com\n"
    r = reflect(step, out)
    assert "api.example.com" in r["findings"]["subdomains"]
    assert any(s.action == "httpx" for s in r["new_steps"])
