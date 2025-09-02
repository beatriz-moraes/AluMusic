from flask import Flask, request, jsonify, render_template, redirect, url_for, session
from flask_jwt_extended import JWTManager, jwt_required, create_access_token, get_jwt_identity
from flask_cors import CORS
from datetime import datetime, timedelta
import os
from dotenv import load_dotenv
import uuid
import json

load_dotenv()

app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev-secret-key-local-alumusic-2024')
app.config['JWT_SECRET_KEY'] = os.getenv('JWT_SECRET_KEY', 'jwt-secret-key-local-alumusic-2024')
app.config['JWT_ACCESS_TOKEN_EXPIRES'] = timedelta(hours=24)

# Configuração de banco com fallback inteligente para SQLite
database_url = os.getenv('DATABASE_URL', 'postgresql://postgres:postgres@localhost/alumusic')

# Detectar se PostgreSQL/psycopg2 está disponível
use_sqlite = False
if database_url.startswith('postgresql://'):
    try:
        import psycopg2
        print(f"✅ PostgreSQL disponível, usando: {database_url}")
        app.config['SQLALCHEMY_DATABASE_URI'] = database_url
    except ImportError:
        print("⚠️  psycopg2 não instalado, usando SQLite como fallback")
        use_sqlite = True
    except Exception as e:
        print(f"⚠️  Erro ao conectar PostgreSQL ({e}), usando SQLite como fallback")
        use_sqlite = True
else:
    app.config['SQLALCHEMY_DATABASE_URI'] = database_url

if use_sqlite:
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///alumusic_local.db'
    print("📁 Usando SQLite local: alumusic_local.db")

app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Importar modelos primeiro para configurar db
from models import db
db.init_app(app)

jwt = JWTManager(app)
CORS(app)

# Importar modelos e rotas
from models import *
from routes.auth import auth_bp
from routes.comentarios import comentarios_bp
from routes.relatorio import relatorio_bp
from routes.dashboard import dashboard_bp
from routes.insights import insights_bp

# Registrar blueprints
app.register_blueprint(auth_bp, url_prefix='/api/auth')
app.register_blueprint(comentarios_bp, url_prefix='/api/comentarios')
app.register_blueprint(relatorio_bp, url_prefix='/relatorio')
app.register_blueprint(dashboard_bp, url_prefix='/dashboard')
app.register_blueprint(insights_bp, url_prefix='/insights')

@app.route('/')
def index():
    return render_template('index.html')

# Flask 3.0 removeu before_first_request
# As tabelas são criadas pelo docker-entrypoint.sh

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)
