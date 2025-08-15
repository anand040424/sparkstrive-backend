import os
import sys
# DON'T CHANGE THIS !!!
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from flask import Flask, send_from_directory
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from src.models.user import db
from src.routes.user import user_bp
from src.routes.auth import auth_bp
from src.routes.food import food_bp
from src.routes.exercise import exercise_bp
from src.routes.progress import progress_bp
from src.routes.health_tips import health_tips_bp
from src.routes.shop import shop_bp

# Admin routes
from src.routes.admin_auth import admin_auth_bp
from src.routes.admin_setup import admin_setup_bp
from src.routes.admin_dashboard import admin_dashboard_bp
from src.routes.admin_payments import admin_payments_bp
from src.routes.admin_oauth import admin_oauth_bp

app = Flask(__name__, static_folder=os.path.join(os.path.dirname(__file__), 'static'))
app.config['SECRET_KEY'] = 'asdf#FGSgvasgf$5$WGT'
app.config['JWT_SECRET_KEY'] = 'jwt-secret-string'

# Enable CORS for all routes
CORS(app, supports_credentials=True)

# Initialize JWT
jwt = JWTManager(app)

# Register user blueprints
app.register_blueprint(user_bp, url_prefix='/api')
app.register_blueprint(auth_bp, url_prefix='/api/auth')
app.register_blueprint(food_bp, url_prefix='/api/food')
app.register_blueprint(exercise_bp, url_prefix='/api/exercise')
app.register_blueprint(progress_bp, url_prefix='/api/progress')
app.register_blueprint(health_tips_bp, url_prefix='/api/health-tips')
app.register_blueprint(shop_bp, url_prefix='/api/shop')

# Register admin blueprints
app.register_blueprint(admin_auth_bp)
app.register_blueprint(admin_setup_bp)
app.register_blueprint(admin_dashboard_bp)
app.register_blueprint(admin_payments_bp)
app.register_blueprint(admin_oauth_bp)

# uncomment if you need to use database
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:////var/data/app.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db.init_app(app)
with app.app_context():
    db.create_all()

@app.route('/', defaults={'path': ''})
@app.route('/<path:path>')
def serve(path):
    static_folder_path = app.static_folder
    if static_folder_path is None:
            return "Static folder not configured", 404

    # Admin routes - serve admin interface
    if path.startswith('admin'):
        index_path = os.path.join(static_folder_path, 'index.html')
        if os.path.exists(index_path):
            return send_from_directory(static_folder_path, 'index.html')
        else:
            return "index.html not found", 404

    if path != "" and os.path.exists(os.path.join(static_folder_path, path)):
        return send_from_directory(static_folder_path, path)
    else:
        index_path = os.path.join(static_folder_path, 'index.html')
        if os.path.exists(index_path):
            return send_from_directory(static_folder_path, 'index.html')
        else:
            return "index.html not found", 404

# Health check endpoint
@app.route('/api/health')
def health_check():
    return {'status': 'healthy', 'service': 'SparkStrive API'}, 200

# Admin mode check
@app.route('/api/admin/mode')
def admin_mode_check():
    admin_mode = os.getenv('ADMIN_MODE', 'true').lower() == 'true'  # Default to true for development
    return {
        'admin_mode_enabled': admin_mode,
        'environment': os.getenv('FLASK_ENV', 'development')
    }, 200

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
