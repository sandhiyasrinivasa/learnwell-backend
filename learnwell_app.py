from flask import Flask, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, date
import json
import pymysql
import os
pymysql.install_as_MySQLdb()

app = Flask(__name__)
CORS(app)

# ✅ Reads from Railway environment variable
db_url = os.environ.get('DATABASE_URL', '')
app.config['SQLALCHEMY_DATABASE_URI'] = db_url
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = 'learnwell_secret'

db = SQLAlchemy(app)


# ─────────────────────────────────────────
# MODELS
# ─────────────────────────────────────────

class User(db.Model):
    __tablename__ = 'users'
    id          = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name        = db.Column(db.String(255), nullable=False)
    email       = db.Column(db.String(255), unique=True, nullable=False)
    password    = db.Column(db.String(255), nullable=False)
    role        = db.Column(db.String(20),  default='Student')
    department  = db.Column(db.String(20),  default='CSE')
    year        = db.Column(db.Integer,     default=1)
    points      = db.Column(db.Integer,     default=0)
    streak_days = db.Column(db.Integer,     default=0)
    created_at  = db.Column(db.DateTime, default=datetime.utcnow)

class ActiveSession(db.Model):
    __tablename__ = 'active_sessions'
    id       = db.Column(db.Integer, primary_key=True, autoincrement=True)
    email    = db.Column(db.String(255), nullable=False)
    login_at = db.Column(db.DateTime, default=datetime.utcnow)

class Subject(db.Model):
    __tablename__ = 'subjects'
    id         = db.Column(db.Integer, primary_key=True, autoincrement=True)
    department = db.Column(db.String(20),  nullable=False)
    code       = db.Column(db.String(20),  unique=True, nullable=False)
    name       = db.Column(db.String(255), nullable=False)
    icon       = db.Column(db.String(50),  nullable=True)
    color      = db.Column(db.String(20),  nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Note(db.Model):
    __tablename__ = 'notes'
    id           = db.Column(db.Integer, primary_key=True, autoincrement=True)
    subject_code = db.Column(db.String(20),  nullable=False)
    heading      = db.Column(db.String(255), nullable=False)
    body         = db.Column(db.Text, nullable=False)
    position     = db.Column(db.Integer, default=0)
    created_at   = db.Column(db.DateTime, default=datetime.utcnow)

class Question(db.Model):
    __tablename__ = 'questions'
    id           = db.Column(db.Integer, primary_key=True, autoincrement=True)
    subject_code = db.Column(db.String(20),  nullable=False)
    question     = db.Column(db.String(500), nullable=False)
    options      = db.Column(db.Text, nullable=False)
    answer_index = db.Column(db.Integer, nullable=False)
    created_at   = db.Column(db.DateTime, default=datetime.utcnow)

class QuizAttempt(db.Model):
    __tablename__ = 'quiz_attempts'
    id           = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id      = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    subject_code = db.Column(db.String(20), nullable=False)
    score        = db.Column(db.Integer, nullable=False)
    total        = db.Column(db.Integer, nullable=False)
    percent      = db.Column(db.Numeric(5, 2), default=0.00)
    attempted_at = db.Column(db.DateTime, default=datetime.utcnow)

class Mood(db.Model):
    __tablename__ = 'moods'
    id         = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id    = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    mood       = db.Column(db.String(50), nullable=False)
    emoji      = db.Column(db.String(10), nullable=True)
    note       = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Badge(db.Model):
    __tablename__ = 'badges'
    id        = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id   = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    badge     = db.Column(db.String(100), nullable=False)
    earned_at = db.Column(db.DateTime, default=datetime.utcnow)


# ─────────────────────────────────────────
# AUTH
# ─────────────────────────────────────────

@app.route('/signup', methods=['POST'])
def signup():
    try:
        data     = request.get_json()
        required = ['name', 'email', 'password']
        if not data or not all(k in data for k in required):
            return jsonify({'error': 'Missing required fields'}), 400
        if User.query.filter_by(email=data['email']).first():
            return jsonify({'error': 'Email already registered'}), 409
        new_user = User(
            name=data['name'], email=data['email'],
            password=generate_password_hash(data['password']),
            role=data.get('role', 'Student'),
            department=data.get('department', 'CSE'),
            year=data.get('year', 1)
        )
        db.session.add(new_user)
        db.session.commit()
        return jsonify({'message': 'User registered successfully', 'id': new_user.id}), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'Server error: {str(e)}'}), 500


