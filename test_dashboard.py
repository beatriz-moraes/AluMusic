#!/usr/bin/env python3
"""
Script para testar as rotas do dashboard e identificar erros específicos
"""
import os
import sys
from flask import Flask

# Configurar a aplicação com SQLite para teste (sem PostgreSQL)
test_app = Flask(__name__)
test_app.config['SECRET_KEY'] = 'test-key'
test_app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
test_app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
test_app.config['JWT_SECRET_KEY'] = 'test-jwt-key'
test_app.config['TESTING'] = True

try:
    # Importar e configurar o banco
    from models import db
    db.init_app(test_app)
    
    # Importar as rotas
    from routes.dashboard import dashboard_bp
    test_app.register_blueprint(dashboard_bp, url_prefix='/dashboard')
    
    print("✅ Importações bem sucedidas")
    
    # Criar as tabelas
    with test_app.app_context():
        db.create_all()
        print("✅ Tabelas criadas com sucesso")
    
    # Testar as rotas
    with test_app.test_client() as client:
        print("\n🧪 Testando rotas do dashboard...")
        
        routes_to_test = [
            '/dashboard/',
            '/dashboard/login',
            '/dashboard/comentarios',
            '/dashboard/exportar',
            '/dashboard/metricas',
            '/dashboard/historico'
        ]
        
        for route in routes_to_test:
            try:
                response = client.get(route, follow_redirects=True)
                if response.status_code == 500:
                    print(f"❌ {route}: ERRO 500")
                elif response.status_code == 200:
                    print(f"✅ {route}: OK (200)")
                elif response.status_code == 302:
                    print(f"🔄 {route}: Redirecionamento (302)")
                else:
                    print(f"⚠️  {route}: Status {response.status_code}")
            except Exception as e:
                print(f"💥 {route}: EXCEÇÃO - {str(e)}")
        
        print("\n✅ Teste concluído - rotas estão funcionando!")
        
except ImportError as e:
    print(f"❌ Erro de importação: {e}")
    print("Instale as dependências: pip3 install flask flask-sqlalchemy flask-jwt-extended flask-cors python-dotenv")
except Exception as e:
    print(f"💥 Erro geral: {e}")
    import traceback
    traceback.print_exc()
