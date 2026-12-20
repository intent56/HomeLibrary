from app.errors import bp
from app.extensions import db
from flask import render_template, current_app


@bp.app_errorhandler(404)
def handle_404(err):
    return render_template("errors/404.html"), 404


@bp.app_errorhandler(405)
def handle_405(err):
    return render_template("errors/405.html"), 405


@bp.app_errorhandler(500)
def handle_500(err):
    db.session.rollback()
    try:
        current_app.logger.exception("Необработанная ошибка: %s", err)
    except Exception:
        pass
    return render_template("errors/500.html"), 500