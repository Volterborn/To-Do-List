# app.py
from flask import Flask, render_template, request, redirect, url_for, flash
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from models import db, User, Task  # On importe nos modèles

app = Flask(__name__)
app.config['SECRET_KEY'] = 'une_cle_secrete_tres_difficile'  # Change ça en prod !
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///todo.db'

# Initialisation des extensions
db.init_app(app)
login_manager = LoginManager()
login_manager.login_view = 'login'  # Où rediriger si l'utilisateur n'est pas connecté
login_manager.init_app(app)


# Fonction pour charger l'utilisateur dans la session
@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


# --- ROUTES ---

@app.route('/')
def home():
    return render_template('login.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        hashed_password = generate_password_hash(password, method='pbkdf2:sha256')

        new_user = User(username=username, password_hash=hashed_password)

        try:
            db.session.add(new_user)
            db.session.commit()
            login_user(new_user)
            return redirect(url_for('dashboard'))
        except Exception as e:
            print(e)
            flash("Erreur technique : " + str(e))

    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        user = User.query.filter_by(username=request.form['username']).first()
        if user and check_password_hash(user.password_hash, request.form['password']):
            login_user(user)
            return redirect(url_for('dashboard'))
        else:
            flash('Login invalide.')

    return render_template('login.html')


@app.route('/dashboard', methods=['GET', 'POST'])
@login_required  # Route protégée !
def dashboard():
    if request.method == 'POST':
        task_content = request.form['content']

        new_task = Task(content=task_content, author=current_user)

        try:
            db.session.add(new_task)
            db.session.commit()
            return redirect('/dashboard')
        except:
            return 'Erreur lors de l\'ajout'

    user_tasks = Task.query.filter_by(user_id=current_user.id).order_by(Task.date_created).all()
    return render_template('dashboard.html', tasks=user_tasks, name=current_user.username)


@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

@app.route('/delete/<int:id>')
@login_required
def delete(id):

    task_to_delete = db.session.get(Task, id)

    if task_to_delete and task_to_delete.user_id == current_user.id:
        try:
            db.session.delete(task_to_delete)
            db.session.commit()
            flash("Tâche supprimée !")
        except:
            flash("Il y a eu un problème lors de la suppression.")
    else:
        flash("Action non autorisée.")

    return redirect(url_for('dashboard'))


@app.route('/update/<int:id>', methods=['GET', 'POST'])
@login_required
def update(id):
    task = db.session.get(Task, id)

    if not task or task.user_id != current_user.id:
        flash("Action non autorisée.")
        return redirect(url_for('dashboard'))


    if request.method == 'POST':
        task.content = request.form['content']

        try:
            db.session.commit()
            return redirect(url_for('dashboard'))
        except:
            return 'Erreur lors de la modification...'

    return render_template('update.html', task=task)


@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    if request.method == 'POST':
        new_username = request.form.get('username')
        new_password = request.form.get('password')

        # 1. Gestion du changement de PSEUDO
        if new_username and new_username != current_user.username:
            existing_user = User.query.filter_by(username=new_username).first()
            if existing_user:
                flash("Ce nom d'utilisateur est déjà pris.")
                return redirect(url_for('profile'))
            else:
                current_user.username = new_username

        # 2. Gestion du changement de MOT DE PASSE
        if new_password:
            current_user.password_hash = generate_password_hash(new_password, method='pbkdf2:sha256')

        try:
            db.session.commit()
            flash("Profil mis à jour avec succès !")
        except:
            flash("Une erreur est survenue.")

    return render_template('profile.html')


@app.route('/delete_account')
@login_required
def delete_account():
    try:
        # On récupère l'objet utilisateur correspondant à celui connecté
        user = db.session.get(User, current_user.id)

        if user:
            # On supprime JUSTE l'utilisateur.
            # Grâce au "cascade" dans models.py, SQLAlchemy supprimera les tâches tout seul !
            db.session.delete(user)
            db.session.commit()
        logout_user()

        flash("Votre compte a été définitivement supprimé.")
        return redirect(url_for('register'))

    except Exception as e:
        print("ERREUR SUPPRESSION :", e)
        db.session.rollback()
        flash("Une erreur est survenue lors de la suppression.")
        return redirect(url_for('dashboard'))

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)