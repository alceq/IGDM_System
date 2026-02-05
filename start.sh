#!/bin/bash

# ===========================================
# SHADOW OPERATOR - STEALTH STARTUP SCRIPT
# ===========================================

set -e

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
CYAN='\033[0;36m'
NC='\033[0m'

echo -e "${CYAN}"
echo "███████╗██╗  ██╗ █████╗ ██████╗  ██████╗ ██╗    ██╗"
echo "██╔════╝██║  ██║██╔══██╗██╔══██╗██╔═══██╗██║    ██║"
echo "███████╗███████║███████║██║  ██║██║   ██║██║ █╗ ██║"
echo "╚════██║██╔══██║██╔══██║██║  ██║██║   ██║██║███╗██║"
echo "███████║██║  ██║██║  ██║██████╔╝╚██████╔╝╚███╔███╔╝"
echo "╚══════╝╚═╝  ╚═╝╚═╝  ╚═╝╚═════╝  ╚═════╝  ╚══╝╚══╝ "
echo -e "${NC}"
echo -e "${GREEN}OPERATOR SYSTEM v2.0${NC}"
echo ""

# Check for required commands
check_requirements() {
    echo -e "${YELLOW}[*] Checking requirements...${NC}"
    
    if ! command -v docker &> /dev/null; then
        echo -e "${RED}[!] Docker not found. Please install Docker.${NC}"
        exit 1
    fi
    
    if ! command -v docker-compose &> /dev/null && ! docker compose version &> /dev/null; then
        echo -e "${RED}[!] Docker Compose not found. Please install Docker Compose.${NC}"
        exit 1
    fi
    
    echo -e "${GREEN}[✓] All requirements met${NC}"
}

# Development mode - run locally without Docker
dev_mode() {
    echo -e "${CYAN}[*] Starting in DEVELOPMENT mode...${NC}"
    
    # Start services in background
    echo -e "${YELLOW}[*] Starting PostgreSQL, Redis, and Vault...${NC}"
    docker-compose up -d postgres redis vault
    
    sleep 3
    
    # Wait for services
    echo -e "${YELLOW}[*] Waiting for services to be ready...${NC}"
    until docker-compose exec -T postgres pg_isready -U shadow -d shadow_operator; do
        sleep 1
    done
    
    echo -e "${GREEN}[✓] Database ready${NC}"
    
    # Run migrations
    echo -e "${YELLOW}[*] Running database migrations...${NC}"
    cd prospecting-api && npx prisma migrate deploy && cd ..
    
    echo ""
    echo -e "${GREEN}[✓] Infrastructure ready!${NC}"
    echo ""
    echo -e "${CYAN}Now run in separate terminals:${NC}"
    echo -e "  Terminal 1: ${YELLOW}cd prospecting-api && npm run dev${NC}"
    echo -e "  Terminal 2: ${YELLOW}cd dashboard && npm run dev${NC}"
    echo -e "  Terminal 3 (optional): ${YELLOW}cd prospecting-api && npm run worker:instagram${NC}"
    echo ""
    echo -e "${GREEN}Access:${NC}"
    echo -e "  Dashboard: http://localhost:3000"
    echo -e "  API:       http://localhost:3001"
}

# Production mode - full Docker deployment
prod_mode() {
    echo -e "${CYAN}[*] Starting in PRODUCTION mode (Stealth)...${NC}"
    
    # Check for proxy configuration
    if [ -z "$INSTAGRAM_PROXY" ]; then
        echo -e "${YELLOW}[!] WARNING: No proxy configured. Traffic will use your IP.${NC}"
        echo -e "    Set INSTAGRAM_PROXY in .env.production for stealth mode."
        echo ""
    fi
    
    # Build and start all services
    echo -e "${YELLOW}[*] Building containers...${NC}"
    docker-compose build
    
    echo -e "${YELLOW}[*] Starting all services...${NC}"
    docker-compose up -d
    
    # Wait for API to be ready
    echo -e "${YELLOW}[*] Waiting for API to start...${NC}"
    sleep 10
    
    # Run migrations
    echo -e "${YELLOW}[*] Running database migrations...${NC}"
    docker-compose exec -T api npx prisma migrate deploy
    
    echo ""
    echo -e "${GREEN}[✓] SHADOW OPERATOR IS ONLINE${NC}"
    echo ""
    echo -e "${CYAN}Services:${NC}"
    echo -e "  Dashboard:  http://localhost:3000"
    echo -e "  API:        http://localhost:3001"
    echo -e "  PostgreSQL: localhost:5432"
    echo -e "  Redis:      localhost:6379"
    echo ""
    echo -e "${CYAN}Commands:${NC}"
    echo -e "  View logs:    ${YELLOW}docker-compose logs -f${NC}"
    echo -e "  Stop all:     ${YELLOW}docker-compose down${NC}"
    echo -e "  Worker logs:  ${YELLOW}docker-compose logs -f worker${NC}"
}

# Stealth stop - clear all traces
stealth_stop() {
    echo -e "${YELLOW}[*] Initiating stealth shutdown...${NC}"
    
    # Stop all containers
    docker-compose down
    
    # Clear worker sessions
    echo -e "${YELLOW}[*] Clearing session data...${NC}"
    docker volume rm shadow_operator_worker_sessions 2>/dev/null || true
    
    # Clear any local cookies
    rm -rf prospecting-api/sessions/* 2>/dev/null || true
    
    echo -e "${GREEN}[✓] All traces cleared${NC}"
}

# Show status
status() {
    echo -e "${CYAN}[*] Service Status:${NC}"
    docker-compose ps
}

# Main menu
case "${1:-}" in
    dev)
        check_requirements
        dev_mode
        ;;
    prod)
        check_requirements
        prod_mode
        ;;
    stop)
        stealth_stop
        ;;
    status)
        status
        ;;
    logs)
        docker-compose logs -f ${2:-}
        ;;
    *)
        echo "Usage: $0 {dev|prod|stop|status|logs [service]}"
        echo ""
        echo "Commands:"
        echo "  dev     - Start infrastructure for local development"
        echo "  prod    - Start full production deployment (Docker)"
        echo "  stop    - Stop all services and clear traces"
        echo "  status  - Show service status"
        echo "  logs    - View logs (optionally specify service)"
        exit 1
        ;;
esac
