#!/usr/bin/env python3
"""
Simple startup script for Alternative Investments Document Intelligence Platform
"""

import os
import sys
import subprocess
from pathlib import Path

def main():
    """Start the simplified application."""
    print("🚀 Starting Alternative Investments Document Intelligence Platform (Simple Version)")
    print("=" * 80)
    
    # Check if virtual environment is active
    if hasattr(sys, 'real_prefix') or (hasattr(sys, 'base_prefix') and sys.base_prefix != sys.prefix):
        print("✅ Virtual environment is active")
    else:
        print("⚠️ Virtual environment is not active")
        print("Please activate your virtual environment first:")
        if os.name == 'nt':
            print("  venv\\Scripts\\activate.bat")
        else:
            print("  source venv/bin/activate")
        print()
    
    # Set environment variables
    os.environ["PYTHONPATH"] = str(Path.cwd())
    
    # Check if .env file exists
    env_file = Path(".env")
    if not env_file.exists():
        print("📝 Creating basic .env file...")
        env_content = """# Basic configuration for Alternative Investments Document Intelligence Platform
DEBUG=True
LOG_LEVEL=INFO
APP_NAME=Alternative Investments Document Intelligence
API_PREFIX=/api/v1

# File Upload Configuration
MAX_FILE_SIZE_MB=50
ALLOWED_FILE_TYPES=application/pdf

# Processing Configuration
CHUNK_SIZE=1000
CHUNK_OVERLAP=200
SIMILARITY_THRESHOLD=0.7
"""
        env_file.write_text(env_content)
        print("✅ .env file created")
    
    print("\n🎉 Starting application...")
    print("📱 Application will be available at: http://localhost:8001")
    print("📚 API Documentation: http://localhost:8001/docs")
    print("🔍 Health Check: http://localhost:8001/health")
    print("=" * 80)
    print("\nPress Ctrl+C to stop the application")
    print()
    
    # Start the application
    try:
        subprocess.run([
            sys.executable, "-m", "uvicorn",
            "src.simple_main:app",
            "--host", "0.0.0.0",
            "--port", "8001",
            "--reload"
        ])
    except KeyboardInterrupt:
        print("\n👋 Application stopped")

if __name__ == "__main__":
    main()
