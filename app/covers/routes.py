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
from app.models.main import Book, Cover
from app.main.forms import FormCover
from app.covers import bp
from config import Config

#cover_list
#add_cover
#edit_cover
#delete_cover
#cover_card
#cover_view

@bp.route('/covers')
def cover_list():
    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '').strip()

    total_covers = Cover.query.count()
    total_books_with_covers = db.session.query(Book.id).filter(
        Book.id_cover.isnot(None)
    ).count()

    query = Cover.query
    if search:
        search_pattern = f'%{search}%'
        query = query.filter(
            or_(
                Cover.name.ilike(search_pattern),
                Cover.code.ilike(search_pattern)
            )
        )
    query = query.order_by(Cover.name)

    pagination = query.paginate(
        page=page,
        per_page=Config.ITEMS_PER_PAGE_COVER,
        error_out=False
    )

    context = dict(
        covers=pagination.items,
        pagination=pagination,
        total_covers=total_covers,
        total_books_with_covers=total_books_with_covers,
        search=search,
    )

    if request.headers.get('HX-Request'):
        return render_template('covers/partials/cover_grid.html', **context)

    return render_template('covers/cover_list.html', **context)


@bp.route('/cover/add', methods=['GET', 'POST'])
def add_cover():
    form = FormCover()

    if form.validate_on_submit():
        try:
            cover = Cover()
            form.populate_obj(cover)

            existing = Cover.query.filter_by(code=cover.code).first()
            if existing:
                flash(f'Код "{cover.code}" уже существует!', 'danger')
                return render_template('covers/add_cover.html', form=form)

            db.session.add(cover)
            db.session.commit()
            flash('Тип переплета успешно добавлен!', 'success')
            return redirect(url_for('covers.cover_list'))
        
        except SQLAlchemyError as e:
            db.session.rollback()
            flash(_log_and_flash_error('Добавление типа переплета', e), 'danger')

    return render_template('covers/add_cover.html', form=form)


@bp.route('/cover/<int:cover_id>/edit', methods=['GET', 'POST'])
def edit_cover(cover_id):
    cover = Cover.query.get_or_404(cover_id)
    form = FormCover(obj=cover)

    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '')
    return_page = request.args.get('return_page', 1, type=int)
    return_search = request.args.get('return_search', '')

    books_query = Book.query.filter(
        Book.id_cover == cover_id).order_by(Book.name.asc())
    pagination = books_query.paginate(
        page=page,
        per_page=Config.ITEMS_PER_PAGE_BOOK,
        error_out=False
    )

    if form.validate_on_submit():
        try:
            form.populate_obj(cover)

            existing = Cover.query.filter(
                Cover.code == cover.code, Cover.id != cover.id).first()
            if existing:
                flash(
                    f'Код "{cover.code}" уже используется другим переплетом!', 'danger')
                return render_template('covers/edit_cover.html',
                                       form=form,
                                       cover=cover,
                                       books=pagination.items,
                                       pagination=pagination,
                                       page=page,
                                       search=search,
                                       return_page=return_page,
                                       return_search=return_search)

            db.session.commit()
            flash('Тип переплета успешно обновлен!', 'success')
            return redirect(url_for('covers.cover_list',
                                    page=return_page,
                                    search=return_search))
        
        except SQLAlchemyError as e:
            db.session.rollback()
            flash(_log_and_flash_error('Обновление типа переплета', e), 'danger')

    return render_template('covers/edit_cover.html',
                           form=form,
                           cover=cover,
                           books=pagination.items,
                           pagination=pagination,
                           page=page,
                           search=search,
                           return_page=return_page,
                           return_search=return_search)


@bp.route('/cover/<int:cover_id>/delete', methods=['POST'])
def delete_cover(cover_id):
    cover = Cover.query.get_or_404(cover_id)
    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '')

    try:
        if cover.cvr_books:
            flash(
                f'Невозможно удалить тип переплета "{cover.name}", так как он используется в {len(cover.cvr_books)} книгах!', 'danger')
            return redirect(url_for('covers.cover_list', page=page, search=search))

        db.session.delete(cover)
        db.session.commit()
        flash('Тип переплета успешно удален!', 'success')

    except SQLAlchemyError as e:
        db.session.rollback()
        flash(_log_and_flash_error('Удаление типа переплета', e), 'danger')

    return redirect(url_for('covers.cover_list', page=page, search=search))


@bp.route('/cover/<int:cover_id>/card')
def cover_card(cover_id):
    cover = Cover.query.get_or_404(cover_id)

    page = request.args.get('page', 1, type=int)
    return_page = request.args.get('return_page', 1, type=int)

    books_query = Book.query.filter_by(
        id_cover=cover_id).order_by(Book.name.asc())
    pagination = books_query.paginate(
        page=page,
        per_page=Config.ITEMS_PER_PAGE_BOOK,
        error_out=False
    )

    return render_template('covers/cover_card.html',
                           cover=cover,
                           books=pagination.items,
                           pagination=pagination,
                           page=page,
                           return_page=return_page)


@bp.route('/cover/<int:cover_id>/view')
def cover_view(cover_id):
    cover = Cover.query.get_or_404(cover_id)

    page = request.args.get('page', 1, type=int)
    return_page = request.args.get('return_page', 1, type=int)

    books_query = Book.query.filter_by(
        id_cover=cover_id).order_by(Book.name.asc())
    pagination = books_query.paginate(
        page=page,
        per_page=Config.ITEMS_PER_PAGE_BOOK,
        error_out=False
    )

    return render_template('covers/cover_card_view.html',
                           cover=cover,
                           books=pagination.items,
                           pagination=pagination,
                           page=page,
                           return_page=return_page)