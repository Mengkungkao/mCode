"""The LCD interface driven through the real SDK InputController.

Gestures go in exactly as the Whisplay button produces them (a fake clock
drives the SDK's gesture timing); keys go in as KeyEvents. Every screen's
footer comes from the same table as its handlers.
"""

from __future__ import annotations

import os
import time
import unittest

from mfruit_sdk.keys import DOWN, UP, KeyEvent
from mfruit_sdk.ui.theme import SCREEN_H, SCREEN_W

from app.lcd import screens as s
from app.lcd.ui import DeviceUI
from app.preview import FakeBoard, FakeStatusMonitor, FakeVoice, build_demo, scenes

from .helpers import FakeClock, TempCase


class LcdCase(TempCase):
    def setUp(self):
        super().setUp()
        self.studio = build_demo(os.path.join(self.tmp, "demo"))
        self.addCleanup(self.studio.stop, 0.5)
        self.clock = FakeClock()
        self.board = FakeBoard()
        self.ui = DeviceUI(self.studio, board=self.board, keyboard=False, threaded=False,
                           clock=self.clock, status=FakeStatusMonitor())
        self.ui.attach_for_tests()
        self.addCleanup(self.ui.studio.events.unsubscribe, self.ui._token)

    # -- gestures exactly as the button makes them
    def step(self, seconds):
        self.clock.advance(seconds)
        self.ui.input.gestures.poll()

    def tap(self, times=1):
        for _ in range(times):
            self.ui.input.press()
            self.step(0.06)
            self.ui.input.release()
            self.step(0.1)
        self.step(0.6)

    def next(self, count=1):
        """Separate single taps (not a multi-click gesture)."""
        for _ in range(count):
            self.tap(1)

    def hold(self, seconds=0.8):
        self.ui.input.press()
        self.step(seconds)
        self.ui.input.release()
        self.step(0.6)

    def key(self, name, kind="key"):
        code = hash(name) % 1000 + 1
        self.ui.input.key_event(KeyEvent(kind, name, DOWN, code))
        self.ui.input.key_event(KeyEvent(kind, name, UP, code))

    def top(self):
        return type(self.ui.top()).__name__


class NavigationTests(LcdCase):
    def test_home_controls_open_each_tile_and_exit(self):
        self.assertEqual(self.top(), "HomeScreen")
        self.hold()
        self.assertEqual(self.top(), "AIScreen")
        self.tap(4)                                       # 4x back
        self.assertEqual(self.top(), "HomeScreen")
        self.tap()                                        # next tile
        self.hold()
        self.assertEqual(self.top(), "ProjectsScreen")
        self.key("escape")
        self.tap(2)                                       # 2x: previous tile
        self.tap(3)                                       # 3x does nothing on Home
        self.assertEqual(self.top(), "HomeScreen")
        self.key("down")
        self.key("down")
        self.key("enter")
        self.assertEqual(self.top(), "BoardsScreen")
        self.key("escape")
        self.key("escape")                                # Back from Home leaves the app
        self.assertTrue(self.ui.exit_requested.is_set())

    def test_hold_only_arms_then_acts_on_release(self):
        self.ui.input.press()
        self.step(0.9)
        self.assertEqual(self.top(), "HomeScreen")       # nothing opened while held
        self.assertTrue(self.ui.armed)
        self.assertEqual(self.ui.top().hints(True), [("release", "to open")])
        self.ui.input.release()
        self.step(0.1)
        self.assertEqual(self.top(), "AIScreen")

    def test_nothing_happens_while_another_app_has_the_screen(self):
        self.board.has_focus = False
        self.key("enter")
        self.hold()
        self.assertEqual(self.top(), "HomeScreen")

    def test_new_project_wizard_by_button(self):
        self.ui.push(s.ProjectsScreen(self.ui))
        projects = len(self.studio.projects.list())
        self.next(projects)                               # to "New project"
        self.hold()
        self.assertEqual(self.top(), "NewPlatformScreen")
        self.hold()                                       # ESP32
        self.assertEqual(self.top(), "NewBoardScreen")
        self.next(3)                                      # past "Default project"
        self.hold()                                       # ESP32-S3
        self.assertEqual(self.top(), "NewFrameworkScreen")
        self.assertEqual(self.ui.top().board_id, "esp32-s3")
        self.hold()                                       # first option
        self.assertEqual(self.top(), "NewNameScreen")
        self.ui.top().create()
        self.assertEqual(self.top(), "CreatingScreen")


