
from flask import Flask, render_template
from database import db

app = Flask(__name__)

app.config["SECRET_KEY"] = "gabriel-chave-local"
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///supermercado.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db.init_app(app)

@app.route("/")
def inicio():
    return render_template("login.html")

@app.route("/dashboard")
def dashboard():
    return render_template("dashboard.html")

if __name__ == "__main__":
    with app.app_context():
        db.create_all()

    app.run(debug=True)
