from app import db
from app.models import Book, Club, ClubMember

# 🛠️ საბაზო კლასი (Parent Class) - მემკვიდრეობითობის საჩვენებლად
class BaseService:
    def __init__(self, model):
        self.model = model

    def get_by_id(self, obj_id):
        return self.model.query.get_or_404(obj_id)

    def get_all(self):
        return self.model.query.all()


# 📚 წიგნების სერვისი (Child Class), რომელიც მემკვიდრეობითობას იღებს BaseService-დან
class BookService(BaseService):
    def __init__(self):
        super().__init__(Book)  # მშობელ კლასს გადასცემს Book მოდელს

    def create_book(self, title, author, isbn=None, cover_url=None, description=None, pages=None, genre=None):
        new_book = Book(
            title=title, author=author, isbn=isbn,
            cover_url=cover_url, description=description,
            pages=pages, genre=genre
        )
        db.session.add(new_book)
        db.session.commit()
        return new_book

    def remove_book(self, book_id):
        book = self.get_by_id(book_id)  # ვიყენებთ მშობლის მეთოდს
        db.session.delete(book)
        db.session.commit()
        return True


# 👥 კლუბების სერვისი (მეორე Child Class) - სილაბუსის მოთხოვნა
class ClubService(BaseService):
    def __init__(self):
        super().__init__(Club)  # მშობელ კლასს გადასცემს Club მოდელს

    def create_club(self, name, description, owner_id, is_private=False):
        new_club = Club(
            name=name,
            description=description,
            owner_id=owner_id,
            is_private=bool(is_private)
        )
        db.session.add(new_club)
        db.session.commit()

        # შემქმნელი ავტომატურად ხდება კლუბის მფლობელი (Owner) წევრების ცხრილშიც
        owner_member = ClubMember(
            club_id=new_club.id,
            user_id=owner_id,
            role='owner'
        )
        db.session.add(owner_member)
        db.session.commit()
        return new_club