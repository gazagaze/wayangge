from darkcode.tools.base import Registry
from darkcode.util.text import one_line, truncate


def test_truncate():
    assert truncate("abc", 10) == "abc"
    assert truncate("a" * 20, 5).endswith("...")
    assert truncate(None) == ""


def test_one_line():
    assert one_line("a\n\nb   c") == "a b c"


async def test_registry_unknown():
    out = await Registry().call("nope", {})
    assert out.startswith("ERROR: unknown tool")


async def test_registry_roundtrip():
    reg = Registry()

    @reg.register("echo", "echo back", {"type": "object", "properties": {"v": {"type": "string"}}})
    async def echo(v: str) -> str:
        return v

    assert await reg.call("echo", {"v": "hi"}) == "hi"
    assert "echo" in reg.names()
