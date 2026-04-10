#!/bin/bash

# Kill any existing processes on port 8000 and 3000
lsof -ti:8000 | xargs -r kill -9 2>/dev/null || true
lsof -ti:3000 | xargs -r kill -9 2>/dev/null || true

echo "Starting Stock Agent..."

# Add uv to PATH
export PATH="$HOME/.local/bin:$PATH"

# Install backend dependencies if needed
echo "Installing backend dependencies..."
pip install -r backend/requirements.txt

# Start Backend
echo "Starting Backend on http://localhost:8000..."
export PYTHONPATH=$PYTHONPATH:.
python3 backend/main.py &
BACKEND_PID=$!

# Start Frontend
echo "Starting Frontend on http://localhost:3000..."
cd frontend
# Install frontend dependencies if needed
npm install
npm run dev &
FRONTEND_PID=$!

# Wait for both
echo "Stock Agent is running!"
echo "Access the web interface at http://localhost:3000"
echo "Press Ctrl+C to stop."

trap "kill $BACKEND_PID $FRONTEND_PID; exit" INT TERM
wait
