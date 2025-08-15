from flask import Blueprint, request, jsonify, session
from datetime import datetime, timedelta
from sqlalchemy import func, desc
from ..models.user import User, FoodLog, ExerciseLog, db
from ..models.admin import Admin, Revenue, UserActivity, AppSettings, PaymentSettings
from .admin_auth import admin_required, super_admin_required

admin_dashboard_bp = Blueprint('admin_dashboard', __name__)

@admin_dashboard_bp.route('/api/admin/dashboard/stats', methods=['GET'])
@admin_required
def get_dashboard_stats():
    try:
        # Get date range (default: last 30 days)
        days = request.args.get('days', 30, type=int)
        start_date = datetime.utcnow() - timedelta(days=days)
        
        # User statistics
        total_users = User.query.count()
        new_users = User.query.filter(User.created_at >= start_date).count()
        premium_users = User.query.filter_by(is_premium=True).count()
        active_users = User.query.filter(User.last_login >= start_date).count()
        
        # Revenue statistics
        total_revenue = db.session.query(func.sum(Revenue.amount)).filter(
            Revenue.status == 'completed'
        ).scalar() or 0
        
        recent_revenue = db.session.query(func.sum(Revenue.amount)).filter(
            Revenue.created_at >= start_date,
            Revenue.status == 'completed'
        ).scalar() or 0
        
        # Activity statistics
        total_food_logs = FoodLog.query.count()
        total_exercise_logs = ExerciseLog.query.count()
        recent_food_logs = FoodLog.query.filter(FoodLog.created_at >= start_date).count()
        recent_exercise_logs = ExerciseLog.query.filter(ExerciseLog.created_at >= start_date).count()
        
        # Daily user registrations (last 7 days)
        daily_registrations = []
        for i in range(7):
            day_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=i)
            day_end = day_start + timedelta(days=1)
            count = User.query.filter(
                User.created_at >= day_start,
                User.created_at < day_end
            ).count()
            daily_registrations.append({
                'date': day_start.strftime('%Y-%m-%d'),
                'count': count
            })
        
        # Daily revenue (last 7 days)
        daily_revenue = []
        for i in range(7):
            day_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=i)
            day_end = day_start + timedelta(days=1)
            amount = db.session.query(func.sum(Revenue.amount)).filter(
                Revenue.created_at >= day_start,
                Revenue.created_at < day_end,
                Revenue.status == 'completed'
            ).scalar() or 0
            daily_revenue.append({
                'date': day_start.strftime('%Y-%m-%d'),
                'amount': float(amount)
            })
        
        return jsonify({
            'user_stats': {
                'total_users': total_users,
                'new_users': new_users,
                'premium_users': premium_users,
                'active_users': active_users,
                'premium_percentage': round((premium_users / total_users * 100) if total_users > 0 else 0, 2)
            },
            'revenue_stats': {
                'total_revenue': float(total_revenue),
                'recent_revenue': float(recent_revenue),
                'average_revenue_per_user': round(float(total_revenue) / premium_users if premium_users > 0 else 0, 2)
            },
            'activity_stats': {
                'total_food_logs': total_food_logs,
                'total_exercise_logs': total_exercise_logs,
                'recent_food_logs': recent_food_logs,
                'recent_exercise_logs': recent_exercise_logs
            },
            'charts': {
                'daily_registrations': list(reversed(daily_registrations)),
                'daily_revenue': list(reversed(daily_revenue))
            }
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@admin_dashboard_bp.route('/api/admin/users', methods=['GET'])
@admin_required
def get_users():
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)
        search = request.args.get('search', '')
        filter_type = request.args.get('filter', 'all')  # all, premium, free, active, inactive
        
        query = User.query
        
        # Apply search filter
        if search:
            query = query.filter(
                (User.username.contains(search)) |
                (User.email.contains(search))
            )
        
        # Apply type filter
        if filter_type == 'premium':
            query = query.filter_by(is_premium=True)
        elif filter_type == 'free':
            query = query.filter_by(is_premium=False)
        elif filter_type == 'active':
            week_ago = datetime.utcnow() - timedelta(days=7)
            query = query.filter(User.last_login >= week_ago)
        elif filter_type == 'inactive':
            week_ago = datetime.utcnow() - timedelta(days=7)
            query = query.filter(User.last_login < week_ago)
        
        # Order by creation date (newest first)
        query = query.order_by(desc(User.created_at))
        
        # Paginate
        pagination = query.paginate(
            page=page, per_page=per_page, error_out=False
        )
        
        users = []
        for user in pagination.items:
            user_data = user.to_dict()
            # Add additional stats
            user_data['food_logs_count'] = FoodLog.query.filter_by(user_id=user.id).count()
            user_data['exercise_logs_count'] = ExerciseLog.query.filter_by(user_id=user.id).count()
            users.append(user_data)
        
        return jsonify({
            'users': users,
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': pagination.total,
                'pages': pagination.pages,
                'has_next': pagination.has_next,
                'has_prev': pagination.has_prev
            }
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@admin_dashboard_bp.route('/api/admin/users/<int:user_id>', methods=['GET'])
@admin_required
def get_user_details(user_id):
    try:
        user = User.query.get_or_404(user_id)
        
        # Get user's activity summary
        food_logs = FoodLog.query.filter_by(user_id=user_id).order_by(desc(FoodLog.created_at)).limit(10).all()
        exercise_logs = ExerciseLog.query.filter_by(user_id=user_id).order_by(desc(ExerciseLog.created_at)).limit(10).all()
        
        # Get revenue from this user
        user_revenue = db.session.query(func.sum(Revenue.amount)).filter(
            Revenue.user_id == user_id,
            Revenue.status == 'completed'
        ).scalar() or 0
        
        return jsonify({
            'user': user.to_dict(),
            'stats': {
                'total_food_logs': FoodLog.query.filter_by(user_id=user_id).count(),
                'total_exercise_logs': ExerciseLog.query.filter_by(user_id=user_id).count(),
                'total_revenue': float(user_revenue)
            },
            'recent_activity': {
                'food_logs': [log.to_dict() for log in food_logs],
                'exercise_logs': [log.to_dict() for log in exercise_logs]
            }
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@admin_dashboard_bp.route('/api/admin/users/<int:user_id>/toggle-premium', methods=['POST'])
@admin_required
def toggle_user_premium(user_id):
    try:
        user = User.query.get_or_404(user_id)
        user.is_premium = not user.is_premium
        
        if user.is_premium:
            user.premium_expires_at = datetime.utcnow() + timedelta(days=365)  # 1 year
        else:
            user.premium_expires_at = None
        
        db.session.commit()
        
        return jsonify({
            'message': f'User premium status {"enabled" if user.is_premium else "disabled"}',
            'user': user.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@admin_dashboard_bp.route('/api/admin/revenue', methods=['GET'])
@admin_required
def get_revenue():
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)
        
        query = Revenue.query.order_by(desc(Revenue.created_at))
        pagination = query.paginate(page=page, per_page=per_page, error_out=False)
        
        revenue_data = []
        for revenue in pagination.items:
            revenue_dict = revenue.to_dict()
            # Add user info
            user = User.query.get(revenue.user_id)
            revenue_dict['user'] = {
                'username': user.username,
                'email': user.email
            } if user else None
            revenue_data.append(revenue_dict)
        
        return jsonify({
            'revenue': revenue_data,
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': pagination.total,
                'pages': pagination.pages,
                'has_next': pagination.has_next,
                'has_prev': pagination.has_prev
            }
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@admin_dashboard_bp.route('/api/admin/settings', methods=['GET'])
@admin_required
def get_app_settings():
    try:
        settings = AppSettings.query.all()
        return jsonify({
            'settings': [setting.to_dict() for setting in settings]
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@admin_dashboard_bp.route('/api/admin/settings', methods=['POST'])
@admin_required
def update_app_settings():
    try:
        data = request.get_json()
        admin_id = session['admin_id']
        
        for key, value in data.items():
            setting = AppSettings.query.filter_by(setting_key=key).first()
            if setting:
                setting.setting_value = str(value)
                setting.updated_by = admin_id
                setting.updated_at = datetime.utcnow()
            else:
                setting = AppSettings(
                    setting_key=key,
                    setting_value=str(value),
                    updated_by=admin_id
                )
                db.session.add(setting)
        
        db.session.commit()
        
        return jsonify({'message': 'Settings updated successfully'}), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

