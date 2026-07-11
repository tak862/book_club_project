from functools import wraps
from flask import session, flash, redirect, url_for

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # ვამოწმებთ, არის თუ არა მომხმარებლის ID სესიაში (ანუ შესულია თუ არა სისტემაში)
        if 'user_id' not in session:
            flash('ამ მოქმედების შესასრულებლად გთხოვთ გაიაროთ ავტორიზაცია!', 'danger')
            return redirect(url_for('auth.login')) # გადამისამართება ავტორიზაციის გვერდზე
            
        return f(*args, **kwargs)
    return decorated_function