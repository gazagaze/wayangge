from darkcode.agent import ladder
from darkcode.llm.base import Message, ToolCall


def test_used_membaca_tool_calls_dan_tool_messages():
    history = [
        Message(
            "assistant",
            "",
            tool_calls=[ToolCall("call-1", "httpx", {})],
        ),
        Message("tool", "done", name="whatweb"),
    ]

    assert ladder.used(history) == {"httpx", "whatweb"}


def test_used_history_kosong():
    assert ladder.used([]) == set()


def test_command_mengutip_url():
    target = "https://example.com/$(id)"
    command = ladder._cmd("httpx", target)

    assert "'https://example.com/$(id)'" in command
    assert command.count("$(id)") == 1


def test_target_tanpa_host_ditolak():
    assert ladder._url("example.com; id") == ""


def test_ladder_menghindari_tool_yang_sudah_dipakai():
    name, params = ladder.next_step(
        "https://example.com",
        sudah={"http_fingerprint"},
    )

    assert name == "httpx"
    assert "https://example.com" in params["command"]


def test_used_membaca_nama_tool_dari_harness():
    history = [
        Message("user", "HARNESS menjalankan httpx", name="httpx"),
        Message("user", "HARNESS menjalankan katana", name="katana"),
    ]

    assert ladder.used(history) == {"httpx", "katana"}


def test_ladder_berpindah_setelah_tool_harness_dicatat():
    history = []
    expected = [
        "http_fingerprint",
        "httpx",
        "whatweb",
        "katana",
    ]

    for tool in expected:
        name, params = ladder.next_step(
            "https://example.com",
            {},
            ladder.used(history),
        )

        assert name == tool
        assert params["command"]

        history.append(
            Message("user", f"HARNESS menjalankan {tool}", name=tool)
        )


def test_ladder_tidak_mengulang_tool_yang_sudah_dicatat():
    history = [
        Message("user", "sudah dijalankan", name="http_fingerprint"),
        Message("user", "sudah dijalankan", name="httpx"),
        Message("user", "sudah dijalankan", name="whatweb"),
    ]

    name, _ = ladder.next_step(
        "https://example.com",
        {},
        ladder.used(history),
    )

    assert name == "katana"
