#!/usr/bin/env python3
"""
Setup script for Alternative Investments Document Intelligence Platform
Creates virtual environment and installs dependencies
"""

import os
import sys
import subprocess
import venv
from pathlib import Path

def run_command(cmd, check=True):
    """Run a command and return the result."""
    print(f"Running: {cmd}")
    result = subprocess.run(cmd, shell=True, check=check, capture_output=True, text=True)
    if result.stdout:
        print(result.stdout)
    if result.stderr:
        print(result.stderr)
    return result

def setup_virtual_environment():
    """Set up virtual environment and install dependencies."""
    print("🚀 Setting up Alternative Investments Document Intelligence Platform")
    print("=" * 70)
    
    # Create virtual environment
    venv_path = Path("venv")
    if venv_path.exists():
        print("✅ Virtual environment already exists")
    else:
        print("📦 Creating virtual environment...")
        venv.create(venv_path, with_pip=True)
        print("✅ Virtual environment created")
    
    # Determine activation script based on OS
    if os.name == 'nt':  # Windows
        activate_script = venv_path / "Scripts" / "activate.bat"
        python_exe = venv_path / "Scripts" / "python.exe"
        pip_exe = venv_path / "Scripts" / "pip.exe"
    else:  # Unix/Linux/Mac
        activate_script = venv_path / "bin" / "activate"
        python_exe = venv_path / "bin" / "python"
        pip_exe = venv_path / "bin" / "pip"
    
    print(f"🐍 Python executable: {python_exe}")
    print(f"📦 Pip executable: {pip_exe}")
    
    # Upgrade pip
    print("⬆️ Upgrading pip...")
    run_command(f'"{pip_exe}" install --upgrade pip')
    
    # Install requirements
    print("📚 Installing Python dependencies...")
    run_command(f'"{pip_exe}" install -r requirements.txt')
    
    # Install development dependencies
    print("🔧 Installing development dependencies...")
    dev_deps = [
        "pytest",
        "pytest-asyncio",
        "pytest-cov",
        "black",
        "flake8",
        "mypy",
        "pre-commit"
    ]
    run_command(f'"{pip_exe}" install {" ".join(dev_deps)}')
    
    # Create .env file if it doesn't exist
    env_file = Path(".env")
    if not env_file.exists():
        print("📝 Creating .env file...")
        env_content = """# Alternative Investments Document Intelligence Platform Configuration

# OpenAI Configuration
OPENAI_API_KEY=your_openai_api_key_here

# Weaviate Configuration
WEAVIATE_URL=http://localhost:8080
WEAVIATE_API_KEY=your_weaviate_api_key_here
WEAVIATE_CLASS_NAME=Document

# Database Configuration
DATABASE_URL=postgresql://alt_invest_user:alt_invest_password@localhost:5432/alt_invest_db

# Redis Configuration
REDIS_URL=redis://localhost:6379

# Application Configuration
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
    else:
        print("✅ .env file already exists")
    
    # Create startup script
    if os.name == 'nt':  # Windows
        startup_script = "start_venv.bat"
        startup_content = f"""@echo off
echo Starting Alternative Investments Document Intelligence Platform
echo ================================================================

REM Activate virtual environment
call venv\\Scripts\\activate.bat

REM Set environment variables
set PYTHONPATH=%CD%

REM Start the application
echo Starting FastAPI server...
python -m uvicorn src.main:app --host 0.0.0.0 --port 8000 --reload

pause
"""
    else:  # Unix/Linux/Mac
        startup_script = "start_venv.sh"
        startup_content = f"""#!/bin/bash
echo "Starting Alternative Investments Document Intelligence Platform"
echo "================================================================"

# Activate virtual environment
source venv/bin/activate

# Set environment variables
export PYTHONPATH=$PWD

# Start the application
echo "Starting FastAPI server..."
python -m uvicorn src.main:app --host 0.0.0.0 --port 8000 --reload
"""
    
    startup_path = Path(startup_script)
    startup_path.write_text(startup_content)
    
    if os.name != 'nt':  # Unix/Linux/Mac
        os.chmod(startup_path, 0o755)
    
    print(f"✅ Startup script created: {startup_script}")
    
    # Create test script
    test_script = "test_venv.py"
    test_content = f"""#!/usr/bin/env python3
\"\"\"
Test script for the platform
\"\"\"

import sys
import subprocess
from pathlib import Path

def run_tests():
    \"\"\"Run all tests.\"\"\"
    print("🧪 Running tests...")
    
    # Determine test command based on OS
    if sys.platform == "win32":
        python_exe = Path("venv/Scripts/python.exe")
    else:
        python_exe = Path("venv/bin/python")
    
    # Run pytest
    cmd = [str(python_exe), "-m", "pytest", "tests/", "-v", "--cov=src"]
    result = subprocess.run(cmd, capture_output=True, text=True)
    
    print(result.stdout)
    if result.stderr:
        print(result.stderr)
    
    return result.returncode == 0

if __name__ == "__main__":
    success = run_tests()
    sys.exit(0 if success else 1)
"""
    
    test_path = Path(test_script)
    test_path.write_text(test_content)
    
    if os.name != 'nt':  # Unix/Linux/Mac
        os.chmod(test_path, 0o755)
    
    print(f"✅ Test script created: {test_script}")
    
    print("\n" + "=" * 70)
    print("🎉 Setup completed successfully!")
    print("\nNext steps:")
    print("1. Edit .env file with your API keys")
    print("2. Start Weaviate: docker run -p 8080:8080 semitechnologies/weaviate:1.21.0")
    print("3. Start PostgreSQL: docker run -p 5432:5432 -e POSTGRES_PASSWORD=alt_invest_password postgres:15")
    print("4. Run the application:")
    if os.name == 'nt':
        print("   - Windows: start_venv.bat")
    else:
        print("   - Unix/Linux/Mac: ./start_venv.sh")
    print("5. Run tests: python test_venv.py")
    print("\nThe application will be available at: http://localhost:8000")
    print("API documentation: http://localhost:8000/docs")

if __name__ == "__main__":
    setup_virtual_environment()
