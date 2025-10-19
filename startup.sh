#!/bin/bash

# Pymock MVP Startup Script
# This script sets up and starts the Pymock application stack

set -e

echo "🚀 Starting Pymock MVP Setup..."

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

print_header() {
    echo -e "${BLUE}$1${NC}"
}

# Check if Docker and Docker Compose are installed
check_dependencies() {
    print_header "=== Checking Dependencies ==="
    
    if ! command -v docker &> /dev/null; then
        print_error "Docker is not installed. Please install Docker first."
        exit 1
    fi
    
    if ! command -v docker-compose &> /dev/null; then
        print_error "Docker Compose is not installed. Please install Docker Compose first."
        exit 1
    fi
    
    print_status "Docker and Docker Compose are installed ✓"
}

# Create directory structure
create_directories() {
    print_header "=== Creating Directory Structure ==="
    
    mkdir -p app/agents
    mkdir -p app/database
    mkdir -p app/services
    mkdir -p logs
    mkdir -p data/mongodb
    mkdir -p data/redis
    
    print_status "Directory structure created ✓"
}

# Create app/__init__.py files
create_init_files() {
    print_header "=== Creating Python Package Files ==="
    
    touch app/__init__.py
    touch app/agents/__init__.py
    touch app/database/__init__.py
    touch app/services/__init__.py
    
    print_status "Python package files created ✓"
}

# Wait for services to be ready
wait_for_services() {
    print_header "=== Waiting for Services ==="
    
    print_status "Waiting for MongoDB..."
    until docker-compose exec mongodb mongo --eval "db.stats()" --quiet; do
        sleep 2
        echo -n "."
    done
    echo ""
    
    print_status "Waiting for Redis..."
    until docker-compose exec redis redis-cli ping; do
        sleep 2
        echo -n "."
    done
    echo ""
    
    print_status "Waiting for Ollama..."
    until curl -s http://localhost:11434/api/version > /dev/null; do
        sleep 2
        echo -n "."
    done
    echo ""
    
    print_status "All services are ready ✓"
}

# Download Gemma2 model
download_model() {
    print_header "=== Downloading Gemma2 Model ==="
    
    print_status "This may take a few minutes depending on your internet connection..."
    
    # Pull the model using Ollama API
    curl -X POST http://localhost:11434/api/pull \
         -H "Content-Type: application/json" \
         -d '{"name": "gemma2:2b"}' &
    
    # Monitor the download
    while ! curl -s http://localhost:11434/api/tags | grep -q "gemma2:2b"; do
        sleep 5
        echo -n "."
    done
    echo ""
    
    print_status "Gemma2 model downloaded successfully ✓"
}

# Test the application
test_application() {
    print_header "=== Testing Application ==="
    
    # Test health endpoint
    print_status "Testing health endpoint..."
    if curl -s http://localhost:5000/health | grep -q "healthy"; then
        print_status "Health check passed ✓"
    else
        print_warning "Health check failed. Check logs for details."
    fi
    
    # Test exam generation
    print_status "Testing exam generation..."
    curl -X POST http://localhost:5000/api/exam/generate \
         -H "Content-Type: application/json" \
         -d '{
           "exam_type": "JEE_MAIN",
           "subject_areas": ["Mathematics", "Physics"],
           "difficulty": "medium",
           "duration": 60,
           "num_questions": 10
         }' > /tmp/test_exam.json
    
    if [ -s /tmp/test_exam.json ]; then
        print_status "Exam generation test passed ✓"
    else
        print_warning "Exam generation test failed."
    fi
}

# Display final information
show_final_info() {
    print_header "=== Pymock MVP is Ready! ==="
    
    echo ""
    echo "🎯 Application URLs:"
    echo "   • API Health Check: http://localhost:5000/health"
    echo "   • API Documentation: http://localhost:5000/api"
    echo "   • MongoDB: localhost:27017"
    echo "   • Redis: localhost:6379"
    echo "   • Ollama: http://localhost:11434"
    echo ""
    echo "📚 API Endpoints:"
    echo "   • POST /api/exam/generate - Generate new exam"
    echo "   • POST /api/exam/{exam_id}/submit - Submit exam answers"
    echo "   • GET  /api/exam/{exam_id} - Get exam details"
    echo "   • GET  /api/feedback/{submission_id} - Get feedback"
    echo "   • POST /api/chat/generate-exam - Chat-based exam generation"
    echo ""
    echo "🔧 Management Commands:"
    echo "   • docker-compose logs -f pymock-api    - View application logs"
    echo "   • docker-compose logs -f ollama        - View Ollama logs"
    echo "   • docker-compose down                  - Stop all services"
    echo "   • docker-compose up -d                 - Start services in background"
    echo ""
    echo "📝 Example Test Command:"
    echo "   curl -X POST http://localhost:5000/api/exam/generate \\"
    echo "        -H 'Content-Type: application/json' \\"
    echo "        -d '{\"exam_type\": \"JEE_MAIN\", \"subject_areas\": [\"Mathematics\"], \"difficulty\": \"medium\", \"duration\": 60, \"num_questions\": 5}'"
    echo ""
    print_status "Ready to generate AI-powered mock exams! 🚀"
}

# Main execution
main() {
    print_header "🎓 Pymock MVP - AI Mock Exam Platform"
    echo "Setting up LangChain + LangGraph + Ollama + MongoDB stack..."
    echo ""
    
    check_dependencies
    create_directories
    create_init_files
    
    print_header "=== Starting Services ==="
    print_status "Starting Docker Compose stack..."
    docker-compose up -d
    
    wait_for_services
    download_model
    
    # Wait a bit more for Flask app to fully start
    print_status "Waiting for Flask application to start..."
    sleep 10
    
    test_application
    show_final_info
}

# Handle script interruption
cleanup() {
    print_warning "Interrupted. Cleaning up..."
    docker-compose down
    exit 1
}

trap cleanup INT

# Run main function
main "$@"