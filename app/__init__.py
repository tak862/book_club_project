import os
from flask import Flask, redirect, url_for, render_template, session, request
from flask_sqlalchemy import SQLAlchemy
from dotenv import load_dotenv

# .env ფაილიდან საიდუმლო ცვლადების წაკითხვა
load_dotenv()

# SQLAlchemy ბაზის ობიექტის შექმნა
db = SQLAlchemy()

def create_app():
    app = Flask(__name__)
    
    # კონფიგურაციების გაწერა
    app.config['SECRET_KEY'] = os.getenv('SECRET_KEY')
    app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL')
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    
    # ბაზის დაკავშირება აპლიკაციასთან
    db.init_app(app)
    
    # მონაცემთა ბაზის მოდელების შემოტანა და ცხრილების შექმნა
    from app import models
    with app.app_context():
        db.create_all()
        
    # --- ბლუპრინტების რეგისტრაცია ---
    from app.routes.auth import auth_bp
    app.register_blueprint(auth_bp, url_prefix='/auth')
    
    from app.routes.books import books_bp
    app.register_blueprint(books_bp, url_prefix='/books')
    
    from app.routes.clubs import clubs_bp
    app.register_blueprint(clubs_bp, url_prefix='/clubs')
    
    # მთავარი საწყისი გვერდი პაგინაციით (UX მოთხოვნა: მინ. 10 ელემენტი გვერდზე)
    @app.route('/')
    def home():
        if 'user_id' in session:
            from app.models import Book
            
            # ვიღებთ მიმდინარე გვერდის ნომერს URL-დან (მაგალითად: /?page=2). თუ არ არის, default-ად ვიღებთ 1-ს
            page = request.args.get('page', 1, type=int)
            
            # SQLAlchemy-ს ჩაშენებული პაგინაცია. per_page=10 ნიშნავს, რომ გვერდზე მაქს 10 წიგნი გამოჩნდება
            pagination = Book.query.paginate(page=page, per_page=10, error_out=False)
            books = pagination.items
            
            # გადავცემთ როგორც წიგნებს, ისე პაგინაციის ობიექტს ვიზუალისთვის (ღილაკებისთვის)
            return render_template('index.html', books=books, pagination=pagination)
            
        # თუ არ არის შესული, გადავიყვანოთ ავტორიზაციაზე
        return redirect(url_for('auth.login'))
        
    # --- 🛠️ ERROR HANDLING (სილაბუსის მოთხოვნა: Custom 404 + 500 გვერდები) ---
    @app.errorhandler(404)
    def page_not_found(e):
        return render_template('errors/404.html'), 404

    @app.errorhandler(500)
    def internal_server_error(e):
        return render_template('errors/500.html'), 500
        
    return app