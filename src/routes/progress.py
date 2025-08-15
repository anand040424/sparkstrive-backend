from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from src.models.user import db, User, FoodLog, ExerciseLog
from datetime import datetime, date, timedelta
from sqlalchemy import func

progress_bp = Blueprint('progress', __name__)

@progress_bp.route('/summary', methods=['GET'])
@jwt_required()
def get_progress_summary():
    try:
        user_id = get_jwt_identity()
        user = User.query.get(user_id)
        
        # Get today's data
        today = date.today()
        
        # Calculate today's calories consumed
        today_food = db.session.query(func.sum(FoodLog.calories)).filter(
            FoodLog.user_id == user_id,
            func.date(FoodLog.created_at) == today
        ).scalar() or 0
        
        # Calculate today's calories burned
        today_exercise = db.session.query(func.sum(ExerciseLog.calories_burned)).filter(
            ExerciseLog.user_id == user_id,
            func.date(ExerciseLog.created_at) == today
        ).scalar() or 0
        
        # Calculate today's exercise duration
        today_duration = db.session.query(func.sum(ExerciseLog.duration_minutes)).filter(
            ExerciseLog.user_id == user_id,
            func.date(ExerciseLog.created_at) == today
        ).scalar() or 0
        
        summary = {
            'calories_consumed': today_food,
            'calories_burned': today_exercise,
            'net_calories': today_food - today_exercise,
            'exercise_duration': today_duration,
            'date': today.isoformat()
        }
        
        return jsonify({
            'summary': summary,
            'is_premium': user.is_premium
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@progress_bp.route('/analytics', methods=['GET'])
@jwt_required()
def get_detailed_analytics():
    try:
        user_id = get_jwt_identity()
        user = User.query.get(user_id)
        
        # Check if user is premium
        if not user.is_premium:
            return jsonify({'error': 'Detailed analytics are a premium feature'}), 403
        
        # Get date range (default to last 30 days)
        days = int(request.args.get('days', 30))
        end_date = date.today()
        start_date = end_date - timedelta(days=days)
        
        # Get daily food data
        food_data = db.session.query(
            func.date(FoodLog.created_at).label('date'),
            func.sum(FoodLog.calories).label('calories'),
            func.sum(FoodLog.protein).label('protein'),
            func.sum(FoodLog.carbs).label('carbs'),
            func.sum(FoodLog.fats).label('fats')
        ).filter(
            FoodLog.user_id == user_id,
            func.date(FoodLog.created_at) >= start_date,
            func.date(FoodLog.created_at) <= end_date
        ).group_by(func.date(FoodLog.created_at)).all()
        
        # Get daily exercise data
        exercise_data = db.session.query(
            func.date(ExerciseLog.created_at).label('date'),
            func.sum(ExerciseLog.calories_burned).label('calories_burned'),
            func.sum(ExerciseLog.duration_minutes).label('duration')
        ).filter(
            ExerciseLog.user_id == user_id,
            func.date(ExerciseLog.created_at) >= start_date,
            func.date(ExerciseLog.created_at) <= end_date
        ).group_by(func.date(ExerciseLog.created_at)).all()
        
        # Format data for charts
        food_chart = []
        for row in food_data:
            food_chart.append({
                'date': row.date.isoformat(),
                'calories': float(row.calories or 0),
                'protein': float(row.protein or 0),
                'carbs': float(row.carbs or 0),
                'fats': float(row.fats or 0)
            })
        
        exercise_chart = []
        for row in exercise_data:
            exercise_chart.append({
                'date': row.date.isoformat(),
                'calories_burned': float(row.calories_burned or 0),
                'duration': int(row.duration or 0)
            })
        
        # Calculate averages
        total_days = len(food_chart) if food_chart else 1
        avg_calories = sum(day['calories'] for day in food_chart) / total_days if food_chart else 0
        avg_exercise = sum(day['duration'] for day in exercise_chart) / total_days if exercise_chart else 0
        
        analytics = {
            'food_data': food_chart,
            'exercise_data': exercise_chart,
            'averages': {
                'daily_calories': round(avg_calories, 2),
                'daily_exercise_minutes': round(avg_exercise, 2)
            },
            'date_range': {
                'start': start_date.isoformat(),
                'end': end_date.isoformat()
            }
        }
        
        return jsonify({
            'analytics': analytics
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@progress_bp.route('/goals', methods=['GET', 'POST'])
@jwt_required()
def manage_goals():
    try:
        user_id = get_jwt_identity()
        user = User.query.get(user_id)
        
        if request.method == 'POST':
            data = request.get_json()
            
            # Update user's fitness goals
            if user.profile:
                user.profile.fitness_goals = data.get('fitness_goals', user.profile.fitness_goals)
            else:
                from src.models.user import Profile
                profile = Profile(user_id=user_id, fitness_goals=data.get('fitness_goals'))
                db.session.add(profile)
            
            db.session.commit()
            
            return jsonify({
                'message': 'Goals updated successfully',
                'goals': user.profile.fitness_goals if user.profile else None
            }), 200
        
        else:
            # Get current goals
            goals = user.profile.fitness_goals if user.profile else None
            
            return jsonify({
                'goals': goals
            }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

