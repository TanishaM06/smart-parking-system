import os

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'smart-parking-secret-key-123'
    # Default to SQLite for easy setup, but MySQL is the requirement for production
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or 'sqlite:///smart_parking.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
