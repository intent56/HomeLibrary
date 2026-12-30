from datetime import datetime
from sqlalchemy.exc import SQLAlchemyError
from flask import (
    render_template,
    url_for,
    request,
    redirect,
    flash,
)
from app.extensions import db
from app.models.main import (
    Book,
    Author,
    Genre,
    Cover,
    Publisher,
    Format,
    Language,
    Interpreter,
    Source,
    Aggregator,
)
from app.utils.errors import (_log_and_flash_error,)
from app.main.forms import FormBook
from app.main import bp
from config import Config

@bp.route("/")
def init():
    return render_template("initial.html")


@bp.route('/index/')
def index():
    total_books = Book.query.count()
    return render_template('index.html', total_books=total_books)


@bp.route('/books')
def book_list():
    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '').strip()
    author_search = request.args.get('author_search', '').strip()
    interpreter_search = request.args.get('interpreter_search', '').strip()
    genre_search = request.args.get('genre_search', '').strip()

    total_books = Book.query.count()

    query = Book.query

    if search:
        search_pattern = f'%{search}%'
        query = query.filter(Book.name.ilike(search_pattern))

    if author_search:
        author_pattern = f'%{author_search}%'
        query = query.filter(Book.author_books.any(
            Author.lastname.ilike(author_pattern)))

    if interpreter_search:
        interpreter_pattern = f'%{interpreter_search}%'
        query = query.filter(Book.interpreter_books.any(
            Interpreter.lastname.ilike(interpreter_pattern)))

    if genre_search:
        genre_pattern = f'%{genre_search}%'
        query = query.filter(
            Book.genre_books.any(
                Genre.name.ilike(genre_pattern)
            )
        )

    query = query.order_by(Book.name.asc())

    pagination = query.paginate(
        page=page,
        per_page=Config.ITEMS_PER_PAGE_BOOK,
        error_out=False
    )

    context = dict(
        books=pagination.items,
        pagination=pagination,
        total_books=total_books,
        search=search,
        author_search=author_search,
        interpreter_search=interpreter_search,
        genre_search=genre_search,
    )

    if request.headers.get('HX-Request'):
        return render_template('main/partials/book_table.html', **context)

    return render_template('main/book_list.html', **context)


@bp.route('/book/add', methods=['GET', 'POST'])
def add_book():
    form = FormBook()

    form.id_cover.choices = [(0, 'Не указан')] + [(
        c.id, f'{c.code} - {c.name}') for c in Cover.query.order_by(Cover.name).all()]
    form.id_language.choices = [(0, 'Не указан')] + [(
        l.id, f'{l.code} - {l.name}') for l in Language.query.order_by(Language.name).all()]
    form.id_format.choices = [
        (0, 'Не указан')] + [(f.id, f'{f.format}') for f in Format.query.order_by(Format.format).all()]

    if form.validate_on_submit():
        try:
            book = Book()
            form.cover.data = None
            form.populate_obj(book)

            if book.id_cover == 0:
                book.id_cover = None
            if book.id_format == 0:
                book.id_format = None

            if 'cover' in request.files:
                file = request.files['cover']
                if file and file.filename:
                    book.cover = file.read()
                else:
                    book.cover = None

            db.session.add(book)
            db.session.commit()

            flash('Книга успешно добавлена!', 'success')
            return redirect(url_for('authors.select_authors', book_id=book.id))
        
        except SQLAlchemyError as e:
            db.session.rollback()
            flash(_log_and_flash_error('Добавление книги', e), 'danger')
        except Exception as e:
            db.session.rollback()
            flash(f'Неожиданная ошибка: {str(e)}', 'danger')

    return render_template('main/add_book.html', form=form)


@bp.route('/book/<int:book_id>/edit', methods=['GET', 'POST'])
def edit_book(book_id):
    book = Book.query.get_or_404(book_id)
    form = FormBook(obj=book)

    return_page = request.args.get('return_page', 1, type=int)
    return_search = request.args.get('return_search', '')
    return_author_search = request.args.get('return_author_search', '')
    return_interpreter_search = request.args.get('return_interpreter_search', '')
    return_genre_search = request.args.get('return_genre_search', '')

    form.id_cover.choices = [(0, 'Не указан')] + [
        (c.id, f'{c.code} - {c.name}')
        for c in Cover.query.order_by(Cover.name).all()
    ]
    form.id_language.choices = [(0, 'Не указан')] + [
        (l.id, f'{l.code} - {l.name}')
        for l in Language.query.order_by(Language.name).all()
    ]
    form.id_format.choices = [(0, 'Не указан')] + [
        (f.id, f'{f.format}')
        for f in Format.query.order_by(Format.format).all()
    ]

    if form.validate_on_submit():
        try:
            current_cover = book.cover
            form.cover.data = None
            form.populate_obj(book)

            if book.id_cover == 0:
                book.id_cover = None
            if book.id_format == 0:
                book.id_format = None

            new_file = request.files.get('cover')
            if new_file and new_file.filename:
                book.cover = new_file.read()
            else:
                book.cover = current_cover

            db.session.commit()
            flash('Книга успешно обновлена!', 'success')
            return redirect(url_for('main.book_list',
                                    page=return_page,
                                    search=return_search,
                                    author_search=return_author_search,
                                    interpreter_search=return_interpreter_search,
                                    genre_search=return_genre_search))
        
        except SQLAlchemyError as e:
            db.session.rollback()
            flash(_log_and_flash_error('Обновление книги', e), 'danger')
        except Exception as e:
            db.session.rollback()
            flash(_log_and_flash_error('Неожиданная ошибка', e), 'danger')

    return render_template('main/edit_book.html', 
                           form=form, 
                           book=book,
                           return_page=return_page,
                           return_search=return_search,
                           return_author_search=return_author_search,
                           return_interpreter_search=return_interpreter_search,
                           return_genre_search=return_genre_search)


