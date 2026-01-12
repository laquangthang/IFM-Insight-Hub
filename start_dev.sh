#!/bin/bash
echo "Starting IFM Insight Hub Development Environment..."

# Function to run command in new terminal or background
run_command() {
    if command -v gnome-terminal &> /dev/null; then
        gnome-terminal --title="$1" -- bash -c "$2; exec bash"
    else
        echo "Starting $1 in background..."
        $2 &
    fi
}

# Start Redis
run_command "Redis" "docker-compose up"

# Start Backend
run_command "Backend" "cd backend && python3 -m venv venv && source venv/bin/activate && pip install -r requirements.txt && uvicorn main:app --reload --host 0.0.0.0"

# Start Frontend
run_command "Frontend" "cd frontend && npm run dev"

echo "All services launched!"
echo "Backend: http://localhost:8000"
echo "Frontend: http://localhost:3000"
