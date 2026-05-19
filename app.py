from flask import Flask,render_template,request,jsonify,url_for,redirect,flash
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import os
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from flask_bcrypt import Bcrypt

app = Flask(__name__)

app.config["SQLALCHEMY_DATABASE_URI"] = "postgresql://postgres:Medo1234@localhost:5432/gym_db"
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-secret-key')
db = SQLAlchemy(app)
bcrypt = Bcrypt(app)
class User(db.Model, UserMixin):
    id = db.Column(db.Integer,primary_key=True)
    email = db.Column(db.String(100),nullable=False,unique=True)
    username = db.Column(db.String(20),nullable=False,unique=True)
    password = db.Column(db.String(200),nullable=False)
    exercises = db.relationship("Exercise", backref="user", lazy=True)
class Exercise(db.Model):
    id = db.Column(db.Integer,primary_key=True)
    exercise_name = db.Column(db.String(50),nullable=False)
    reps = db.Column(db.Integer)
    weight = db.Column(db.Integer)
    date = db.Column(db.DateTime,nullable=False)
    
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    def to_dict(self):
      return  {
            "id": self.id,
            "exercise_name" : self.exercise_name,
            "reps": self.reps,
            "weight":self.weight ,
            "date": self.date.strftime("%Y-%m-%d") if self.date else None,
            "day": self.date.strftime("%A"),
            "week": self.date.strftime("%U")
        }
with app.app_context():
    db.create_all()
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"
@login_manager.unauthorized_handler
def unauthorized():
    if request.path.startswith("/progress"):
        return jsonify({"message": "Login required"}), 401
    return redirect(url_for("login"))

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))
@app.route("/")
@login_required
def index():
    return render_template ("index.html")
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":

        if request.is_json:
            data = request.get_json()
            email = data.get("email")
            password = data.get("password")
        else:
            email = request.form.get("email")
            password = request.form.get("password")

        user = User.query.filter_by(email=email).first()

        if user and bcrypt.check_password_hash(user.password, password):
            login_user(user)
            return redirect(url_for("index"))

        flash("Wrong email or password")
        return redirect(url_for("login"))

    return render_template("login.html")
@app.route("/signup",methods=["GET","POST"])
def signup():
    if request.method == "POST":
        data = request.get_json()
        email = data["email"]
        username = data["username"]
        password = data["password"]
      
        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
           return jsonify({"message": "Email already exists"}), 400
        hashed_password = bcrypt.generate_password_hash(password).decode("utf-8")

        new_user = User(
            username=username,
            email=email,
            password=hashed_password  
        )
    
        db.session.add(new_user)
        db.session.commit()

        return jsonify({"message": "Account created successfully"}), 201
    return render_template("signup.html")
@app.route("/progress-page")
@login_required
def progress_page():
    return render_template("progress.html")
@app.route("/progress",methods=["POST"])
@login_required
def add_exercise():
    data = request.get_json()
    new_exercise = Exercise(exercise_name=data["exercise_name"],
                            reps=data["reps"],
                            weight=data["weight"],
                            date=datetime.strptime(data["date"], "%Y-%m-%d"),
                            user_id=current_user.id
                            )
    db.session.add(new_exercise)
    db.session.commit()
    return jsonify(new_exercise.to_dict()), 201
@app.route("/progress",methods=["GET"])
@login_required
def get_all_exercises():
    exercises = Exercise.query.filter_by(user_id=current_user.id).all()
    return jsonify([exercise.to_dict() for exercise in exercises])
@app.route("/progress/<int:id>",methods=["GET"])
@login_required
def get_exercise(id):
    exercise = Exercise.query.get(id)
    if exercise:
        return jsonify(exercise.to_dict())
    else:
        return {"message":"Exercise not found"},404
@app.route("/progress/<int:id>",methods=["PUT"])
@login_required
def update_exercise(id):
    data = request.get_json()
    exercise = Exercise.query.get(id)
    if exercise:
        exercise.exercise_name=data["exercise_name"]
        exercise.reps=data["reps"]
        exercise.weight=data["weight"]
        exercise.date = datetime.strptime(data["date"], "%Y-%m-%d")
        db.session.commit()
        return jsonify(exercise.to_dict())
    else:
        return {"message": "exercise not found!"},404
@app.route("/progress/<int:id>",methods=["DELETE"])
@login_required
def delete_exercise(id):
    exercise=Exercise.query.get(id)
    if exercise:
        db.session.delete(exercise)
        db.session.commit()
        return {"message":"Exercise was deleted successfully"}
    else:
        return {"message": "exercise not found!"},404
@app.route("/progress/<exercise_name>/weekly", methods=["GET"])
@login_required
def weekly_progress(exercise_name):
    exercises = Exercise.query.filter_by(
        user_id=current_user.id,
        exercise_name=exercise_name
    ).order_by(Exercise.date).all()

    result = {}

    for ex in exercises:
        week = ex.date.strftime("%Y-W%U")

        if week not in result:
            result[week] = {
                "week": week,
                "total_reps": 0,
                "max_weight": 0,
                "sessions": 0
            }

        result[week]["total_reps"] += ex.reps
        result[week]["max_weight"] = max(result[week]["max_weight"], ex.weight)
        result[week]["sessions"] += 1

    return jsonify(list(result.values()))
if __name__ == '__main__':
    app.run(debug=True)