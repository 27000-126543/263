#!/bin/bash
echo "========================================"
echo "  Employee Mental Health Monitoring System"
echo "  One-click Start Script (Linux/macOS)"
echo "========================================"
echo ""

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"

echo "[1/3] Starting backend server (port 8000)..."
cd "$SCRIPT_DIR/backend"
uvicorn app:app --reload --port 8000 &
BACKEND_PID=$!

echo "Waiting for backend to start..."
sleep 5

echo ""
echo "[2/3] Starting frontend dev server (port 5173)..."
cd "$SCRIPT_DIR/frontend"
npm run dev &
FRONTEND_PID=$!

echo "Waiting for frontend to start..."
sleep 8

echo ""
echo "[3/3] Opening browser..."
if command -v xdg-open &> /dev/null; then
    xdg-open http://localhost:5173
elif command -v open &> /dev/null; then
    open http://localhost:5173
fi

echo ""
echo "========================================"
echo "  Startup complete!"
echo "  Backend API:  http://localhost:8000/docs"
echo "  Frontend:     http://localhost:5173"
echo "  Default account: admin / admin123"
echo ""
echo "  Press Ctrl+C to stop all services"
echo "========================================"

trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit" INT
wait
