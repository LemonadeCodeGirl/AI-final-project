import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

def configure_app(app):
    """Configure Flask application with environment variables and settings."""
    
    # Basic Flask configuration
    app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production')
    
    # Upload configuration
    upload_dir = Path(os.environ.get('UPLOAD_DIR', str(BASE_DIR / 'uploads')))
    app.config['UPLOAD_FOLDER'] = str(upload_dir)
    app.config['UPLOAD_DIR'] = upload_dir  # Also set as Path for routes that need it
    app.config['MAX_CONTENT_LENGTH'] = int(os.environ.get('MAX_CONTENT_LENGTH', 10 * 1024 * 1024))  # 10MB default
    
    # Create upload directory if it doesn't exist
    upload_dir.mkdir(exist_ok=True)
    
    # CORS configuration (if needed)
    app.config['CORS_ORIGINS'] = ['http://localhost:5000', 'http://localhost:8080', 'http://127.0.0.1:5000', 'http://127.0.0.1:8080']
    
    # Development settings
    if os.environ.get('FLASK_ENV') == 'development':
        app.config['DEBUG'] = True
        app.config['TEMPLATES_AUTO_RELOAD'] = True

