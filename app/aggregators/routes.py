from datetime import datetime
from sqlalchemy import or_
from sqlalchemy.exc import SQLAlchemyError
from flask import (
    render_template,
    url_for,
    request,
    redirect,
    flash,
    jsonify,
)
import urllib.parse
from app.utils.errors import (_log_and_flash_error,)
from app.extensions import db
from app.models.main import Aggregator
from app.main.forms import FormAggregator
from app.aggregators import bp
from config import Config

#aggregator_list
#add_aggregator
#edit_aggregator
#toggle_aggregator_htmx
#delete_aggregator_htmx
#delete_aggregator
#get_aggregators (API)
#go_alib (API)


@bp.route('/aggregators')
def aggregator_list():
    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '').strip()

    total_aggregators = Aggregator.query.count()

    query = Aggregator.query
    if search:
        search_pattern = f'%{search}%'
        query = query.filter(
            or_(
                Aggregator.name.ilike(search_pattern),
                Aggregator.code.ilike(search_pattern),
                Aggregator.url_template.ilike(search_pattern),
            )
        )
    query = query.order_by(Aggregator.name.asc())

    pagination = query.paginate(
        page=page,
        per_page=Config.ITEMS_PER_PAGE_AGGREGATOR,
        error_out=False
    )

    context = dict(
        aggregators=pagination.items,
        pagination=pagination,
        total_aggregators=total_aggregators,
        search=search,
    )

    if request.headers.get('HX-Request'):
        return render_template('aggregators/partials/aggregator_table.html', **context)

    return render_template('aggregators/aggregator_list.html', **context)


@bp.route('/aggregator/add', methods=['GET', 'POST'])
def add_aggregator():
    form = FormAggregator()
    if form.validate_on_submit():
        try:
            aggregator = Aggregator()
            form.populate_obj(aggregator)
            aggregator.created_at = datetime.now()
            db.session.add(aggregator)
            db.session.commit()
            flash('Агрегатор успешно добавлен!', 'success')
            return redirect(url_for('aggregators.aggregator_list'))
        
        except SQLAlchemyError as e:
            db.session.rollback()
            flash(_log_and_flash_error('Добавление агрегатора', e), 'danger')

    return render_template('aggregators/add_aggregator.html', form=form)


@bp.route('/aggregator/<int:aggregator_id>/edit', methods=['GET', 'POST'])
def edit_aggregator(aggregator_id):
    aggregator = Aggregator.query.get_or_404(aggregator_id)
    form = FormAggregator(obj=aggregator)

    return_page = request.args.get('return_page', 1, type=int)
    return_search = request.args.get('return_search', '')

    if form.validate_on_submit():
        try:
            form.populate_obj(aggregator)
            db.session.commit()
            flash('Агрегатор успешно обновлен!', 'success')
            return redirect(url_for('aggregators.aggregator_list',
                                    page=return_page,
                                    search=return_search))
        
        except SQLAlchemyError as e:
            db.session.rollback()
            flash(_log_and_flash_error('Обновление агрегатора', e), 'danger')

    return render_template('aggregators/edit_aggregator.html',
                           form=form,
                           aggregator=aggregator,
                           return_page=return_page,
                           return_search=return_search)


@bp.route('/aggregator/<int:aggregator_id>/toggle-htmx', methods=['POST'])
def toggle_aggregator_htmx(aggregator_id):
    """HTMX-версия переключения статуса"""
    aggregator = Aggregator.query.get_or_404(aggregator_id)
    try:
        aggregator.is_active = not aggregator.is_active
        db.session.commit()
        return render_template('aggregators/partials/aggregator_row.html', aggregator=aggregator)
    
    except SQLAlchemyError as e:
        db.session.rollback()
        return '<span class="badge status-badge">Ошибка</span>', 500
    

@bp.route('/aggregator/<int:aggregator_id>/delete-htmx', methods=['DELETE'])
def delete_aggregator_htmx(aggregator_id):
    """HTMX-версия удаления агрегатора"""
    aggregator = Aggregator.query.get_or_404(aggregator_id)
    try:
        db.session.delete(aggregator)
        db.session.commit()
        return '', 200
    
    except SQLAlchemyError as e:
        db.session.rollback()
        message = _log_and_flash_error('Удаление агрегатора', e)
    return (f'<div class="alert alert-danger">{message}</div>',  500, )


@bp.route('/aggregator/<int:aggregator_id>/delete', methods=['POST'])
def delete_aggregator(aggregator_id):
    """POST-удаление агрегатора (для общей модалки delete_modal.html)."""
    aggregator = Aggregator.query.get_or_404(aggregator_id)
    try:
        db.session.delete(aggregator)
        db.session.commit()
        flash(f'Агрегатор "{aggregator.name}" успешно удалён!', 'success')

    except SQLAlchemyError as e:
            db.session.rollback()
            flash(_log_and_flash_error('Удаление агрегатора', e), 'danger')

    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '')
    return redirect(url_for('aggregators.aggregator_list', page=page, search=search))


# ============================================================
# API
# ============================================================

@bp.route('/api/aggregators')
def get_aggregators():
    """API: получить список активных агрегаторов (JSON)."""
    aggregators = Aggregator.query.filter_by(is_active=True).order_by(Aggregator.name).all()
    return jsonify([{
        'id': a.id,
        'name': a.name,
        'code': a.code,
        'url_template': a.url_template,
        'icon': a.icon or 'bi-box-seam',
        'search_type': a.search_type or 'standard',
    } for a in aggregators])


@bp.route('/go/alib')
def go_alib():
    """Перенаправление на alib.ru с корректной кодировкой запроса (Windows-1251)."""
    query = request.args.get('q', '').strip()

    if not query:
        flash('Пожалуйста, введите запрос для поиска на Alib.ru.', 'warning')
        return redirect(url_for('main.book_list'))

    encoded_query = urllib.parse.quote(query, encoding='windows-1251')
    alib_url = f'https://www.alib.ru/find3.php4?tfind={encoded_query}'

    return redirect(alib_url)