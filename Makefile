# Makefile para AluMusic
# Comandos úteis para desenvolvimento e produção

.PHONY: help install dev prod test clean docker logs backup

# Configurações
PYTHON := python3
PIP := pip3
DOCKER_COMPOSE := docker-compose

help: ## Mostrar ajuda
	@echo "AluMusic - Sistema de Análise de Feedbacks Musicais"
	@echo "Comandos disponíveis:"
	@awk 'BEGIN {FS = ":.*?## "} /^[a-zA-Z_-]+:.*?## / {printf "  %-15s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

install: ## Instalar dependências
	$(PIP) install -r requirements.txt
	@echo "✅ Dependências instaladas"

install-dev: ## Instalar dependências de desenvolvimento
	$(PIP) install -r requirements.txt
	$(PIP) install pytest pytest-cov pytest-flask black flake8 mypy
	@echo "✅ Dependências de desenvolvimento instaladas"

dev: ## Executar em modo desenvolvimento
	@echo "🚀 Iniciando aplicação em modo desenvolvimento..."
	FLASK_ENV=development $(PYTHON) app.py

prod: ## Executar em modo produção (local)
	@echo "🚀 Iniciando aplicação em modo produção..."
	gunicorn --bind 0.0.0.0:5000 --workers 4 app:app

docker-build: ## Construir imagem Docker
	@echo "🐳 Construindo imagem Docker..."
	docker build -t alumusic:latest .

docker-up: ## Subir containers Docker
	@echo "🐳 Iniciando containers..."
	$(DOCKER_COMPOSE) up -d
	@echo "✅ Containers iniciados"
	@echo "📊 Dashboard: http://localhost:5000/dashboard"
	@echo "📈 Relatório: http://localhost:5000/relatorio/semana"

docker-down: ## Parar containers Docker
	@echo "🐳 Parando containers..."
	$(DOCKER_COMPOSE) down
	@echo "✅ Containers parados"

docker-restart: docker-down docker-up ## Reiniciar containers

docker-logs: ## Ver logs dos containers
	$(DOCKER_COMPOSE) logs -f

docker-clean: ## Limpar volumes e containers Docker
	@echo "🧹 Limpando containers e volumes..."
	$(DOCKER_COMPOSE) down -v
	docker system prune -f
	@echo "✅ Limpeza concluída"

test: ## Executar todos os testes
	@echo "🧪 Executando testes..."
	pytest -v

test-cov: ## Executar testes com cobertura
	@echo "🧪 Executando testes com cobertura..."
	pytest --cov=. --cov-report=html --cov-report=term

test-unit: ## Executar apenas testes unitários
	@echo "🧪 Executando testes unitários..."
	pytest tests/ -m unit -v

test-integration: ## Executar apenas testes de integração
	@echo "🧪 Executando testes de integração..."
	pytest tests/ -m integration -v

test-api: ## Executar apenas testes de API
	@echo "🧪 Executando testes de API..."
	pytest tests/test_api*.py -v

lint: ## Verificar código com linters
	@echo "🔍 Verificando código..."
	flake8 --max-line-length=100 --ignore=E203,W503 .
	black --check --diff .
	@echo "✅ Código verificado"

format: ## Formatar código
	@echo "✨ Formatando código..."
	black .
	@echo "✅ Código formatado"

eval: ## Executar avaliação do modelo
	@echo "📊 Executando avaliação do modelo..."
	$(PYTHON) avaliar_modelo.py

eval-verbose: ## Executar avaliação detalhada
	@echo "📊 Executando avaliação detalhada..."
	$(PYTHON) avaliar_modelo.py --verbose

resumo: ## Gerar resumo semanal
	@echo "📄 Gerando resumo semanal..."
	$(PYTHON) gerar_resumo_semanal.py

resumo-dry: ## Gerar resumo sem enviar email
	@echo "📄 Gerando resumo (modo teste)..."
	$(PYTHON) gerar_resumo_semanal.py --dry-run

resumo-list: ## Listar semanas disponíveis
	@echo "📄 Listando semanas disponíveis..."
	$(PYTHON) gerar_resumo_semanal.py --list-weeks

db-init: ## Inicializar banco de dados
	@echo "🗄️ Inicializando banco de dados..."
	$(PYTHON) -c "from app import app, db; app.app_context().push(); db.create_all(); print('✅ Banco inicializado')"

db-migrate: ## Executar migrações (se houver)
	@echo "🗄️ Executando migrações..."
	$(PYTHON) -c "from app import app, db; app.app_context().push(); db.create_all(); print('✅ Migrações executadas')"

db-seed: ## Popular banco com dados de exemplo
	@echo "🌱 Populando banco com dados de exemplo..."
	$(PYTHON) -c "\
	from app import app, db; \
	from models import Usuario; \
	app.app_context().push(); \
	if not Usuario.query.filter_by(username='admin').first(): \
		admin = Usuario(username='admin', email='admin@alumusic.com', is_admin=True); \
		admin.set_password('admin123'); \
		db.session.add(admin); \
		db.session.commit(); \
		print('✅ Usuário admin criado: admin/admin123'); \
	else: \
		print('ℹ️ Usuário admin já existe')"

