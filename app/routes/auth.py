from flask import Blueprint, render_template, redirect, url_for, flash, request, session
from werkzeug.security import generate_password_hash, check_password_hash
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, TextAreaField, SubmitField
from wtforms.validators import DataRequired, Email, Length, EqualTo
from app import db
from app.models import User

# ბლუპრინტის ინიციალიზაცია
auth_bp = Blueprint('auth', __name__)

# --- 1. ფორმების ვალიდაცია (Flask-WTF) ---
class RegisterForm(FlaskForm):
    username = StringField('მომხმარებლის სახელი', validators=[DataRequired(), Length(min=3, max=50)])
    email = StringField('ელ-ფოსტა', validators=[DataRequired(), Email(), Length(max=120)])
    password = PasswordField('პაროლი', validators=[DataRequired(), Length(min=6)])
    confirm_password = PasswordField('გაიმეორეთ პაროლი', validators=[DataRequired(), EqualTo('password', message='პაროლები არ ემთხვევა!')])
    bio = TextAreaField('ჩემ შესახებ (არასავალდებულო)')
    submit = SubmitField('რეგისტრაცია')

class LoginForm(FlaskForm):
    email = StringField('ელ-ფოსტა', validators=[DataRequired(), Email()])
    password = PasswordField('პაროლი', validators=[DataRequired()])
    submit = SubmitField('შესვლა')


# --- 2. როუტები (Routes) ---

# ა) რეგისტრაციის როუტი
@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    form = RegisterForm()
    if form.validate_on_submit():
        existing_user = User.query.filter((User.email == form.email.data) | (User.username == form.username.data)).first()
        if existing_user:
            flash('მომხმარებელი ამ სახელით ან ელ-ფოსტით უკვე არსებობს!', 'danger')
            return redirect(url_for('auth.register'))
        
        hashed_pw = generate_password_hash(form.password.data)
        
        new_user = User(
            username=form.username.data,
            email=form.email.data,
            password_hash=hashed_pw,
            bio=form.bio.data
        )
        db.session.add(new_user)
        db.session.commit()
        
        flash('რეგისტრაცია წარმატებით დასრულდა! შეგიძლიათ შეხვიდეთ სისტემაში.', 'success')
        return redirect(url_for('auth.login'))
        
    return render_template('register.html', form=form)

# ბ) სისტემაში შესვლის როუტი
@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        
        if user and check_password_hash(user.password_hash, form.password.data):
            session['user_id'] = user.id
            session['username'] = user.username
            flash(f'მოგესალმებით, {user.username}!', 'success')
            return redirect(url_for('home'))
            
        flash('არასწორი ელ-ფოსტა ან პაროლი!', 'danger')
        
    return render_template('login.html', form=form)

# გ) სისტემიდან გამოსვლის როუტი
@auth_bp.route('/logout')
def logout():
    session.pop('user_id', None)
    session.pop('username', None)
    flash('თქვენ გამოხვედით სისტემიდან.', 'info')
    return redirect(url_for('auth.login'))