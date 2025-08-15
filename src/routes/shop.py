from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from src.models.user import db, User, WorkoutPlan, PurchasedPlan

shop_bp = Blueprint('shop', __name__)

@shop_bp.route('/plans', methods=['GET'])
@jwt_required()
def get_workout_plans():
    try:
        user_id = get_jwt_identity()
        user = User.query.get(user_id)
        
        # Get all workout plans
        plans = WorkoutPlan.query.all()
        
        # Get user's purchased plans
        purchased_plan_ids = [p.plan_id for p in user.purchased_plans]
        
        plans_data = []
        for plan in plans:
            plan_dict = plan.to_dict()
            plan_dict['is_purchased'] = plan.id in purchased_plan_ids
            plan_dict['can_access'] = (
                plan.id in purchased_plan_ids or 
                (not plan.is_premium_only) or 
                user.is_premium
            )
            plans_data.append(plan_dict)
        
        return jsonify({
            'plans': plans_data,
            'is_premium': user.is_premium
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@shop_bp.route('/purchase', methods=['POST'])
@jwt_required()
def purchase_plan():
    try:
        user_id = get_jwt_identity()
        data = request.get_json()
        
        plan_id = data.get('plan_id')
        if not plan_id:
            return jsonify({'error': 'Plan ID is required'}), 400
        
        # Check if plan exists
        plan = WorkoutPlan.query.get(plan_id)
        if not plan:
            return jsonify({'error': 'Plan not found'}), 404
        
        # Check if user already purchased this plan
        existing_purchase = PurchasedPlan.query.filter_by(
            user_id=user_id, 
            plan_id=plan_id
        ).first()
        
        if existing_purchase:
            return jsonify({'error': 'Plan already purchased'}), 400
        
        # Create purchase record
        purchase = PurchasedPlan(
            user_id=user_id,
            plan_id=plan_id
        )
        
        db.session.add(purchase)
        db.session.commit()
        
        return jsonify({
            'message': 'Plan purchased successfully',
            'purchase': purchase.to_dict()
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@shop_bp.route('/subscription/upgrade', methods=['POST'])
@jwt_required()
def upgrade_to_premium():
    try:
        user_id = get_jwt_identity()
        user = User.query.get(user_id)
        
        if user.is_premium:
            return jsonify({'error': 'User is already premium'}), 400
        
        # In a real app, this would integrate with a payment gateway
        # For now, we'll just simulate the upgrade
        user.is_premium = True
        db.session.commit()
        
        return jsonify({
            'message': 'Successfully upgraded to premium',
            'user': user.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@shop_bp.route('/my-purchases', methods=['GET'])
@jwt_required()
def get_my_purchases():
    try:
        user_id = get_jwt_identity()
        user = User.query.get(user_id)
        
        purchases = [purchase.to_dict() for purchase in user.purchased_plans]
        
        return jsonify({
            'purchases': purchases,
            'is_premium': user.is_premium
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Initialize some sample workout plans
@shop_bp.route('/init-plans', methods=['POST'])
def initialize_plans():
    try:
        # Check if plans already exist
        if WorkoutPlan.query.first():
            return jsonify({'message': 'Plans already initialized'}), 200
        
        sample_plans = [
            WorkoutPlan(
                name='Beginner Strength Training',
                description='A 4-week program designed for beginners to build foundational strength.',
                price=19.99,
                is_premium_only=False
            ),
            WorkoutPlan(
                name='Advanced HIIT Program',
                description='High-intensity interval training for experienced athletes.',
                price=29.99,
                is_premium_only=True
            ),
            WorkoutPlan(
                name='Yoga & Flexibility',
                description='Improve flexibility and mindfulness with this comprehensive yoga program.',
                price=24.99,
                is_premium_only=False
            ),
            WorkoutPlan(
                name='Elite Performance Package',
                description='Complete training system with nutrition and recovery protocols.',
                price=49.99,
                is_premium_only=True
            )
        ]
        
        for plan in sample_plans:
            db.session.add(plan)
        
        db.session.commit()
        
        return jsonify({
            'message': 'Sample workout plans initialized successfully'
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

