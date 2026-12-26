import shlex
from types import SimpleNamespace

from darkcode.hunt.attack import _curl
from darkcode.agent.planner import initial_plan
from darkcode.agent.loop import _forced_cmd


def test_curl_url_dipertahankan_sebagai_satu_argumen():
    url = "https://example.com/$(touch /tmp/wy_pwned); echo test"
    command = _curl(url)

    args = shlex.split(command)
    assert args[-1] == url


def test_planner_url_dipertahankan_sebagai_satu_argumen():
    target = "https://example.com/$(touch /tmp/wy_pwned)"
    plan = initial_plan(target)

    command = plan.steps[0].params["command"]
    args = shlex.split(command)

    assert args[-1] == target


def test_forced_cmd_url_dipertahankan_sebagai_satu_argumen():
    target = "https://example.com/$(touch /tmp/wy_pwned); echo test"
    command = _forced_cmd(SimpleNamespace(target=target))

    lexer = shlex.shlex(command, posix=True, punctuation_chars=";&|")
    lexer.whitespace_split = True
    args = list(lexer)
    index = args.index("--max-time")
    assert args[index + 2] == target
    assert args[index + 3] == ";"
