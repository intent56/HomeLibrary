from sqlalchemy import or_
from sqlalchemy.exc import SQLAlchemyError
from flask import (
    render_template,
    url_for,
    request,
    redirect,
    flash,
)
from app.extensions import db
from app.utils.errors import (_log_and_flash_error,)
from app.models.main import Book, Author, book_authors
from app.models.main import Book, Format
from app.main.forms import FormFormat
from app.formats import bp
from config import Config

#format_list
#add_format
#edit_format
#delete_format
#search_formats_ajax
#format_card
#format_view

@bp.route('/formats')
def format_list():
    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '').strip()

    total_formats = Format.query.count()

    query = Format.query
    if search:
        search_pattern = f'%{search}%'
        query = query.filter(
            or_(
                Format.format.ilike(search_pattern),
                Format.comment.ilike(search_pattern)
            )
        )
    query = query.order_by(Format.format)

    pagination = query.paginate(
        page=page,
        per_page=Config.ITEMS_PER_PAGE_FORMAT,
        error_out=False
    )

    total_books_with_formats = db.session.query(Book.id).filter(
        Book.id_format.isnot(None)
    ).count()

    context = dict(
        formats=pagination.items,
        pagination=pagination,
        total_formats=total_formats,
        total_books_with_formats=total_books_with_formats,
        search=search,
    )

    if request.headers.get('HX-Request'):
        return render_template('formats/partials/format_table.html', **context)

    return render_template('formats/format_list.html', **context)


@bp.route('/format/add', methods=['GET', 'POST'])
def add_format():
    form = FormFormat()

    if form.validate_on_submit():
        try:
            format = Format()
            form.populate_obj(format)
            db.session.add(format)
            db.session.commit()
            flash('Формат успешно добавлен!', 'success')
            return redirect(url_for('formats.format_list'))
        
        except SQLAlchemyError as e:
            db.session.rollback()
            flash(_log_and_flash_error('Добавление формата', e), 'danger')

    return render_template('formats/add_format.html', form=form)


@bp.route('/format/<int:format_id>/edit', methods=['GET', 'POST'])
def edit_format(format_id):
    format = Format.query.get_or_404(format_id)
    form = FormFormat(obj=format)

    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '')
    return_page = request.args.get('return_page', 1, type=int)
    return_search = request.args.get('return_search', '')

    books_query = Book.query.filter(
        Book.id_format == format_id).order_by(Book.name.asc())
    pagination = books_query.paginate(
        page=page,
        per_page=Config.ITEMS_PER_PAGE_BOOK,
        error_out=False
    )

    if form.validate_on_submit():
        try:
            form.populate_obj(format)
            db.session.commit()
            flash('Формат успешно обновлен!', 'success')
            return redirect(url_for('formats.format_list',
                                    page=return_page,
                                    search=return_search))
        
        except SQLAlchemyError as e:
            db.session.rollback()
            flash(_log_and_flash_error('Обновление формата', e), 'danger')

    return render_template('formats/edit_format.html',
                           form=form,
                           format=format,
                           books=pagination.items,
                           pagination=pagination,
                           page=page,
                           search=search,
                           return_page=return_page,
                           return_search=return_search)


@bp.route('/format/<int:format_id>/delete', methods=['POST'])
def delete_format(format_id):
    format = Format.query.get_or_404(format_id)
    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '')

    try:
        if format.fmt_books:
            flash(
                f'Невозможно удалить формат "{format.format}", так как он используется в {len(format.fmt_books)} книгах!', 'danger')
            return redirect(url_for('formats.format_list', page=page, search=search))

        db.session.delete(format)
        db.session.commit()
        flash('Формат успешно удален!', 'success')

    except SQLAlchemyError as e:
        db.session.rollback()
        flash(_log_and_flash_error('Удаление формата', e), 'danger')

    return redirect(url_for('formats.format_list', page=page, search=search))


@bp.route('/search/formats_ajax')
def search_formats_ajax():
    """Поиск форматов для HTMX и модальных окон (возвращает HTML)"""
    from markupsafe import escape

    query = request.args.get('q', '').strip()

    if len(query) < 1:
        return '<div class="form-text text-white-50">Введите формат для поиска.</div>'

    formats = Format.query.filter(
        Format.format.ilike(f'%{query}%')
    ).limit(10).all()

    if not formats:
        return '<div class="form-text text-white-50">Форматы не найдены.</div>'

    html = ''.join([
        f'<a href="#" class="list-group-item list-group-item-action" data-id="{fmt.id}" data-name="{escape(fmt.format)}">'
        f'<div class="d-flex w-100 justify-content-between">'
        f'<h6 class="mb-1">{escape(fmt.format)}</h6>'
        f'<small>{escape(fmt.height or "?")}x{escape(fmt.width or "?")} мм</small>'
        f'</div>'
        f'</a>'
        for fmt in formats
    ])
    return html


@bp.route('/format/<int:format_id>/card')
def format_card(format_id):
    format = Format.query.get_or_404(format_id)

    page = request.args.get('page', 1, type=int)
    return_page = request.args.get('return_page', 1, type=int)
    return_search = request.args.get('return_search', '')

    books_query = Book.query.filter_by(
        id_format=format_id).order_by(Book.name.asc())
    pagination = books_query.paginate(
        page=page,
        per_page=Config.ITEMS_PER_PAGE_BOOK,
        error_out=False
    )

    return render_template('formats/format_card.html',
                           format=format,
                           books=pagination.items,
                           pagination=pagination,
                           page=page,
                           return_page=return_page,
                           return_search=return_search)


@bp.route('/format/<int:format_id>/view')
def format_view(format_id):
    format_obj = Format.query.get_or_404(format_id)
    page = request.args.get('page', 1, type=int)
    return_page = request.args.get('return_page', 1, type=int)

    books_query = Book.query.filter_by(
        id_format=format_obj.id).order_by(Book.name.asc())
    pagination = books_query.paginate(
        page=page,
        per_page=Config.ITEMS_PER_PAGE_BOOK,
        error_out=False
    )

    return render_template('formats/format_card_view.html',
                           format=format_obj,
                           books=pagination.items,
                           pagination=pagination,
                           return_page=return_page)