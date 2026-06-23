from vector_db.pgvector_db import get_connection


# ==========================================================
# GET ALL CHAT SESSIONS FOR SIDEBAR
# ==========================================================
def get_chat_sessions(user_id, search_term=None):

    conn = get_connection()
    cur = conn.cursor()

    try:

        if search_term:

            cur.execute("""
                SELECT DISTINCT
                    session_id,
                    COALESCE(chat_title, message) AS title,
                    created_at
                FROM chat_history
                WHERE user_id = %s
                  AND is_hidden = FALSE
                  AND LOWER(message) LIKE LOWER(%s)
                ORDER BY created_at DESC
            """, (
                user_id,
                f"%{search_term}%"
            ))

        else:

            cur.execute("""
                SELECT
                    session_id,
                    COALESCE(chat_title, message) AS title,
                    created_at
                FROM (
                    SELECT
                        session_id,
                        message,
                        chat_title,
                        created_at,
                        ROW_NUMBER() OVER (
                            PARTITION BY session_id
                            ORDER BY created_at ASC
                        ) AS row_num
                    FROM chat_history
                    WHERE user_id = %s
                      AND role = 'user'
                      AND is_hidden = FALSE
                ) first_user_msg
                WHERE row_num = 1
                ORDER BY created_at DESC
            """, (user_id,))

        sessions = cur.fetchall()

        return sessions

    except Exception as e:

        print("Error fetching chat sessions:", e)
        return []

    finally:

        cur.close()
        conn.close()


# ==========================================================
# LOAD FULL CHAT CONVERSATION
# ==========================================================
def load_chat(session_id):

    conn = get_connection()
    cur = conn.cursor()

    try:

        cur.execute("""
            SELECT
                role,
                message
            FROM chat_history
            WHERE session_id = %s
            ORDER BY created_at ASC
        """, (session_id,))

        messages = cur.fetchall()

        return messages

    except Exception as e:

        print("Error loading chat:", e)
        return []

    finally:

        cur.close()
        conn.close()


# ==========================================================
# HIDE CHAT
# ==========================================================
def hide_chat(session_id):

    conn = get_connection()
    cur = conn.cursor()

    try:

        cur.execute("""
            UPDATE chat_history
            SET is_hidden = TRUE
            WHERE session_id = %s
        """, (session_id,))

        conn.commit()

    except Exception as e:

        print("Error hiding chat:", e)

    finally:

        cur.close()
        conn.close()