@app.route('/login', methods=['POST'])
def login():
    try:
        data = request.get_json()
        if not data or 'email' not in data or 'password' not in data:
            return jsonify({'error': 'Email and password required'}), 400
        user = User.query.filter_by(email=data['email']).first()
        if not user or not check_password_hash(user.password, data['password']):
            return jsonify({'error': 'Invalid credentials'}), 401
        session = ActiveSession(email=user.email)
        db.session.add(session)
        db.session.commit()
        return jsonify({'message': 'Login successful', 'user': {
            'id': user.id, 'name': user.name, 'email': user.email,
            'role': user.role, 'department': user.department, 'year': user.year,
            'points': user.points, 'streak_days': user.streak_days
        }}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'Server error: {str(e)}'}), 500


@app.route('/get_current_user', methods=['GET'])
def get_current_user():
    try:
        last = ActiveSession.query.order_by(ActiveSession.id.desc()).first()
        if not last:
            return jsonify({'error': 'No active user found'}), 404
        user = User.query.filter_by(email=last.email).first()
        if not user:
            return jsonify({'error': 'User not found'}), 404
        return jsonify({
            'id': user.id, 'name': user.name, 'email': user.email,
            'role': user.role, 'department': user.department, 'year': user.year,
            'points': user.points, 'streak_days': user.streak_days
        }), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/logout', methods=['POST'])
