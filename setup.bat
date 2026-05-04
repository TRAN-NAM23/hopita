@echo off
REM Setup script for RAG System (Windows)

echo.
echo 🚀 Setting up AI Assistant RAG + Department Agents System...
echo.

REM 1. Create data folders
echo 📁 Creating data folder structure...
if not exist "backend\data\hr" mkdir backend\data\hr
if not exist "backend\data\sales" mkdir backend\data\sales
if not exist "backend\data\dev" mkdir backend\data\dev
if not exist "backend\data\ceo" mkdir backend\data\ceo
if not exist "backend\data\marketing" mkdir backend\data\marketing
if not exist "backend\data\finance" mkdir backend\data\finance
if not exist "backend\vectorstore" mkdir backend\vectorstore
if not exist "backend\logs" mkdir backend\logs
echo ✓ Data folders created

REM 2. Create sample documents
echo.
echo 📄 Creating sample documents...

REM HR Sample
(
echo # Employee Policies
echo.
echo ## Working Hours
echo - Standard working hours: 9:00 AM - 5:00 PM
echo - Flexible working allowed with manager approval
echo - Remote work policy: 2 days per week
echo.
echo ## Leave Policy
echo - Annual leave: 20 days per year
echo - Sick leave: 10 days per year
echo - Health insurance for employee and family
) > backend\data\hr\sample_policies.txt

REM Sales Sample
(
echo # Sales Strategies
echo.
echo ## Sales Pipeline
echo 1. Prospecting - Target 10 new leads per week
echo 2. Qualifying - BANT qualification method
echo 3. Proposal - Custom proposal within 48 hours
echo 4. Closing - Follow-up every 2 days
echo.
echo ## Pricing Strategy
echo - Enterprise: Custom pricing
echo - Mid-market: $5000-20000/year
) > backend\data\sales\sample_strategies.txt

REM Dev Sample
(
echo # Development Architecture
echo.
echo ## Technology Stack
echo - Backend: Python + FastAPI
echo - Database: MongoDB
echo - Vector DB: Chroma
echo - Frontend: React + Vite
echo.
echo ## Code Standards
echo - PEP 8 for Python
echo - Pre-commit hooks required
echo - Minimum 80%% test coverage
) > backend\data\dev\sample_architecture.txt

echo ✓ Sample documents created

REM 3. Check Python installation
echo.
echo 🐍 Checking Python installation...
python --version >nul 2>&1
if errorlevel 1 (
    echo ⚠ Python not found. Please install Python 3.11+
    pause
    exit /b 1
)
for /f "tokens=2" %%i in ('python --version 2^>^&1') do set PYTHON_VERSION=%%i
echo ✓ Python %PYTHON_VERSION% installed

REM 4. Create virtual environment
echo.
echo 🔧 Creating/activating virtual environment...
if not exist "backend\.venv" (
    cd backend
    python -m venv .venv
    call .venv\Scripts\activate.bat
    cd ..
) else (
    cd backend
    call .venv\Scripts\activate.bat
    cd ..
)
echo ✓ Virtual environment ready

REM 5. Install dependencies
echo.
echo 📦 Installing Python dependencies...
cd backend
python -m pip install --upgrade pip >nul 2>&1
pip install -r requirements.txt
cd ..
echo ✓ Dependencies installed

REM 6. Check for .env file
echo.
echo ⚙️  Checking environment configuration...
if not exist "backend\.env" (
    echo ⚠ .env file not found. Creating template...
    (
        echo # OpenAI Configuration
        echo OPENAI_API_KEY=your_openai_api_key_here
        echo.
        echo # MongoDB Configuration
        echo MONGODB_URI=mongodb://localhost:27017
        echo DATABASE_NAME=ai_assistant
        echo.
        echo # Logging
        echo LOG_LEVEL=INFO
    ) > backend\.env
    echo ⚠ Please update backend\.env with your API keys
) else (
    echo ✓ .env file exists
)

echo.
echo ✅ Setup Complete!
echo.
echo 📋 Next steps:
echo 1. Update backend\.env with your OpenAI API key
echo 2. Ensure MongoDB is running
echo 3. Start the backend: cd backend && python -m uvicorn app.main:app --reload
echo 4. Initialize RAG system: curl -X POST http://localhost:8000/rag/initialize
echo 5. Add your documents to backend\data\{department}\ folders
echo.
echo 📚 Documentation:
echo See RAG_SYSTEM_GUIDE.md for detailed setup instructions
echo.
pause
