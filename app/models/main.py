from typing import List
from datetime import datetime
from decimal import Decimal

from sqlalchemy import Integer, String, Numeric, Text, ForeignKey, Column, LargeBinary, Boolean, DateTime
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.extensions import db

# book_authors Книги и их авторы
book_authors = db.Table(
    "book_authors",
    Column("id_book", ForeignKey("books.id", ondelete="CASCADE"), primary_key=True),
    Column("id_author", ForeignKey("authors.id", ondelete="CASCADE"), primary_key=True),
)

# book_interpreters Книги и их переводчики
book_interpreters = db.Table(
    "book_interpreters",
    Column("id_book", ForeignKey("books.id", ondelete="CASCADE"), primary_key=True),
    Column("id_interpreter", ForeignKey("interpreters.id", ondelete="CASCADE"), primary_key=True),
)

# book_genres Книги и их жанры
book_genres = db.Table(
    "book_genres",
    Column("id_book", ForeignKey("books.id", ondelete="CASCADE"), primary_key=True),
    Column("id_genre", ForeignKey("genres.id", ondelete="CASCADE"), primary_key=True),
)

# book_publishers Книги и их издатели
book_publishers = db.Table(
    "book_publishers",
    Column("id_book", ForeignKey("books.id", ondelete="CASCADE"), primary_key=True),
    Column("id_publisher", ForeignKey("publishers.id", ondelete="CASCADE"), primary_key=True),
)

# interpreter_languages Переводчики и их языки
interpreter_languages = db.Table(
    "interpreter_languages",
    Column("id_interpreter", ForeignKey("interpreters.id", ondelete="CASCADE"), primary_key=True),
    Column("id_language", ForeignKey("languages.id", ondelete="CASCADE"), primary_key=True),
)

# publishers Справочник издателей книг
class Publisher(db.Model):
    __tablename__ = "publishers"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    ref_publisher: Mapped[str] = mapped_column(String(255), nullable=True)
    comment: Mapped[str] = mapped_column(Text, nullable=True)
    about: Mapped[bytes] = mapped_column(LargeBinary, nullable=True)
    about_mime: Mapped[str] = mapped_column(String(100), nullable=True)
    book_publishers: Mapped[List["Book"]] = relationship(
        secondary=book_publishers,
        back_populates="publisher_books",
    )
    def __repr__(self):
        return "Publisher('{0}')".format(self.name)

# formats Справочник форматов книг
class Format(db.Model):
    __tablename__ = "formats"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    format: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    height: Mapped[int] = mapped_column(Integer, nullable=True)
    width: Mapped[int] = mapped_column(Integer, nullable=True)
    comment: Mapped[str] = mapped_column(Text, nullable=True)
    fmt_books: Mapped[List["Book"]] = relationship(back_populates="fmt")
    def __repr__(self):
        return "Format('{0}')".format(self.format)

# genres Справочник жанров книг
class Genre(db.Model):
    __tablename__ = "genres"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    comment: Mapped[str] = mapped_column(Text, nullable=True)
    book_genres: Mapped[List["Book"]] = relationship(
        secondary=book_genres,
        back_populates="genre_books",
    )
    def __repr__(self):
        return "Genre('{0}')".format(self.name)

# covers Справочник переплетов книг
class Cover(db.Model):
    __tablename__ = "covers"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    comment: Mapped[str] = mapped_column(Text, nullable=True)
    cvr_books: Mapped[List["Book"]] = relationship(back_populates="cvr")
    def __repr__(self):
        return "Cover('{0}')".format(self.name)

# languages Справочник языков книг
class Language(db.Model):
    __tablename__ = "languages"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    comment: Mapped[str] = mapped_column(Text, nullable=True)
    lang_books: Mapped[List["Book"]] = relationship(back_populates="lang")
    interpreter_langs: Mapped[List["Interpreter"]] = relationship(
        secondary=interpreter_languages,
        back_populates="lang_interpreters",
    )
    def __repr__(self):
        return "Language('{0}','{1}')".format(self.code, self.name)

# authors Справочник авторов книг
class Author(db.Model):
    __tablename__ = "authors"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    lastname: Mapped[str] = mapped_column(String(100), nullable=False)
    firstname: Mapped[str] = mapped_column(String(100), nullable=True)
    secondname: Mapped[str] = mapped_column(String(100), nullable=True)
    fio: Mapped[str] = mapped_column(Text, nullable=False)
    ref_author: Mapped[str] = mapped_column(String(255), nullable=True)
    ref_photo: Mapped[str] = mapped_column(String(255), nullable=True)
    # ref_photo — устаревшее поле (ссылка на файл с фото), не используется.
    # Фото хранится в photo (LargeBinary). Оставлено для совместимости.
    comment: Mapped[str] = mapped_column(Text, nullable=True)
    photo: Mapped[bytes] = mapped_column(LargeBinary, nullable=True)
    about: Mapped[str] = mapped_column(Text, nullable=True)
    about_mime: Mapped[str] = mapped_column(String(100), nullable=True)
    book_authors: Mapped[List["Book"]] = relationship(
        secondary=book_authors,
        back_populates="author_books",
    )
    def __repr__(self):
        return "Author('{0}','{1}')".format(self.lastname, self.fio)

