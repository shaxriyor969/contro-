import sqlite3

class Database:
    def __init__(self, db_file="bot_database.db"):
        self.connection = sqlite3.connect(db_file, check_same_thread=False)
        self.cursor = self.connection.cursor()
        self.create_tables()

    def create_tables(self):
        with self.connection:
            self.cursor.execute("""
                CREATE TABLE IF NOT EXISTS groups (
                    chat_id INTEGER PRIMARY KEY,
                    title TEXT,
                    welcome_text TEXT DEFAULT 'Xush kelibsiz, {name}! Guruh qoidalariga rioya qiling.',
                    goodbye_text TEXT DEFAULT 'Xayr, {name}! Yana kutib qolamiz.',
                    antimat INTEGER DEFAULT 1,
                    antilink INTEGER DEFAULT 1,
                    welcome_status INTEGER DEFAULT 1,
                    captcha_status INTEGER DEFAULT 1,
                    antilink_channel INTEGER DEFAULT 1,
                    antisticker INTEGER DEFAULT 0,
                    channel_username TEXT DEFAULT ''
                )
            """)
            self.cursor.execute("""
                CREATE TABLE IF NOT EXISTS bad_words (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    word TEXT UNIQUE
                )
            """)
            self.cursor.execute("""
                CREATE TABLE IF NOT EXISTS warnings (
                    user_id INTEGER,
                    chat_id INTEGER,
                    warns INTEGER DEFAULT 0,
                    PRIMARY KEY (user_id, chat_id)
                )
            """)
            self.cursor.execute("""
                CREATE TABLE IF NOT EXISTS auto_replies (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    trigger TEXT UNIQUE,
                    reply TEXT
                )
            """)
            self.cursor.execute("""
                CREATE TABLE IF NOT EXISTS user_stats (
                    user_id INTEGER,
                    chat_id INTEGER,
                    full_name TEXT,
                    msg_count INTEGER DEFAULT 0,
                    PRIMARY KEY (user_id, chat_id)
                )
            """)
            default_words = ['ahmoq', 'jinni', 'tentak', 'hayvon', 'suka', 'blat']
            for w in default_words:
                self.cursor.execute("INSERT OR IGNORE INTO bad_words (word) VALUES (?)", (w,))

    def add_group(self, chat_id, title):
        with self.connection:
            self.cursor.execute("INSERT OR IGNORE INTO groups (chat_id, title) VALUES (?, ?)", (chat_id, title))
            self.cursor.execute("UPDATE groups SET title = ? WHERE chat_id = ?", (title, chat_id))

    def get_all_groups(self):
        with self.connection:
            return self.cursor.execute("SELECT chat_id, title FROM groups").fetchall()

    def get_group_settings(self, chat_id):
        with self.connection:
            return self.cursor.execute("SELECT * FROM groups WHERE chat_id = ?", (chat_id,)).fetchone()

    def update_setting(self, chat_id, column, value):
        with self.connection:
            self.cursor.execute(f"UPDATE groups SET {column} = ? WHERE chat_id = ?", (value, chat_id))

    def set_global_channel(self, channel_username):
        with self.connection:
            self.cursor.execute("UPDATE groups SET channel_username = ?", (channel_username,))

    def get_bad_words(self):
        with self.connection:
            rows = self.cursor.execute("SELECT word FROM bad_words").fetchall()
            return [row[0] for row in rows]

    def add_bad_word(self, word):
        with self.connection:
            self.cursor.execute("INSERT OR IGNORE INTO bad_words (word) VALUES (?)", (word.lower(),))

    def remove_bad_word(self, word):
        with self.connection:
            self.cursor.execute("DELETE FROM bad_words WHERE word = ?", (word.lower(),))

    def add_warn(self, user_id, chat_id):
        with self.connection:
            self.cursor.execute("INSERT OR IGNORE INTO warnings (user_id, chat_id, warns) VALUES (?, ?, 0)", (user_id, chat_id))
            self.cursor.execute("UPDATE warnings SET warns = warns + 1 WHERE user_id = ? AND chat_id = ?", (user_id, chat_id))
            return self.cursor.execute("SELECT warns FROM warnings WHERE user_id = ? AND chat_id = ?", (user_id, chat_id)).fetchone()[0]

    def get_warns(self, user_id, chat_id):
        with self.connection:
            res = self.cursor.execute("SELECT warns FROM warnings WHERE user_id = ? AND chat_id = ?", (user_id, chat_id)).fetchone()
            return res[0] if res else 0

    def reset_warns(self, user_id, chat_id):
        with self.connection:
            self.cursor.execute("UPDATE warnings SET warns = 0 WHERE user_id = ? AND chat_id = ?", (user_id, chat_id))

    def add_auto_reply(self, trigger, reply):
        with self.connection:
            self.cursor.execute("INSERT OR REPLACE INTO auto_replies (trigger, reply) VALUES (?, ?)", (trigger.lower().strip(), reply.strip()))

    def get_auto_replies(self):
        with self.connection:
            return self.cursor.execute("SELECT trigger, reply FROM auto_replies").fetchall()

    def clear_auto_replies(self):
        with self.connection:
            self.cursor.execute("DELETE FROM auto_replies")

    def add_msg_stat(self, user_id, chat_id, full_name):
        with self.connection:
            self.cursor.execute("INSERT OR IGNORE INTO user_stats (user_id, chat_id, full_name, msg_count) VALUES (?, ?, ?, 0)", (user_id, chat_id, full_name))
            self.cursor.execute("UPDATE user_stats SET msg_count = msg_count + 1, full_name = ? WHERE user_id = ? AND chat_id = ?", (full_name, user_id, chat_id))

    def get_user_stat(self, user_id, chat_id):
        with self.connection:
            res = self.cursor.execute("SELECT msg_count FROM user_stats WHERE user_id = ? AND chat_id = ?", (user_id, chat_id)).fetchone()
            return res[0] if res else 0

    def get_top_users(self, chat_id):
        with self.connection:
            return self.cursor.execute("SELECT full_name, msg_count FROM user_stats WHERE chat_id = ? ORDER BY msg_count DESC LIMIT 10", (chat_id,)).fetchall()
