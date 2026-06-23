from vector_db.pgvector_db import get_connection

def save_chat(user_id, session_id, user_question, bot_answer,title=None):
    conn = get_connection()
    cur = conn.cursor()

    try:
        # Save user message
        cur.execute("""
            INSERT INTO chat_history (
                user_id,
                session_id,
                role,
                message,
                chat_title    
            )
            VALUES (%s, %s, %s, %s, %s)
        """, (user_id, session_id, "user", user_question,title))

        # Save bot message
        cur.execute("""
            INSERT INTO chat_history (
                user_id,
                session_id,
                role,
                message,
                chat_title    
            )
            VALUES (%s, %s, %s, %s, %s)
        """, (user_id, session_id, "assistant", bot_answer,None))

        conn.commit()

    except Exception as e:
        print("Error saving chat:", e)

    finally:
        cur.close()
        conn.close()