class FeedbackTests(LcdCase):
    def test_results_are_announced_only_while_in_front(self):
        voice = self.studio.voice
        self.studio.events.publish("build", {"action": "build", "state": "succeeded", "source": "lcd"})
        self.studio.events.publish("upload", {"action": "upload", "state": "failed"})
        self.studio.events.publish("build", {"action": "build", "state": "failed", "source": "ai"})
        self.studio.events.publish("ai", {"what": "turn", "turn": {"state": "review"}, "status": {}})
        self.assertEqual(voice.said, ["build_ok", "error", "review"])
        self.board.has_focus = False
        self.studio.events.publish("build", {"action": "build", "state": "succeeded", "source": "lcd"})
        self.assertEqual(voice.said, ["build_ok", "error", "review"])


class AIScreenTests(LcdCase):
    def setUp(self):
        super().setUp()
        self.ui.push(s.AIScreen(self.ui))
        self.voice = self.studio.voice

    def test_hold_talks_and_release_sends_for_transcription(self):
        self.assertTrue(self.voice.armed, "the microphone should open with the screen")
        self.ui.input.press()
        self.step(0.4)                                    # talk starts after 350 ms
        self.assertEqual(self.voice.state, "listening")
        self.ui.input.release()
        self.step(0.1)
        self.assertEqual(self.voice.state, "processing")

    def test_heard_text_is_shown_with_a_send_choice(self):
        self.voice.state = "heard"
        self.voice.text = "Blink the LED faster"
        screen = self.ui.top()
        self.assertFalse(screen.talk())
        labels = [i.label for i in screen.items()]
        self.assertEqual(labels, ["Send to Claude", "Talk again", "Cancel"])
        sent = []
        self.studio.ai.ask = lambda project, text, **kw: sent.append(text)
        self.hold()
        self.assertEqual(sent, ["Blink the LED faster"])

    def test_typing_on_a_keyboard_sends_a_request(self):
        sent = []
        self.studio.ai.ask = lambda project, text, **kw: sent.append((text, kw.get("source")))
        for ch in "hi":                                   # the key hub sends characters on key-down
            self.ui.input.key_event(KeyEvent("char", ch, DOWN, ord(ch)))
        self.assertTrue(self.ui.top().typing())
        self.key("enter")
        self.assertEqual(sent, [("hi", "keyboard")])

    def test_menu_on_triple_and_leaving_closes_the_microphone(self):
        self.tap(3)
        self.assertEqual(self.top(), "AIMenuScreen")
        self.key("escape")
        self.key("escape")
        self.assertEqual(self.top(), "HomeScreen")
        self.assertFalse(self.voice.armed)


class FooterTableTests(LcdCase):
    def test_every_screen_footer_matches_its_handlers(self):
        for name, setup in scenes(self.studio, self.ui):
            setup()
            screen = self.ui.top()
            controls = screen.controls()
            handled = {c.action for c in controls}
            for control in controls:
                self.assertTrue(callable(control.run), name)
            shown = [label for _gesture, label in screen.hints(False)]
            for control in controls:
                if control.label:
                    self.assertIn(control.label, shown, f"{name}: {control.label} not in footer")
            if isinstance(screen, s.ListScreen) and screen.items():
                self.assertIn("select", handled, name)
            image = self.ui.render()
            self.assertEqual(image.size, (SCREEN_W, SCREEN_H), name)

    def test_flash_needs_a_deliberate_hold_on_confirm(self):
        from app.hardware.upload import Check, UploadPlan
        project = self.studio.projects.current()
        screen = s.FlashConfirmScreen(self.ui, project.id)
        screen.enter = lambda: None
        screen.plan = UploadPlan("upload", project.id, project.name, project.board_name,
                                 "/dev/ttyACM0", "", "firmware.bin",
                                 [Check("board", True, "ok", "info")], token="t")
        started = []
        self.studio.uploads.start = lambda token, confirmed: started.append((token, confirmed))
        self.ui.push(screen)
        self.tap()                                        # moves to Cancel: nothing flashed
        self.assertEqual(started, [])
        self.tap(2)                                       # back to Confirm
        self.hold()
        self.assertEqual(started, [("t", True)])


