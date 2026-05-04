#!/bin/bash

# Setup and initialization script for RAG System

echo "🚀 Setting up AI Assistant RAG + Department Agents System..."

# Color codes
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# 1. Create data folders for each department
echo -e "${BLUE}📁 Creating data folder structure...${NC}"
mkdir -p backend/data/{hr,sales,dev,ceo,marketing,finance}
mkdir -p backend/vectorstore
mkdir -p backend/logs
echo -e "${GREEN}✓ Data folders created${NC}"

# 2. Create sample documents if they don't exist
echo -e "${BLUE}📄 Creating sample documents...${NC}"

# HR Sample
cat > backend/data/hr/sample_policies.txt << 'EOF'
# Employee Policies

## Working Hours
- Standard working hours: 9:00 AM - 5:00 PM
- Flexible working allowed with manager approval
- Remote work policy: 2 days per week

## Leave Policy
- Annual leave: 20 days per year
- Sick leave: 10 days per year
- Public holidays: As per government notification
- Maternity leave: 120 days
- Paternity leave: 10 days

## Benefits
- Health insurance for employee and family
- Dental coverage
- Vision coverage
- 401(k) retirement plan with company match (5%)
- Professional development budget: $2000/year
EOF

# Sales Sample
cat > backend/data/sales/sample_strategies.txt << 'EOF'
# Sales Strategies

## Sales Pipeline
1. Prospecting
   - Target 10 new leads per week
   - Use LinkedIn for B2B outreach
   - Referral program incentives

2. Qualifying
   - BANT qualification method
   - Budget, Authority, Need, Timeline
   - Initial call within 24 hours

3. Proposal
   - Custom proposal within 48 hours
   - Include ROI calculation
   - Reference case studies

4. Closing
   - Follow-up every 2 days
   - Escalate after 2 weeks of no response
   - Closing techniques: takeaway, urgency

## Pricing Strategy
- Enterprise: Custom pricing
- Mid-market: $5000-20000/year
- SMB: $500-5000/year
- Special discounts for annual commitment (20%)
EOF

# Dev Sample
cat > backend/data/dev/sample_architecture.txt << 'EOF'
# Development Architecture

## Technology Stack
- Backend: Python + FastAPI
- Database: MongoDB
- Vector DB: Chroma
- Frontend: React + Vite
- API: REST + WebSockets
- Auth: JWT tokens

## Deployment
- Docker containers
- Kubernetes orchestration
- CI/CD with GitHub Actions
- Infrastructure: AWS/Azure

## Code Standards
- PEP 8 for Python
- Pre-commit hooks required
- Minimum 80% test coverage
- Code review before merge
- Documentation required for public APIs

## Development Process
1. Create feature branch
2. Write tests first
3. Implement feature
4. Submit PR with description
5. Code review (minimum 2 approvals)
6. Merge and deploy

## API Guidelines
- RESTful endpoint design
- Semantic versioning
- Backward compatibility for 1 major version
- Rate limiting: 1000 req/min per user
- API documentation with Swagger
EOF

echo -e "${GREEN}✓ Sample documents created${NC}"

# 3. Check Python installation
echo -e "${BLUE}🐍 Checking Python installation...${NC}"
if ! command -v python3 &> /dev/null; then
    echo -e "${YELLOW}⚠ Python 3 not found. Please install Python 3.11+${NC}"
    exit 1
fi
PYTHON_VERSION=$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
echo -e "${GREEN}✓ Python ${PYTHON_VERSION} installed${NC}"

# 4. Create virtual environment if it doesn't exist
if [ ! -d "backend/.venv" ]; then
    echo -e "${BLUE}🔧 Creating virtual environment...${NC}"
    cd backend
    python3 -m venv .venv
    source .venv/bin/activate
    echo -e "${GREEN}✓ Virtual environment created${NC}"
else
    source backend/.venv/bin/activate
    echo -e "${GREEN}✓ Virtual environment activated${NC}"
fi

# 5. Install dependencies
echo -e "${BLUE}📦 Installing Python dependencies...${NC}"
pip install --upgrade pip
pip install -r backend/requirements.txt
echo -e "${GREEN}✓ Dependencies installed${NC}"

# 6. Check for .env file
echo -e "${BLUE}⚙️  Checking environment configuration...${NC}"
if [ ! -f "backend/.env" ]; then
    echo -e "${YELLOW}⚠ .env file not found. Creating template...${NC}"
    cat > backend/.env << 'EOF'
# OpenAI Configuration
OPENAI_API_KEY=your_openai_api_key_here

# MongoDB Configuration
MONGODB_URI=mongodb://localhost:27017
DATABASE_NAME=ai_assistant

# Logging
LOG_LEVEL=INFO
EOF
    echo -e "${YELLOW}⚠ Please update backend/.env with your API keys${NC}"
else
    echo -e "${GREEN}✓ .env file exists${NC}"
fi

echo ""
echo -e "${GREEN}✅ Setup Complete!${NC}"
echo ""
echo -e "${BLUE}Next steps:${NC}"
echo "1. Update backend/.env with your OpenAI API key"
echo "2. Ensure MongoDB is running"
echo "3. Start the backend: cd backend && python -m uvicorn app.main:app --reload"
echo "4. Initialize RAG system: curl -X POST http://localhost:8000/rag/initialize"
echo "5. Add your documents to backend/data/{department}/ folders"
echo ""
echo -e "${BLUE}Documentation:${NC}"
echo "See RAG_SYSTEM_GUIDE.md for detailed setup instructions"
echo ""
