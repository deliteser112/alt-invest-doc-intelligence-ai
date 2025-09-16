#!/usr/bin/env python3
"""
Local development runner for Alternative Investments Document Intelligence Platform
"""

import os
import sys
import subprocess
import time
from pathlib import Path

def check_venv():
    """Check if virtual environment exists and is activated."""
    if hasattr(sys, 'real_prefix') or (hasattr(sys, 'base_prefix') and sys.base_prefix != sys.prefix):
        print("✅ Virtual environment is active")
        return True
    else:
        print("❌ Virtual environment is not active")
        print("Please activate your virtual environment first:")
        if os.name == 'nt':
            print("  venv\\Scripts\\activate.bat")
        else:
            print("  source venv/bin/activate")
        return False

def check_dependencies():
    """Check if required dependencies are installed."""
    try:
        import fastapi
        import uvicorn
        import weaviate
        import openai
        print("✅ Core dependencies are installed")
        return True
    except ImportError as e:
        print(f"❌ Missing dependency: {e}")
        print("Please install dependencies: pip install -r requirements.txt")
        return False

def check_env_file():
    """Check if .env file exists and has required variables."""
    env_file = Path(".env")
    if not env_file.exists():
        print("❌ .env file not found")
        print("Please create .env file with required configuration")
        return False
    
    # Read .env file and check for required variables
    env_content = env_file.read_text()
    required_vars = ["OPENAI_API_KEY", "WEAVIATE_URL", "DATABASE_URL"]
    missing_vars = []
    
    for var in required_vars:
        if f"{var}=" not in env_content or f"{var}=your_" in env_content:
            missing_vars.append(var)
    
    if missing_vars:
        print(f"❌ Missing or incomplete environment variables: {', '.join(missing_vars)}")
        print("Please update .env file with your actual values")
        return False
    
    print("✅ Environment configuration looks good")
    return True

def start_services():
    """Start required services (Weaviate, PostgreSQL, Redis)."""
    print("🚀 Starting required services...")
    
    # Check if Docker is available
    try:
        subprocess.run(["docker", "--version"], check=True, capture_output=True)
        print("✅ Docker is available")
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("❌ Docker is not available")
        print("Please install Docker or start services manually")
        return False
    
    # Start Weaviate
    print("Starting Weaviate...")
    weaviate_cmd = [
        "docker", "run", "-d",
        "--name", "weaviate",
        "-p", "8080:8080",
        "-e", "QUERY_DEFAULTS_LIMIT=25",
        "-e", "AUTHENTICATION_ANONYMOUS_ACCESS_ENABLED=true",
        "-e", "DEFAULT_VECTORIZER_MODULE=text2vec-openai",
        "-e", "ENABLE_MODULES=text2vec-openai,generative-openai",
        "semitechnologies/weaviate:1.21.0"
    ]
    
    try:
        subprocess.run(weaviate_cmd, check=True)
        print("✅ Weaviate started")
    except subprocess.CalledProcessError:
        print("⚠️ Weaviate might already be running")
    
    # Start PostgreSQL
    print("Starting PostgreSQL...")
    postgres_cmd = [
        "docker", "run", "-d",
        "--name", "postgres",
        "-p", "5432:5432",
        "-e", "POSTGRES_DB=alt_invest_db",
        "-e", "POSTGRES_USER=alt_invest_user",
        "-e", "POSTGRES_PASSWORD=alt_invest_password",
        "postgres:15"
    ]
    
    try:
        subprocess.run(postgres_cmd, check=True)
        print("✅ PostgreSQL started")
    except subprocess.CalledProcessError:
        print("⚠️ PostgreSQL might already be running")
    
    # Start Redis
    print("Starting Redis...")
    redis_cmd = [
        "docker", "run", "-d",
        "--name", "redis",
        "-p", "6379:6379",
        "redis:7-alpine"
    ]
    
    try:
        subprocess.run(redis_cmd, check=True)
        print("✅ Redis started")
    except subprocess.CalledProcessError:
        print("⚠️ Redis might already be running")
    
    # Wait for services to be ready
    print("⏳ Waiting for services to be ready...")
    time.sleep(10)
    
    return True

def start_application():
    """Start the FastAPI application."""
    print("🚀 Starting Alternative Investments Document Intelligence Platform...")
    
    # Set environment variables
    os.environ["PYTHONPATH"] = str(Path.cwd())
    
    # Start the application
    cmd = [
        sys.executable, "-m", "uvicorn",
        "src.main:app",
        "--host", "0.0.0.0",
        "--port", "8000",
        "--reload"
    ]
    
    print(f"Running: {' '.join(cmd)}")
    print("\n" + "=" * 70)
    print("🎉 Application is starting!")
    print("📱 Frontend: http://localhost:8000")
    print("📚 API Docs: http://localhost:8000/docs")
    print("🔍 Health Check: http://localhost:8000/api/v1/health")
    print("=" * 70)
    print("\nPress Ctrl+C to stop the application")
    
    try:
        subprocess.run(cmd)
    except KeyboardInterrupt:
        print("\n👋 Application stopped")

def main():
    """Main function."""
    print("🔧 Alternative Investments Document Intelligence Platform - Local Runner")
    print("=" * 70)
    
    # Check prerequisites
    if not check_venv():
        return 1
    
    if not check_dependencies():
        return 1
    
    if not check_env_file():
        return 1
    
    # Ask user if they want to start services
    response = input("\nDo you want to start required services (Weaviate, PostgreSQL, Redis)? [y/N]: ")
    if response.lower() in ['y', 'yes']:
        if not start_services():
            return 1
    
    # Start the application
    start_application()
    return 0

if __name__ == "__main__":
    sys.exit(main())
