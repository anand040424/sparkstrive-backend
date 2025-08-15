from flask import Blueprint, request, jsonify, session, redirect, url_for
import requests
import os
from datetime import datetime
from ..models.admin import Admin, db

admin_oauth_bp = Blueprint('admin_oauth', __name__)

# Google OAuth configuration
GOOGLE_CLIENT_ID = os.getenv('GOOGLE_CLIENT_ID', 'your-google-client-id')
GOOGLE_CLIENT_SECRET = os.getenv('GOOGLE_CLIENT_SECRET', 'your-google-client-secret')
GOOGLE_REDIRECT_URI = os.getenv('GOOGLE_REDIRECT_URI', 'http://localhost:5001/api/admin/auth/google/callback')

# Authorized admin emails (configure these in environment)
AUTHORIZED_ADMIN_EMAILS = os.getenv('AUTHORIZED_ADMIN_EMAILS', '').split(',')

@admin_oauth_bp.route('/api/admin/auth/google/login', methods=['GET'])
def google_login():
    """Initiate Google OAuth login for admin"""
    try:
        # Check if admin mode is enabled
        admin_mode = os.getenv('ADMIN_MODE', 'false').lower() == 'true'
        if not admin_mode:
            return jsonify({'error': 'Admin access is disabled in production mode'}), 403
        
        # Google OAuth URL
        google_auth_url = (
            f"https://accounts.google.com/o/oauth2/auth?"
            f"client_id={GOOGLE_CLIENT_ID}&"
            f"redirect_uri={GOOGLE_REDIRECT_URI}&"
            f"scope=openid email profile&"
            f"response_type=code&"
            f"access_type=offline&"
            f"prompt=consent"
        )
        
        return jsonify({
            'auth_url': google_auth_url,
            'message': 'Redirect to this URL for Google authentication'
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@admin_oauth_bp.route('/api/admin/auth/google/callback', methods=['GET'])
def google_callback():
    """Handle Google OAuth callback"""
    try:
        # Check if admin mode is enabled
        admin_mode = os.getenv('ADMIN_MODE', 'false').lower() == 'true'
        if not admin_mode:
            return jsonify({'error': 'Admin access is disabled in production mode'}), 403
        
        code = request.args.get('code')
        if not code:
            return jsonify({'error': 'Authorization code not provided'}), 400
        
        # Exchange code for access token
        token_data = {
            'client_id': GOOGLE_CLIENT_ID,
            'client_secret': GOOGLE_CLIENT_SECRET,
            'code': code,
            'grant_type': 'authorization_code',
            'redirect_uri': GOOGLE_REDIRECT_URI
        }
        
        token_response = requests.post(
            'https://oauth2.googleapis.com/token',
            data=token_data
        )
        
        if token_response.status_code != 200:
            return jsonify({'error': 'Failed to get access token'}), 400
        
        token_info = token_response.json()
        access_token = token_info.get('access_token')
        
        # Get user info from Google
        user_response = requests.get(
            f'https://www.googleapis.com/oauth2/v2/userinfo?access_token={access_token}'
        )
        
        if user_response.status_code != 200:
            return jsonify({'error': 'Failed to get user information'}), 400
        
        user_info = user_response.json()
        email = user_info.get('email')
        name = user_info.get('name')
        
        # Check if email is authorized for admin access
        if email not in AUTHORIZED_ADMIN_EMAILS and AUTHORIZED_ADMIN_EMAILS != ['']:
            return jsonify({'error': 'Email not authorized for admin access'}), 403
        
        # Find or create admin user
        admin = Admin.query.filter_by(email=email).first()
        
        if not admin:
            # Create new admin
            admin = Admin(
                username=email.split('@')[0],
                email=email,
                full_name=name or email,
                role='super_admin' if email == AUTHORIZED_ADMIN_EMAILS[0] else 'admin'
            )
            # Set a random password (won't be used since we use OAuth)
            admin.set_password(os.urandom(32).hex())
            db.session.add(admin)
        
        # Update last login
        admin.last_login = datetime.utcnow()
        db.session.commit()
        
        # Set admin session
        session['admin_id'] = admin.id
        session['admin_username'] = admin.username
        session['admin_role'] = admin.role
        session['admin_email'] = admin.email
        session['is_admin'] = True
        session['auth_method'] = 'google_oauth'
        
        # Redirect to admin dashboard
        return redirect('/admin/dashboard')
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@admin_oauth_bp.route('/api/admin/auth/setup', methods=['POST'])
def setup_admin():
    """Setup initial admin account (only works if no admins exist)"""
    try:
        # Check if any admins already exist
        if Admin.query.count() > 0:
            return jsonify({'error': 'Admin accounts already exist'}), 400
        
        data = request.get_json()
        email = data.get('email')
        full_name = data.get('full_name')
        setup_key = data.get('setup_key')
        
        # Check setup key (should be set in environment for security)
        expected_setup_key = os.getenv('ADMIN_SETUP_KEY', 'sparkstrive_admin_setup_2024')
        if setup_key != expected_setup_key:
            return jsonify({'error': 'Invalid setup key'}), 403
        
        if not email or not full_name:
            return jsonify({'error': 'Email and full name are required'}), 400
        
        # Create super admin
        admin = Admin(
            username=email.split('@')[0],
            email=email,
            full_name=full_name,
            role='super_admin'
        )
        admin.set_password(os.urandom(32).hex())  # Random password, OAuth will be used
        
        db.session.add(admin)
        db.session.commit()
        
        # Add to authorized emails environment (for this session)
        global AUTHORIZED_ADMIN_EMAILS
        if email not in AUTHORIZED_ADMIN_EMAILS:
            AUTHORIZED_ADMIN_EMAILS.append(email)
        
        return jsonify({
            'message': 'Super admin account created successfully',
            'admin': admin.to_dict(),
            'next_step': 'Use Google OAuth to login with this email'
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@admin_oauth_bp.route('/api/admin/auth/check-setup', methods=['GET'])
def check_admin_setup():
    """Check if admin setup is required"""
    try:
        admin_count = Admin.query.count()
        admin_mode = os.getenv('ADMIN_MODE', 'false').lower() == 'true'
        
        return jsonify({
            'setup_required': admin_count == 0,
            'admin_mode_enabled': admin_mode,
            'admin_count': admin_count
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@admin_oauth_bp.route('/api/admin/auth/environment-info', methods=['GET'])
def get_environment_info():
    """Get environment configuration info for admin setup"""
    try:
        return jsonify({
            'admin_mode': os.getenv('ADMIN_MODE', 'false').lower() == 'true',
            'google_oauth_configured': bool(GOOGLE_CLIENT_ID and GOOGLE_CLIENT_ID != 'your-google-client-id'),
            'authorized_emails_configured': bool(AUTHORIZED_ADMIN_EMAILS and AUTHORIZED_ADMIN_EMAILS != ['']),
            'setup_key_configured': bool(os.getenv('ADMIN_SETUP_KEY')),
            'environment': os.getenv('FLASK_ENV', 'production')
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@admin_oauth_bp.route('/api/admin/auth/add-authorized-email', methods=['POST'])
def add_authorized_email():
    """Add new authorized admin email (super admin only)"""
    try:
        # Check if user is super admin
        if 'admin_id' not in session or session.get('admin_role') != 'super_admin':
            return jsonify({'error': 'Super admin access required'}), 403
        
        data = request.get_json()
        email = data.get('email')
        
        if not email:
            return jsonify({'error': 'Email is required'}), 400
        
        # Add to authorized emails (this would need to be persisted in a real app)
        global AUTHORIZED_ADMIN_EMAILS
        if email not in AUTHORIZED_ADMIN_EMAILS:
            AUTHORIZED_ADMIN_EMAILS.append(email)
        
        return jsonify({
            'message': f'Email {email} added to authorized admin list',
            'authorized_emails': AUTHORIZED_ADMIN_EMAILS
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

