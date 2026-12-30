import logging
import uuid

from flask import current_app
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

logger = logging.getLogger(__name__)


def _log_and_flash_error(action: str, exc: Exception) -> str:
    """Логирует исключение и возвращает безопасное сообщение для flash.

    Полная информация (traceback, SQL, параметры) уходит в лог.
    Пользователю — общее сообщение с коротким correlation id,
    по которому разработчик найдёт запись в логе.

    :param action: человекочитаемое описание действия, например
        «добавлении автора», «обновлении автора», «удалении автора»,
        «сохранении изменений».
    :param exc: пойманное исключение.
    :return: строка для flash (без деталей исключения).
    """
    correlation_id = uuid.uuid4().hex[:8]

    # Логируем полную информацию — traceback, SQL, параметры
    logger.error(
        "Ошибка при %s (correlation_id=%s): %s",
        action,
        correlation_id,
        exc,
        exc_info=True,
        extra={"correlation_id": correlation_id, "action": action},
    )

    # Специфичные сообщения для известных типов ошибок
    if isinstance(exc, IntegrityError):
        # IntegrityError — нарушение ограничений БД (UNIQUE, FK, NOT NULL).
        # str(exc) содержит имя таблицы/колонки — пользователю не показываем.
        return (
            "Не удалось сохранить изменения: нарушено ограничение целостности данных. "
            f"Если проблема повторяется, сообщите код: {correlation_id}"
        )

    if isinstance(exc, SQLAlchemyError):
        return (
            f"Ошибка базы данных при {action}. "
            f"Попробуйте ещё раз. Если проблема повторяется, сообщите код: {correlation_id}"
        )

    # Неожиданные ошибки — общее сообщение
    return (
        f"Неожиданная ошибка при {action}. "
        f"Если проблема повторяется, сообщите код: {correlation_id}"
    )