
__version__ = "2.0.0"

import os
import json
import time
import threading
import ssl
import certifi
import urllib.request
import urllib.error

from kivy.app import App
from kivy.clock import Clock
from kivy.metrics import dp
from kivy.core.window import Window
from kivy.utils import get_color_from_hex
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.scrollview import ScrollView
from kivy.uix.popup import Popup

try:
    from plyer import tts
except ImportError:
    tts = None


RED = "#F0273C"
BLACK = "#09090D"
WHITE = "#F4F4F6"
GREY = "#171720"

SYSTEM_PROMPT = (
    "You are MAXX VILLAIN, a futuristic fictional AI assistant. "
    "Speak confidently and helpfully. Respond in Hindi, Marathi, "
    "or English according to the user's language. Never encourage "
    "real-world violence, crime, or unauthorized access."
)


class MAXXVILLAIN(App):

    def build(self):
        self.title = "MAXX VILLAIN"
        Window.clearcolor = get_color_from_hex(BLACK)

        self.api_key = ""
        self.model = "gemini-3.8-flash"
        self.history = []
        self.busy = False
        self.last_answer = ""

        self.load_settings()

        root = BoxLayout(
            orientation="vertical",
            padding=dp(10),
            spacing=dp(8)
        )

        header = Label(
            text="[b][color=F0273C]MAXX VILLAIN[/color][/b]\n"
                 "[color=AAAAAA]ULTIMATE AI SYSTEM[/color]",
            markup=True,
            font_size="22sp",
            size_hint_y=None,
            height=dp(75)
        )
        root.add_widget(header)

        self.status = Label(
            text="SYSTEM ONLINE",
            color=get_color_from_hex(RED),
            size_hint_y=None,
            height=dp(25)
        )
        root.add_widget(self.status)

        self.scroll = ScrollView()

        self.chat = BoxLayout(
            orientation="vertical",
            spacing=dp(10),
            size_hint_y=None
        )

        self.chat.bind(
            minimum_height=self.chat.setter("height")
        )

        self.scroll.add_widget(self.chat)
        root.add_widget(self.scroll)

        self.message = TextInput(
            hint_text="Talk to MAXX...",
            multiline=False,
            size_hint_y=None,
            height=dp(48),
            background_color=get_color_from_hex(GREY),
            foreground_color=get_color_from_hex(WHITE),
            cursor_color=get_color_from_hex(RED)
        )

        self.message.bind(
            on_text_validate=lambda *_: self.send()
        )

        root.add_widget(self.message)

        row = BoxLayout(
            size_hint_y=None,
            height=dp(48),
            spacing=dp(5)
        )

        buttons = [
            ("SEND", self.send),
            ("API KEY", self.settings),
            ("SPEAK", self.speak),
            ("CLEAR", self.clear)
        ]

        for name, action in buttons:
            btn = Button(
                text=name,
                background_normal="",
                background_color=get_color_from_hex(RED),
                font_size="12sp"
            )

            btn.bind(
                on_release=lambda _, fn=action: fn()
            )

            row.add_widget(btn)

        root.add_widget(row)

        self.add_chat(
            "MAXX",
            "Systems activated. Welcome to MAXX VILLAIN."
        )

        return root

    def add_chat(self, sender, message):

        label = Label(
            text=f"[b][color=F0273C]{sender}[/color][/b]\n"
                 f"{message}",
            markup=True,
            size_hint_y=None,
            halign="left",
            valign="top",
            padding=(dp(10), dp(8)),
            font_size="14sp"
        )

        label.bind(
            width=lambda obj, width:
            setattr(obj, "text_size", (width, None))
        )

        label.bind(
            texture_size=lambda obj, size:
            setattr(obj, "height", size[1] + dp(18))
        )

        self.chat.add_widget(label)

        Clock.schedule_once(
            lambda _: setattr(self.scroll, "scroll_y", 0),
            0.2
        )

    def send(self):

        if self.busy:
            return

        question = self.message.text.strip()

        if not question:
            return

        self.message.text = ""
        self.add_chat("YOU", question)

        if not self.api_key:
            self.add_chat(
                "SYSTEM",
                "API KEY NOT SET. Press API KEY first."
            )
            return

        self.history.append({
            "role": "user",
            "parts": [{"text": question}]
        })

        self.busy = True
        self.status.text = "MAXX THINKING..."

        threading.Thread(
            target=self.ask_ai,
            daemon=True
        ).start()

    def ask_ai(self):

        max_attempts = 4

        try:

            url = (
                "https://generativelanguage.googleapis.com/"
                "v1beta/models/"
                + self.model
                + ":generateContent"
            )

            payload = {
                "systemInstruction": {
                    "parts": [{"text": SYSTEM_PROMPT}]
                },
                "contents": self.history[-20:],
                "generationConfig": {
                    "temperature": 0.7,
                    "maxOutputTokens": 1200
                }
            }

            data = json.dumps(payload).encode("utf-8")

            context = ssl.create_default_context(
                cafile=certifi.where()
            )

            for attempt in range(max_attempts):

                request = urllib.request.Request(
                    url,
                    data=data,
                    headers={
                        "Content-Type": "application/json",
                        "x-goog-api-key": self.api_key
                    },
                    method="POST"
                )

                try:

                    with urllib.request.urlopen(
                        request,
                        timeout=60,
                        context=context
                    ) as response:

                        result = json.loads(
                            response.read().decode("utf-8")
                        )

                    candidates = result.get("candidates", [])

                    if not candidates:
                        raise RuntimeError(
                            "Gemini returned no answer. "
                            "Check API access and safety feedback."
                        )

                    answer = (
                        candidates[0]
                        ["content"]["parts"][0]["text"]
                    )

                    self.history.append({
                        "role": "model",
                        "parts": [{"text": answer}]
                    })

                    Clock.schedule_once(
                        lambda _: self.show_answer(answer)
                    )
                    return

                except urllib.error.HTTPError as error:

                    error_code = error.code

                    try:
                        details = error.read().decode(
                            "utf-8", errors="replace"
                        )
                    except Exception:
                        details = str(error)

                    if (
                        error_code in (408, 429, 500, 502, 503, 504)
                        and attempt < max_attempts - 1
                    ):
                        delay = 2 ** (attempt + 1)

                        Clock.schedule_once(
                            lambda _, d=delay:
                            self.set_status(
                                f"RETRYING IN {d} SECONDS..."
                            )
                        )

                        time.sleep(delay)
                        continue

                    raise RuntimeError(
                        f"HTTP Error {error_code}: {details[:700]}"
                    )

                except (
                    urllib.error.URLError,
                    TimeoutError,
                    ConnectionError
                ) as error:

                    if attempt < max_attempts - 1:

                        delay = 2 ** (attempt + 1)
                        time.sleep(delay)
                        continue

                    raise RuntimeError(
                        f"Network connection failed: {error}"
                    )

            raise RuntimeError(
                "MAXX could not connect after 4 attempts."
            )

        except Exception as error:

            message = str(error)

            Clock.schedule_once(
                lambda _: self.show_error(message)
            )

    def set_status(self, message):
        self.status.text = message

    def show_answer(self, answer):

        self.last_answer = answer
        self.add_chat("MAXX", answer)
        self.status.text = "SYSTEM ONLINE"
        self.busy = False

    def show_error(self, error):

        self.add_chat("ERROR", error)
        self.status.text = "CHECK CONNECTION"
        self.busy = False

        if self.history and self.history[-1]["role"] == "user":
            self.history.pop()

    def settings(self):

        box = BoxLayout(
            orientation="vertical",
            padding=dp(12),
            spacing=dp(10)
        )

        box.add_widget(Label(
            text="Enter your Gemini API key",
            size_hint_y=None,
            height=dp(35)
        ))

        key = TextInput(
            hint_text="Paste API key",
            password=True,
            multiline=False,
            size_hint_y=None,
            height=dp(48)
        )

        key.text = self.api_key
        box.add_widget(key)

        model = TextInput(
            text=self.model,
            multiline=False,
            size_hint_y=None,
            height=dp(45)
        )

        box.add_widget(model)

        popup = Popup(
            title="MAXX CONFIGURATION",
            content=box,
            size_hint=(0.9, None),
            height=dp(260)
        )

        def save(*args):

            self.api_key = key.text.strip()

            self.model = (
                model.text.strip()
                or "gemini-3.8-flash"
            )

            self.save_settings()
            popup.dismiss()

            self.add_chat(
                "SYSTEM",
                "Configuration saved."
            )

        button = Button(
            text="SAVE",
            size_hint_y=None,
            height=dp(45),
            background_normal="",
            background_color=get_color_from_hex(RED)
        )

        button.bind(on_release=save)
        box.add_widget(button)

        popup.open()

    def save_settings(self):

        os.makedirs(self.user_data_dir, exist_ok=True)

        path = os.path.join(
            self.user_data_dir,
            "settings.json"
        )

        with open(path, "w", encoding="utf-8") as file:

            json.dump({
                "api_key": self.api_key,
                "model": self.model
            }, file)

    def load_settings(self):

        try:

            path = os.path.join(
                self.user_data_dir,
                "settings.json"
            )

            with open(path, "r", encoding="utf-8") as file:
                data = json.load(file)

            self.api_key = data.get("api_key", "")

            self.model = data.get(
                "model",
                "gemini-3.8-flash"
            )

        except Exception:
            pass

    def speak(self):

        if not self.last_answer:
            self.add_chat("SYSTEM", "No response to speak.")
            return

        if tts:

            try:
                tts.speak(self.last_answer)

            except Exception as error:
                self.add_chat("SYSTEM", str(error))

        else:

            self.add_chat(
                "SYSTEM",
                "Text-to-speech is unavailable."
            )

    def clear(self):

        self.chat.clear_widgets()
        self.history = []
        self.last_answer = ""

        self.add_chat(
            "MAXX",
            "Memory cleared. Ready."
        )


if __name__ == "__main__":
    MAXXVILLAIN().run()
