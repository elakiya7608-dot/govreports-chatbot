from vector_db.pgvector_db import get_connection


def save_chat(user_id, session_id, user_question, bot_answer, title=None):
    conn = get_connection()
    cur = conn.cursor()

    try:
        cur.execute("""
            INSERT INTO chat_history (
                user_id, session_id, role, message, chat_title
            ) VALUES (%s, %s, %s, %s, %s)
        """, (user_id, session_id, "user", user_question, title))

        cur.execute("""
            INSERT INTO chat_history (
                user_id, session_id, role, message, chat_title
            ) VALUES (%s, %s, %s, %s, %s)
        """, (user_id, session_id, "assistant", bot_answer, None))

        conn.commit()

    except Exception as e:
        print("Error saving chat:", e)

    finally:
        cur.close()
        conn.close()


# ============================================================
# NEW — Append messages to an EXISTING session
# (used when the user continues a loaded chat)
# ============================================================
def update_chat(user_id, session_id, user_question, bot_answer):
    """
    Inserts new user + assistant messages into an existing session.
    Never changes chat_title — the original title is preserved.
    """
    conn = get_connection()
    cur = conn.cursor()

    try:
        cur.execute("""
            INSERT INTO chat_history (
                user_id, session_id, role, message, chat_title
            ) VALUES (%s, %s, %s, %s, %s)
        """, (user_id, session_id, "user", user_question, None))

        cur.execute("""
            INSERT INTO chat_history (
                user_id, session_id, role, message, chat_title
            ) VALUES (%s, %s, %s, %s, %s)
        """, (user_id, session_id, "assistant", bot_answer, None))

        conn.commit()

    except Exception as e:
        print("Error updating chat:", e)

    finally:
        cur.close()
        conn.close()