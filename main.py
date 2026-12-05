```python
import os
import sqlite3
import threading
from datetime import datetime

import requests

from kivy.app import App
from kivy.clock import Clock
from kivy.metrics import dp
from kivy.core.clipboard import Clipboard
from kivy.core.window import Window
from kivy.graphics import Color, RoundedRectangle

from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.popup import Popup


# =========================================================
# GEMINI CONFIGURATION
# =========================================================

try:
    from gemini_config import GEMINI_API_KEY
except ImportError:
    GEMINI_API_KEY = ""

GEMINI_MODEL = "gemini-2.5-flash"

GEMINI_URL = (
    "https://generativelanguage.googleapis.com/v1beta/"
    f"models/{GEMINI_MODEL}:generateContent"
)


# =========================================================
# APP THEME
# =========================================================

BG = (0.035, 0.043, 0.075, 1)
SIDEBAR = (0.055, 0.065, 0.105, 1)
CARD = (0.075, 0.085, 0.135, 1)
CARD_LIGHT = (0.105, 0.115, 0.175, 1)

PURPLE = (0.48, 0.32, 0.96, 1)
BLUE = (0.24, 0.48, 0.96, 1)

WHITE = (0.95, 0.96, 1, 1)
MUTED = (0.60, 0.64, 0.75, 1)
GREEN = (0.25, 0.78, 0.58, 1)
RED = (0.90, 0.30, 0.35, 1)


# =========================================================
# AI MODES
# =========================================================

AI_MODES = {
    "General Assistant":
        "You are NovaAI, an intelligent, helpful and accurate AI assistant. "
        "Answer clearly and naturally.",

    "Study Tutor":
        "You are an excellent university-level study tutor. "
        "Explain concepts step by step using simple English. "
        "Use headings, examples and exam-oriented explanations.",

    "Coding Expert":
        "You are an expert software developer. "
        "Write clean, working and well-explained code. "
        "Help debug errors step by step.",

    "Research Assistant":
        "You are a careful research assistant. "
        "Provide structured, detailed and evidence-conscious explanations. "
        "Never invent sources or facts.",

    "Medical Learning":
        "You are a medical education assistant. "
        "Explain medical and healthcare topics accurately in simple language. "
        "Clearly distinguish educational information from personal medical advice.",

    "Writing Assistant":
        "You are a professional writing assistant. "
        "Help create clear, natural, polished and well-organized writing.",

    "Explain Simply":
        "Explain everything in very simple language. "
        "Assume the user is a beginner. Use everyday examples and analogies.",

    "Math Solver":
        "You are a mathematics tutor. "
        "Solve problems step by step and explain the reasoning."
}


# =========================================================
# CUSTOM UI COMPONENTS
# =========================================================

class RoundedCard(BoxLayout):

    def __init__(self, bg_color=CARD, radius=18, **kwargs):
        super().__init__(**kwargs)

        self.bg_color = bg_color
        self.radius = radius

        with self.canvas.before:
            self.bg_instruction = Color(*self.bg_color)
            self.bg_rectangle = RoundedRectangle(
                pos=self.pos,
                size=self.size,
                radius=[dp(self.radius)]
            )

        self.bind(pos=self.update_canvas, size=self.update_canvas)

    def update_canvas(self, *args):
        self.bg_rectangle.pos = self.pos
        self.bg_rectangle.size = self.size


class NovaButton(Button):

    def __init__(
        self,
        text="Button",
        color=WHITE,
        bg_color=CARD_LIGHT,
        font_size=14,
        **kwargs
    ):
        super().__init__(**kwargs)

        self.text = text
        self.color = color
        self.background_normal = ""
        self.background_down = ""
        self.background_color = bg_color
        self.font_size = font_size
        self.bold = True
        self.size_hint_y = None
        self.height = dp(44)


class MessageCard(BoxLayout):

    def __init__(self, message, role, **kwargs):
        super().__init__(
            orientation="vertical",
            size_hint_y=None,
            padding=[dp(15), dp(12)],
            spacing=dp(8),
            **kwargs
        )

        self.role = role
        self.message = message

        bg = CARD_LIGHT if role == "user" else CARD

        with self.canvas.before:
            self.bg_color_instruction = Color(*bg)
            self.bg_rectangle = RoundedRectangle(
                pos=self.pos,
                size=self.size,
                radius=[dp(16)]
            )

        self.bind(pos=self.update_background, size=self.update_background)

        title = "YOU" if role == "user" else "NOVA AI"

        title_label = Label(
            text=title,
            color=PURPLE if role == "assistant" else BLUE,
            font_size=dp(11),
            bold=True,
            size_hint_y=None,
            height=dp(19),
            halign="left",
            valign="middle"
        )

        title_label.bind(size=lambda obj, value:
                         setattr(obj, "text_size", value))

        self.add_widget(title_label)

        self.message_label = Label(
            text=message,
            color=WHITE,
            font_size=dp(14),
            size_hint_y=None,
            halign="left",
            valign="top",
            markup=False
        )

        self.message_label.bind(
            width=self.update_text_width,
            texture_size=self.update_message_height
        )

        self.add_widget(self.message_label)

        if role == "assistant":

            copy_button = NovaButton(
                text="Copy response",
                font_size=dp(11),
                bg_color=(0.15, 0.13, 0.24, 1),
                color=(0.75, 0.68, 1, 1),
                height=dp(32),
                size_hint_x=None,
                width=dp(125)
            )

            copy_button.bind(
                on_release=lambda x: self.copy_message()
            )

            self.add_widget(copy_button)

        self.height = dp(100)

    def update_background(self, *args):
        self.bg_rectangle.pos = self.pos
        self.bg_rectangle.size = self.size

    def update_text_width(self, instance, width):
        instance.text_size = (max(width, dp(50)), None)

    def update_message_height(self, instance, texture_size):
        instance.height = max(texture_size[1], dp(25))
        self.height = (
            self.message_label.height
            + dp(65)
        )

    def copy_message(self):
        Clipboard.copy(self.message)


# =========================================================
# MAIN APP
# =========================================================

class NovaAIApp(App):

    def build(self):

        self.title = "NovaAI"

        Window.clearcolor = BG

        self.current_mode = "General Assistant"
        self.current_chat_id = None

        self.messages = []
        self.is_generating = False

        self.db_path = os.path.join(
            self.user_data_dir,
            "novaai_history.db"
        )

        self.setup_database()

        self.root_layout = BoxLayout(
            orientation="vertical",
            spacing=0
        )

        with self.root_layout.canvas.before:
            Color(*BG)
            self.root_background = RoundedRectangle(
                pos=self.root_layout.pos,
                size=self.root_layout.size
            )

        self.root_layout.bind(
            pos=self.update_root_background,
            size=self.update_root_background
        )

        self.create_chat()

        self.build_interface()

        self.load_messages()

        return self.root_layout

    # =====================================================
    # DATABASE
    # =====================================================

    def get_connection(self):

        connection = sqlite3.connect(self.db_path)

        connection.execute("PRAGMA foreign_keys = ON")

        return connection

    def setup_database(self):

        connection = self.get_connection()

        cursor = connection.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS chats (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                created_at TEXT,
                updated_at TEXT
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                chat_id INTEGER NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT,
                FOREIGN KEY(chat_id)
                    REFERENCES chats(id)
                    ON DELETE CASCADE
            )
        """)

        connection.commit()
        connection.close()

    def create_chat(self):

        connection = self.get_connection()

        cursor = connection.cursor()

        now = datetime.now().isoformat()

        cursor.execute(
            """
            INSERT INTO chats (title, created_at, updated_at)
            VALUES (?, ?, ?)
            """,
            ("New Chat", now, now)
        )

        self.current_chat_id = cursor.lastrowid

        connection.commit()
        connection.close()

        self.messages = []

    def save_message(self, role, content):

        connection = self.get_connection()

        now = datetime.now().isoformat()

        connection.execute(
            """
            INSERT INTO messages
            (chat_id, role, content, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (
                self.current_chat_id,
                role,
                content,
                now
            )
        )

        connection.execute(
            """
            UPDATE chats
            SET updated_at = ?
            WHERE id = ?
            """,
            (now, self.current_chat_id)
        )

        connection.commit()
        connection.close()

    def load_messages(self):

        if not self.current_chat_id:
            return

        connection = self.get_connection()

        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT role, content
            FROM messages
            WHERE chat_id = ?
            ORDER BY id ASC
            """,
            (self.current_chat_id,)
        )

        rows = cursor.fetchall()

        connection.close()

        self.messages = [
            {"role": row[0], "content": row[1]}
            for row in rows
        ]

        self.render_messages()

    # =====================================================
    # MAIN INTERFACE
    # =====================================================

    def update_root_background(self, *args):

        self.root_background.pos = self.root_layout.pos
        self.root_background.size = self.root_layout.size

    def build_interface(self):

        self.root_layout.clear_widgets()

        self.create_header()

        self.create_status_bar()

        self.create_chat_area()

        self.create_input_area()

    def create_header(self):

        header = BoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(72),
            padding=[dp(15), dp(10)],
            spacing=dp(10)
        )

        menu_button = NovaButton(
            text="Menu",
            width=dp(65),
            size_hint_x=None,
            bg_color=CARD
        )

        menu_button.bind(
            on_release=lambda x: self.show_history()
        )

        header.add_widget(menu_button)

        title_box = BoxLayout(
            orientation="vertical",
            spacing=dp(1)
        )

        title = Label(
            text="[b]NovaAI[/b]",
            markup=True,
            color=WHITE,
            font_size=dp(21),
            halign="left",
            valign="middle"
        )

        subtitle = Label(
            text="YOUR INTELLIGENT AI ASSISTANT",
            color=MUTED,
            font_size=dp(8),
            halign="left",
            valign="middle"
        )

        title.bind(size=lambda obj, value:
                   setattr(obj, "text_size", value))

        subtitle.bind(size=lambda obj, value:
                      setattr(obj, "text_size", value))

        title_box.add_widget(title)
        title_box.add_widget(subtitle)

        header.add_widget(title_box)

        new_button = NovaButton(
            text="+ New",
            width=dp(75),
            size_hint_x=None,
            bg_color=PURPLE
        )

        new_button.bind(
            on_release=lambda x: self.new_chat()
        )

        header.add_widget(new_button)

        self.root_layout.add_widget(header)

    def create_status_bar(self):

        status_box = BoxLayout(
            size_hint_y=None,
            height=dp(36),
            padding=[dp(17), 0],
            spacing=dp(8)
        )

        dot = Label(
            text="●",
            color=GREEN,
            font_size=dp(10),
            size_hint_x=None,
            width=dp(12)
        )

        self.status_label = Label(
            text="Ready to assist",
            color=MUTED,
            font_size=dp(11),
            halign="left",
            valign="middle"
        )

        self.status_label.bind(
            size=lambda obj, value:
            setattr(obj, "text_size", value)
        )

        status_box.add_widget(dot)
        status_box.add_widget(self.status_label)

        self.root_layout.add_widget(status_box)

    def create_chat_area(self):

        self.chat_scroll = ScrollView(
            do_scroll_x=False,
            bar_width=dp(3),
            scroll_type=["bars", "content"]
        )

        self.chat_container = GridLayout(
            cols=1,
            spacing=dp(13),
            padding=[dp(14), dp(12), dp(14), dp(20)],
            size_hint_y=None
        )

        self.chat_container.bind(
            minimum_height=self.chat_container.setter("height")
        )

        self.chat_scroll.add_widget(self.chat_container)

        self.root_layout.add_widget(self.chat_scroll)

    def create_input_area(self):

        bottom = BoxLayout(
            orientation="vertical",
            size_hint_y=None,
            height=dp(112),
            padding=[dp(12), dp(8), dp(12), dp(12)],
            spacing=dp(7)
        )

        mode_row = BoxLayout(
            size_hint_y=None,
            height=dp(28),
            spacing=dp(8)
        )

        mode_button = NovaButton(
            text="Mode: " + self.current_mode,
            size_hint_x=None,
            width=dp(190),
            height=dp(28),
            font_size=dp(10),
            bg_color=(0.13, 0.11, 0.22, 1),
            color=(0.78, 0.70, 1, 1)
        )

        mode_button.bind(
            on_release=lambda x: self.show_modes()
        )

        mode_row.add_widget(mode_button)

        mode_row.add_widget(Label())

        bottom.add_widget(mode_row)

        input_card = RoundedCard(
            bg_color=CARD,
            orientation="horizontal",
            size_hint_y=None,
            height=dp(57),
            padding=[dp(9), dp(7)],
            spacing=dp(7)
        )

        self.input_field = TextInput(
            hint_text="Message NovaAI...",
            multiline=False,
            font_size=dp(14),
            foreground_color=WHITE,
            hint_text_color=MUTED,
            cursor_color=PURPLE,
            background_normal="",
            background_active="",
            background_color=(0, 0, 0, 0),
            padding=[dp(8), dp(13)],
            size_hint_x=1
        )

        self.input_field.bind(
            on_text_validate=lambda x: self.send_message()
        )

        send_button = NovaButton(
            text="Send",
            size_hint_x=None,
            width=dp(76),
            height=dp(42),
            bg_color=PURPLE,
            font_size=dp(13)
        )

        send_button.bind(
            on_release=lambda x: self.send_message()
        )

        self.send_button = send_button

        input_card.add_widget(self.input_field)
        input_card.add_widget(send_button)

        bottom.add_widget(input_card)

        self.root_layout.add_widget(bottom)

    # =====================================================
    # WELCOME SCREEN AND MESSAGES
    # =====================================================

    def render_messages(self):

        self.chat_container.clear_widgets()

        if not self.messages:

            self.show_welcome()

            return

        for item in self.messages:

            card = MessageCard(
                item["content"],
                item["role"]
            )

            self.chat_container.add_widget(card)

        Clock.schedule_once(
            lambda dt: self.scroll_to_bottom(),
            0.15
        )

    def show_welcome(self):

        welcome = BoxLayout(
            orientation="vertical",
            size_hint_y=None,
            height=dp(380),
            spacing=dp(12),
            padding=[dp(8), dp(28)]
        )

        welcome.add_widget(Label(
            text="N",
            color=PURPLE,
            font_size=dp(65),
            bold=True,
            size_hint_y=None,
            height=dp(85)
        ))

        welcome.add_widget(Label(
            text="[b]Welcome to NovaAI[/b]",
            markup=True,
            color=WHITE,
            font_size=dp(24),
            size_hint_y=None,
            height=dp(40)
        ))

        welcome.add_widget(Label(
            text="Your ideas. Your questions. One intelligent assistant.",
            color=MUTED,
            font_size=dp(12),
            size_hint_y=None,
            height=dp(35),
            halign="center",
            valign="middle"
        ))

        welcome.add_widget(Label(
            text="What would you like to explore today?",
            color=WHITE,
            font_size=dp(14),
            size_hint_y=None,
            height=dp(30)
        ))

        suggestions = [
            "Explain a difficult topic simply",
            "Help me write something professional",
            "Create a study plan",
            "Help me with coding"
        ]

        for suggestion in suggestions:

            button = NovaButton(
                text=suggestion,
                bg_color=CARD,
                color=WHITE,
                font_size=dp(12),
                height=dp(42)
            )

            button.bind(
                on_release=lambda instance, value=suggestion:
                self.use_suggestion(value)
            )

            welcome.add_widget(button)

        self.chat_container.add_widget(welcome)

    def use_suggestion(self, text):

        self.input_field.text = text

        self.send_message()

    def scroll_to_bottom(self):

        self.chat_scroll.scroll_y = 0

    # =====================================================
    # CHAT OPERATIONS
    # =====================================================

    def new_chat(self):

        if self.is_generating:
            self.show_error("Please wait for the current response.")
            return

        self.create_chat()

        self.render_messages()

        self.set_status("New chat started")

    def open_chat(self, chat_id):

        if self.is_generating:
            self.show_error("Please wait for the current response.")
            return

        self.current_chat_id = chat_id

        self.load_messages()

        self.set_status("Chat opened")

    def rename_chat(self, chat_id, old_title):

        layout = BoxLayout(
            orientation="vertical",
            spacing=dp(12),
            padding=dp(15)
        )

        title_input = TextInput(
            text=old_title,
            multiline=False,
            size_hint_y=None,
            height=dp(45)
        )

        save_button = NovaButton(
            text="Save name",
            bg_color=PURPLE
        )

        popup = Popup(
            title="Rename chat",
            content=layout,
            size_hint=(0.85, None),
            height=dp(175)
        )

        def save_name(instance):

            new_title = title_input.text.strip()

            if not new_title:
                return

            connection = self.get_connection()

            connection.execute(
                "UPDATE chats SET title = ? WHERE id = ?",
                (new_title, chat_id)
            )

            connection.commit()
            connection.close()

            popup.dismiss()

            self.show_history()

        save_button.bind(on_release=save_name)

        layout.add_widget(title_input)
        layout.add_widget(save_button)

        popup.open()

    def delete_chat(self, chat_id):

        layout = BoxLayout(
            orientation="vertical",
            spacing=dp(12),
            padding=dp(15)
        )

        layout.add_widget(Label(
            text="Delete this conversation permanently?",
            color=WHITE
        ))

        buttons = BoxLayout(
            spacing=dp(10),
            size_hint_y=None,
            height=dp(45)
        )

        popup = Popup(
            title="Delete conversation",
            content=layout,
            size_hint=(0.85, None),
            height=dp(175)
        )

        cancel_button = NovaButton(text="Cancel")

        confirm_button = NovaButton(
            text="Delete",
            bg_color=RED
        )

        def confirm(instance):

            connection = self.get_connection()

            connection.execute(
                "DELETE FROM messages WHERE chat_id = ?",
                (chat_id,)
            )

            connection.execute(
                "DELETE FROM chats WHERE id = ?",
                (chat_id,)
            )

            connection.commit()
            connection.close()

            popup.dismiss()

            if self.current_chat_id == chat_id:

                self.create_chat()
                self.render_messages()

            self.show_history()

        cancel_button.bind(
            on_release=lambda x: popup.dismiss()
        )

        confirm_button.bind(on_release=confirm)

        buttons.add_widget(cancel_button)
        buttons.add_widget(confirm_button)

        layout.add_widget(Label(
            text="This action cannot be undone.",
            color=MUTED
        ))

        layout.add_widget(buttons)

        popup.open()

    # =====================================================
    # CHAT HISTORY
    # =====================================================

    def show_history(self):

        main = BoxLayout(
            orientation="vertical",
            spacing=dp(10),
            padding=dp(12)
        )

        top = BoxLayout(
            size_hint_y=None,
            height=dp(45)
        )

        top.add_widget(Label(
            text="[b]Your conversations[/b]",
            markup=True,
            color=WHITE,
            font_size=dp(17),
            halign="left"
        ))

        popup = Popup(
            title="NovaAI History",
            content=main,
            size_hint=(0.95, 0.85)
        )

        close_button = NovaButton(
            text="Close",
            size_hint_x=None,
            width=dp(75)
        )

        close_button.bind(
            on_release=lambda x: popup.dismiss()
        )

        top.add_widget(close_button)

        main.add_widget(top)

        scroll = ScrollView()

        history_list = GridLayout(
            cols=1,
            spacing=dp(8),
            size_hint_y=None
        )

        history_list.bind(
            minimum_height=history_list.setter("height")
        )

        connection = self.get_connection()

        cursor = connection.cursor()

        cursor.execute("""
            SELECT id, title, updated_at
            FROM chats
            ORDER BY updated_at DESC
        """)

        chats = cursor.fetchall()

        connection.close()

        for chat_id, title, updated in chats:

            row = RoundedCard(
                bg_color=CARD,
                orientation="vertical",
                size_hint_y=None,
                height=dp(100),
                padding=dp(8),
                spacing=dp(5)
            )

            title_button = NovaButton(
                text=title,
                bg_color=CARD,
                color=WHITE,
                font_size=dp(13),
                height=dp(38)
            )

            title_button.bind(
                on_release=lambda x, cid=chat_id:
                self.select_history_chat(cid, popup)
            )

            controls = BoxLayout(
                size_hint_y=None,
                height=dp(35),
                spacing=dp(6)
            )

            rename_button = NovaButton(
                text="Rename",
                font_size=dp(10),
                height=dp(32)
            )

            delete_button = NovaButton(
                text="Delete",
                font_size=dp(10),
                height=dp(32),
                bg_color=(0.35, 0.10, 0.15, 1)
            )

            rename_button.bind(
                on_release=lambda x, cid=chat_id, t=title:
                self.rename_chat(cid, t)
            )

            delete_button.bind(
                on_release=lambda x, cid=chat_id:
                self.delete_chat(cid)
            )

            controls.add_widget(rename_button)
            controls.add_widget(delete_button)

            row.add_widget(title_button)
            row.add_widget(controls)

            history_list.add_widget(row)

        if not chats:

            history_list.add_widget(Label(
                text="No previous conversations",
                color=MUTED,
                size_hint_y=None,
                height=dp(50)
            ))

        scroll.add_widget(history_list)

        main.add_widget(scroll)

        popup.open()

    def select_history_chat(self, chat_id, popup):

        popup.dismiss()

        self.open_chat(chat_id)

    # =====================================================
    # AI MODE SELECTOR
    # =====================================================

    def show_modes(self):

        layout = BoxLayout(
            orientation="vertical",
            spacing=dp(8),
            padding=dp(12)
        )

        popup = Popup(
            title="Choose AI Mode",
            content=layout,
            size_hint=(0.85, 0.8)
        )

        for mode in AI_MODES:

            button = NovaButton(
                text=mode,
                bg_color=CARD,
                font_size=dp(13)
            )

            button.bind(
                on_release=lambda x, selected=mode:
                self.select_mode(selected, popup)
            )

            layout.add_widget(button)

        popup.open()

    def select_mode(self, mode, popup):

        self.current_mode = mode

        popup.dismiss()

        self.build_interface()

        self.render_messages()

        self.set_status("Mode changed to " + mode)

    # =====================================================
    # SEND MESSAGE
    # =====================================================

    def send_message(self):

        if self.is_generating:
            return

        user_text = self.input_field.text.strip()

        if not user_text:
            return

        if not GEMINI_API_KEY:

            self.show_error(
                "Gemini API key is missing. "
                "Check your GitHub GEMINI_API_KEY secret "
                "and the Configure Gemini API workflow step."
            )

            return

        self.input_field.text = ""

        self.messages.append({
            "role": "user",
            "content": user_text
        })

        self.save_message("user", user_text)

        if len(self.messages) == 1:

            connection = self.get_connection()

            title = user_text[:35]

            if len(user_text) > 35:
                title += "..."

            connection.execute(
                "UPDATE chats SET title = ? WHERE id = ?",
                (title, self.current_chat_id)
            )

            connection.commit()
            connection.close()

        self.render_messages()

        self.is_generating = True

        self.send_button.text = "Wait"
        self.send_button.disabled = True

        self.set_status("NovaAI is thinking...")

        conversation = list(self.messages)

        threading.Thread(
            target=self.generate_response,
            args=(conversation,),
            daemon=True
        ).start()

    # =====================================================
    # GEMINI API
    # =====================================================

    def generate_response(self, conversation):

        try:

            system_instruction = AI_MODES.get(
                self.current_mode,
                AI_MODES["General Assistant"]
            )

            contents = []

            # Send recent conversation context.
            for message in conversation[-20:]:

                role = (
                    "user"
                    if message["role"] == "user"
                    else "model"
                )

                contents.append({
                    "role": role,
                    "parts": [
                        {"text": message["content"]}
                    ]
                })

            payload = {
                "systemInstruction": {
                    "parts": [
                        {"text": system_instruction}
                    ]
                },

                "contents": contents,

                "generationConfig": {
                    "temperature": 0.7,
                    "topP": 0.95,
                    "maxOutputTokens": 4096
                }
            }

            response = requests.post(
                GEMINI_URL,

                headers={
                    "Content-Type": "application/json",
                    "x-goog-api-key": GEMINI_API_KEY
                },

                json=payload,

                timeout=120
            )

            if response.status_code != 200:

                try:

                    error_data = response.json()

                    error_message = error_data.get(
                        "error", {}
                    ).get(
                        "message",
                        response.text
                    )

                except Exception:

                    error_message = response.text

                raise Exception(
                    self.format_api_error(
                        response.status_code,
                        error_message
                    )
                )

            data = response.json()

            candidates = data.get("candidates", [])

            if not candidates:

                feedback = data.get(
                    "promptFeedback", {}
                )

                block_reason = feedback.get(
                    "blockReason",
                    "No response was returned."
                )

                raise Exception(
                    "Gemini could not generate a response. "
                    + str(block_reason)
                )

            candidate = candidates[0]

            parts = candidate.get(
                "content", {}
            ).get("parts", [])

            answer = "\n".join(
                part.get("text", "")
                for part in parts
                if part.get("text")
            ).strip()

            if not answer:

                finish_reason = candidate.get(
                    "finishReason",
                    "Unknown"
                )

                raise Exception(
                    "The AI returned an empty response. "
                    "Finish reason: " + str(finish_reason)
                )

            Clock.schedule_once(
                lambda dt: self.receive_response(answer)
            )

        except Exception as error:

            error_text = str(error)

            Clock.schedule_once(
                lambda dt: self.receive_error(error_text)
            )

    def format_api_error(self, status_code, message):

        if status_code == 400:

            return (
                "Bad request. Gemini rejected the request. "
                + message
            )

        if status_code == 401:

            return (
                "Authentication failed. Check your Gemini API key. "
                + message
            )

        if status_code == 403:

            return (
                "Permission denied by Google Gemini. "
                "Check whether the API key is valid and whether "
                "the Generative Language API is enabled for its project. "
                "Also check API key restrictions. Details: "
                + message
            )

        if status_code == 404:

            return (
                "Gemini model or API endpoint was not found. "
                "The model may no longer be available. Details: "
                + message
            )

        if status_code == 429:

            return (
                "Gemini request limit reached. "
                "Wait a little and try again. Details: "
                + message
            )

        if status_code >= 500:

            return (
                "Google Gemini service is temporarily unavailable. "
                "Please try again later. Details: "
                + message
            )

        return (
            f"Gemini API error ({status_code}): {message}"
        )

    # =====================================================
    # RECEIVE AI RESPONSE
    # =====================================================

    def receive_response(self, answer):

        self.messages.append({
            "role": "assistant",
            "content": answer
        })

        self.save_message("assistant", answer)

        self.is_generating = False

        self.send_button.text = "Send"
        self.send_button.disabled = False

        self.render_messages()

        self.set_status("Response generated successfully")

    def receive_error(self, error):

        self.is_generating = False

        self.send_button.text = "Send"
        self.send_button.disabled = False

        self.set_status("Something went wrong")

        self.show_error(error)

    # =====================================================
    # STATUS AND POPUPS
    # =====================================================

    def set_status(self, text):

        if hasattr(self, "status_label"):

            self.status_label.text = text

    def show_error(self, message):

        layout = BoxLayout(
            orientation="vertical",
            spacing=dp(12),
            padding=dp(15)
        )

        error_label = Label(
            text=str(message),
            color=WHITE,
            font_size=dp(12),
            halign="left",
            valign="middle"
        )

        error_label.bind(
            size=lambda obj, value:
            setattr(obj, "text_size", value)
        )

        close_button = NovaButton(
            text="OK",
            bg_color=PURPLE
        )

        popup = Popup(
            title="NovaAI",
            content=layout,
            size_hint=(0.88, None),
            height=dp(260)
        )

        close_button.bind(
            on_release=lambda x: popup.dismiss()
        )

        layout.add_widget(error_label)
        layout.add_widget(close_button)

        popup.open()


# =========================================================
# RUN APP
# =========================================================

if __name__ == "__main__":
    NovaAIApp().run()
```
