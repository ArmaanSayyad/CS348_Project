#!/bin/bash

# Library Management System - Quick Start Script
# Stage 2 - Due: 11/7/2025

echo "🚀 Starting Library Management System..."
echo ""

# Check if database exists, create if not
if [ ! -f "library.db" ]; then
    echo "📦 Database not found. Initializing with sample data..."
    python database.py
    echo ""
fi

# Check if Flask is installed
if ! python -c "import flask" 2>/dev/null; then
    echo "⚠️  Flask not found. Installing..."
    pip install flask
    echo ""
fi

echo "✅ Starting Flask server on http://localhost:5000"
echo ""
echo "📖 Demo Instructions:"
echo "   1. Open http://localhost:5000 in your browser"
echo "   2. Follow DEMO_SCRIPT.md for stage 2 presentation"
echo "   3. Press Ctrl+C to stop the server"
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# Start Flask app
python app.py

