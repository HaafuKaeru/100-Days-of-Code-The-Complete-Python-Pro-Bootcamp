from flask import Flask, render_template, request, url_for, redirect, flash, send_from_directory
from werkzeug.security import generate_password_hash, check_password_hash
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy import Integer, String
from flask_login import UserMixin, login_user, LoginManager, login_required, current_user, logout_user

app = Flask(__name__)
app.config['SECRET_KEY'] = 'secret-key-goes-here'
app.config['UPLOAD_FOLDER'] = "static/files/"


# CREATE DATABASE

class Base(DeclarativeBase):
    pass


app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///users.db'
db = SQLAlchemy(model_class=Base)
db.init_app(app)


# CREATE TABLE IN DB

class User(UserMixin, db.Model):
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(1000))
    email: Mapped[str] = mapped_column(String(100), unique=True)
    password: Mapped[str] = mapped_column(String(100))


with app.app_context():
    db.create_all()


# Create login manager
login_manager = LoginManager()
login_manager.init_app(app)

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, user_id)


@app.route('/')
def home():
    return render_template("index.html")


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form["name"]
        email = request.form["email"]
        hashed_pass = generate_password_hash(request.form["password"], method="pbkdf2:sha256", salt_length=8)
        new_user = User(name=name, email=email, password=hashed_pass)
        if db.session.execute(db.select(User).where(User.email == email)).scalar_one_or_none():
            flash("You have already registered with this email. Please login.")
            return redirect(url_for("login"))
        db.session.add(new_user)
        db.session.commit()
        login_user(new_user)
        return redirect(url_for("secrets", user=name))
    return render_template("register.html")


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        input_email = request.form["email"]
        input_pass = request.form["password"]
        user = db.session.execute(db.select(User).where(User.email == input_email)).scalar_one_or_none()
        if not user:
            flash("The email does not exist. Please try again.")
            return render_template("login.html")
        if check_password_hash(user.password, input_pass):
            login_user(user)
            return redirect(url_for("secrets", user=user.name))
        else:
            flash("Incorrect credentials. Please try again.")
    return render_template("login.html")


@app.route('/secrets')
@login_required
def secrets():
    username = request.args["user"]
    return render_template("secrets.html", username=username)


@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for("home"))


@app.route('/download')
@login_required
def download():
    return send_from_directory(
        app.config["UPLOAD_FOLDER"], "cheat_sheet.pdf", as_attachment=True
    )


if __name__ == "__main__":
    app.run(debug=True)