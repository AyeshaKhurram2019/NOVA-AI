import os
import sqlite3
import threading
import requests
from datetime import datetime

from kivy.app import App
from kivy.clock import Clock
from kivy.metrics import dp
from kivy.core.clipboard import Clipboard
from kivy.core.window import Window

from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.popup import Popup
from kivy.uix.spinner import Spinner


# ==========================================
# NOVAAI CONFIGURATION
# ==========================================

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")

GEMINI_MODEL = "gemini-2.5-flash"

GEMINI_URL = (
    f"https://generativelanguage.googleapis.com/v1beta/"
    f"models/{GEMINI_MODEL}:generateContent"
)

Window.clearcolor = (0.055, 0.06, 0.09, 1)


# ==========================================
# COLORS
# ==========================================

BG = (0.055, 0.06, 0.09, 1)
SIDEBAR = (0.075, 0.08, 0.12, 1)
CARD = (0.10, 0.11, 0.16, 1)
ACCENT = (0.35, 0.40, 1, 1)
WHITE = (0.95, 0.96, 1, 1)
GRAY = (0.60, 0.62, 0.70, 1)
GREEN = (0.20, 0.75, 0.55, 1)


# ==========================================
# AI MODES
# ==========================================

AI_MODES = {
    "General Assistant":
        "You are NovaAI, an intelligent and helpful AI assistant.",

    "Study Tutor":
        "You are an excellent university study tutor. "
        "Explain concepts step by step using simple language, "
        "examples, headings and exam-oriented explanations.",

    "Coding Expert":
        "You are an expert programming assistant. "
        "Write accurate, clean and well-explained code.",

    "Research Assistant":
        "You are a research assistant. "
        "Give structured, accurate and detailed explanations. "
        "Clearly distinguish verified facts from uncertainty.",

    "Medical Learning":
        "You are a medical education assistant. "
        "Explain medical concepts scientifically and simply. "
        "Do not pretend to replace a healthcare professional.",

    "Writing Assistant":
        "You are a professional writing assistant. "
        "Produce clear, natural and polished writing.",

    "Explain Simply":
        "Explain everything as if teaching a complete beginner. "
        "Use simple English, examples and step-by-step explanations.",

    "Math Solver":
        "You are a mathematics expert. "
        "Solve problems step by step and explain the calculations."
}


# ==========================================
# MAIN APP
# ==========================================

