from sqlalchemy.exc import SQLAlchemyError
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
from app.models.main import Book, Interpreter, Language, book_interpreters
from app.main.forms import FormInterpreter
from app.interpreters import bp
from app.utils.session_changes import (
    init_book_changes_session,
    add_to_session,
    remove_from_session,
    apply_session_changes,
    clear_session_changes,
    get_session_changes,
)
from config import Config

#interpreter_list
#add_interpreter
#edit_interpreter
#delete_interpreter
#select_interpreters
#search_interpreters
#add_interpreter_to_book_session
#remove_interpreter_from_book_session
#save_interpreters_changes
#cancel_interpreters_changes
#interpreter_card
#interpreter_view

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


@bp.route('/interpreters')
def interpreter_list():
    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '').strip()

    total_interpreters = Interpreter.query.count()

    query = Interpreter.query

    if search:
        search_pattern = f'%{search}%'
        query = query.filter(Interpreter.lastname.ilike(search_pattern))

    query = query.order_by(Interpreter.fio)

    pagination = query.paginate(
        page=page,
        per_page=Config.ITEMS_PER_PAGE_INTERPRETER,
        error_out=False
    )

    context = dict(
        interpreters=pagination.items,
        pagination=pagination,
        total_interpreters=total_interpreters,
        search=search,
    )

    if request.headers.get('HX-Request'):
        return render_template('interpreters/partials/interpreter_grid.html', **context)

    return render_template('interpreters/interpreter_list.html', **context)

@bp.route('/interpreter/add', methods=['GET', 'POST'])
def add_interpreter():
    form = FormInterpreter()

    if form.validate_on_submit():
        try:
            interpreter = Interpreter()
            form.photo.data = None
            form.populate_obj(interpreter)
            
            interpreter.fio = _build_fio(
            interpreter.lastname,
            interpreter.firstname,
            interpreter.secondname,
            )

            if 'photo' in request.files:
                file = request.files['photo']
                if file and file.filename:
                    interpreter.photo = file.read()

            language_ids = request.form.getlist('language_ids')
            if language_ids:
                languages = Language.query.filter(
                    Language.id.in_(language_ids)).all()
                interpreter.lang_interpreters.extend(languages)

            db.session.add(interpreter)
            db.session.commit()

            flash('Переводчик успешно добавлен!', 'success')
            book_id = request.form.get('book_id', type=int) \
                      or request.args.get('book_id', type=int)
            if book_id:
                book = Book.query.get(book_id)
                if book:
                    return redirect(url_for(
                        'interpreters.select_interpreters', book_id=book_id))

            return redirect(url_for('interpreters.interpreter_list'))
        except SQLAlchemyError as e:
            db.session.rollback()
            flash(_log_and_flash_error('Добавление переводчика', e), 'danger')
        except Exception as e:
            db.session.rollback()
            flash(_log_and_flash_error('Неожиданная ошибка', e), 'danger')

    languages = Language.query.order_by(Language.name).all()
    return render_template('interpreters/add_interpreter.html', form=form,
                           book_id=request.form.get('book_id', type=int)
                                   or request.args.get('book_id', 0),
                           languages=languages)

