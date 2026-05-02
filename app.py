from flask import Flask,render_template,request,jsonify
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

app = Flask(__name__)

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///gym.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)
class Exercise(db.Model):
    id = db.Column(db.Integer,primary_key=True)
    exercise_name = db.Column(db.String(50),nullable=False)
    reps = db.Column(db.Integer)
    weight = db.Column(db.Integer)
    date = db.Column(db.DateTime,nullable=False)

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
@app.route("/")
def index():
    return render_template ("index.html")
@app.route("/progress-page")
def progress_page():
    return render_template("progress.html")
@app.route("/progress",methods=["POST"])
def add_exercise():
    data = request.get_json()
    new_exercise = Exercise(exercise_name=data["exercise_name"],
                            reps=data["reps"],
                            weight=data["weight"],
                            date=datetime.strptime(data["date"], "%Y-%m-%d")
                            )
    db.session.add(new_exercise)
    db.session.commit()
    return jsonify(new_exercise.to_dict()), 201
@app.route("/progress",methods=["GET"])
def get_all_exercises():
    exercises=Exercise.query.all()
    return jsonify([exercise.to_dict() for exercise in exercises])
@app.route("/progress/<int:id>",methods=["GET"])
def get_exercise(id):
    exercise = Exercise.query.get(id)
    if exercise:
        return jsonify(exercise.to_dict())
    else:
        return {"message":"Exercise not found"},404
@app.route("/progress/<int:id>",methods=["PUT"])
def update_exercise(id):
    data = request.get_json()
    exercise = Exercise.query.get(id)
    if exercise:
        exercise.exercise_name=data["exercise_name"]
        exercise.reps=data["reps"]
        exercise.weight=data["weight"]
        exercise.date=data["date"]
        db.session.commit()
        return jsonify(exercise.to_dict())
    else:
        return {"message": "exercise not found!"},404
@app.route("/progress/<int:id>",methods=["DELETE"])
def delete_exercise(id):
    exercise=Exercise.query.get(id)
    if exercise:
        db.session.delete(exercise)
        db.session.commit()
        return {"message":"Exercise was deleted successfully"}
    else:
        return {"message": "exercise not found!"},404
if __name__ == '__main__':
    app.run(debug=True)