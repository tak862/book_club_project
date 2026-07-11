from flask import Blueprint, render_template, redirect, url_for, flash, session, request, jsonify
from app import db
from app.models import Club, ClubMember, Discussion, User, Book, Comment
from app.decorators import login_required
from app.services import ClubService  # OOP სერვისის შემოტანა

# ⚠️ აქ აღარ ვწერთ url_prefix-ს, რადგან __init__.py-ში უკვე ადევს '/clubs'
clubs_bp = Blueprint('clubs', __name__)
club_service = ClubService()

# 1. ყველა კლუბის სიის ჩვენება -> მისამართი: /clubs/
@clubs_bp.route('/')
def list_clubs():
    # ვიყენებთ სერვისის მეთოდს get_all(), რომელიც მემკვიდრეობით მიიღო BaseService-სგან
    all_clubs = club_service.get_all()
    return render_template('clubs/list.html', clubs=all_clubs)


# 2. ახალი წიგნის კლუბის შექმნა -> მისამართი: /clubs/create
@clubs_bp.route('/create', methods=['GET', 'POST'])
@login_required
def create_club():
    if request.method == 'POST':
        name = request.form.get('name')
        description = request.form.get('description')
        is_private = True if request.form.get('is_private') else False
        owner_id = session['user_id']

        if not name:
            flash('კლუბის სახელი სავალდებულოა!', 'danger')
            return redirect(url_for('clubs.create_club'))

        # კლუბის შექმნას ვანდობთ სერვისს
        new_club = club_service.create_club(
            name=name, 
            description=description, 
            owner_id=owner_id, 
            is_private=is_private
        )

        flash(f'კლუბი "{name}" წარმატებით შეიქმნა! 🎉', 'success')
        return redirect(url_for('clubs.list_clubs'))

    return render_template('clubs/create.html')


# 3. კონკრეტული კლუბის შიდა გვერდი -> მისამართი: /clubs/<id>
@clubs_bp.route('/<int:club_id>')
def view_club(club_id):
    club = club_service.get_by_id(club_id)
    
    is_member = False
    user_role = None
    if 'user_id' in session:
        member_record = ClubMember.query.filter_by(club_id=club_id, user_id=session['user_id']).first()
        if member_record:
            is_member = True
            user_role = member_record.role

    all_books = Book.query.all()
    botm = Book.query.get(club.book_of_the_month_id) if club.book_of_the_month_id else None

    return render_template(
        'clubs/view.html', 
        club=club, 
        is_member=is_member, 
        user_role=user_role, 
        all_books=all_books,
        botm=botm
    )


# 4. კლუბში გაწევრიანება (Join) -> მისამართი: /clubs/<id>/join
@clubs_bp.route('/<int:club_id>/join', methods=['POST'])
@login_required
def join_club(club_id):
    club = club_service.get_by_id(club_id)
    user_id = session['user_id']

    existing_member = ClubMember.query.filter_by(club_id=club_id, user_id=user_id).first()
    if existing_member:
        flash('თქვენ უკვე ხართ ამ კლუბის წევრი!', 'info')
        return redirect(url_for('clubs.view_club', club_id=club_id))

    new_member = ClubMember(club_id=club_id, user_id=user_id, role='member')
    db.session.add(new_member)
    db.session.commit()

    flash(f'თქვენ წარმატებით გაწევრიანდით კლუბში "{club.name}"! 🤝', 'success')
    return redirect(url_for('clubs.view_club', club_id=club_id))


# 5. თვის წიგნის არჩევა -> მისამართი: /clubs/<id>/select_book
@clubs_bp.route('/<int:club_id>/select_book', methods=['POST'])
@login_required
def select_book_of_the_month(club_id):
    club = club_service.get_by_id(club_id)
    
    if club.owner_id != session['user_id']:
        flash('მხოლოდ კლუბის მფლობელს შეუძლია თვის წიგნის არჩევა!', 'danger')
        return redirect(url_for('clubs.view_club', club_id=club_id))
        
    book_id = request.form.get('book_id')
    if book_id:
        club.book_of_the_month_id = int(book_id)
        db.session.commit()
        flash('თვის წიგნი წარმატებით განახლდა! 📚🌟', 'success')
        
    return redirect(url_for('clubs.view_club', club_id=club_id))


# 6. დისკუსიის დაწყება კლუბში -> მისამართი: /clubs/<id>/discuss
@clubs_bp.route('/<int:club_id>/discuss', methods=['POST'])
@login_required
def create_discussion(club_id):
    title = request.form.get('title')
    content = request.form.get('content')
    book_id = request.form.get('book_id')
    
    if not title or not content:
        flash('დისკუსიის სათაური და კონტენტი აუცილებელია!', 'danger')
        return redirect(url_for('clubs.view_club', club_id=club_id))
        
    new_discussion = Discussion(
        club_id=club_id,
        title=title,
        content=content,
        author_id=session['user_id'],
        book_id=int(book_id) if book_id else None
    )
    db.session.add(new_discussion)
    db.session.commit()
    
    flash('ახალი დისკუსია წარმატებით დაიწყო! 💬', 'success')
    return redirect(url_for('clubs.view_club', club_id=club_id))


# =========================================================
# 🚀 REST API ენდპოინტები კლუბებისთვის (Prefix-ის გათვალისწინებით)
# =========================================================

# API 4: საჯარო კლუბების სია -> GET /clubs/api/clubs
@clubs_bp.route('/api/clubs', methods=['GET'])
def get_public_clubs_api():
    clubs = Club.query.filter_by(is_private=False).all()
    clubs_data = []
    for c in clubs:
        clubs_data.append({
            'id': c.id,
            'name': c.name,
            'description': c.description,
            'owner_id': c.owner_id
        })
    return jsonify(clubs_data), 200


# API 5: კლუბის წევრების სია -> GET /clubs/api/clubs/<id>/members
@clubs_bp.route('/api/clubs/<int:club_id>/members', methods=['GET'])
def get_club_members_api(club_id):
    club = Club.query.get_or_404(club_id)
    members = db.session.query(User.id, User.username, ClubMember.role).\
               join(ClubMember, User.id == ClubMember.user_id).\
               filter(ClubMember.club_id == club_id).all()
               
    members_data = []
    for m in members:
        members_data.append({
            'user_id': m.id,
            'username': m.username,
            'role': m.role
        })
    return jsonify({
        'club_id': club.id,
        'club_name': club.name,
        'members': members_data
    }), 200