#!/usr/bin/env bash
set -e

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="$REPO_ROOT/backend"
FRONTEND_DIR="$REPO_ROOT/frontend"
VENV_DIR="$BACKEND_DIR/.venv"

RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'
CYAN='\033[0;36m'; BOLD='\033[1m'; NC='\033[0m'

info()    { echo -e "${CYAN}[INFO]${NC}  $*"; }
success() { echo -e "${GREEN}[OK]${NC}    $*"; }
warn()    { echo -e "${YELLOW}[WARN]${NC}  $*"; }
error()   { echo -e "${RED}[ERROR]${NC} $*" >&2; }

require() {
  if ! command -v "$1" &>/dev/null; then
    error "Required command '$1' not found. Run './run_local.sh --setup' first."
    exit 1
  fi
}

wait_for_port() {
  local name="$1" port="$2" retries=45
  info "Waiting for $name on port $port…"
  for ((i=1; i<=retries; i++)); do
    if nc -z localhost "$port" 2>/dev/null; then
      success "$name is up (port $port)"
      return 0
    fi
    sleep 2
  done
  error "$name did not start on port $port after $((retries*2))s"
  return 1
}

setup() {
  echo -e "\n${BOLD}=== AEGIS Local Setup ===${NC}\n"

  if ! command -v brew &>/dev/null; then
    error "Homebrew not found. Install it: https://brew.sh"
    exit 1
  fi

  info "Installing system dependencies via Homebrew…"
  brew install python@3.12 postgresql@16 neo4j redis ollama 2>/dev/null || true

  curl -L -o qdrant-mac.tar.gz https://github.com/qdrant/qdrant/releases/download/v1.12.4/qdrant-aarch64-apple-darwin.tar.gz
  tar -xzf qdrant-mac.tar.gz
  rm qdrant-mac.tar.gz
  chmod +x qdrant
  mkdir -p /opt/homebrew/bin
  mv qdrant /opt/homebrew/bin/qdrant
  xattr -d com.apple.quarantine /opt/homebrew/bin/qdrant 2>/dev/null || true

  info "Creating Python 3.12 venv at $VENV_DIR…"
  /opt/homebrew/bin/python3.12 -m venv "$VENV_DIR"
  source "$VENV_DIR/bin/activate"
  pip install --upgrade pip -q
  pip install -r "$BACKEND_DIR/requirements.txt"
  success "Python deps installed"

  info "Installing frontend Node deps…"
  cd "$FRONTEND_DIR" && npm install && cd "$REPO_ROOT"
  success "Node deps installed"

  if [ ! -f "$FRONTEND_DIR/.env.local" ]; then
    cp "$FRONTEND_DIR/.env.local.example" "$FRONTEND_DIR/.env.local"
    success "Created frontend/.env.local"
  fi

  neo4j-admin dbms set-initial-password aegis_dev_password 2>/dev/null || true

  info "Pulling Ollama model llama3.2:3b…"
  ollama pull llama3.2:3b || warn "Pull failed — run manually: ollama pull llama3.2:3b"

  echo -e "\n${GREEN}${BOLD}Setup complete! Now run: ./run_local.sh${NC}\n"
  exit 0
}

[ "${1}" == "--setup" ] && setup

echo -e "\n${BOLD}=== Starting AEGIS (local) ===${NC}\n"

require nc
require python3
require node
require npm

if [ ! -d "$VENV_DIR" ]; then
  error "Python venv not found. Run: ./run_local.sh --setup"
  exit 1
fi
source "$VENV_DIR/bin/activate"

info "Starting PostgreSQL…"
if ! pg_isready -q 2>/dev/null; then
  brew services start postgresql@16
  wait_for_port "PostgreSQL" 5432
else
  success "PostgreSQL already running"
fi

CURRENT_USER="$(whoami)"
psql -U "$CURRENT_USER" postgres -tc "SELECT 1 FROM pg_roles WHERE rolname='aegis'" \
  | grep -q 1 || psql -U "$CURRENT_USER" postgres \
  -c "CREATE USER aegis WITH PASSWORD 'aegis_dev_password';"
psql -U "$CURRENT_USER" postgres -tc "SELECT 1 FROM pg_database WHERE datname='aegis'" \
  | grep -q 1 || psql -U "$CURRENT_USER" postgres \
  -c "CREATE DATABASE aegis OWNER aegis;"

info "Starting Neo4j…"
if ! nc -z localhost 7687 2>/dev/null; then
  brew services start neo4j
  wait_for_port "Neo4j" 7687
else
  success "Neo4j already running"
fi

info "Starting Redis…"
if ! nc -z localhost 6379 2>/dev/null; then
  brew services start redis
  wait_for_port "Redis" 6379
else
  success "Redis already running"
fi

info "Starting Qdrant…"
if ! nc -z localhost 6333 2>/dev/null; then
  qdrant >> /tmp/qdrant.log 2>&1 &
  QDRANT_PID=$!
  wait_for_port "Qdrant" 6333
else
  success "Qdrant already running"
fi

info "Starting Ollama…"
if ! nc -z localhost 11434 2>/dev/null; then
  brew services start ollama
  wait_for_port "Ollama" 11434
else
  success "Ollama already running"
fi

info "Starting FastAPI backend…"
cd "$BACKEND_DIR"
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload >> /tmp/aegis_backend.log 2>&1 &
BACKEND_PID=$!
wait_for_port "Backend" 8000
success "Backend PID $BACKEND_PID → http://localhost:8000"

info "Starting Next.js frontend…"
cd "$FRONTEND_DIR"
npm run dev >> /tmp/aegis_frontend.log 2>&1 &
FRONTEND_PID=$!
wait_for_port "Frontend" 3000
success "Frontend PID $FRONTEND_PID → http://localhost:3000"

echo ""
echo -e "${GREEN}${BOLD}╔══════════════════════════════════════════╗${NC}"
echo -e "${GREEN}${BOLD}║       AEGIS is running locally! 🚀       ║${NC}"
echo -e "${GREEN}${BOLD}╠══════════════════════════════════════════╣${NC}"
echo -e "${GREEN}${BOLD}║  Frontend  →  http://localhost:3000      ║${NC}"
echo -e "${GREEN}${BOLD}║  Landing   →  http://localhost:3000/landing ║${NC}"
echo -e "${GREEN}${BOLD}║  Backend   →  http://localhost:8000      ║${NC}"
echo -e "${GREEN}${BOLD}║  API Docs  →  http://localhost:8000/docs ║${NC}"
echo -e "${GREEN}${BOLD}║  Neo4j UI  →  http://localhost:7474      ║${NC}"
echo -e "${GREEN}${BOLD}╚══════════════════════════════════════════╝${NC}"
echo ""
echo -e "Logs: ${YELLOW}/tmp/aegis_backend.log${NC}  /  ${YELLOW}/tmp/aegis_frontend.log${NC}"
echo -e "Press ${BOLD}Ctrl+C${NC} to stop backend & frontend."

cleanup() {
  echo -e "\n${YELLOW}Stopping app processes…${NC}"
  kill "$BACKEND_PID" "$FRONTEND_PID" "$QDRANT_PID" 2>/dev/null || true
  echo -e "${GREEN}Done. To also stop services:${NC}"
  echo "  brew services stop postgresql@16 neo4j redis ollama"
}
trap cleanup INT TERM

wait "$BACKEND_PID" "$FRONTEND_PID"
