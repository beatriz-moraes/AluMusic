import pytest
import os
import tempfile
from app import app, db
from models import Usuario, Comentario

@pytest.fixture(scope='session')
def test_app():
    """Cria aplicação Flask para testes"""
    
    # Configurar banco de dados temporário
    db_fd, db_path = tempfile.mkstemp()
    
    app.config.update({
        'TESTING': True,
        'SQLALCHEMY_DATABASE_URI': f'sqlite:///{db_path}',
        'SQLALCHEMY_TRACK_MODIFICATIONS': False,
        'SECRET_KEY': 'test-secret-key',
        'JWT_SECRET_KEY': 'test-jwt-secret-key',
        'WTF_CSRF_ENABLED': False
    })
    
    with app.app_context():
        db.create_all()
        yield app
        
    # Cleanup
    os.close(db_fd)
    os.unlink(db_path)

@pytest.fixture
def client(test_app):
    """Cliente de teste Flask"""
    return test_app.test_client()

@pytest.fixture
def runner(test_app):
    """Runner de comandos CLI"""
    return test_app.test_cli_runner()

@pytest.fixture
def app_context(test_app):
    """Contexto da aplicação"""
    with test_app.app_context():
        yield test_app

@pytest.fixture
def db_session(app_context):
    """Sessão do banco de dados para testes"""
    db.session.begin()
    yield db.session
    db.session.rollback()
    db.session.close()

@pytest.fixture
def usuario_teste(app_context):
    """Usuário de teste"""
    usuario = Usuario(
        username='teste_user',
        email='teste@example.com',
        is_admin=False
    )
    usuario.set_password('senha123')
    
    db.session.add(usuario)
    db.session.commit()
    
    return usuario

@pytest.fixture
def admin_teste(app_context):
    """Usuário admin de teste"""
    admin = Usuario(
        username='admin_user',
        email='admin@example.com',
        is_admin=True
    )
    admin.set_password('admin123')
    
    db.session.add(admin)
    db.session.commit()
    
    return admin

@pytest.fixture
def comentario_teste(app_context):
    """Comentário de teste"""
    comentario = Comentario(
        id='teste-uuid-123',
        texto='Este é um comentário de teste muito interessante',
        artista='Artista Teste',
        album='Album Teste',
        categoria='ELOGIO',
        confianca=0.85,
        processed=True
    )
    comentario.set_tags([
        {'codigo': 'feat_vocal', 'explicacao': 'Comentário sobre performance vocal'},
        {'codigo': 'album_producao', 'explicacao': 'Comentário sobre produção do álbum'}
    ])
    
    db.session.add(comentario)
    db.session.commit()
    
    return comentario

@pytest.fixture
def token_auth(client, usuario_teste):
    """Token JWT para autenticação"""
    response = client.post('/api/auth/login', json={
        'username': usuario_teste.username,
        'password': 'senha123'
    })
    
    data = response.get_json()
    return data['access_token']

@pytest.fixture
def token_admin(client, admin_teste):
    """Token JWT para admin"""
    response = client.post('/api/auth/login', json={
        'username': admin_teste.username,
        'password': 'admin123'
    })
    
    data = response.get_json()
    return data['access_token']

@pytest.fixture
def headers_auth(token_auth):
    """Headers com autenticação JWT"""
    return {'Authorization': f'Bearer {token_auth}'}

@pytest.fixture
def headers_admin(token_admin):
    """Headers com autenticação JWT admin"""
    return {'Authorization': f'Bearer {token_admin}'}

# Fixtures para dados de exemplo
@pytest.fixture
def comentarios_exemplo():
    """Lista de comentários para testes"""
    return [
        {
            'id': 'exemplo-1',
            'texto': 'Música incrível, amei muito!',
            'artista': 'Artista 1'
        },
        {
            'id': 'exemplo-2', 
            'texto': 'Não gostei nada, muito ruim',
            'artista': 'Artista 2'
        },
        {
            'id': 'exemplo-3',
            'texto': 'Deveria fazer uma colaboração',
            'artista': 'Artista 3'
        },
        {
            'id': 'exemplo-4',
            'texto': 'Quando sai o próximo álbum?',
            'artista': 'Artista 4'
        },
        {
            'id': 'exemplo-5',
            'texto': 'Clique aqui para desconto',
            'artista': 'Artista 5'
        }
    ]
