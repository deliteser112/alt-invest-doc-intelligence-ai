#!/bin/bash

# Alternative Investments Document Intelligence Platform Startup Script

set -e

echo "🚀 Starting Alternative Investments Document Intelligence Platform..."

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "❌ Docker is not running. Please start Docker and try again."
    exit 1
fi

# Check if .env file exists
if [ ! -f .env ]; then
    echo "⚠️  .env file not found. Creating from template..."
    cp env.example .env
    echo "📝 Please edit .env file and add your OpenAI API key before continuing."
    echo "   You can get an API key from: https://platform.openai.com/api-keys"
    read -p "Press Enter to continue after adding your API key..."
fi

# Load environment variables
export $(cat .env | grep -v '^#' | xargs)

# Check if OpenAI API key is set
if [ -z "$OPENAI_API_KEY" ] || [ "$OPENAI_API_KEY" = "your_openai_api_key_here" ]; then
    echo "❌ OpenAI API key not set in .env file."
    echo "   Please add your OpenAI API key to the .env file."
    exit 1
fi

echo "✅ Environment configuration validated"

# Create necessary directories
mkdir -p data uploads logs

# Generate sample data if it doesn't exist
if [ ! -f data/sample_data.json ]; then
    echo "📊 Generating sample data..."
    python scripts/generate_sample_data.py
fi

# Start the platform
echo "🐳 Starting services with Docker Compose..."

# Check if we're in development mode
if [ "$1" = "dev" ]; then
    echo "🔧 Starting in development mode..."
    docker-compose -f docker-compose.dev.yml up -d
    echo "⏳ Waiting for services to be ready..."
    sleep 10
    
    echo "🐍 Starting Python backend in development mode..."
    python -m uvicorn src.main:app --reload --host 0.0.0.0 --port 8000 &
    BACKEND_PID=$!
    
    echo "⚛️  Starting React frontend in development mode..."
    cd frontend
    npm install
    npm start &
    FRONTEND_PID=$!
    cd ..
    
    echo "✅ Development environment started!"
    echo "   Frontend: http://localhost:3000"
    echo "   Backend API: http://localhost:8000"
    echo "   API Docs: http://localhost:8000/docs"
    echo "   Weaviate: http://localhost:8080"
    
    # Wait for user to stop
    echo "Press Ctrl+C to stop all services..."
    trap "kill $BACKEND_PID $FRONTEND_PID; docker-compose -f docker-compose.dev.yml down; exit" INT
    wait
else
    echo "🚀 Starting in production mode..."
    docker-compose up -d
    
    echo "⏳ Waiting for services to be ready..."
    sleep 15
    
    echo "✅ Platform started successfully!"
    echo "   Application: http://localhost:8000"
    echo "   API Docs: http://localhost:8000/docs"
    echo "   Weaviate: http://localhost:8080"
    
    echo ""
    echo "📊 Platform Status:"
    echo "   - Frontend: React application served by FastAPI"
    echo "   - Backend: FastAPI with async processing"
    echo "   - Vector DB: Weaviate for semantic search"
    echo "   - Cache: Redis for performance"
    echo "   - Database: PostgreSQL for metadata"
    
    echo ""
    echo "🔍 To check service health:"
    echo "   curl http://localhost:8000/api/v1/health"
    
    echo ""
    echo "📚 To view logs:"
    echo "   docker-compose logs -f"
    
    echo ""
    echo "🛑 To stop the platform:"
    echo "   docker-compose down"
fi