backup: ## Fazer backup do banco
	@echo "💾 Fazendo backup do banco..."
	@if [ -z "$$DATABASE_URL" ]; then \
		echo "❌ DATABASE_URL não definida"; \
		exit 1; \
	fi
	@BACKUP_FILE="backup_$$(date +%Y%m%d_%H%M%S).sql"; \
	pg_dump "$$DATABASE_URL" > "$$BACKUP_FILE"; \
	echo "✅ Backup salvo: $$BACKUP_FILE"

restore: ## Restaurar backup (usar: make restore BACKUP_FILE=arquivo.sql)
	@echo "🔄 Restaurando backup..."
	@if [ -z "$$BACKUP_FILE" ]; then \
		echo "❌ Use: make restore BACKUP_FILE=arquivo.sql"; \
		exit 1; \
	fi
	@if [ -z "$$DATABASE_URL" ]; then \
		echo "❌ DATABASE_URL não definida"; \
		exit 1; \
	fi
	psql "$$DATABASE_URL" < "$$BACKUP_FILE"
	@echo "✅ Backup restaurado"

status: ## Ver status dos serviços
	@echo "📊 Status dos serviços:"
	@if docker-compose ps > /dev/null 2>&1; then \
		$(DOCKER_COMPOSE) ps; \
	else \
		echo "❌ Docker Compose não está rodando"; \
	fi

health: ## Verificar saúde da aplicação
	@echo "🏥 Verificando saúde da aplicação..."
	@curl -s -o /dev/null -w "%{http_code}" http://localhost:5000/ | grep -q 200 && \
		echo "✅ Aplicação respondendo" || \
		echo "❌ Aplicação não responde"

clean: ## Limpar arquivos temporários
	@echo "🧹 Limpando arquivos temporários..."
	find . -type f -name "*.pyc" -delete
	find . -type d -name "__pycache__" -delete
	find . -type f -name "*.log" -delete
	rm -rf .pytest_cache/
	rm -rf htmlcov/
	rm -rf .coverage
	rm -f relatorio_metricas_*.txt
	@echo "✅ Limpeza concluída"

requirements: ## Atualizar requirements.txt
	@echo "📋 Atualizando requirements.txt..."
	pip freeze > requirements.txt
	@echo "✅ Requirements atualizados"

setup: install db-init db-seed ## Configuração inicial completa
	@echo "🎉 Configuração inicial concluída!"
	@echo ""
	@echo "Próximos passos:"
	@echo "1. Configurar variáveis de ambiente (.env)"
	@echo "2. Executar: make docker-up"
	@echo "3. Acessar: http://localhost:5000"

deploy: ## Deploy para produção (Docker)
	@echo "🚀 Fazendo deploy para produção..."
	@if [ ! -f .env ]; then \
		echo "❌ Arquivo .env não encontrado"; \
		echo "Copie env.example para .env e configure as variáveis"; \
		exit 1; \
	fi
	$(DOCKER_COMPOSE) -f docker-compose.yml --profile production up -d
	@echo "✅ Deploy concluído"

logs-app: ## Ver logs da aplicação
	$(DOCKER_COMPOSE) logs -f app

logs-db: ## Ver logs do banco
	$(DOCKER_COMPOSE) logs -f postgres

logs-redis: ## Ver logs do Redis
	$(DOCKER_COMPOSE) logs -f redis

logs-nginx: ## Ver logs do Nginx
	$(DOCKER_COMPOSE) logs -f nginx

monitor: ## Monitorar recursos dos containers
	@echo "📊 Monitorando recursos..."
	watch -n 2 'docker stats --format "table {{.Container}}\t{{.CPUPerc}}\t{{.MemUsage}}\t{{.NetIO}}\t{{.BlockIO}}"'

shell: ## Entrar no container da aplicação
	$(DOCKER_COMPOSE) exec app /bin/bash

shell-db: ## Entrar no container do banco
	$(DOCKER_COMPOSE) exec postgres psql -U postgres -d alumusic

# Comandos avançados
stress-test: ## Teste de carga básico
	@echo "🔥 Executando teste de carga..."
	@for i in {1..10}; do \
		curl -s http://localhost:5000/relatorio/semana?formato=json > /dev/null & \
	done; \
	wait; \
	echo "✅ Teste de carga concluído"

security-scan: ## Verificação básica de segurança
	@echo "🔒 Verificando segurança básica..."
	@echo "Checando headers de segurança..."
	@curl -I http://localhost:5000/ 2>/dev/null | grep -E "(X-Frame-Options|X-Content-Type-Options|X-XSS-Protection)" || \
		echo "⚠️ Headers de segurança podem estar ausentes"
	@echo "✅ Verificação concluída"

docs: ## Gerar documentação da API
	@echo "📚 Gerando documentação..."
	@echo "Documentação disponível no README.md"

all: clean install test lint docker-build ## Executar pipeline completo
