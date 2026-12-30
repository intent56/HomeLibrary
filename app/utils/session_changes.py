"""Утилиты для работы с сессионными изменениями связей книга-сущность.

Сессионный механизм используется в blueprint'ах authors, interpreters,
publishers, genres: пользователь добавляет/удаляет сущности в рамках
редактирования книги, изменения копятся в session и применяются к БД
только по кнопке «Сохранить».

Ключ сессии: ``book_{book_id}_{entity_key}_changes``.
Значение: ``{'added': [id, ...], 'removed': [id, ...]}``.
"""

from flask import session
from app.extensions import db

# Ключ, хранящий id книги, с которой пользователь работал последней.
# Нужен, чтобы при переходе на другую книгу сбрасывать «зависшие»
# несохранённые изменения от предыдущей.
LAST_BOOK_KEY = 'last_book_changes'


def _session_key(book_id, entity_key):
    return f'book_{book_id}_{entity_key}_changes'


def _ensure_changes_structure(changes):
    """Гарантирует, что changes — dict с ключами 'added' и 'removed' (list).

    Если структура битая (не dict, отсутствуют ключи, значения не list) —
    пересоздаёт её. Возвращает нормализованный dict.

    Это защита от:
    - старых cookie после деплоя новой версии (другой формат);
    - ручного вмешательства в session;
    - ошибок сериализации.
    """
    if not isinstance(changes, dict):
        return {'added': [], 'removed': []}

    added = changes.get('added')
    removed = changes.get('removed')

    # Значения должны быть list (или iterable, приводимый к list).
    # set/tuple тоже допустимы — приводим к list для JSON-сериализации.
    if not isinstance(added, list):
        if isinstance(added, (set, tuple)):
            added = list(added)
        else:
            added = []
    if not isinstance(removed, list):
        if isinstance(removed, (set, tuple)):
            removed = list(removed)
        else:
            removed = []

    # Нормализуем id к int (на случай строк из старой версии)
    def _to_int_list(values):
        result = []
        for v in values:
            try:
                result.append(int(v))
            except (TypeError, ValueError):
                # Пропускаем некорректные значения
                continue
        return result

    return {
        'added': _to_int_list(added),
        'removed': _to_int_list(removed),
    }


def init_book_changes_session(book_id, entity_key):
    """Инициализирует сессию изменений для книги, сбрасывая чужие.

    Если пользователь ранее работал с другой книгой (LAST_BOOK_KEY
    указывает на другой id), все ``book_*_changes`` из сессии удаляются.
    Затем создаётся (если ещё нет) словарь изменений для текущей книги.

    Возвращает кортеж ``(changes_dict, session_key)``.
    """
    last_book_id = session.get(LAST_BOOK_KEY)
    if last_book_id is not None and last_book_id != book_id:
        for key in list(session.keys()):
            if key.startswith('book_') and key.endswith('_changes'):
                session.pop(key, None)

    session[LAST_BOOK_KEY] = book_id
    session_key = _session_key(book_id, entity_key)
    if session_key not in session:
        session[session_key] = {'added': [], 'removed': []}
    else:
        # Валидируем существующую структуру (защита от старых cookie,
        # ручного вмешательства, ошибок сериализации).
        normalized = _ensure_changes_structure(session[session_key])
        if normalized != session[session_key]:
            session[session_key] = normalized
            session.modified = True

    return session[session_key], session_key


def get_session_changes(book_id, entity_key):
    """Читает сессию изменений без сброса «чужих» книг.

    Используется в add/remove/save/cancel — там сброс не нужен, так как
    пользователь уже внутри процесса редактирования конкретной книги.

    Возвращает кортеж ``(changes_dict, session_key)``.
    """
    session_key = _session_key(book_id, entity_key)
    if session_key not in session:
        session[session_key] = {'added': [], 'removed': []}
    else:
        # Валидируем существующую структуру (защита от старых cookie,
        # ручного вмешательства, ошибок сериализации).
        normalized = _ensure_changes_structure(session[session_key])
        if normalized != session[session_key]:
            session[session_key] = normalized
            session.modified = True
            
    return session[session_key], session_key


def clear_session_changes(book_id, entity_key):
    """Очищает сессию изменений для книги (используется в save/cancel)."""
    session.pop(_session_key(book_id, entity_key), None)
    session.modified = True


# ---------------------------------------------------------------------------
# Обобщённые операции над сессией и БД
# ---------------------------------------------------------------------------

def add_to_session(book_id, entity_key, entity_id, *,
                   model, link_table, fk_book, fk_entity,
                   warning_message='Запись уже добавлена к книге',
                   error_no_id='Не указан идентификатор',
                   error_not_found='Запись не найдена'):
    """Добавляет entity_id во временный список ``added``.

    Если entity_id уже есть в ``removed`` — переносит его в ``added``
    (пользователь передумал удалять). Если запись уже существует в БД
    (таблица связи) — возвращает ``{'warning': ...}``.

    Возвращает кортеж ``(dict, status_code)`` для ``jsonify``:
    - ``({'error': ...}, 400)`` — не передан entity_id;
    - ``({'error': ...}, 404)`` — сущность не найдена;
    - ``({'warning': ...}, 200)`` — запись уже есть в БД;
    - ``({'success': True}, 200)`` — добавлено.
    """
    if not entity_id:
        return {'error': error_no_id}, 400

    entity = db.session.get(model, entity_id)
    if not entity:
        return {'error': error_not_found}, 404

    changes, _ = get_session_changes(book_id, entity_key)

    if entity_id in changes['removed']:
        changes['removed'].remove(entity_id)
    elif entity_id not in changes['added']:
        exists = db.session.query(link_table).filter_by(
            **{fk_book: book_id, fk_entity: entity_id}
        ).first() is not None

        if exists:
            return {'warning': warning_message}, 200

        changes['added'].append(entity_id)

    session.modified = True
    return {'success': True}, 200


def remove_from_session(book_id, entity_key, entity_id):
    """Удаляет entity_id из временного списка (или переносит в ``removed``)."""
    changes, _ = get_session_changes(book_id, entity_key)

    if entity_id in changes['added']:
        changes['added'].remove(entity_id)
    elif entity_id not in changes['removed']:
        changes['removed'].append(entity_id)

    session.modified = True
    return {'success': True}


def apply_session_changes(book_id, entity_key, *,
                          book, model, relation_attr, link_table,
                          fk_book, fk_entity):
    """Применяет накопленные в сессии изменения к БД.

    ``relation_attr`` — имя атрибута связи на ``Book`` (например, ``'author_books'``).
    Возвращает True при успехе, False при ошибке (с откатом).
    """
    session_key = _session_key(book_id, entity_key)

    if session_key not in session:
        return False

    changes = session[session_key]
    relation = getattr(book, relation_attr)

    try:
        for entity_id in changes['removed']:
            entity = model.query.get(entity_id)
            if entity and entity in relation:
                relation.remove(entity)

        for entity_id in changes['added']:
            exists = db.session.query(link_table).filter_by(
                **{fk_book: book_id, fk_entity: entity_id}
            ).first() is not None

            if not exists:
                entity = model.query.get(entity_id)
                if entity and entity not in relation:
                    relation.append(entity)

        db.session.commit()
        clear_session_changes(book_id, entity_key)
        return True
    except Exception:
        db.session.rollback()
        raise
