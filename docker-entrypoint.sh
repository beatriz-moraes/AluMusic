#!/bin/bash
set -e

echo "=== AluMusic Docker Entrypoint ==="

# Aguardar PostgreSQL estar pronto
echo "Aguardando PostgreSQL..."
while ! nc -z $POSTGRES_HOST $POSTGRES_PORT; do
  sleep 1
done
echo "PostgreSQL está pronto!"

# Aguardar Redis estar pronto (se configurado)
if [ -n "$REDIS_URL" ]; then
    echo "Aguardando Redis..."
    while ! nc -z redis 6379; do
        sleep 1
    done
    echo "Redis está pronto!"
fi

# Executar migrações do banco
echo "Executando migrações do banco..."
python -c "
from app import app, db
with app.app_context():
    db.create_all()
    print('Tabelas criadas/atualizadas com sucesso!')
"

# Criar usuário admin padrão se não existir
echo "Verificando usuário admin padrão..."
python -c "
from app import app, db
from models import Usuario
with app.app_context():
    admin = Usuario.query.filter_by(username='admin').first()
    if not admin:
        admin = Usuario(
            username='admin',
            email='admin@alumusic.com',
            is_admin=True
        )
        admin.set_password('admin123')
        db.session.add(admin)
        db.session.commit()
        print('Usuário admin criado: admin/admin123')
    else:
        print('Usuário admin já existe')
"

# Executar comando passado
echo "Iniciando aplicação..."
exec "$@"