if __name__ == "__main__":
    unittest.main()


class NoBoardTests(LcdCase):
    def test_empty_board_list_says_what_to_check(self):
        empty = os.path.join(self.tmp, "nosys")
        os.makedirs(os.path.join(empty, "class", "udc", "musb-hdrc.5.auto"))
        self.studio.devices.sysfs = empty
        self.studio.devices.scan()
        self.ui.push(s.BoardsScreen(self.ui))
        self.ui.top().enter()
        self.assertEqual([i.label for i in self.ui.top().items()],
                         ["Refresh", "What to check", "Back"])
        image = self.ui.render()
        self.assertEqual(image.size, (SCREEN_W, SCREEN_H))
        self.next()                                       # to "What to check"
        self.hold()
        self.assertEqual(self.top(), "ReaderScreen")
        self.assertIn("musb-hdrc.5.auto", self.ui.top().text)


class LoginStepsTests(LcdCase):
    def setUp(self):
        super().setUp()
        from app.ai.claude import LoginSession
        session = LoginSession(["true"], {})
        session.state = "waiting"
        session.url = "https://claude.ai/oauth/authorize?fake"
        self.studio.ai.login_session = session
        self.addCleanup(setattr, self.studio.ai, "login_session", None)
        self.ui.push(s.LoginScreen(self.ui))

    def test_tap_switches_between_the_two_qr_codes(self):
        screen = self.ui.top()
        self.assertEqual(screen.get_title(), "1 · Sign in")
        self.assertIn(("tap", "step 2"), screen.hints(False))
        self.tap()
        self.assertEqual(screen.get_title(), "2 · Send code")
        self.ui.render()                                  # no network page: typing help
        self.tap()
        self.assertEqual(screen.get_title(), "1 · Sign in")

    def test_typed_code_is_sent_with_a_hold(self):
        sent = []
        self.studio.ai.login_code = lambda code: sent.append(code)
        screen = self.ui.top()
        for char in "ab#c":                               # the key hub sends characters on key-down
            self.ui.input.key_event(KeyEvent("char", char, DOWN, ord(char)))
        self.assertEqual(screen.step, 2)                  # typing shows step 2
        self.assertIn(("hold", "send code"), screen.hints(False))
        self.hold()
        self.assertEqual(sent, ["ab#c"])


