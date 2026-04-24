from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_migrate import Migrate
from flask_bcrypt import Bcrypt
from flask_cors import CORS
import os
from dotenv import load_dotenv

load_dotenv()

db = SQLAlchemy()
login_manager = LoginManager()
migrate = Migrate()
bcrypt = Bcrypt()

def create_app():
    app = Flask(__name__)
    
    # Configuration
    app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'futuristic-parking-secret-key')
    
    # Use SQLite by default for portability, but allow MySQL via env var
    mysql_uri = os.getenv('DATABASE_URL')
    if mysql_uri:
        app.config['SQLALCHEMY_DATABASE_URI'] = mysql_uri
    else:
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///parking.db'
        
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    # Initialize extensions
    db.init_app(app)
    login_manager.init_app(app)
    migrate.init_app(app, db)
    bcrypt.init_app(app)
    CORS(app)

    login_manager.login_view = 'auth.login'
    login_manager.login_message_category = 'info'

    # Register Blueprints
    from app.routes.auth_routes import auth_bp
    from app.routes.user_routes import user_bp
    from app.routes.booking_routes import booking_bp
    from app.routes.admin_routes import admin_bp
    from app.routes.vehicle_routes import vehicle_bp
    from app.routes.payment_routes import payment_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(user_bp)
    app.register_blueprint(booking_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(vehicle_bp)
    app.register_blueprint(payment_bp)

    return app