def logout():
    try:
        data  = request.get_json()
        email = data.get('email') if data else None
        if not email:
            return jsonify({'error': 'Email required'}), 400
        ActiveSession.query.filter_by(email=email).delete()
        db.session.commit()
        return jsonify({'message': 'Logged out successfully'}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


# ─────────────────────────────────────────
# PROFILE
# ─────────────────────────────────────────

@app.route('/profile/<int:user_id>', methods=['GET'])
def get_profile(user_id):
    try:
        user = User.query.get(user_id)
        if not user:
            return jsonify({'error': 'User not found'}), 404
        return jsonify({
            'id': user.id, 'name': user.name, 'email': user.email,
            'role': user.role, 'department': user.department, 'year': user.year,
            'points': user.points, 'streak_days': user.streak_days,
            'created_at': user.created_at.strftime('%d %b %Y')
        }), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/profile/<int:user_id>', methods=['PUT'])
def update_profile(user_id):
    try:
        data = request.get_json()
        user = User.query.get(user_id)
        if not user:
            return jsonify({'error': 'User not found'}), 404
        user.name       = data.get('name',       user.name)
        user.department = data.get('department', user.department)
        user.year       = data.get('year',       user.year)
        db.session.commit()
        return jsonify({'message': 'Profile updated'}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


# ─────────────────────────────────────────
# SUBJECTS
# ─────────────────────────────────────────

@app.route('/subjects', methods=['GET'])
def get_subjects():
    try:
        department = request.args.get('department')
        query      = Subject.query
        if department:
            query = query.filter(Subject.department.in_(['COMMON', department]))
        subjects = query.order_by(Subject.department.asc(), Subject.id.asc()).all()
        result = []
        for s in subjects:
            result.append({
                'id': s.id, 'department': s.department, 'code': s.code,
                'name': s.name, 'icon': s.icon, 'color': s.color,
                'note_count':     Note.query.filter_by(subject_code=s.code).count(),
                'question_count': Question.query.filter_by(subject_code=s.code).count()
            })
        return jsonify(result), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/subjects', methods=['POST'])
def add_subject():
    try:
        data     = request.get_json()
        required = ['department', 'code', 'name']
        if not data or not all(k in data for k in required):
            return jsonify({'error': 'Missing required fields'}), 400
        if Subject.query.filter_by(code=data['code']).first():
            return jsonify({'error': 'Subject code already exists'}), 409
        subject = Subject(
            department=data['department'], code=data['code'], name=data['name'],
            icon=data.get('icon', ''), color=data.get('color', '')
        )
        db.session.add(subject)
        db.session.commit()
        return jsonify({'message': 'Subject added', 'id': subject.id}), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@app.route('/subjects/<int:subject_id>', methods=['DELETE'])
def delete_subject(subject_id):
    try:
        subject = Subject.query.get(subject_id)
        if not subject:
            return jsonify({'error': 'Subject not found'}), 404
        Note.query.filter_by(subject_code=subject.code).delete()
        Question.query.filter_by(subject_code=subject.code).delete()
        db.session.delete(subject)
        db.session.commit()
        return jsonify({'message': 'Subject deleted'}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


# ─────────────────────────────────────────
# NOTES
# ─────────────────────────────────────────

@app.route('/notes/<subject_code>', methods=['GET'])
def get_notes(subject_code):
    try:
        notes = Note.query.filter_by(subject_code=subject_code)\
            .order_by(Note.position.asc(), Note.id.asc()).all()
        return jsonify([{
            'id': n.id, 'heading': n.heading, 'body': n.body, 'position': n.position
        } for n in notes]), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/notes', methods=['POST'])
def add_note():
    try:
        data     = request.get_json()
        required = ['subject_code', 'heading', 'body']
        if not data or not all(k in data for k in required):
            return jsonify({'error': 'Missing required fields'}), 400
        count = Note.query.filter_by(subject_code=data['subject_code']).count()
        note  = Note(
            subject_code=data['subject_code'], heading=data['heading'],
            body=data['body'], position=data.get('position', count)
        )
        db.session.add(note)
        db.session.commit()
        return jsonify({'message': 'Note added', 'id': note.id}), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@app.route('/notes/<int:note_id>', methods=['DELETE'])
def delete_note(note_id):
    try:
        note = Note.query.get(note_id)
        if not note:
            return jsonify({'error': 'Note not found'}), 404
        db.session.delete(note)
        db.session.commit()
        return jsonify({'message': 'Note deleted'}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


# ─────────────────────────────────────────
# QUESTIONS / MCQs
# ─────────────────────────────────────────

@app.route('/questions/<subject_code>', methods=['GET'])
def get_questions(subject_code):
    try:
        qs = Question.query.filter_by(subject_code=subject_code)\
            .order_by(Question.id.asc()).all()
        return jsonify([{
            'id': q.id, 'question': q.question,
            'options': json.loads(q.options) if q.options else [],
            'answer_index': q.answer_index
        } for q in qs]), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/questions', methods=['POST'])
def add_question():
    try:
        data     = request.get_json()
        required = ['subject_code', 'question', 'options', 'answer_index']
        if not data or not all(k in data for k in required):
            return jsonify({'error': 'Missing required fields'}), 400
        if not isinstance(data['options'], list) or len(data['options']) < 2:
            return jsonify({'error': 'At least 2 options required'}), 400
        q = Question(
            subject_code=data['subject_code'], question=data['question'],
            options=json.dumps(data['options']),
            answer_index=data['answer_index']
        )
        db.session.add(q)
        db.session.commit()
        return jsonify({'message': 'Question added', 'id': q.id}), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@app.route('/questions/<int:question_id>', methods=['DELETE'])
def delete_question(question_id):
    try:
        q = Question.query.get(question_id)
        if not q:
            return jsonify({'error': 'Question not found'}), 404
        db.session.delete(q)
        db.session.commit()
        return jsonify({'message': 'Question deleted'}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


# ─────────────────────────────────────────
# QUIZ ATTEMPTS
# ─────────────────────────────────────────

@app.route('/quiz_attempts', methods=['POST'])
def add_quiz_attempt():
    try:
        data     = request.get_json()
        required = ['user_id', 'subject_code', 'score', 'total']
        if not data or not all(k in data for k in required):
            return jsonify({'error': 'Missing required fields'}), 400
        score   = int(data['score'])
        total   = int(data['total'])
        percent = round((score / total) * 100, 2) if total > 0 else 0
        attempt = QuizAttempt(
            user_id=data['user_id'], subject_code=data['subject_code'],
            score=score, total=total, percent=percent
        )
        db.session.add(attempt)
        user   = User.query.get(data['user_id'])
        earned = score * 10
        if user:
            user.points = (user.points or 0) + earned
            if score == total and not Badge.query.filter_by(
                    user_id=user.id, badge='Quiz Master').first():
                db.session.add(Badge(user_id=user.id, badge='Quiz Master'))
        db.session.commit()
        return jsonify({'message': 'Attempt saved', 'percent': percent,
                        'points_earned': earned}), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@app.route('/progress/<int:user_id>', methods=['GET'])
def get_progress(user_id):
    try:
        rows = db.session.execute(db.text("""
            SELECT qa.subject_code, s.name, MAX(qa.percent) AS best
            FROM quiz_attempts qa
            JOIN subjects s ON s.code = qa.subject_code
            WHERE qa.user_id = :uid
            GROUP BY qa.subject_code, s.name
            ORDER BY s.name ASC
        """), {'uid': user_id}).fetchall()
        return jsonify([{
            'subject_code': r[0], 'name': r[1], 'percent': float(r[2])
        } for r in rows]), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ─────────────────────────────────────────
# MOODS
# ─────────────────────────────────────────

@app.route('/moods/<int:user_id>', methods=['GET'])
def get_moods(user_id):
    try:
        limit = int(request.args.get('limit', 20))
        moods = Mood.query.filter_by(user_id=user_id)\
            .order_by(Mood.created_at.desc()).limit(limit).all()
        return jsonify([{
            'id': m.id, 'mood': m.mood, 'emoji': m.emoji, 'note': m.note,
            'created_at': m.created_at.strftime('%d %b %Y, %I:%M %p')
        } for m in moods]), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/moods', methods=['POST'])
def add_mood():
    try:
        data     = request.get_json()
        required = ['user_id', 'mood']
        if not data or not all(k in data for k in required):
            return jsonify({'error': 'Missing required fields'}), 400
        mood = Mood(
            user_id=data['user_id'], mood=data['mood'],
            emoji=data.get('emoji', ''), note=data.get('note', '')
        )
        db.session.add(mood)
        user = User.query.get(data['user_id'])
        if user:
            user.points = (user.points or 0) + 5
        db.session.commit()
        return jsonify({'message': 'Mood logged', 'id': mood.id}), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


# ─────────────────────────────────────────
# REWARDS
# ─────────────────────────────────────────

@app.route('/rewards/<int:user_id>', methods=['GET'])
def get_rewards(user_id):
    try:
        user = User.query.get(user_id)
        if not user:
            return jsonify({'error': 'User not found'}), 404
        badges = Badge.query.filter_by(user_id=user_id)\
            .order_by(Badge.earned_at.asc()).all()
        return jsonify({
            'points': user.points, 'streak_days': user.streak_days,
            'badges': [b.badge for b in badges]
        }), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/rewards/<int:user_id>/add_points', methods=['POST'])
def add_points(user_id):
    try:
        data   = request.get_json()
        amount = int(data.get('points', 0)) if data else 0
        user   = User.query.get(user_id)
        if not user:
            return jsonify({'error': 'User not found'}), 404
        user.points = (user.points or 0) + amount
        db.session.commit()
        return jsonify({'message': 'Points added', 'points': user.points}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@app.route('/badges', methods=['POST'])
def award_badge():
    try:
        data = request.get_json()
        if not data or 'user_id' not in data or 'badge' not in data:
            return jsonify({'error': 'Missing required fields'}), 400
        if Badge.query.filter_by(user_id=data['user_id'], badge=data['badge']).first():
            return jsonify({'message': 'Badge already earned'}), 200
        db.session.add(Badge(user_id=data['user_id'], badge=data['badge']))
        db.session.commit()
        return jsonify({'message': 'Badge awarded'}), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


# ─────────────────────────────────────────
# DASHBOARD
# ─────────────────────────────────────────

@app.route('/dashboard/<int:user_id>', methods=['GET'])
def get_dashboard(user_id):
    try:
        user = User.query.get(user_id)
        if not user:
            return jsonify({'error': 'User not found'}), 404
        badges         = Badge.query.filter_by(user_id=user_id).all()
        subjects_count = Subject.query.filter(
            Subject.department.in_(['COMMON', user.department])).count()
        recent_moods   = Mood.query.filter_by(user_id=user_id)\
            .order_by(Mood.created_at.desc()).limit(5).all()
        rows = db.session.execute(db.text("""
            SELECT qa.subject_code, s.name, MAX(qa.percent) AS best
            FROM quiz_attempts qa
            JOIN subjects s ON s.code = qa.subject_code
            WHERE qa.user_id = :uid
            GROUP BY qa.subject_code, s.name
        """), {'uid': user_id}).fetchall()
        return jsonify({
            'name': user.name, 'department': user.department, 'year': user.year,
            'points': user.points, 'streak_days': user.streak_days,
            'badges': [b.badge for b in badges],
            'subjects_count': subjects_count,
            'recent_moods': [{
                'mood': m.mood, 'emoji': m.emoji,
                'created_at': m.created_at.strftime('%d %b, %I:%M %p')
            } for m in recent_moods],
            'progress': [{
                'subject_code': r[0], 'name': r[1], 'percent': float(r[2])
            } for r in rows]
        }), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(debug=False, host='0.0.0.0', port=port)
