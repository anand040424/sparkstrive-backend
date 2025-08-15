from flask import Blueprint, request, jsonify, session
from datetime import datetime
from ..models.admin import Admin, db
import secrets
import string

admin_setup_bp = Blueprint('admin_setup', __name__)

@admin_setup_bp.route('/api/admin/setup/create-owner', methods=['POST'])
def create_owner_admin():
    """Create the owner admin account with specified email"""
    try:
        # Check if owner admin already exists
        owner_admin = Admin.query.filter_by(email='Anandoff28@gmail.com').first()
        if owner_admin:
            return jsonify({
                'error': 'Owner admin already exists',
                'message': 'Use the existing credentials to login'
            }), 400
        
        # Generate temporary password
        temp_password = 'SparkStrive2024!'  # Simple temp password
        
        # Create owner admin
        admin = Admin(
            username='anandoff28',
            email='Anandoff28@gmail.com',
            full_name='App Owner',
            role='super_admin',
            is_active=True
        )
        admin.set_password(temp_password)
        
        db.session.add(admin)
        db.session.commit()
        
        return jsonify({
            'message': 'Owner admin account created successfully',
            'credentials': {
                'email': 'Anandoff28@gmail.com',
                'username': 'anandoff28',
                'temporary_password': temp_password,
                'role': 'super_admin'
            },
            'instructions': [
                '1. Use these credentials to login at /admin/login',
                '2. Change your password immediately after first login',
                '3. Set up payment details in admin dashboard',
                '4. Configure app settings as needed'
            ],
            'admin_login_url': '/admin/login'
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@admin_setup_bp.route('/api/admin/auth/change-password', methods=['POST'])
def change_admin_password():
    """Change admin password (requires current password)"""
    try:
        data = request.get_json()
        current_password = data.get('current_password')
        new_password = data.get('new_password')
        confirm_password = data.get('confirm_password')
        
        if not all([current_password, new_password, confirm_password]):
            return jsonify({'error': 'All password fields are required'}), 400
        
        if new_password != confirm_password:
            return jsonify({'error': 'New passwords do not match'}), 400
        
        if len(new_password) < 8:
            return jsonify({'error': 'Password must be at least 8 characters long'}), 400
        
        # Check if admin is logged in
        if 'admin_id' not in session:
            return jsonify({'error': 'Admin authentication required'}), 401
        
        admin = Admin.query.get(session['admin_id'])
        if not admin:
            return jsonify({'error': 'Admin not found'}), 404
        
        # Verify current password
        if not admin.check_password(current_password):
            return jsonify({'error': 'Current password is incorrect'}), 400
        
        # Update password
        admin.set_password(new_password)
        db.session.commit()
        
        return jsonify({
            'message': 'Password changed successfully',
            'timestamp': datetime.utcnow().isoformat()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@admin_setup_bp.route('/api/admin/auth/login-with-password', methods=['POST'])
def admin_login_with_password():
    """Admin login with username/email and password"""
    try:
        data = request.get_json()
        username_or_email = data.get('username_or_email')
        password = data.get('password')
        
        if not username_or_email or not password:
            return jsonify({'error': 'Username/email and password are required'}), 400
        
        # Find admin by username or email
        admin = Admin.query.filter(
            (Admin.username == username_or_email) | 
            (Admin.email == username_or_email)
        ).filter_by(is_active=True).first()
        
        if admin and admin.check_password(password):
            # Update last login
            admin.last_login = datetime.utcnow()
            db.session.commit()
            
            # Set admin session
            session['admin_id'] = admin.id
            session['admin_username'] = admin.username
            session['admin_email'] = admin.email
            session['admin_role'] = admin.role
            session['is_admin'] = True
            session['auth_method'] = 'password'
            
            return jsonify({
                'message': 'Admin login successful',
                'admin': admin.to_dict(),
                'requires_password_change': password == 'SparkStrive2024!'  # Check if using temp password
            }), 200
        else:
            return jsonify({'error': 'Invalid credentials'}), 401
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@admin_setup_bp.route('/api/admin/setup/initialize-app', methods=['POST'])
def initialize_app_data():
    """Initialize app with sample data and settings"""
    try:
        # Check if admin is logged in
        if 'admin_id' not in session or session.get('admin_role') != 'super_admin':
            return jsonify({'error': 'Super admin access required'}), 403
        
        from ..models.admin import AppSettings, PaymentSettings
        
        # Initialize default app settings
        default_settings = [
            {
                'setting_key': 'app_name',
                'setting_value': 'SparkStrive',
                'setting_type': 'string',
                'description': 'Application name'
            },
            {
                'setting_key': 'premium_price_monthly',
                'setting_value': '9.99',
                'setting_type': 'number',
                'description': 'Monthly premium subscription price'
            },
            {
                'setting_key': 'premium_price_yearly',
                'setting_value': '99.99',
                'setting_type': 'number',
                'description': 'Yearly premium subscription price'
            },
            {
                'setting_key': 'free_trial_days',
                'setting_value': '7',
                'setting_type': 'number',
                'description': 'Free trial period in days'
            },
            {
                'setting_key': 'max_free_food_logs',
                'setting_value': '10',
                'setting_type': 'number',
                'description': 'Maximum food logs for free users per day'
            },
            {
                'setting_key': 'admin_email',
                'setting_value': 'Anandoff28@gmail.com',
                'setting_type': 'string',
                'description': 'Admin contact email'
            }
        ]
        
        admin_id = session['admin_id']
        
        for setting_data in default_settings:
            existing = AppSettings.query.filter_by(setting_key=setting_data['setting_key']).first()
            if not existing:
                setting = AppSettings(
                    setting_key=setting_data['setting_key'],
                    setting_value=setting_data['setting_value'],
                    setting_type=setting_data['setting_type'],
                    description=setting_data['description'],
                    updated_by=admin_id
                )
                db.session.add(setting)
        
        # Initialize sample workout plans (if not already done)
        from ..routes.shop import initialize_sample_plans
        try:
            initialize_sample_plans()
        except:
            pass  # Plans might already exist
        
        db.session.commit()
        
        return jsonify({
            'message': 'App initialized successfully',
            'settings_created': len(default_settings),
            'next_steps': [
                'Set up payment details',
                'Configure premium features',
                'Review app settings',
                'Test user registration and premium upgrade'
            ]
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@admin_setup_bp.route('/api/admin/setup/status', methods=['GET'])
def get_setup_status():
    """Get current setup status"""
    try:
        # Check if owner admin exists
        owner_exists = Admin.query.filter_by(email='Anandoff28@gmail.com').first() is not None
        
        # Check if app settings exist
        settings_count = AppSettings.query.count() if 'AppSettings' in globals() else 0
        
        # Check if payment settings exist
        payment_settings_exist = False
        try:
            from ..models.admin import PaymentSettings
            payment_settings_exist = PaymentSettings.query.filter_by(is_active=True).first() is not None
        except:
            pass
        
        return jsonify({
            'owner_admin_exists': owner_exists,
            'app_settings_configured': settings_count > 0,
            'payment_settings_configured': payment_settings_exist,
            'setup_complete': owner_exists and settings_count > 0,
            'admin_count': Admin.query.count()
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@admin_setup_bp.route('/api/admin/quick-setup', methods=['POST'])
def quick_setup():
    """One-click setup for the entire admin system"""
    try:
        # Create owner admin if doesn't exist
        owner_admin = Admin.query.filter_by(email='Anandoff28@gmail.com').first()
        if not owner_admin:
            temp_password = 'SparkStrive2024!'
            
            owner_admin = Admin(
                username='anandoff28',
                email='Anandoff28@gmail.com',
                full_name='App Owner',
                role='super_admin',
                is_active=True
            )
            owner_admin.set_password(temp_password)
            db.session.add(owner_admin)
            db.session.flush()  # Get the ID
        
        # Set session for initialization
        session['admin_id'] = owner_admin.id
        session['admin_role'] = 'super_admin'
        
        # Initialize app settings
        from ..models.admin import AppSettings
        
        default_settings = [
            ('app_name', 'SparkStrive', 'string', 'Application name'),
            ('premium_price_monthly', '9.99', 'number', 'Monthly premium price'),
            ('premium_price_yearly', '99.99', 'number', 'Yearly premium price'),
            ('free_trial_days', '7', 'number', 'Free trial days'),
            ('admin_email', 'Anandoff28@gmail.com', 'string', 'Admin email')
        ]
        
        for key, value, type_, desc in default_settings:
            existing = AppSettings.query.filter_by(setting_key=key).first()
            if not existing:
                setting = AppSettings(
                    setting_key=key,
                    setting_value=value,
                    setting_type=type_,
                    description=desc,
                    updated_by=owner_admin.id
                )
                db.session.add(setting)
        
        db.session.commit()
        
        return jsonify({
            'message': 'Quick setup completed successfully!',
            'admin_credentials': {
                'email': 'Anandoff28@gmail.com',
                'username': 'anandoff28',
                'temporary_password': 'SparkStrive2024!',
                'role': 'super_admin'
            },
            'instructions': [
                '1. Login with the credentials above',
                '2. Change your password immediately',
                '3. Set up payment details',
                '4. Configure app as needed'
            ],
            'login_url': '/admin/login'
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

