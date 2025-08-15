from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from src.models.user import db, User, ExerciseLog
from datetime import datetime, date

exercise_bp = Blueprint('exercise', __name__)

@exercise_bp.route('/log', methods=['POST'])
@jwt_required()
def log_exercise():
    try:
        user_id = get_jwt_identity()
        data = request.get_json()
        
        # Validate required fields
        if not data.get('exercise_name'):
            return jsonify({'error': 'Exercise name is required'}), 400
        
        # Create exercise log entry
        exercise_log = ExerciseLog(
            user_id=user_id,
            exercise_name=data['exercise_name'],
            duration_minutes=data.get('duration_minutes', 0),
            calories_burned=data.get('calories_burned', 0)
        )
        
        db.session.add(exercise_log)
        db.session.commit()
        
        return jsonify({
            'message': 'Exercise logged successfully',
            'exercise_log': exercise_log.to_dict()
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@exercise_bp.route('/logs', methods=['GET'])
@jwt_required()
def get_exercise_logs():
    try:
        user_id = get_jwt_identity()
        
        # Get date filter if provided
        date_str = request.args.get('date')
        if date_str:
            try:
                filter_date = datetime.strptime(date_str, '%Y-%m-%d').date()
                exercise_logs = ExerciseLog.query.filter(
                    ExerciseLog.user_id == user_id,
                    db.func.date(ExerciseLog.created_at) == filter_date
                ).order_by(ExerciseLog.created_at.desc()).all()
            except ValueError:
                return jsonify({'error': 'Invalid date format. Use YYYY-MM-DD'}), 400
        else:
            # Get today's logs by default
            today = date.today()
            exercise_logs = ExerciseLog.query.filter(
                ExerciseLog.user_id == user_id,
                db.func.date(ExerciseLog.created_at) == today
            ).order_by(ExerciseLog.created_at.desc()).all()
        
        return jsonify({
            'exercise_logs': [log.to_dict() for log in exercise_logs]
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@exercise_bp.route('/library', methods=['GET'])
@jwt_required()
def get_exercise_library():
    try:
        user_id = get_jwt_identity()
        user = User.query.get(user_id)
        
        # Basic exercises for all users
        basic_exercises = [
            {'name': 'Push-ups', 'category': 'Strength', 'calories_per_minute': 8},
            {'name': 'Running', 'category': 'Cardio', 'calories_per_minute': 12},
            {'name': 'Walking', 'category': 'Cardio', 'calories_per_minute': 4},
            {'name': 'Squats', 'category': 'Strength', 'calories_per_minute': 6},
            {'name': 'Jumping Jacks', 'category': 'Cardio', 'calories_per_minute': 10}
        ]
        
        # Premium exercises for premium users
        premium_exercises = [
            {'name': 'HIIT Training', 'category': 'Cardio', 'calories_per_minute': 15},
            {'name': 'Yoga Flow', 'category': 'Flexibility', 'calories_per_minute': 3},
            {'name': 'Pilates', 'category': 'Strength', 'calories_per_minute': 5},
            {'name': 'Boxing', 'category': 'Cardio', 'calories_per_minute': 13},
            {'name': 'Weightlifting', 'category': 'Strength', 'calories_per_minute': 7}
        ]
        
        exercises = basic_exercises
        if user.is_premium:
            exercises.extend(premium_exercises)
        
        return jsonify({
            'exercises': exercises,
            'is_premium': user.is_premium
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@exercise_bp.route('/workouts', methods=['GET'])
@jwt_required()
def get_workouts():
    try:
        user_id = get_jwt_identity()
        user = User.query.get(user_id)
        
        # Basic workouts for all users
        basic_workouts = [
            {
                'name': 'Beginner Full Body',
                'duration': 30,
                'exercises': ['Push-ups', 'Squats', 'Walking'],
                'difficulty': 'Beginner'
            },
            {
                'name': 'Cardio Blast',
                'duration': 20,
                'exercises': ['Running', 'Jumping Jacks'],
                'difficulty': 'Intermediate'
            }
        ]
        
        # Premium workouts for premium users
        premium_workouts = [
            {
                'name': 'Advanced HIIT',
                'duration': 45,
                'exercises': ['HIIT Training', 'Boxing', 'Burpees'],
                'difficulty': 'Advanced'
            },
            {
                'name': 'Strength & Flexibility',
                'duration': 60,
                'exercises': ['Weightlifting', 'Yoga Flow', 'Pilates'],
                'difficulty': 'Intermediate'
            }
        ]
        
        workouts = basic_workouts
        if user.is_premium:
            workouts.extend(premium_workouts)
        
        return jsonify({
            'workouts': workouts,
            'is_premium': user.is_premium
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

