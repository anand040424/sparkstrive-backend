from flask import Blueprint, request, jsonify, session
from datetime import datetime
from ..models.admin import Admin, db

admin_auth_bp = Blueprint('admin_auth', __name__)

@admin_auth_bp.route('/api/admin/auth/login', methods=['POST'])
def admin_login():
    try:
        data = request.get_json()
        username = data.get('username')
        password = data.get('password')
        
        if not username or not password:
            return jsonify({'error': 'Username and password are required'}), 400
        
        admin = Admin.query.filter_by(username=username, is_active=True).first()
        
        if admin and admin.check_password(password):
            # Update last login
            admin.last_login = datetime.utcnow()
            db.session.commit()
            
            # Set admin session
            session['admin_id'] = admin.id
            session['admin_username'] = admin.username
            session['admin_role'] = admin.role
            session['is_admin'] = True
            
            return jsonify({
                'message': 'Admin login successful',
                'admin': admin.to_dict()
            }), 200
        else:
            return jsonify({'error': 'Invalid credentials'}), 401
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@admin_auth_bp.route('/api/admin/auth/logout', methods=['POST'])
def admin_logout():
    try:
        # Clear admin session
        session.pop('admin_id', None)
        session.pop('admin_username', None)
        session.pop('admin_role', None)
        session.pop('is_admin', None)
        
        return jsonify({'message': 'Admin logout successful'}), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@admin_auth_bp.route('/api/admin/auth/check', methods=['GET'])
def check_admin_auth():
    try:
        if 'admin_id' in session and session.get('is_admin'):
            admin = Admin.query.get(session['admin_id'])
            if admin and admin.is_active:
                return jsonify({
                    'authenticated': True,
                    'admin': admin.to_dict()
                }), 200
        
        return jsonify({'authenticated': False}), 401
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@admin_auth_bp.route('/api/admin/auth/create-admin', methods=['POST'])
def create_admin():
    try:
        data = request.get_json()
        username = data.get('username')
        email = data.get('email')
        password = data.get('password')
        full_name = data.get('full_name')
        role = data.get('role', 'admin')
        
        if not all([username, email, password, full_name]):
            return jsonify({'error': 'All fields are required'}), 400
        
        # Check if admin already exists
        if Admin.query.filter_by(username=username).first():
            return jsonify({'error': 'Username already exists'}), 400
        
        if Admin.query.filter_by(email=email).first():
            return jsonify({'error': 'Email already exists'}), 400
        
        # Create new admin
        admin = Admin(
            username=username,
            email=email,
            full_name=full_name,
            role=role
        )
        admin.set_password(password)
        
        db.session.add(admin)
        db.session.commit()
        
        return jsonify({
            'message': 'Admin created successfully',
            'admin': admin.to_dict()
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

# Admin authentication decorator
def admin_required(f):
    def decorated_function(*args, **kwargs):
        if 'admin_id' not in session or not session.get('is_admin'):
            return jsonify({'error': 'Admin authentication required'}), 401
        
        admin = Admin.query.get(session['admin_id'])
        if not admin or not admin.is_active:
            return jsonify({'error': 'Invalid admin session'}), 401
        
        return f(*args, **kwargs)
    decorated_function.__name__ = f.__name__
    return decorated_function

# Super admin required decorator
def super_admin_required(f):
    def decorated_function(*args, **kwargs):
        if 'admin_id' not in session or not session.get('is_admin'):
            return jsonify({'error': 'Admin authentication required'}), 401
        
        admin = Admin.query.get(session['admin_id'])
        if not admin or not admin.is_active or admin.role != 'super_admin':
            return jsonify({'error': 'Super admin privileges required'}), 403
        
        return f(*args, **kwargs)
    decorated_function.__name__ = f.__name__
    return decorated_function

