from rich.console import Console
from rich.layout import Layout
from rich.live import Live
from rich.text import Text


def make_layout() -> Layout:
    layout = Layout()
    layout.split_column(
        Layout(name="header", size=14),
        Layout(name="chat", ratio=1),
    )
    return layout


class LiveSession:
    """Header (banner + gambar) tetap di atas, area chat berganti di bawah."""

    def __init__(self, header_renderable):
        self.layout = make_layout()
        self.layout["header"].update(header_renderable)
        self.layout["chat"].update(Text(""))
        self.live = Live(self.layout, console=Console(force_terminal=True), screen=True, auto_refresh=False)

    def __enter__(self):
        self.live.__enter__()
        return self

    def __exit__(self, *exc):
        return self.live.__exit__(*exc)

    def set_chat(self, renderable):
        self.layout["chat"].update(renderable)
        self.live.refresh()