@bp.route('/book/<int:book_id>/delete', methods=['POST'])
def delete_book(book_id):
    book = Book.query.get_or_404(book_id)
    try:
        db.session.delete(book)
        db.session.commit()
        flash('Книга успешно удалена!', 'success')

    except SQLAlchemyError as e:
        db.session.rollback()
        flash(_log_and_flash_error('Удаление книги', e), 'danger')

    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '')
    author_search = request.args.get('author_search', '')
    interpreter_search = request.args.get('interpreter_search', '')
    genre_search = request.args.get('genre_search', '')

    return redirect(url_for('main.book_list',
                            page=page,
                            search=search,
                            author_search=author_search,
                            interpreter_search=interpreter_search,
                            genre_search=genre_search))


@bp.route('/book/<int:book_id>')
def book_detail(book_id):
    book = Book.query.get_or_404(book_id)
    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '')
    author_search = request.args.get('author_search', '')
    interpreter_search = request.args.get('interpreter_search', '')
    genre_search = request.args.get('genre_search', '')
    return_page = request.args.get('return_page', page, type=int)

    return render_template('main/book_detail.html',
                           book=book,
                           page=page,
                           search=search,
                           author_search=author_search,
                           interpreter_search=interpreter_search,
                           genre_search=genre_search,
                           return_page=return_page)


@bp.route('/book/<int:book_id>/view')
def book_view(book_id):
    book = Book.query.get_or_404(book_id)
    id = request.args.get('id', 1, type=int)
    page1 = request.args.get('page1', 1, type=int)
    return_search = request.args.get('return_search', '')
    return_page = request.args.get('return_page', 1, type=int)
    return_to = request.args.get('return_to', '')

    back_url = None
    back_label = 'Назад'

    if return_to == 'author_card':
        back_url = url_for('authors.author_card', author_id=id, page=page1,
                           return_search=return_search, return_page=return_page)
        back_label = 'Назад к автору'
    elif return_to == 'interpreter_card':
        back_url = url_for('interpreters.interpreter_card', interpreter_id=id, page=page1,
                           return_search=return_search, return_page=return_page)
        back_label = 'Назад к переводчику'
    elif return_to == 'publisher_card':
        back_url = url_for('publishers.publisher_card', publisher_id=id, page=page1,
                           return_search=return_search, return_page=return_page)
        back_label = 'Назад к издателю'
    elif return_to == 'genre_card':
        back_url = url_for('genres.genre_card', genre_id=id, page=page1,
                           return_search=return_search, return_page=return_page)
        back_label = 'Назад к жанру'
    elif return_to == 'cover_card':
        back_url = url_for('covers.cover_card', cover_id=id, page=page1,
                           return_search=return_search, return_page=return_page)
        back_label = 'Назад к переплету'
    elif return_to == 'language_card':
        back_url = url_for('languages.language_card', language_id=id, page=page1,
                           return_search=return_search, return_page=return_page)
        back_label = 'Назад к языку'
    elif return_to == 'format_card':
        back_url = url_for('formats.format_card', format_id=id, page=page1,
                           return_search=return_search, return_page=return_page)
        back_label = 'Назад к формату'
    elif return_to == 'edit_author':
        back_url = url_for('authors.edit_author', author_id=id, page=page1,
                           return_search=return_search, return_page=return_page)
        back_label = 'Назад к автору'
    elif return_to == 'edit_cover':
        back_url = url_for('covers.edit_cover', cover_id=id, page=page1,
                           return_search=return_search, return_page=return_page)
        back_label = 'Назад к переплету'
    elif return_to == 'edit_format':
        back_url = url_for('formats.edit_format', format_id=id, page=page1,
                           return_search=return_search, return_page=return_page)
        back_label = 'Назад к формату'
    elif return_to == 'edit_genre':
        back_url = url_for('genres.edit_genre', genre_id=id, page=page1,
                           return_search=return_search, return_page=return_page)
        back_label = 'Назад к жанру'
    elif return_to == 'edit_publisher':
        back_url = url_for('publishers.edit_publisher', publisher_id=id, page=page1,
                           return_search=return_search, return_page=return_page)
        back_label = 'Назад к издателю'
    elif return_to == 'edit_interpreter':
        back_url = url_for('interpreters.edit_interpreter', interpreter_id=id, page=page1,
                           return_search=return_search, return_page=return_page)
        back_label = 'Назад к переводчику'
    elif return_to == 'edit_language':
        back_url = url_for('languages.edit_language', language_id=id, page=page1,
                           return_search=return_search, return_page=return_page)
        back_label = 'Назад к языку'
    else:
        back_url = url_for('main.book_list', page=return_page)
        back_label = 'Назад к списку книг'

    return render_template('main/book_detail_view.html',
                           book=book,
                           id=id,
                           page1=page1,
                           return_search=return_search,
                           return_page=return_page,
                           return_to=return_to,
                           back_url=back_url,
                           back_label=back_label)


