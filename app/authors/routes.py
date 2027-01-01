from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import selectinload
from flask import (
    render_template,
    url_for,
    request,
    redirect,
    flash,
    jsonify,
    session,
)
from app.extensions import db
from app.utils.errors import (_log_and_flash_error,)
from app.models.main import Book, Author, book_authors
from app.main.forms import FormAuthor
from app.authors import bp
from app.utils.session_changes import (
    init_book_changes_session,
    add_to_session,
    remove_from_session,
    apply_session_changes,
    clear_session_changes,
    get_session_changes,
)
from config import Config

#author_list
#add_author
#edit_author
#delete_author
#select_authors
#search_authors
#add_author_to_book_session
#remove_author_from_book_session
#save_authors_changes
#cancel_authors_changes
#author_card
#author_view

def _build_fio(lastname: str, firstname: str, secondname: str) -> str:
    """Формирует ФИО из компонентов, нормализуя пробелы.

    - Обрезает ведущие/замыкающие пробелы у каждого компонента.
    - Отбрасывает пустые компоненты (None, "", "   ").
    - Соединяет через один пробел.
    - Нормализует внутренние пробелы (несколько → один).

    Примеры:
        _build_fio("Толстой", "", "Николаевич") -> "Толстой Николаевич"
        _build_fio("Толстой", "Лев", "") -> "Толстой Лев"
        _build_fio("  Толстой  ", " Лев ", "") -> "Толстой Лев"
        _build_fio("Толстой", "Лев", "Николаевич") -> "Толстой Лев Николаевич"
        _build_fio("", "", "") -> ""
    """
    parts = []
    for part in (lastname, firstname, secondname):
        if not part:
            continue
        # Нормализуем внутренние пробелы: split() без аргументов
        # разбивает по любым пробельным символам и отбрасывает пустые.
        normalized = " ".join(part.split())
        if normalized:
            parts.append(normalized)
    return " ".join(parts)


def _extract_photo_from_request(default=None):
    """Возвращает bytes из request.files['photo'] или default.

    Если файл не выбран (filename пуст) — возвращает default.
    """
    file = request.files.get('photo')
    if file and file.filename:
        return file.read()
    return default


@bp.route('/authors')
def author_list():
    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '').strip()

    total_authors = Author.query.count()

    query = Author.query.options(
        selectinload(Author.book_authors)
    )

    if search:
        search_pattern = f'%{search}%'
        query = query.filter(
            Author.lastname.ilike(search_pattern)
        )

    query = query.order_by(Author.fio)

    pagination = query.paginate(
        page=page,
        per_page=Config.ITEMS_PER_PAGE_AUTHOR,
        error_out=False
    )

    context = dict(
        authors=pagination.items,
        pagination=pagination,
        total_authors=total_authors,
        search=search,
    )

    if request.headers.get('HX-Request'):
        return render_template('authors/partials/author_grid.html', **context)

    return render_template('authors/author_list.html', **context)


@bp.route('/author/add', methods=['GET', 'POST'])
def add_author():
    form = FormAuthor()

    # book_id: из формы (POST) или из args (GET).
    # Явная проверка is not None — не трактуем 0 как falsy.
    book_id = request.form.get('book_id', type=int)
    if book_id is None:
        raw_book_id = request.args.get('book_id')
        if raw_book_id is not None:
            try:
                book_id = int(raw_book_id)
            except (TypeError, ValueError):
                flash('Некорректный идентификатор книги', 'warning')
                book_id = None
            else:
                book_id = None
    # Валидация: положительный целый или None.
    if book_id is not None and book_id <= 0:
        book_id = None

    if form.validate_on_submit():
        try:
            author = Author()
            author.lastname = form.lastname.data
            author.firstname = form.firstname.data
            author.secondname = form.secondname.data
            author.ref_author = form.ref_author.data
            author.comment = form.comment.data
            author.photo = _extract_photo_from_request(default=None)
            author.fio = _build_fio(
                author.lastname,
                author.firstname,
                author.secondname,
            )

            db.session.add(author)
            db.session.commit()

            flash('Автор успешно добавлен!', 'success')

            if book_id:
                book = db.session.get(Book, book_id)
                if book:
                    return redirect(url_for(
                        'authors.select_authors', book_id=book_id))
            return redirect(url_for('authors.author_list'))
        except SQLAlchemyError as e:
            db.session.rollback()
            flash(_log_and_flash_error('добавлении автора', e), 'danger')
        except Exception as e:
            db.session.rollback()
            flash(_log_and_flash_error('добавлении автора', e), 'danger')

    return render_template('authors/add_author.html',
                           form=form,
                           book_id=book_id if book_id is not None else 0)


