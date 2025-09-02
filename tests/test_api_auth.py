import pytest
from models import Usuario

class TestAuthAPI:
    """Testes para API de autenticação"""
    
    def test_registro_usuario_sucesso(self, client):
        """Teste registro de usuário com sucesso"""
        data = {
            'username': 'novo_usuario',
            'email': 'novo@example.com',
            'password': 'SenhaSegura123'
        }
        
        response = client.post('/api/auth/registro', json=data)
        assert response.status_code == 201
        
        json_data = response.get_json()
        assert 'mensagem' in json_data
        assert json_data['usuario']['username'] == 'novo_usuario'
        assert json_data['usuario']['email'] == 'novo@example.com'
        assert json_data['usuario']['is_admin'] == False
        assert 'password_hash' not in json_data['usuario']
    
    def test_registro_usuario_dados_invalidos(self, client):
        """Teste registro com dados inválidos"""
        # Username muito curto
        response = client.post('/api/auth/registro', json={
            'username': 'ab',
            'email': 'email@test.com',
            'password': 'SenhaSegura123'
        })
        assert response.status_code == 400
        assert 'Username deve ter pelo menos 3 caracteres' in response.get_json()['erro']
        
        # Email inválido
        response = client.post('/api/auth/registro', json={
            'username': 'usuario_teste',
            'email': 'email_invalido',
            'password': 'SenhaSegura123'
        })
        assert response.status_code == 400
        assert 'Email inválido' in response.get_json()['erro']
        
        # Senha fraca
        response = client.post('/api/auth/registro', json={
            'username': 'usuario_teste',
            'email': 'email@test.com',
            'password': '123'
        })
        assert response.status_code == 400
        assert 'Senha deve ter pelo menos' in response.get_json()['erro']
    
    def test_registro_usuario_duplicado(self, client, usuario_teste):
        """Teste registro com username/email já existente"""
        # Username duplicado
        response = client.post('/api/auth/registro', json={
            'username': usuario_teste.username,
            'email': 'outro@email.com',
            'password': 'SenhaSegura123'
        })
        assert response.status_code == 400
        assert 'Username já existe' in response.get_json()['erro']
        
        # Email duplicado
        response = client.post('/api/auth/registro', json={
            'username': 'outro_username',
            'email': usuario_teste.email,
            'password': 'SenhaSegura123'
        })
        assert response.status_code == 400
        assert 'Email já está registrado' in response.get_json()['erro']
    
    def test_login_sucesso(self, client, usuario_teste):
        """Teste login com sucesso"""
        response = client.post('/api/auth/login', json={
            'username': usuario_teste.username,
            'password': 'senha123'
        })
        assert response.status_code == 200
        
        json_data = response.get_json()
        assert 'access_token' in json_data
        assert 'usuario' in json_data
        assert json_data['usuario']['username'] == usuario_teste.username
        assert 'mensagem' in json_data
    
    def test_login_com_email(self, client, usuario_teste):
        """Teste login usando email em vez de username"""
        response = client.post('/api/auth/login', json={
            'username': usuario_teste.email,  # Usando email
            'password': 'senha123'
        })
        assert response.status_code == 200
        
        json_data = response.get_json()
        assert 'access_token' in json_data
        assert json_data['usuario']['email'] == usuario_teste.email
    
    def test_login_credenciais_invalidas(self, client, usuario_teste):
        """Teste login com credenciais inválidas"""
        # Senha incorreta
        response = client.post('/api/auth/login', json={
            'username': usuario_teste.username,
            'password': 'senha_errada'
        })
        assert response.status_code == 401
        assert 'Credenciais inválidas' in response.get_json()['erro']
        
        # Usuário inexistente
        response = client.post('/api/auth/login', json={
            'username': 'usuario_inexistente',
            'password': 'qualquer_senha'
        })
        assert response.status_code == 401
        assert 'Credenciais inválidas' in response.get_json()['erro']
    
    def test_login_dados_ausentes(self, client):
        """Teste login sem username ou senha"""
        response = client.post('/api/auth/login', json={})
        assert response.status_code == 400
        
        response = client.post('/api/auth/login', json={'username': 'test'})
        assert response.status_code == 400
        
        response = client.post('/api/auth/login', json={'password': 'test'})
        assert response.status_code == 400
    
    def test_perfil_usuario_autenticado(self, client, headers_auth, usuario_teste):
        """Teste obter perfil do usuário autenticado"""
        response = client.get('/api/auth/perfil', headers=headers_auth)
        assert response.status_code == 200
        
        json_data = response.get_json()
        assert json_data['usuario']['username'] == usuario_teste.username
        assert json_data['usuario']['email'] == usuario_teste.email
    
    def test_perfil_sem_autenticacao(self, client):
        """Teste obter perfil sem autenticação"""
        response = client.get('/api/auth/perfil')
        assert response.status_code == 401
    
    def test_logout(self, client, headers_auth):
        """Teste logout"""
        response = client.post('/api/auth/logout', headers=headers_auth)
        assert response.status_code == 200
        assert 'Logout realizado com sucesso' in response.get_json()['mensagem']
    
    def test_listar_usuarios_admin(self, client, headers_admin):
        """Teste listar usuários (somente admin)"""
        response = client.get('/api/auth/usuarios', headers=headers_admin)
        assert response.status_code == 200
        
        json_data = response.get_json()
        assert 'usuarios' in json_data
        assert isinstance(json_data['usuarios'], list)
    
    def test_listar_usuarios_nao_admin(self, client, headers_auth):
        """Teste listar usuários sem ser admin"""
        response = client.get('/api/auth/usuarios', headers=headers_auth)
        assert response.status_code == 403
        assert 'Apenas administradores' in response.get_json()['erro']
    
    def test_alterar_status_admin(self, client, headers_admin, usuario_teste):
        """Teste alterar status de admin de usuário"""
        response = client.patch(
            f'/api/auth/usuarios/{usuario_teste.id}/admin',
            headers=headers_admin,
            json={'is_admin': True}
        )
        assert response.status_code == 200
        
        json_data = response.get_json()
        assert json_data['usuario']['is_admin'] == True
    
    def test_alterar_status_admin_nao_autorizado(self, client, headers_auth, usuario_teste):
        """Teste alterar status admin sem autorização"""
        response = client.patch(
            f'/api/auth/usuarios/{usuario_teste.id}/admin',
            headers=headers_auth,
            json={'is_admin': True}
        )
        assert response.status_code == 403
        
    def test_alterar_status_admin_usuario_inexistente(self, client, headers_admin):
        """Teste alterar status de usuário inexistente"""
        response = client.patch(
            '/api/auth/usuarios/999999/admin',
            headers=headers_admin,
            json={'is_admin': True}
        )
        assert response.status_code == 404

