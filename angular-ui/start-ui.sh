#!/bin/bash
# Start script for Angular UI

echo "Starting Catalog Chatbot Angular UI..."
echo "======================================"

# Check if node_modules exists
if [ ! -d "node_modules" ]; then
    echo "Installing dependencies..."
    npm install
fi

# Start the Angular development server
echo "Starting development server..."
echo "The UI will be available at http://10.142.124.206:4200"
echo "Make sure the Flask API is running on http://10.142.124.206:5000"
echo ""
npm start