@bp.route('/interpreter/<int:interpreter_id>/edit', methods=['GET', 'POST'])
def edit_interpreter(interpreter_id):
    interpreter = Interpreter.query.get_or_404(interpreter_id)
    form = FormInterpreter(obj=interpreter)

    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '')
    return_page = request.args.get('return_page', 1, type=int)
    return_search = request.args.get('return_search', '')

    books_query = Book.query.join(book_interpreters).filter(
        book_interpreters.c.id_interpreter == interpreter_id).order_by(Book.name.asc())
    pagination = books_query.paginate(
        page=page,
        per_page=Config.ITEMS_PER_PAGE_BOOK,
        error_out=False
    )

    all_languages = Language.query.order_by(Language.name).all()

    if request.method == 'GET':
        selected_language_ids = {l.id for l in interpreter.lang_interpreters}
    else:
        selected_language_ids = set(
            request.form.getlist('language_ids', type=int)
        )

    if form.validate_on_submit():
        try:
            current_photo = interpreter.photo
            form.photo.data = None
            form.populate_obj(interpreter)

            interpreter.fio = (
                f"{interpreter.lastname} "
                f"{interpreter.firstname or ''} "
                f"{interpreter.secondname or ''}"
            ).strip()

            new_file = request.files.get('photo')
            if new_file and new_file.filename:
                interpreter.photo = new_file.read()
            else:
                interpreter.photo = current_photo

            new_language_ids = set(
                request.form.getlist('language_ids', type=int)
            )
            current_language_ids = {
                l.id for l in interpreter.lang_interpreters}

            for lang in list(interpreter.lang_interpreters):
                if lang.id not in new_language_ids:
                    interpreter.lang_interpreters.remove(lang)

            ids_to_add = new_language_ids - current_language_ids
            if ids_to_add:
                languages = Language.query.filter(
                    Language.id.in_(ids_to_add)).all()
                interpreter.lang_interpreters.extend(languages)

            db.session.commit()
            flash('Переводчик успешно обновлен!', 'success')
            return redirect(url_for('interpreters.interpreter_list',
                                    page=return_page,
                                    search=return_search))
        
        except SQLAlchemyError as e:
            db.session.rollback()
            flash(_log_and_flash_error('Обновление переводчика', e), 'danger')
        except Exception as e:
            db.session.rollback()
            flash(_log_and_flash_error('Неожиданная ошибка', e), 'danger')

    return render_template('interpreters/edit_interpreter.html',
                           form=form,
                           interpreter=interpreter,
                           books=pagination.items,
                           pagination=pagination,
                           all_languages=all_languages,
                           selected_language_ids=selected_language_ids,
                           page=page,
                           search=search,
                           return_page=return_page,
                           return_search=return_search)

@bp.route('/interpreter/<int:interpreter_id>/delete', methods=['POST'])
def delete_interpreter(interpreter_id):
    interpreter = Interpreter.query.get_or_404(interpreter_id)
    try:
        db.session.delete(interpreter)
        db.session.commit()
        flash('Переводчик успешно удален!', 'success')

    except SQLAlchemyError as e:
        db.session.rollback()
        flash(_log_and_flash_error('Удаление переводчика', e), 'danger')

    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '')
    return redirect(url_for('interpreters.interpreter_list',
                            page=page, search=search))

@bp.route('/book/<int:book_id>/interpreters', methods=['GET'])
def select_interpreters(book_id):
    """Страница выбора переводчиков для книги."""
    book = Book.query.get_or_404(book_id)

    original_interpreters = book.interpreter_books
    original_interpreter_ids = [i.id for i in original_interpreters]

    changes, session_key = init_book_changes_session(book_id, 'interpreters')
    added_ids = changes.get('added', [])
    removed_ids = changes.get('removed', [])

    final_interpreters = []
    for interpreter in original_interpreters:
        if interpreter.id not in removed_ids:
            final_interpreters.append(interpreter)

    for interpreter_id in added_ids:
        if interpreter_id not in original_interpreter_ids:
            interpreter = Interpreter.query.get(interpreter_id)
            if interpreter and interpreter.id not in removed_ids:
                final_interpreters.append(interpreter)

    has_changes = bool(added_ids) or bool(removed_ids)

    return render_template('interpreters/select_interpreters.html',
                           book=book,
                           selected_interpreters=final_interpreters,
                           original_interpreter_ids=original_interpreter_ids,
                           pending_added=added_ids,
                           pending_removed=removed_ids,
                           has_changes=has_changes)

@bp.route('/search/interpreters')
def search_interpreters():
    query = request.args.get('q', '').strip()
    book_id = request.args.get('book_id', 0, type=int)

    if len(query) < 2:
        return render_template('interpreters/search_interpreters.html',
                               interpreters=[], book_id=book_id)

    q = Interpreter.query.filter(
        Interpreter.lastname.ilike(f'%{query}%'))

    if book_id:
        book = Book.query.get(book_id)
        if book:
            existing_ids = {i.id for i in book.interpreter_books}
            changes, _ = get_session_changes(book_id, 'interpreters')
            existing_ids |= set(changes.get('added', []))
            existing_ids -= set(changes.get('removed', []))

            if existing_ids:
                q = q.filter(~Interpreter.id.in_(existing_ids))

    interpreters = q.limit(10).all()

    if request.headers.get('HX-Request'):
        return render_template('interpreters/search_interpreters.html',
                               interpreters=interpreters, book_id=book_id)
    else:
        return jsonify([{
            'id': i.id,
            'fio': i.fio,
            'lastname': i.lastname,
            'firstname': i.firstname or ''
        } for i in interpreters])


