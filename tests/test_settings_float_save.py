"""Settings: while something is changed and not saved, Save floats at the bottom of the screen (no scrolling to
the end of the form for it). Every field, box and button tells the form when it was used."""

import types
import unittest

try:
    import flet as ft

    from aprs_kiss_app.views.settings import FLOAT_HIDDEN, FLOAT_SHOWN, SettingsView, _watch
except ImportError:  # the CI's core-only install has no Flet
    ft = SettingsView = _watch = FLOAT_HIDDEN = FLOAT_SHOWN = None


@unittest.skipIf(SettingsView is None, "flet is not installed")
class WatchTest(unittest.IsolatedAsyncioTestCase):
    async def test_fields_boxes_and_buttons_tell_after_their_own_handler(self):
        told, own = [], []
        field = ft.TextField()
        box = ft.Checkbox(on_change=lambda _e: own.append("box"))
        pick = ft.Dropdown()

        async def pressed(_e):
            own.append("button")
        button = ft.OutlinedButton("Add", on_click=pressed)
        text = ft.Text("not an input")
        form = ft.Column([ft.Card(content=ft.ExpansionTile(title=ft.Text("Block"), controls=[field, box, pick])),
                          ft.Row([button, text])])
        seen: set[int] = set()
        _watch(form, lambda: told.append(len(own)), seen)
        _watch(form, lambda: told.append("twice"), seen)  # once only
        for control, event in ((field, "on_change"), (box, "on_change"), (pick, "on_select"), (button, "on_click")):
            await getattr(control, event)(None)
        self.assertEqual(own, ["box", "button"])
        self.assertEqual(told, [0, 1, 1, 2])  # after each control's own handler
        self.assertIsNone(getattr(text, "on_click", None))


def view(dirty: bool, saves: bool = True, error: str = ""):
    calls = {"toast": [], "shown": 0}
    button = types.SimpleNamespace(disabled=True, offset=None,
                                   update=lambda: calls.__setitem__("shown", calls["shown"] + 1))
    v = types.SimpleNamespace(
        float_save=button, prof_list=ft.Column() if ft else None, _watched=set(), _show_float_save=lambda **_k: None,
        error=types.SimpleNamespace(value=""), dirty=lambda: dirty,
        app=types.SimpleNamespace(
            toast=lambda text, error=False, seconds=4: calls["toast"].append((text, error)),
            update_shown=lambda: calls.__setitem__("shown", calls["shown"] + 1)))

    async def save(_e):
        v.error.value = error
        return saves
    v._save = save
    return v, calls


@unittest.skipIf(SettingsView is None, "flet is not installed")
class FloatSaveTest(unittest.IsolatedAsyncioTestCase):
    def test_shown_while_changed(self):
        v, calls = view(dirty=True)
        SettingsView._show_float_save(v)
        self.assertFalse(v.float_save.disabled)
        self.assertEqual(v.float_save.offset, FLOAT_SHOWN)
        self.assertEqual(calls["shown"], 1)  # only the button redrawn
        SettingsView._show_float_save(v)  # still changed: nothing to redraw
        self.assertEqual(calls["shown"], 1)

    def test_hidden_when_saved_or_changed_back(self):
        v, calls = view(dirty=False)
        v.float_save.disabled = False
        SettingsView._show_float_save(v)
        self.assertTrue(v.float_save.disabled)  # slid below the edge, and cannot be pressed or reached by Tab
        self.assertEqual(v.float_save.offset, FLOAT_HIDDEN)

    async def test_not_saved_says_why_where_the_user_is(self):
        v, calls = view(dirty=True, saves=False, error="Invalid setting: Latitude")
        await SettingsView._float_save_click(v, None)
        self.assertEqual(calls["toast"], [("Invalid setting: Latitude", True)])


if __name__ == "__main__":
    unittest.main()