class OtherChipTests(LcdCase):
    """The flash check finds an ESP32-C5 where the project is for an ESP32 DevKit
    (the owner's .130 board, 2026-11-27)."""

    def setUp(self):
        super().setUp()
        devices = self.studio.devices
        self.acm = next(d for d in devices.list() if d.short_port == "ttyACM0")
        devices.remember_chip(self.acm, {"chip": "ESP32-C5HF4 (revision v1.2)"})

    def flash_screen(self, toolchain, framework):
        project = self.studio.projects.create(f"LED {toolchain}", "esp32-devkit", toolchain,
                                              framework, init_git=False)
        self.studio.devices.select(self.studio.devices.get(self.acm.port), project)
        screen = s.FlashConfirmScreen(self.ui, project.id)
        self.ui.push(screen)
        screen.enter()
        self.assertIn("ESP32-C5", screen.plan.problem())
        return project, screen

    def test_same_toolchain_offers_to_switch_the_board(self):
        project, screen = self.flash_screen("arduino-cli", "arduino")
        labels = [i.label for i in screen.items()]
        self.assertIn("Make it ESP32-C5", labels)
        screen.index = labels.index("Make it ESP32-C5")
        self.hold()
        self.assertEqual(self.top(), "ConfirmScreen")
        self.hold()                                       # "Change and build"
        self.assertEqual(self.studio.projects.find(project.id).board_id, "esp32-c5")

    def test_toolchain_without_the_chip_offers_a_new_project(self):
        _project, screen = self.flash_screen("platformio", "espidf")
        labels = [i.label for i in screen.items()]
        self.assertIn("New ESP32-C5 project", labels)
        self.assertNotIn("Make it ESP32-C5", labels)

    def test_wizard_lists_the_connected_chip_first(self):
        self.ui.push(s.NewBoardScreen(self.ui, "esp32"))
        items = self.ui.top().items()
        self.assertEqual((items[0].label, items[0].subtitle),
                         ("Default project", "ESP32-C5 · Arduino CLI"))
        self.assertEqual((items[1].label, items[1].subtitle), ("ESP32-C5", "connected now"))

    def test_default_project_is_created_in_two_presses(self):
        """Platform → "Default project": a fresh starter for the connected board."""
        self.ui.push(s.NewPlatformScreen(self.ui))
        self.hold()                                       # ESP32
        self.assertEqual(self.top(), "NewBoardScreen")
        self.hold()                                       # Default project
        self.assertEqual(self.top(), "CreatingScreen")
        screen = self.ui.top()
        deadline = time.time() + 10                       # enter() creates it on a thread
        while not screen.done and time.time() < deadline:
            time.sleep(0.02)
        self.assertTrue(screen.done)
        self.assertIsNotNone(screen.project, screen.error)
        self.assertEqual(screen.project.board_id, "esp32-c5")
        self.assertEqual(screen.project.name, "ESP32-C5 project")


class BoardSettingsScreenTests(LcdCase):
    def setUp(self):
        super().setUp()
        devices = self.studio.devices
        acm = next(d for d in devices.list() if d.short_port == "ttyACM0")
        devices.remember_chip(acm, {"chip": "ESP32-C3"})
        self.project = self.studio.projects.create("C3 test", "esp32-s3", "platformio",
                                                   "arduino", init_git=False)
        devices.select(devices.get(acm.port), self.project)
        self.ui.push(s.ProjectScreen(self.ui, self.project.id))
        labels = [i.label for i in self.ui.top().items()]
        self.ui.top().index = labels.index("Board settings")
        self.hold()
        self.assertEqual(self.top(), "BoardSettingsScreen")
        self.ui.top()._load()

    def test_use_the_connected_board_and_switch_cdc(self):
        screen = self.ui.top()
        labels = [i.label for i in screen.items()]
        self.assertEqual(labels[0], "Use ESP32-C3")
        screen.index = 0
        self.hold()
        self.assertEqual(self.studio.projects.find(self.project.id).board_id, "esp32-c3")
        screen._load()
        labels = [i.label for i in screen.items()]
        self.assertNotIn("Use ESP32-C3", labels)
        screen.index = labels.index("USB CDC on boot")
        self.hold()
        project = self.studio.projects.find(self.project.id)
        self.assertTrue(project.usb_cdc_on_boot)
        with open(os.path.join(project.path, "platformio.ini")) as handle:
            text = handle.read()
        self.assertIn("board = esp32-c3-devkitm-1", text)
        self.assertIn("-DARDUINO_USB_CDC_ON_BOOT=1", text)

    def test_choose_upload_speed_from_a_list(self):
        screen = self.ui.top()
        labels = [i.label for i in screen.items()]
        screen.index = labels.index("Upload speed")
        self.hold()
        self.assertEqual(self.top(), "MenuScreen")
        choices = [i.label for i in self.ui.top().items()]
        self.ui.top().index = choices.index("230400")
        self.hold()
        self.assertEqual(self.studio.projects.find(self.project.id).upload_speed, 230400)
        self.assertEqual(self.top(), "BoardSettingsScreen")