class TestTokenJWT:
    """Testes específicos para tokens JWT"""
    
    def test_token_expiracao(self, client, usuario_teste):
        """Teste que token JWT é gerado corretamente"""
        response = client.post('/api/auth/login', json={
            'username': usuario_teste.username,
            'password': 'senha123'
        })
        
        json_data = response.get_json()
        token = json_data['access_token']
        
        # Token deve ser uma string não vazia
        assert isinstance(token, str)
        assert len(token) > 0
        
        # Token deve conter 3 partes separadas por pontos (JWT format)
        parts = token.split('.')
        assert len(parts) == 3
    
    def test_token_invalido(self, client):
        """Teste acesso com token inválido"""
        headers = {'Authorization': 'Bearer token_invalido'}
        
        response = client.get('/api/auth/perfil', headers=headers)
        assert response.status_code == 422  # JWT Error
    
    def test_token_sem_bearer(self, client):
        """Teste acesso com header de autorização incorreto"""
        headers = {'Authorization': 'token_sem_bearer'}
        
        response = client.get('/api/auth/perfil', headers=headers)
        assert response.status_code == 401
    
    def test_acesso_sem_header_authorization(self, client):
        """Teste acesso a endpoint protegido sem header Authorization"""
        response = client.get('/api/auth/perfil')
        assert response.status_code == 401