@bp.route('/init_db')
def init_db():
    """Инициализация справочников"""

    sources_data = [
        {
            'name': 'Google Books',
            'code': 'google_books',
            'url': 'https://www.googleapis.com/books/v1/',
            'is_active': True,
            'chk_books': True,
            'chk_authors': True,
            'chk_interpreters': True,
            'comment': 'API Google Books для поиска книг, авторов и переводчиков'
        },
        {
            'name': 'Open Library',
            'code': 'open_library',
            'url': 'https://openlibrary.org/',
            'is_active': True,
            'chk_books': True,
            'chk_authors': True,
            'chk_interpreters': False,
            'comment': 'Открытая библиотека для поиска книг и авторов'
        },
        {
            'name': 'WorldCat',
            'code': 'worldcat',
            'url': 'https://www.worldcat.org/',
            'is_active': False,
            'chk_books': True,
            'chk_authors': False,
            'chk_interpreters': False,
            'comment': 'Глобальный каталог библиотек (требуется API-ключ)'
        },
        {
            'name': 'ISBNdb',
            'code': 'isbndb',
            'url': 'https://isbndb.com/',
            'is_active': False,
            'chk_books': True,
            'chk_authors': False,
            'chk_interpreters': False,
            'comment': 'База данных книг по ISBN (требуется API-ключ)'
        }
    ]

    for data in sources_data:
        if not Source.query.filter_by(code=data['code']).first():
            source = Source(
                name=data['name'],
                code=data['code'],
                url=data['url'],
                is_active=data['is_active'],
                chk_books=data['chk_books'],
                chk_authors=data['chk_authors'],
                chk_interpreters=data['chk_interpreters'],
                comment=data['comment'],
                created_at=datetime.now()
            )
            db.session.add(source)

    aggregators_data = [
        {
            'name': 'Ozon',
            'code': 'ozon',
            'url_template': 'https://www.ozon.ru/search/?text={query}',
            'icon': 'bi-bag',
            'search_type': 'standard',
            'comment': 'Маркетплейс Ozon'
        },
        {
            'name': 'Wildberries',
            'code': 'wildberries',
            'url_template': 'https://www.wildberries.ru/catalog/0/search.aspx?search={query}',
            'icon': 'bi-basket',
            'search_type': 'standard',
            'comment': 'Маркетплейс Wildberries'
        },
        {
            'name': 'Лабиринт',
            'code': 'labirint',
            'url_template': 'https://www.labirint.ru/search/{query}/',
            'icon': 'bi-compass',
            'search_type': 'standard',
            'comment': 'Книжный интернет-магазин Лабиринт'
        },
        {
            'name': 'Book24',
            'code': 'book24',
            'url_template': 'https://book24.ru/search/?q={query}',
            'icon': 'bi-book',
            'search_type': 'standard',
            'comment': 'Книжный интернет-магазин Book24'
        },
        {
            'name': 'Alib.ru',
            'code': 'alib_ru',
            'url_template': 'https://www.alib.ru/find3.php4?tfind={query}',
            'icon': 'bi-box-seam',
            'search_type': 'redirect',
            'comment': 'Агрегатор объявлений букинистических магазинов (специальная обработка)'
        }
    ]

    for data in aggregators_data:
        if not Aggregator.query.filter_by(code=data['code']).first():
            aggregator = Aggregator(
                name=data['name'],
                code=data['code'],
                url_template=data['url_template'],
                icon=data['icon'],
                search_type=data['search_type'],
                comment=data['comment'],
                created_at=datetime.now()
            )
            db.session.add(aggregator)

    db.session.commit()
    flash('Справочники успешно инициализированы!', 'success')
    return redirect(url_for('main.index'))