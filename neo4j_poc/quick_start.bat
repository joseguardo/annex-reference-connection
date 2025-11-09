@echo off
REM Quick Start Script for Neo4j POC (Windows)

echo ==================================================
echo Neo4j POC Quick Start
echo ==================================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo Error: Python 3 is not installed
    echo Please install Python 3.8 or higher
    pause
    exit /b 1
)

echo Python found
python --version

REM Check if .env exists
if not exist .env (
    echo.
    echo No .env file found. Creating from template...
    copy .env.example .env
    echo Created .env file
    echo.
    echo Please edit .env and set your Neo4j password:
    echo    NEO4J_PASSWORD=your_password_here
    echo.
    pause
)

REM Install dependencies
echo.
echo Installing Python dependencies...
pip install -q -r requirements.txt
echo Dependencies installed

REM Check if Docker is available
echo.
echo Checking for Neo4j...
docker --version >nul 2>&1
if not errorlevel 1 (
    echo Docker found
    echo.
    set /p DOCKER_START="Would you like to start Neo4j with Docker? (y/n) "
    if /i "%DOCKER_START%"=="y" (
        echo Starting Neo4j in Docker...
        docker run -d --name neo4j-poc -p 7474:7474 -p 7687:7687 -e NEO4J_AUTH=neo4j/password neo4j:latest
        echo.
        echo IMPORTANT: Default password is 'password'
        echo    Update your .env file to match: NEO4J_PASSWORD=password
        echo.
        echo Neo4j is starting... (waiting 10 seconds)
        timeout /t 10 >nul
    )
) else (
    echo Docker not found. Make sure Neo4j is running at bolt://localhost:7687
)

REM Run the loader
echo.
echo ==================================================
echo Loading data into Neo4j...
echo ==================================================
echo.

python neo4j_loader.py

if errorlevel 1 (
    echo.
    echo Error loading data. Please check:
    echo 1. Neo4j is running (http://localhost:7474)
    echo 2. Password in .env matches Neo4j password
    echo 3. Connection settings in .env are correct
    pause
    exit /b 1
)

echo.
echo ==================================================
echo SUCCESS! Neo4j POC is ready
echo ==================================================
echo.
echo Next steps:
echo 1. Open Neo4j Browser: http://localhost:7474
echo 2. Login with: neo4j / password (or your configured password)
echo 3. Run example queries: python example_queries.py
echo.
echo Try this query in Neo4j Browser:
echo   MATCH (e:EventOfDefault) RETURN e LIMIT 25
echo.
pause