@bp.route('/book/<int:book_id>/interpreters/add', methods=['POST'])
def add_interpreter_to_book_session(book_id):
    """Добавляет переводчика во временный список сессии."""
    book = Book.query.get_or_404(book_id)
    interpreter_id = request.form.get('interpreter_id', type=int)

    result, status = add_to_session(
        book_id, 'interpreters', interpreter_id,
        model=Interpreter, link_table=book_interpreters,
        fk_book='id_book', fk_entity='id_interpreter',
        warning_message='Переводчик уже добавлен к книге',
        error_no_id='Не указан переводчик',
        error_not_found='Переводчик не найден',
    )
    if status == 200 and result.get('success'):
        result['interpreter_id'] = interpreter_id
    return jsonify(result), status

@bp.route('/book/<int:book_id>/interpreters/remove/<int:interpreter_id>', methods=['POST'])
def remove_interpreter_from_book_session(book_id, interpreter_id):
    """Удаляет переводчика из временного списка сессии."""
    book = Book.query.get_or_404(book_id)
    return jsonify(remove_from_session(book_id, 'interpreters', interpreter_id))

@bp.route('/book/<int:book_id>/interpreters/save', methods=['POST'])
def save_interpreters_changes(book_id):
    """Сохраняет все изменения переводчиков в БД."""
    book = Book.query.get_or_404(book_id)

    try:
        ok = apply_session_changes(
            book_id, 'interpreters',
            book=book, model=Interpreter, relation_attr='interpreter_books',
            link_table=book_interpreters,
            fk_book='id_book', fk_entity='id_interpreter',
        )
        if ok:
            flash('Изменения переводчиков успешно сохранены!', 'success')
        else:
            flash('Нет изменений для сохранения', 'info')

    except SQLAlchemyError as e:
        flash(_log_and_flash_error('Сохранение изменений переводчика', e), 'danger')

    return redirect(url_for('main.book_detail', book_id=book_id))

@bp.route('/book/<int:book_id>/interpreters/cancel', methods=['POST'])
def cancel_interpreters_changes(book_id):
    """Отменяет все изменения переводчиков."""
    clear_session_changes(book_id, 'interpreters')
    flash('Изменения переводчиков отменены', 'info')
    return redirect(url_for('main.book_detail', book_id=book_id))

@bp.route('/interpreter/<int:interpreter_id>/card')
def interpreter_card(interpreter_id):
    interpreter = Interpreter.query.get_or_404(interpreter_id)
    page = request.args.get('page', 1, type=int)

    search = request.args.get('search', '')
    return_page = request.args.get('return_page', 1, type=int)
    return_search = request.args.get('return_search', '')

    books_query = Book.query.join(book_interpreters).filter(
        book_interpreters.c.id_interpreter == interpreter_id).order_by(Book.name.asc())
    pagination = books_query.paginate(
        page=page,
        per_page=Config.ITEMS_PER_PAGE_BOOK,
        error_out=False
    )

    return render_template('interpreters/interpreter_card.html',
                           interpreter=interpreter,
                           books=pagination.items,
                           pagination=pagination,
                           page=page,
                           search=search,
                           return_page=return_page,
                           return_search=return_search)

@bp.route('/interpreter/<int:interpreter_id>/view')
def interpreter_view(interpreter_id):
    interpreter = Interpreter.query.get_or_404(interpreter_id)
    books_page = request.args.get('books_page', 1, type=int)
    book_id = request.args.get('book_id', type=int)

    return_to = request.args.get('return_to')
    search = request.args.get('search', '')
    author_search = request.args.get('author_search', '')
    interpreter_search = request.args.get('interpreter_search', '')
    genre_search = request.args.get('genre_search', '')
    return_page = request.args.get('return_page', 1, type=int)

    books_query = Book.query.join(book_interpreters).filter(
        book_interpreters.c.id_interpreter == interpreter_id).order_by(Book.name.asc())
    pagination = books_query.paginate(
        page=books_page,
        per_page=Config.ITEMS_PER_PAGE_BOOK,
        error_out=False
    )

    return render_template('interpreters/interpreter_card_view.html',
                           interpreter=interpreter,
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