# interpreters Справочник переводчиков книг
class Interpreter(db.Model):
    __tablename__ = "interpreters"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    lastname: Mapped[str] = mapped_column(String(100), nullable=False)
    firstname: Mapped[str] = mapped_column(String(100), nullable=True)
    secondname: Mapped[str] = mapped_column(String(100), nullable=True)
    fio: Mapped[str] = mapped_column(Text, nullable=False)
    ref_interpreter: Mapped[str] = mapped_column(String(255), nullable=True)
    ref_photo: Mapped[str] = mapped_column(String(255), nullable=True)
    comment: Mapped[str] = mapped_column(Text, nullable=True)
    photo: Mapped[bytes] = mapped_column(LargeBinary, nullable=True)
    about: Mapped[str] = mapped_column(Text, nullable=True)
    about_mime: Mapped[str] = mapped_column(String(100), nullable=True)
    book_interpreters: Mapped[List["Book"]] = relationship(
        secondary=book_interpreters,
        back_populates="interpreter_books",
    )
    lang_interpreters: Mapped[List["Language"]] = relationship(
        secondary=interpreter_languages,
        back_populates="interpreter_langs",
    )
    def __repr__(self):
        return "Interpreter('{0}','{1}')".format(self.lastname, self.fio)

# books Список книг
class Book(db.Model):
    __tablename__ = "books"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    fullname: Mapped[str] = mapped_column(Text, nullable=True)
    location: Mapped[str] = mapped_column(String(100), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=True)
    content: Mapped[str] = mapped_column(Text, nullable=True)
    seria_global: Mapped[str] = mapped_column(String(100), nullable=True)
    seria_local: Mapped[str] = mapped_column(String(100), nullable=True)
    edition: Mapped[str] = mapped_column(String(100), nullable=True)
    year_edition: Mapped[int] = mapped_column(Integer, nullable=True)
    id_cover: Mapped[int] = mapped_column(
        Integer, ForeignKey(column="covers.id", ondelete="SET NULL"), nullable=True
    )
    id_format: Mapped[int] = mapped_column(
        Integer, ForeignKey(column="formats.id", ondelete="SET NULL"), nullable=True
    )
    id_language: Mapped[int] = mapped_column(
        Integer, ForeignKey(column="languages.id", ondelete="SET NULL"), nullable=True
    )
    circulation: Mapped[int] = mapped_column(Integer, nullable=True)
    pages: Mapped[int] = mapped_column(Integer, nullable=True)
    barcode: Mapped[str] = mapped_column(String(100), nullable=True)
    isbn: Mapped[str] = mapped_column(String(50), nullable=True)
    price: Mapped[Decimal] = mapped_column(Numeric(8, 2), nullable=True)
    cover_file: Mapped[str] = mapped_column(String(100), nullable=True)
    cover: Mapped[bytes] = mapped_column(LargeBinary, nullable=True)
    add_info: Mapped[str] = mapped_column(Text, nullable=True)
    ref_url: Mapped[str] = mapped_column(Text, nullable=True)
    id_trans: Mapped[int] = mapped_column(Integer, nullable=True)
    cvr: Mapped["Cover"] = relationship(back_populates="cvr_books")
    fmt: Mapped["Format"] = relationship(back_populates="fmt_books")
    lang: Mapped["Language"] = relationship(back_populates="lang_books")
    author_books: Mapped[List["Author"]] = relationship(
        secondary=book_authors,
        back_populates="book_authors",
    )
    interpreter_books: Mapped[List["Interpreter"]] = relationship(
        secondary=book_interpreters,
        back_populates="book_interpreters",
    )
    genre_books: Mapped[List["Genre"]] = relationship(
        secondary=book_genres,
        back_populates="book_genres",
    )
    publisher_books: Mapped[List["Publisher"]] = relationship(
        secondary=book_publishers,
        back_populates="book_publishers",
    )
    def __repr__(self):
        return "Book('{0}','{1}')".format(self.name, self.location)

# Источники информации в Интернете
class Source(db.Model):
    __tablename__ = "sources"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    url: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    chk_books: Mapped[bool] = mapped_column(Boolean, default=True)
    chk_authors: Mapped[bool] = mapped_column(Boolean, default=True)
    chk_interpreters: Mapped[bool] = mapped_column(Boolean, default=True)
    comment: Mapped[str] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    def __repr__(self):
        return f"Source('{self.name}','{self.code}')"

class Aggregator(db.Model):
    __tablename__ = "aggregators"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    url_template: Mapped[str] = mapped_column(String(255), nullable=False)
    icon: Mapped[str] = mapped_column(String(50), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    search_type: Mapped[str] = mapped_column(String(20), default='standard', nullable=False)
    comment: Mapped[str] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    def __repr__(self):
        return f"Aggregator('{self.name}','{self.code}')"