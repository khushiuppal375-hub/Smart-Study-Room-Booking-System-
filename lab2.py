#from flask import render_template
from app import app, db, login 
from app.models import User,Room
from flask_login import current_user

@login.user_loader
def load_user(id):
    return User.query.get(int(id))


@app.shell_context_processor
def make_shell_context():
    return {'db': db, 'User': User,'Room':Room}


if __name__ == '__main__':
    app.debug=True
    app.run(host='127.0.0.1', port=5000)