"""
AI Data Analytics Platform - Main Application
"""
from flask import Flask
from flask_cors import CORS
import os

from config import Config
from services.gemini_service import GeminiService
from services.data_service import DataService
from services.chart_service import ChartService
from routes.main import main_bp
from routes.api import api_bp, init_services


def create_app():
    """Application factory"""
    app = Flask(__name__)
    
    # Load configuration
    app.config.from_object(Config)
    Config.init_app(app)
    
    # Enable CORS
    CORS(app)
    
    # Initialize services
    gemini_service = GeminiService(app.config['GEMINI_API_KEY'])
    data_service = DataService()
    chart_service = ChartService()
    
    # Pass services to API routes
    init_services(data_service, gemini_service, chart_service)
    
    # Register blueprints
    app.register_blueprint(main_bp)
    app.register_blueprint(api_bp)
    
    return app


# Create the application instance
app = create_app()

if __name__ == '__main__':
    print("\n" + "="*60)
    print("AI Data Analytics Platform")
    print("="*60)
    print(f"Server running at: http://localhost:5000")
    print(f"Upload folder: {Config.UPLOAD_FOLDER}")
    print("="*60 + "\n")
    
    app.run(host='0.0.0.0', port=5000, debug=True)
