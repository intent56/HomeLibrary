from flask import session

LAST_BOOK_KEY = 'last_book_changes'


def init_book_changes_session(book_id, entity_key):
    """Инициализирует сессию изменений для книги, сбрасывая чужие.

    Возвращает (changes_dict, session_key).
    """
    last_book_id = session.get(LAST_BOOK_KEY)
    if last_book_id is not None and last_book_id != book_id:
        # пользователь переключился на другую книгу — чистим старые изменения
        for key in list(session.keys()):
            if key.startswith('book_') and key.endswith('_changes'):
                session.pop(key, None)

    session[LAST_BOOK_KEY] = book_id
    session_key = f'book_{book_id}_{entity_key}_changes'
    if session_key not in session:
        session[session_key] = {'added': [], 'removed': []}

    return session[session_key], session_key


def get_session_changes(book_id, entity_key):
    """Читает сессию изменений без сброса (для add/remove/save/cancel)."""
    session_key = f'book_{book_id}_{entity_key}_changes'
    if session_key not in session:
        session[session_key] = {'added': [], 'removed': []}
    return session[session_key], session_key


def clear_session_changes(book_id, entity_key):
    """Очищает сессию изменений (для save/cancel)."""
    session_key = f'book_{book_id}_{entity_key}_changes'
    session.pop(session_key, None)
    session.modified = True