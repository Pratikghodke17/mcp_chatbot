@echo off
REM Start script for Angular UI (Windows)

echo Starting Catalog Chatbot Angular UI...
echo ======================================

REM Check if node_modules exists
if not exist "node_modules" (
    echo Installing dependencies...
    call npm install
)

REM Start the Angular development server
echo Starting development server...
echo The UI will be available at http://localhost:4200
echo Make sure the Flask API is running on http://localhost:5000
echo.
call npm start

pause