@bp.route('/author/<int:author_id>/edit', methods=['GET', 'POST'])
def edit_author(author_id):
    author = Author.query.get_or_404(author_id)
    form = FormAuthor(obj=author)

    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '')
    return_page = request.args.get('return_page', 1, type=int)
    return_search = request.args.get('return_search', '')

    books_query = (
        Book.query
        .join(book_authors)
        .filter(book_authors.c.id_author == author_id)
        .options(selectinload(Book.publisher_books))
        .order_by(Book.name.asc())
    )

    pagination = books_query.paginate(
        page=page,
        per_page=Config.ITEMS_PER_PAGE_BOOK,
        error_out=False
    )

    if form.validate_on_submit():
        try:
            current_photo = author.photo
            author.lastname = form.lastname.data
            author.firstname = form.firstname.data
            author.secondname = form.secondname.data
            author.ref_author = form.ref_author.data
            author.comment = form.comment.data
            author.photo = _extract_photo_from_request(default=current_photo)
            author.fio = _build_fio(
                author.lastname,
                author.firstname,
                author.secondname,
            )
            
            db.session.commit()
            flash('Автор успешно обновлен!', 'success')
            return redirect(url_for('authors.author_list',
                                    page=return_page,
                                    search=return_search))

        except SQLAlchemyError as e:
            db.session.rollback()
            flash(_log_and_flash_error('Обновление автора', e), 'danger')
        except Exception as e:
            db.session.rollback()
            flash(_log_and_flash_error('Обновление автора', e), 'danger')

    return render_template('authors/edit_author.html',
                           form=form,
                           author=author,
                           books=pagination.items,
                           pagination=pagination,
                           page=page,
                           search=search,
                           return_page=return_page,
                           return_search=return_search)


from sqlalchemy.exc import IntegrityError

@bp.route('/author/<int:author_id>/delete', methods=['POST'])
def delete_author(author_id):
    author = Author.query.get_or_404(author_id)
    try:
        db.session.delete(author)
        db.session.commit()
        flash('Автор успешно удален!', 'success')

    except IntegrityError:
        db.session.rollback()
        # Специфичное сообщение — но БЕЗ str(e)
        flash(
            'Нельзя удалить автора: у него есть связанные книги. '
            'Сначала отвяжите книги или удалите их.',
            'danger',
        )
    except SQLAlchemyError as e:
        db.session.rollback()
        flash(_log_and_flash_error('Удаление автора', e), 'danger')
    except Exception as e:
        db.session.rollback()
        flash(_log_and_flash_error('Удаление автора', e), 'danger')
        

@bp.route('/search/authors')
def search_authors():
    query = request.args.get('q', '').strip()
    book_id = request.args.get('book_id', 0, type=int)

    if len(query) < 2:
        return render_template('authors/search_authors.html',
                               authors=[],
                               book_id=book_id)

    q = Author.query.filter(Author.lastname.ilike(f'%{query}%'))

    if book_id:
        book = Book.query.get(book_id)
        if book:
            # уже в БД
            existing_ids = {a.id for a in book.author_books}
            # + то, что пользователь добавил в сессии (ещё не сохранено)
            changes, _ = get_session_changes(book_id, 'authors')
            existing_ids |= set(changes.get('added', []))
            existing_ids -= set(changes.get('removed', []))

            if existing_ids:
                q = q.filter(~Author.id.in_(existing_ids))

    authors = q.limit(10).all()

    if request.headers.get('HX-Request'):
        return render_template('authors/search_authors.html',
                               authors=authors,
                               book_id=book_id)
    else:
        return jsonify([{
            'id': a.id,
            'fio': a.fio,
            'lastname': a.lastname,
            'firstname': a.firstname or ''
        } for a in authors])
    

@bp.route('/book/<int:book_id>/authors', methods=['GET'])
def select_authors(book_id):
    book = Book.query.get_or_404(book_id)

    original_authors = list(book.author_books)
    original_author_ids = [a.id for a in original_authors]
    original_author_id_set = set(original_author_ids)

    changes, session_key = init_book_changes_session(book_id, 'authors')
    # .get — defensive: если структура сессии изменится
    added_ids = changes.get('added', [])
    removed_ids = changes.get('removed', [])

    # Инвариант added ∩ removed = ∅ обеспечивается session_changes.py
    # (add_to_session/remove_from_session переносят id между списками).
    # Нормализация не нужна.

    final_authors = [a for a in original_authors if a.id not in removed_ids]

    # Авторы, добавленные в сессии и ещё не присутствующие в original
    ids_to_add = [aid for aid in added_ids if aid not in original_author_id_set]
    if ids_to_add:
        extra_authors = Author.query.filter(Author.id.in_(ids_to_add)).all()
        final_authors.extend(extra_authors)

    # has_changes — по фактической разнице (устойчиво к любым инвариантам)
    final_author_id_set = {a.id for a in final_authors}
    has_changes = final_author_id_set != original_author_id_set

    return render_template('authors/select_authors.html',
                           book=book,
                           selected_authors=final_authors,
                           original_author_ids=original_author_ids,
                           pending_added=list(added_ids),
                           pending_removed=list(removed_ids),
                           has_changes=has_changes)


