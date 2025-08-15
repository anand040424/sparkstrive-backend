from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from src.models.user import db, User, FoodLog
from datetime import datetime, date

food_bp = Blueprint('food', __name__)

@food_bp.route('/log', methods=['POST'])
@jwt_required()
def log_food():
    try:
        user_id = get_jwt_identity()
        data = request.get_json()
        
        # Validate required fields
        if not data.get('food_name'):
            return jsonify({'error': 'Food name is required'}), 400
        
        # Create food log entry
        food_log = FoodLog(
            user_id=user_id,
            food_name=data['food_name'],
            calories=data.get('calories', 0),
            protein=data.get('protein', 0),
            carbs=data.get('carbs', 0),
            fats=data.get('fats', 0)
        )
        
        db.session.add(food_log)
        db.session.commit()
        
        return jsonify({
            'message': 'Food logged successfully',
            'food_log': food_log.to_dict()
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@food_bp.route('/logs', methods=['GET'])
@jwt_required()
def get_food_logs():
    try:
        user_id = get_jwt_identity()
        
        # Get date filter if provided
        date_str = request.args.get('date')
        if date_str:
            try:
                filter_date = datetime.strptime(date_str, '%Y-%m-%d').date()
                food_logs = FoodLog.query.filter(
                    FoodLog.user_id == user_id,
                    db.func.date(FoodLog.created_at) == filter_date
                ).order_by(FoodLog.created_at.desc()).all()
            except ValueError:
                return jsonify({'error': 'Invalid date format. Use YYYY-MM-DD'}), 400
        else:
            # Get today's logs by default
            today = date.today()
            food_logs = FoodLog.query.filter(
                FoodLog.user_id == user_id,
                db.func.date(FoodLog.created_at) == today
            ).order_by(FoodLog.created_at.desc()).all()
        
        return jsonify({
            'food_logs': [log.to_dict() for log in food_logs]
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@food_bp.route('/barcode', methods=['POST'])
@jwt_required()
def scan_barcode():
    try:
        user_id = get_jwt_identity()
        user = User.query.get(user_id)
        
        # Check if user is premium
        if not user.is_premium:
            return jsonify({'error': 'Barcode scanning is a premium feature'}), 403
        
        data = request.get_json()
        barcode = data.get('barcode')
        
        if not barcode:
            return jsonify({'error': 'Barcode is required'}), 400
        
        # Mock barcode scanning functionality
        # In a real app, this would integrate with a food database API
        mock_food_data = {
            'food_name': 'Sample Food Item',
            'calories': 250,
            'protein': 10,
            'carbs': 30,
            'fats': 8
        }
        
        return jsonify({
            'message': 'Barcode scanned successfully',
            'food_data': mock_food_data
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@food_bp.route('/suggestions', methods=['GET'])
@jwt_required()
def get_ai_suggestions():
    try:
        user_id = get_jwt_identity()
        user = User.query.get(user_id)
        
        # Check if user is premium
        if not user.is_premium:
            return jsonify({'error': 'AI suggestions are a premium feature'}), 403
        
        # Mock AI suggestions
        suggestions = [
            {
                'meal': 'Breakfast',
                'suggestion': 'Greek yogurt with berries and granola',
                'calories': 300,
                'reason': 'High in protein and probiotics'
            },
            {
                'meal': 'Lunch',
                'suggestion': 'Grilled chicken salad with quinoa',
                'calories': 450,
                'reason': 'Balanced macronutrients and fiber'
            },
            {
                'meal': 'Dinner',
                'suggestion': 'Salmon with roasted vegetables',
                'calories': 400,
                'reason': 'Rich in omega-3 fatty acids'
            }
        ]
        
        return jsonify({
            'suggestions': suggestions
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