class NovaAI(App):

    def build(self):

        self.title = "NovaAI"

        self.db_path = os.path.join(
            self.user_data_dir,
            "novaai_history.db"
        )

        self.current_chat = None
        self.current_mode = "General Assistant"
        self.messages = []
        self.is_generating = False

        self.setup_database()

        self.root_layout = BoxLayout(
            orientation="vertical",
            spacing=dp(0)
        )

        self.build_interface()

        self.new_chat()

        return self.root_layout

    # ======================================
    # DATABASE
    # ======================================

    def setup_database(self):

        connection = sqlite3.connect(self.db_path)
        cursor = connection.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS chats (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT,
                created_at TEXT
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                chat_id INTEGER,
                role TEXT,
                content TEXT,
                created_at TEXT
            )
        """)

        connection.commit()
        connection.close()

    def db_connect(self):
        return sqlite3.connect(self.db_path)

    def create_chat(self, title="New Chat"):

        connection = self.db_connect()
        cursor = connection.cursor()

        cursor.execute(
            "INSERT INTO chats (title, created_at) VALUES (?, ?)",
            (title, datetime.now().isoformat())
        )

        chat_id = cursor.lastrowid

        connection.commit()
        connection.close()

        return chat_id

    def save_message(self, role, content):

        if not self.current_chat:
            return

        connection = self.db_connect()
        cursor = connection.cursor()

        cursor.execute("""
            INSERT INTO messages
            (chat_id, role, content, created_at)
            VALUES (?, ?, ?, ?)
        """, (
            self.current_chat,
            role,
            content,
            datetime.now().isoformat()
        ))

        connection.commit()
        connection.close()

    def get_messages(self, chat_id):

        connection = self.db_connect()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT role, content
            FROM messages
            WHERE chat_id = ?
            ORDER BY id ASC
        """, (chat_id,))

        result = cursor.fetchall()

        connection.close()

        return result

    def get_chats(self):

        connection = self.db_connect()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT id, title
            FROM chats
            ORDER BY id DESC
        """)

        result = cursor.fetchall()

        connection.close()

        return result

    # ======================================
    # MAIN INTERFACE
    # ======================================

    def build_interface(self):

        self.root_layout.clear_widgets()

        header = BoxLayout(
            size_hint_y=None,
            height=dp(65),
            padding=[dp(12), dp(8)],
            spacing=dp(8)
        )

        menu_btn = Button(
            text="☰",
            size_hint_x=None,
            width=dp(48),
            background_color=CARD,
            background_normal=""
        )

        menu_btn.bind(on_release=self.show_history)

        title = Label(
            text="[b]NovaAI[/b]",
            markup=True,
            font_size="23sp",
            color=WHITE,
            halign="left"
        )

        new_btn = Button(
            text="+ New",
            size_hint_x=None,
            width=dp(85),
            background_color=ACCENT,
            background_normal=""
        )

        new_btn.bind(on_release=lambda x: self.new_chat())

        header.add_widget(menu_btn)
        header.add_widget(title)
        header.add_widget(new_btn)

        self.root_layout.add_widget(header)

        # AI mode selection

        mode_bar = BoxLayout(
            size_hint_y=None,
            height=dp(48),
            padding=[dp(12), dp(4)]
        )

        self.mode_spinner = Spinner(
            text="General Assistant",
            values=list(AI_MODES.keys()),
            size_hint=(1, 1),
            background_color=CARD,
            color=WHITE
        )

        self.mode_spinner.bind(
            text=self.change_mode
        )

        mode_bar.add_widget(self.mode_spinner)

        self.root_layout.add_widget(mode_bar)

        # Conversation area

        self.scroll = ScrollView(
            do_scroll_x=False,
            bar_width=dp(3)
        )

        self.chat_area = BoxLayout(
            orientation="vertical",
            size_hint_y=None,
            padding=[dp(12), dp(12)],
            spacing=dp(14)
        )

        self.chat_area.bind(
            minimum_height=self.chat_area.setter("height")
        )

        self.scroll.add_widget(self.chat_area)

        self.root_layout.add_widget(self.scroll)

        # Input area

        bottom = BoxLayout(
            orientation="vertical",
            size_hint_y=None,
            height=dp(115),
            padding=[dp(10), dp(8)],
            spacing=dp(6)
        )

        input_row = BoxLayout(
            spacing=dp(7)
        )

        self.message_input = TextInput(
            hint_text="Message NovaAI...",
            multiline=True,
            size_hint_x=1,
            background_color=CARD,
            foreground_color=WHITE,
            hint_text_color=GRAY,
            cursor_color=ACCENT,
            padding=[dp(12), dp(12)]
        )

        send_btn = Button(
            text="➤",
            size_hint_x=None,
            width=dp(55),
            background_color=ACCENT,
            background_normal="",
            font_size="22sp"
        )

        send_btn.bind(
            on_release=lambda x: self.send_message()
        )

        input_row.add_widget(self.message_input)
        input_row.add_widget(send_btn)

        bottom.add_widget(input_row)

        footer = Label(
            text="NovaAI can make mistakes. Verify important information.",
            font_size="10sp",
            color=GRAY,
            size_hint_y=None,
            height=dp(18)
        )

        bottom.add_widget(footer)

        self.root_layout.add_widget(bottom)

    # ======================================
    # CHAT MANAGEMENT
    # ======================================

    def new_chat(self):

        self.current_chat = self.create_chat()

        self.messages = []

        self.refresh_messages()

    def open_chat(self, chat_id):

        self.current_chat = chat_id

        self.messages = self.get_messages(chat_id)

        self.refresh_messages()

    def delete_chat(self, chat_id):

        connection = self.db_connect()
        cursor = connection.cursor()

        cursor.execute(
            "DELETE FROM messages WHERE chat_id = ?",
            (chat_id,)
        )

        cursor.execute(
            "DELETE FROM chats WHERE id = ?",
            (chat_id,)
        )

        connection.commit()
        connection.close()

        if self.current_chat == chat_id:
            self.new_chat()

        self.show_history()

    def rename_chat(self, chat_id):

        box = BoxLayout(
            orientation="vertical",
            padding=dp(12),
            spacing=dp(10)
        )

        title_input = TextInput(
            hint_text="Enter new chat name",
            multiline=False,
            size_hint_y=None,
            height=dp(45)
        )

        save_btn = Button(
            text="Save",
            size_hint_y=None,
            height=dp(45),
            background_color=ACCENT,
            background_normal=""
        )

        box.add_widget(title_input)
        box.add_widget(save_btn)

        popup = Popup(
            title="Rename Conversation",
            content=box,
            size_hint=(0.85, 0.35)
        )

        def save_name(instance):

            name = title_input.text.strip()

            if name:

                connection = self.db_connect()
                cursor = connection.cursor()

                cursor.execute(
                    "UPDATE chats SET title = ? WHERE id = ?",
                    (name, chat_id)
                )

                connection.commit()
                connection.close()

            popup.dismiss()
            self.show_history()

        save_btn.bind(on_release=save_name)

        popup.open()

    def show_history(self, *args):

        layout = BoxLayout(
            orientation="vertical",
            spacing=dp(8),
            padding=dp(12)
        )

        scroll = ScrollView()

        items = GridLayout(
            cols=1,
            spacing=dp(7),
            size_hint_y=None
        )

        items.bind(
            minimum_height=items.setter("height")
        )

        for chat_id, title in self.get_chats():

            row = BoxLayout(
                size_hint_y=None,
                height=dp(48),
                spacing=dp(5)
            )

            open_btn = Button(
                text=title or "New Chat",
                background_color=CARD,
                background_normal="",
                halign="left"
            )

            open_btn.bind(
                on_release=lambda x, cid=chat_id:
                self.open_chat_from_popup(cid, popup)
            )

            rename_btn = Button(
                text="✎",
                size_hint_x=None,
                width=dp(42)
            )

            rename_btn.bind(
                on_release=lambda x, cid=chat_id:
                self.rename_chat(cid)
            )

            delete_btn = Button(
                text="×",
                size_hint_x=None,
                width=dp(42),
                background_color=(0.65, 0.18, 0.22, 1)
            )

            delete_btn.bind(
                on_release=lambda x, cid=chat_id:
                self.delete_chat(cid)
            )

            row.add_widget(open_btn)
            row.add_widget(rename_btn)
            row.add_widget(delete_btn)

            items.add_widget(row)

        scroll.add_widget(items)

        layout.add_widget(scroll)

        delete_all_btn = Button(
            text="Delete All Chats",
            size_hint_y=None,
            height=dp(45),
            background_color=(0.65, 0.18, 0.22, 1)
        )

        delete_all_btn.bind(
            on_release=lambda x: self.delete_all_chats(popup)
        )

        layout.add_widget(delete_all_btn)

        popup = Popup(
            title="Your Conversations",
            content=layout,
            size_hint=(0.95, 0.85)
        )

        popup.open()

    def open_chat_from_popup(self, chat_id, popup):

        popup.dismiss()
        self.open_chat(chat_id)

    def delete_all_chats(self, popup):

        connection = self.db_connect()
        cursor = connection.cursor()

        cursor.execute("DELETE FROM messages")
        cursor.execute("DELETE FROM chats")

        connection.commit()
        connection.close()

        popup.dismiss()

        self.new_chat()

    # ======================================
    # MODE
    # ======================================

    def change_mode(self, spinner, text):

        self.current_mode = text

    # ======================================
    # DISPLAY MESSAGES
    # ======================================

    def refresh_messages(self):

        self.chat_area.clear_widgets()

        if not self.messages:

            welcome = Label(
                text="[b]Hello! I'm NovaAI.[/b]\n\n"
                     "Your intelligent AI assistant.\n"
                     "What would you like to explore today?",
                markup=True,
                color=WHITE,
                font_size="19sp",
                halign="center",
                valign="middle",
                size_hint_y=None,
                height=dp(180)
            )

            self.chat_area.add_widget(welcome)

        for role, content in self.messages:

            self.add_message_widget(role, content)

        Clock.schedule_once(
            lambda dt: setattr(self.scroll, "scroll_y", 0),
            0.1
        )

    def add_message_widget(self, role, content):

        is_user = role == "user"

        box = BoxLayout(
            orientation="vertical",
            size_hint_y=None,
            padding=dp(12),
            spacing=dp(6)
        )

        box.bind(
            minimum_height=box.setter("height")
        )

        name = "You" if is_user else "NovaAI"

        name_label = Label(
            text=f"[b]{name}[/b]",
            markup=True,
            color=ACCENT if is_user else GREEN,
            size_hint_y=None,
            height=dp(25),
            halign="left"
        )

        name_label.bind(
            size=lambda obj, value:
            setattr(obj, "text_size", (value[0], None))
        )

        message_label = Label(
            text=content,
            color=WHITE,
            size_hint_y=None,
            halign="left",
            valign="top"
        )

        message_label.bind(
            width=lambda obj, value:
            setattr(obj, "text_size", (value - dp(10), None))
        )

        message_label.bind(
            texture_size=lambda obj, value:
            setattr(obj, "height", value[1] + dp(8))
        )

        box.add_widget(name_label)
        box.add_widget(message_label)

        box.background_color = CARD

        self.chat_area.add_widget(box)

        if not is_user:

            copy_btn = Button(
                text="Copy response",
                size_hint=(None, None),
                size=(dp(115), dp(32)),
                background_color=CARD,
                background_normal=""
            )

            copy_btn.bind(
                on_release=lambda x, text=content:
                Clipboard.copy(text)
            )

            self.chat_area.add_widget(copy_btn)

    # ======================================
    # SEND MESSAGE
    # ======================================

    def send_message(self):

        if self.is_generating:
            return

        message = self.message_input.text.strip()

        if not message:
            return

        if GEMINI_API_KEY == "PASTE_YOUR_GEMINI_API_KEY_HERE":

            self.show_error(
                "Please add your Gemini API key in main.py first."
            )
            return

        self.message_input.text = ""

        self.messages.append(("user", message))

        self.save_message("user", message)

        # Automatically name the conversation

        if len(self.messages) == 1:

            title = message[:35]

            connection = self.db_connect()
            cursor = connection.cursor()

            cursor.execute(
                "UPDATE chats SET title = ? WHERE id = ?",
                (title, self.current_chat)
            )

            connection.commit()
            connection.close()

        self.refresh_messages()

        self.is_generating = True

        self.status_label = Label(
            text="NovaAI is thinking...",
            color=GREEN,
            size_hint_y=None,
            height=dp(35)
        )

        self.chat_area.add_widget(self.status_label)

        thread = threading.Thread(
            target=self.generate_response,
            args=(message,),
            daemon=True
        )

        thread.start()

    # ======================================
    # GEMINI API
    # ======================================

    def generate_response(self, message):

        try:

            system_instruction = AI_MODES[self.current_mode]

            contents = []

            # Send previous conversation context

            for role, content in self.messages[-21:]:

                gemini_role = (
                    "user" if role == "user" else "model"
                )

                contents.append({
                    "role": gemini_role,
                    "parts": [{"text": content}]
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
                    "maxOutputTokens": 4096
                }
            }

            response = requests.post(
                GEMINI_URL,
                params={"key": GEMINI_API_KEY},
                json=payload,
                timeout=120
            )

            if response.status_code != 200:

                error_data = response.json()

                error_message = error_data.get(
                    "error", {}
                ).get(
                    "message",
                    "Gemini API request failed."
                )

                raise Exception(error_message)

            data = response.json()

            reply = data["candidates"][0]["content"]["parts"][0]["text"]

            Clock.schedule_once(
                lambda dt: self.receive_response(reply)
            )

        except Exception as error:

            Clock.schedule_once(
                lambda dt, err=str(error):
                self.receive_error(err)
            )

    # ======================================
    # RECEIVE RESPONSE
    # ======================================

    def receive_response(self, reply):

        self.is_generating = False

        self.messages.append(("assistant", reply))

        self.save_message("assistant", reply)

        self.refresh_messages()

    def receive_error(self, error):

        self.is_generating = False

        self.refresh_messages()

        self.show_error(
            "Something went wrong:\n\n" + error
        )

    # ======================================
    # ERROR POPUP
    # ======================================

    def show_error(self, message):

        popup = Popup(
            title="NovaAI",
            content=Label(
                text=message,
                color=WHITE
            ),
            size_hint=(0.85, 0.4)
        )

        popup.open()


# ==========================================
# RUN APP
# ==========================================

if __name__ == "__main__":

    NovaAI().run()
