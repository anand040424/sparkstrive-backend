from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from src.models.user import db, User

health_tips_bp = Blueprint('health_tips', __name__)

@health_tips_bp.route('/', methods=['GET'])
@jwt_required()
def get_health_tips():
    try:
        user_id = get_jwt_identity()
        user = User.query.get(user_id)
        
        # Sample health tips
        health_tips = [
            {
                'id': 1,
                'title': 'Stay Hydrated',
                'content': 'Drink at least 8 glasses of water daily to maintain proper hydration and support your metabolism.',
                'category': 'Nutrition',
                'read_time': '2 min'
            },
            {
                'id': 2,
                'title': 'Get Enough Sleep',
                'content': 'Aim for 7-9 hours of quality sleep each night to support recovery and maintain energy levels.',
                'category': 'Wellness',
                'read_time': '3 min'
            },
            {
                'id': 3,
                'title': 'Eat Protein with Every Meal',
                'content': 'Include a source of protein in each meal to support muscle growth and keep you feeling full.',
                'category': 'Nutrition',
                'read_time': '4 min'
            },
            {
                'id': 4,
                'title': 'Take Rest Days',
                'content': 'Allow your body to recover with at least one rest day per week from intense exercise.',
                'category': 'Exercise',
                'read_time': '3 min'
            }
        ]
        
        # Premium tips for premium users
        premium_tips = [
            {
                'id': 5,
                'title': 'Advanced Meal Timing',
                'content': 'Learn about nutrient timing and how to optimize your meals around your workouts for maximum results.',
                'category': 'Premium Nutrition',
                'read_time': '8 min',
                'is_premium': True
            },
            {
                'id': 6,
                'title': 'Personalized Recovery Strategies',
                'content': 'Discover advanced recovery techniques including cold therapy, compression, and targeted stretching.',
                'category': 'Premium Wellness',
                'read_time': '10 min',
                'is_premium': True
            }
        ]
        
        # Add ads for free users
        ads = []
        if not user.is_premium:
            ads = [
                {
                    'type': 'banner',
                    'title': 'Premium Protein Powder',
                    'description': 'Get 20% off your first order',
                    'link': '#',
                    'image': 'protein-ad.jpg'
                },
                {
                    'type': 'affiliate',
                    'title': 'Fitness Tracker Watch',
                    'description': 'Track your progress with this amazing fitness watch',
                    'price': '$199.99',
                    'link': '#',
                    'image': 'watch-ad.jpg'
                }
            ]
        
        # Include premium tips for premium users
        all_tips = health_tips
        if user.is_premium:
            all_tips.extend(premium_tips)
        
        return jsonify({
            'tips': all_tips,
            'ads': ads,
            'is_premium': user.is_premium
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@health_tips_bp.route('/<int:tip_id>', methods=['GET'])
@jwt_required()
def get_health_tip_detail(tip_id):
    try:
        user_id = get_jwt_identity()
        user = User.query.get(user_id)
        
        # Mock detailed tip content
        tip_details = {
            1: {
                'id': 1,
                'title': 'Stay Hydrated',
                'content': '''
                <h2>The Importance of Hydration</h2>
                <p>Water is essential for every function in your body. Here's why staying hydrated is crucial for your fitness journey:</p>
                <ul>
                    <li>Regulates body temperature</li>
                    <li>Transports nutrients to cells</li>
                    <li>Removes waste products</li>
                    <li>Lubricates joints</li>
                    <li>Supports metabolism</li>
                </ul>
                <h3>How Much Water Do You Need?</h3>
                <p>The general recommendation is 8 glasses (64 ounces) per day, but this can vary based on:</p>
                <ul>
                    <li>Activity level</li>
                    <li>Climate</li>
                    <li>Overall health</li>
                    <li>Body size</li>
                </ul>
                ''',
                'category': 'Nutrition',
                'read_time': '2 min'
            }
        }
        
        tip = tip_details.get(tip_id)
        if not tip:
            return jsonify({'error': 'Tip not found'}), 404
        
        # Check if tip is premium and user has access
        if tip.get('is_premium') and not user.is_premium:
            return jsonify({'error': 'This is a premium tip. Upgrade to access.'}), 403
        
        return jsonify({
            'tip': tip,
            'is_premium': user.is_premium
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

