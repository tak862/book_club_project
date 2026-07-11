from datetime import datetime
from app import db

# 1. მომხმარებლის ცხრილი (User)
class User(db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False) # ჰეშირებული პაროლისთვის
    bio = db.Column(db.Text, nullable=True)
    
    # კავშირები (Relationships) - ლექტორისთვის საჩვენებლად
    books = db.relationship('UserBook', backref='user', lazy=True)
    reviews = db.relationship('Review', backref='user', lazy=True)
    owned_clubs = db.relationship('Club', backref='owner', lazy=True)
    memberships = db.relationship('ClubMember', backref='user', lazy=True)
    discussions = db.relationship('Discussion', backref='author', lazy=True)
    comments = db.relationship('Comment', backref='user', lazy=True)

# 2. წიგნის ცხრილი (Book)
class Book(db.Model):
    __tablename__ = 'books'
    
    id = db.Column(db.Integer, primary_key=True)
    isbn = db.Column(db.String(20), unique=True, nullable=True)
    title = db.Column(db.String(200), nullable=False)
    author = db.Column(db.String(150), nullable=False)
    cover_url = db.Column(db.Text, nullable=True)
    description = db.Column(db.Text, nullable=True)
    pages = db.Column(db.Integer, nullable=True)
    genre = db.Column(db.String(100), nullable=True)
    
    # 🛡️ კავშირები cascade="all, delete-orphan"-ით
    # ეს უზრუნველყოფს, რომ წიგნის წაშლისას ავტომატურად წაიშალოს მისი რევიუები და პროგრესის ჩანაწერები
    user_books = db.relationship('UserBook', backref='book', lazy=True, cascade="all, delete-orphan")
    reviews = db.relationship('Review', backref='book', lazy=True, cascade="all, delete-orphan")
    discussions = db.relationship('Discussion', backref='book', lazy=True, cascade="all, delete-orphan")
    
# 3. მომხმარებლის პირადი ბიბლიოთეკა და პროგრესი (UserBook)
# აკავშირებს მომხმარებელს და წიგნს (Many-to-Many-ს მსგავსი, დამატებითი ველებით)
class UserBook(db.Model):
    __tablename__ = 'user_books'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    book_id = db.Column(db.Integer, db.ForeignKey('books.id'), nullable=False)
    status = db.Column(db.String(20), default='want-to-read') # reading, read, want-to-read
    current_page = db.Column(db.Integer, default=0)           # პროგრესის თრექერისთვის
    started_at = db.Column(db.DateTime, nullable=True)
    finished_at = db.Column(db.DateTime, nullable=True)

# 4. შეფასებების ცხრილი (Review)
class Review(db.Model):
    __tablename__ = 'reviews'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    book_id = db.Column(db.Integer, db.ForeignKey('books.id'), nullable=False)
    rating = db.Column(db.Integer, nullable=False) # 1-დან 5-მდე ვარსკვლავი
    text = db.Column(db.Text, nullable=False)      # მინ 50, მაქს 2000 სიმბოლო (ვალიდაციას ფორმებში ვუზამთ)
    is_public = db.Column(db.Boolean, default=True) # საჯაროა თუ პირადი
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

# 5. წიგნის კლუბების ცხრილი (Club)
class Club(db.Model):
    __tablename__ = 'clubs'
    
    id = db.Column(db.Integer, primary_key=True)
    owner_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False) # კლუბის შემქმნელი
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=True)
    is_private = db.Column(db.Boolean, default=False) # საჯარო თუ პირადი
    book_of_the_month_id = db.Column(db.Integer, db.ForeignKey('books.id'), nullable=True) # 👈 ახალი ველი თვის წიგნისთვის
    
    # კავშირები
    members = db.relationship('ClubMember', backref='club', lazy=True)
    discussions = db.relationship('Discussion', backref='club', lazy=True)

# 6. კლუბის წევრების ცხრილი (ClubMember)
class ClubMember(db.Model):
    __tablename__ = 'club_members'
    
    id = db.Column(db.Integer, primary_key=True)
    club_id = db.Column(db.Integer, db.ForeignKey('clubs.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    role = db.Column(db.String(20), default='member') # owner ან member
    joined_at = db.Column(db.DateTime, default=datetime.utcnow)

# 7. კლუბის შიდა დისკუსიები (Discussion)
class Discussion(db.Model):
    __tablename__ = 'discussions'
    
    id = db.Column(db.Integer, primary_key=True)
    club_id = db.Column(db.Integer, db.ForeignKey('clubs.id'), nullable=False)
    book_id = db.Column(db.Integer, db.ForeignKey('books.id'), nullable=True) # დისკუსია შეიძლება კონკრეტულ წიგნზე იყოს
    title = db.Column(db.String(150), nullable=False)
    content = db.Column(db.Text, nullable=False)
    author_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # კავშირები
    comments = db.relationship('Comment', backref='discussion', lazy=True)

# 8. დისკუსიის კომენტარები (Comment)
class Comment(db.Model):
    __tablename__ = 'comments'
    
    id = db.Column(db.Integer, primary_key=True)
    discussion_id = db.Column(db.Integer, db.ForeignKey('discussions.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    content = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)