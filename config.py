import os
from dotenv import load_dotenv

load_dotenv()

# Check if running on Vercel (serverless environment)
IS_VERCEL = os.environ.get('VERCEL', False)

class Config:
    """Application configuration"""
    SECRET_KEY = os.getenv('FLASK_SECRET_KEY', 'dev-secret-key-change-in-production')
    
    # Upload settings - use /tmp on Vercel (only writable directory)
    if IS_VERCEL:
        UPLOAD_FOLDER = '/tmp/uploads'
    else:
        UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'uploads')
    
    MAX_CONTENT_LENGTH = int(os.getenv('MAX_CONTENT_LENGTH', 10 * 1024 * 1024))  # 10MB
    ALLOWED_EXTENSIONS = {'csv', 'xlsx', 'db'}
    
    # Gemini API
    GEMINI_API_KEY = os.getenv('GEMINI_API_KEY', '')
    
    # Debug mode
    DEBUG = os.getenv('FLASK_DEBUG', 'False').lower() == 'true'

    @staticmethod
    def init_app(app):
        # Create upload folder if it doesn't exist (skip if read-only filesystem)
        try:
            os.makedirs(Config.UPLOAD_FOLDER, exist_ok=True)
        except OSError:
            # On serverless/read-only environments, this may fail
            pass
