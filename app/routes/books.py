import urllib.parse
import requests
from flask import Blueprint, render_template, redirect, url_for, flash, session, request, jsonify
from sqlalchemy import func
from app import db
from app.models import Book, UserBook, Review, User
from app.decorators import login_required
from app.services import BookService

books_bp = Blueprint('books', __name__)
book_service = BookService()

# 🔑 Google Books API Key
GOOGLE_BOOKS_API_KEY = "AIzaSyDSsdz0Se98IG85Eopy5W0GCc1woCcEY-A"

# ==============================================================================
# UI მარშრუტები (გვერდების რენდერინგი)
# ==============================================================================

@books_bp.route('/add', methods=['GET', 'POST'])
@login_required
def add_book():
    if request.method == 'POST':
        title = request.form.get('title')
        author = request.form.get('author')
        isbn = request.form.get('isbn')
        cover_url = request.form.get('cover_url')
        description = request.form.get('description')
        pages = request.form.get('pages')
        genre = request.form.get('genre')
        
        if not title or not author:
            flash('სათაური და ავტორი სავალდებულოა!', 'danger')
            return redirect(url_for('books.add_book'))
            
        book_service.create_book(
            title=title, author=author, isbn=isbn,
            cover_url=cover_url, description=description,
            pages=pages, genre=genre
        )
        flash('წიგნი წარმატებით დაემატა პლატფორმაზე! 📚', 'success')
        return redirect(url_for('home'))
        
    return render_template('add_book.html')

@books_bp.route('/delete/<int:book_id>', methods=['POST'])
@login_required
def delete_book(book_id):
    book_service.remove_book(book_id)
    flash('წიგნი წარმატებით წაიშალა! 🗑️', 'warning')
    return redirect(url_for('home'))

@books_bp.route('/track/<int:book_id>', methods=['POST'])
@login_required
def track_progress(book_id):
    user_id = session.get('user_id')
    status = request.form.get('status')
    current_page = request.form.get('current_page', 0, type=int)
    
    user_book = UserBook.query.filter_by(user_id=user_id, book_id=book_id).first()
    if not user_book:
        user_book = UserBook(user_id=user_id, book_id=book_id)
        db.session.add(user_book)
        
    user_book.status = status
    user_book.current_page = current_page
    db.session.commit()
    
    flash('კითხვის პროგრესი განახლდა! 📈', 'success')
    return redirect(url_for('home'))

@books_bp.route('/review/<int:book_id>', methods=['GET'])
@login_required
def review_page(book_id):
    book = Book.query.get_or_404(book_id)
    return render_template('review.html', book=book)

@books_bp.route('/catalog')
def catalog():
    all_books = Book.query.all()
    return render_template('catalog.html', books=all_books)

# 🏆 ლიდერბორდი და 🌟 საზოგადოების ფავორიტები
@books_bp.route('/leaderboard', methods=['GET'])
def leaderboard():
    top_readers = db.session.query(
        User.username, func.count(UserBook.id).label('book_count')
    ).join(UserBook, User.id == UserBook.user_id).\
    filter(UserBook.status == 'read').\
    group_by(User.id).\
    order_by(func.count(UserBook.id).desc()).limit(10).all()
    
    return render_template('books/leaderboard.html', top_readers=top_readers)

@books_bp.route('/community', methods=['GET'])
def community_books():
    best_books = db.session.query(
        Book, func.avg(Review.rating).label('average_rating')
    ).join(Review, Book.id == Review.book_id).\
    group_by(Book.id).\
    order_by(func.avg(Review.rating).desc()).limit(10).all()
    
    return render_template('books/community.html', best_books=best_books)

@books_bp.route('/review/add/<int:book_id>', methods=['POST'])
@login_required
def add_review(book_id):
    rating = request.form.get('rating')
    review_text = request.form.get('review_text')
    
    if not rating or not review_text:
        flash('გთხოვთ შეავსოთ ყველა ველი!', 'danger')
        return redirect(url_for('home'))
        
    new_review = Review(
        user_id=session['user_id'],
        book_id=book_id,
        rating=int(rating),
        text=review_text.strip(),
        is_public=True
    )
    db.session.add(new_review)
    db.session.commit()
    flash('გამოხმაურება დაემატა! ⭐', 'success')
    return redirect(url_for('home'))

# ==============================================================================
# REST API ენდპოინტები (სავალდებულო მოთხოვნები)
# ==============================================================================

@books_bp.route('/api/books/search', methods=['GET'])
def search_google_books():
    query = request.args.get('q')
    if not query:
        return jsonify({'error': 'საძიებო პარამეტრი "q" სავალდებულოა!'}), 400
    
    encoded_query = urllib.parse.quote(query)
    url = f"https://www.googleapis.com/books/v1/volumes?q={encoded_query}&key={GOOGLE_BOOKS_API_KEY}"
    
    try:
        response = requests.get(url, timeout=5)
        return jsonify(response.json()), response.status_code
    except Exception as e:
        return jsonify({'error': 'გარე API სერვისთან კავშირი ვერ დამყარდა', 'details': str(e)}), 503

@books_bp.route('/api/books/<string:isbn>', methods=['GET'])
def get_book_by_isbn(isbn):
    book = Book.query.filter_by(isbn=isbn).first()
    if not book:
        return jsonify({'error': 'წიგნი ვერ მოიძებნა!'}), 404
    return jsonify({
        'id': book.id, 'title': book.title, 'author': book.author,
        'isbn': book.isbn, 'description': book.description
    }), 200

@books_bp.route('/api/reviews', methods=['POST'])
def add_review_api():
    data = request.get_json() or {}
    user_id = session.get('user_id')
    
    if not user_id:
        return jsonify({'error': 'საჭიროა ავტორიზაცია!'}), 401
    
    book_id = data.get('book_id')
    rating = data.get('rating')
    text = data.get('text', '').strip()
    
    # ვალიდაციები
    if not book_id or not rating or not text:
        return jsonify({'error': 'ყველა ველი (book_id, rating, text) სავალდებულოა!'}), 400
    if len(text) < 50 or len(text) > 2000:
        return jsonify({'error': 'შეფასება უნდა იყოს 50-დან 2000 სიმბოლომდე!'}), 400
    if not (1 <= int(rating) <= 5):
        return jsonify({'error': 'რეიტინგი უნდა იყოს 1-დან 5-მდე!'}), 400

    new_review = Review(user_id=user_id, book_id=int(book_id), rating=int(rating), text=text)
    db.session.add(new_review)
    db.session.commit()
    
    return jsonify({'message': 'შეფასება წარმატებით დაემატა! ⭐', 'review_id': new_review.id}), 201

# [დამატებითი სივრცე კოდის დასაგრძელებლად და კომენტარებისათვის]