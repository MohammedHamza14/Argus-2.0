@echo off
echo ======================================================================
echo Starting Sentinel CCTV Human Movement Detection and Video Summarizer
echo ======================================================================

set YOLO_CONFIG_DIR=%CD%\.ultralytics

if exist "backend\venv\Scripts\activate.bat" (
    echo Activating Python virtual environment: backend\venv...
    call "backend\venv\Scripts\activate.bat"
)

echo [1/2] Checking database migrations...
python backend\manage.py migrate --no-input

echo [2/2] Launching Django Surveillance Application on http://127.0.0.1:8000
echo Access the full web interface at: http://127.0.0.1:8000
python backend\manage.py runserver 0.0.0.0:8000
pause
