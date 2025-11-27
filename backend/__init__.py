from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from flask_caching import Cache
from backend.config import Config
from backend.config import Config
from backend.extensions import db, jwt, cache

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    
    # Init extensions
    db.init_app(app)
    CORS(app)
    jwt.init_app(app)
    cache.init_app(app)
    
    # Register Blueprints
    from backend.routes import api
    app.register_blueprint(api)
    
    # Create Database Tables
    with app.app_context():
        db.create_all()
        
        # Create Admin if not exists
        from backend.models import User
        if not User.query.filter_by(role='admin').first():
            admin = User(
                username='admin',
                email='admin@hms.com',
                password='admin', # hashed password
                role='admin'
            )
            db.session.add(admin)
            db.session.commit()
            print("Admin user created.")
            
    return app