@bp.route('/book/<int:book_id>/authors/add', methods=['POST'])
def add_author_to_book_session(book_id):
    """Добавляет автора во временный список сессии"""
    book = Book.query.get_or_404(book_id)
    author_id = request.form.get('author_id', type=int)

    result, status = add_to_session(
        book_id, 'authors', author_id,
        model=Author, link_table=book_authors,
        fk_book='id_book', fk_entity='id_author',
        warning_message='Автор уже добавлен к книге',
        error_no_id='Не указан автор',
        error_not_found='Автор не найден',
    )
    if status == 200 and result.get('success'):
        result['author_id'] = author_id
    return jsonify(result), status


@bp.route('/book/<int:book_id>/authors/remove/<int:author_id>', methods=['POST'])
def remove_author_from_book_session(book_id, author_id):
    """Удаляет автора из временного списка сессии"""
    book = Book.query.get_or_404(book_id)
    return jsonify(remove_from_session(book_id, 'authors', author_id))


@bp.route('/book/<int:book_id>/authors/save', methods=['POST'])
def save_authors_changes(book_id):
    """Сохраняет все изменения в БД"""
    book = Book.query.get_or_404(book_id)

    try:
        ok = apply_session_changes(
            book_id, 'authors',
            book=book, model=Author, relation_attr='author_books',
            link_table=book_authors,
            fk_book='id_book', fk_entity='id_author',
        )
        if ok:
            flash('Изменения успешно сохранены!', 'success')
        else:
            flash('Нет изменений для сохранения', 'info')

    except SQLAlchemyError as e:
        db.session.rollback()  # ← добавил rollback (см. ниже)
        flash(_log_and_flash_error('Сохранение изменений автора', e), 'danger')
    except Exception as e:
        db.session.rollback()
        flash(_log_and_flash_error('Сохранение изменений автора', e), 'danger')

    return redirect(url_for('main.book_detail', book_id=book_id))


@bp.route('/book/<int:book_id>/authors/cancel', methods=['POST'])
def cancel_authors_changes(book_id):
    """Отменяет все изменения"""
    clear_session_changes(book_id, 'authors')
    flash('Изменения отменены', 'info')
    return redirect(url_for('main.book_detail', book_id=book_id))


@bp.route('/author/<int:author_id>/card')
def author_card(author_id):
    author = (
        Author.query
        .options(selectinload(Author.book_authors))
        .get_or_404(author_id)
    )
    page = request.args.get('page', 1, type=int)

    search = request.args.get('search', '')
    return_page = request.args.get('return_page', 1, type=int)
    return_search = request.args.get('return_search', '')

    books_query = (
        Book.query
        .join(book_authors)
        .filter(book_authors.c.id_author == author_id)
        .options(selectinload(Book.publisher_books))
        .order_by(Book.name.asc())
    )
    pagination = books_query.paginate(
        page=page,
        per_page=Config.ITEMS_PER_PAGE_BOOK,
        error_out=False
    )

    return render_template('authors/author_card.html',
                           author=author,
                           books=pagination.items,
                           pagination=pagination,
                           page=page,
                           search=search,
                           return_page=return_page,
                           return_search=return_search)


@bp.route('/author/<int:author_id>/view')
def author_view(author_id):
    author = (
        Author.query
        .options(selectinload(Author.book_authors))
        .get_or_404(author_id)
    )
    books_page = request.args.get('books_page', 1, type=int)
    book_id = request.args.get('book_id', type=int)
    return_to = request.args.get('return_to')
    search = request.args.get('search', '')
    author_search = request.args.get('author_search', '')
    interpreter_search = request.args.get('interpreter_search', '')
    genre_search = request.args.get('genre_search', '')
    return_page = request.args.get('return_page', 1, type=int)

    books_query = (
        Book.query
        .join(book_authors)
        .filter(book_authors.c.id_author == author_id)
        .options(selectinload(Book.publisher_books))
        .order_by(Book.name.asc())
    )
    pagination = books_query.paginate(
        page=books_page,
        per_page=Config.ITEMS_PER_PAGE_BOOK,
        error_out=False
    )

    return render_template('authors/author_card_view.html',
                           author=author,
                           books=pagination.items,
                           pagination=pagination,
                           book_id=book_id,
                           return_to=return_to,
                           books_page=books_page,
                           search=search,
                           author_search=author_search,
                           interpreter_search=interpreter_search,
                           genre_search=genre_search,
                           return_page=return_page)