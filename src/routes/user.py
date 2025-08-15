from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from src.models.user import db, User, Profile

user_bp = Blueprint('user', __name__)

@user_bp.route('/profile', methods=['GET', 'PUT'])
@jwt_required()
def manage_profile():
    try:
        user_id = get_jwt_identity()
        user = User.query.get(user_id)
        
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        if request.method == 'PUT':
            data = request.get_json()
            
            # Update or create profile
            if not user.profile:
                profile = Profile(user_id=user_id)
                db.session.add(profile)
            else:
                profile = user.profile
            
            # Update profile fields
            if 'name' in data:
                profile.name = data['name']
            if 'age' in data:
                profile.age = data['age']
            if 'weight' in data:
                profile.weight = data['weight']
            if 'height' in data:
                profile.height = data['height']
            if 'fitness_goals' in data:
                profile.fitness_goals = data['fitness_goals']
            
            db.session.commit()
            
            return jsonify({
                'message': 'Profile updated successfully',
                'profile': profile.to_dict()
            }), 200
        
        else:
            # Get profile
            profile_data = user.profile.to_dict() if user.profile else None
            
            return jsonify({
                'user': user.to_dict(),
                'profile': profile_data
            }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@user_bp.route('/subscription', methods=['GET'])
@jwt_required()
def get_subscription_info():
    try:
        user_id = get_jwt_identity()
        user = User.query.get(user_id)
        
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        subscription_info = {
            'is_premium': user.is_premium,
            'plan_type': 'Premium' if user.is_premium else 'Free',
            'features': {
                'barcode_scanning': user.is_premium,
                'ai_suggestions': user.is_premium,
                'detailed_analytics': user.is_premium,
                'ad_free_experience': user.is_premium,
                'premium_workouts': user.is_premium
            }
        }
        
        return jsonify({
            'subscription': subscription_info
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500
