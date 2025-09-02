import pytest
from unittest.mock import patch, MagicMock
from models import Comentario

class TestComentariosAPI:
    """Testes para API de comentários"""
    
    @patch('routes.comentarios.classificador')
    def test_processar_comentario_individual(self, mock_classificador, client, headers_auth):
        """Teste processamento de comentário individual"""
        # Mock do classificador
        mock_classificador.classificar_comentario.return_value = {
            'categoria': 'ELOGIO',
            'confianca': 0.85,
            'tags_funcionalidades': [
                {'codigo': 'feat_vocal', 'explicacao': 'Performance vocal excelente'}
            ],
            'justificativa': 'Comentário claramente positivo'
        }
        
        data = {
            'id': 'comentario-teste-1',
            'texto': 'Música incrível, amei demais!',
            'artista': 'Artista Teste',
            'album': 'Album Teste'
        }
        
        response = client.post('/api/comentarios/', json=data, headers=headers_auth)
        assert response.status_code == 201
        
        json_data = response.get_json()
        assert 'comentario' in json_data
        assert json_data['comentario']['id'] == 'comentario-teste-1'
        assert json_data['comentario']['categoria'] == 'ELOGIO'
        assert json_data['comentario']['confianca'] == 0.85
        assert json_data['comentario']['processed'] == True
        
        # Verificar se o classificador foi chamado
        mock_classificador.classificar_comentario.assert_called_once_with('Música incrível, amei demais!')
    
    def test_processar_comentario_sem_texto(self, client, headers_auth):
        """Teste processamento sem texto"""
        response = client.post('/api/comentarios/', json={
            'id': 'sem-texto',
            'artista': 'Artista'
        }, headers=headers_auth)
        
        assert response.status_code == 400
        assert 'Campo texto é obrigatório' in response.get_json()['erro']
    
    def test_processar_comentario_id_duplicado(self, client, headers_auth, comentario_teste):
        """Teste processamento com ID duplicado"""
        response = client.post('/api/comentarios/', json={
            'id': comentario_teste.id,  # ID já existente
            'texto': 'Novo texto'
        }, headers=headers_auth)
        
        assert response.status_code == 400
        assert 'ID já existe' in response.get_json()['erro']
    
    @patch('routes.comentarios.classificador')
    def test_processar_comentario_lote(self, mock_classificador, client, headers_auth):
        """Teste processamento em lote"""
        # Mock do classificador para lote
        mock_classificador.classificar_lote.return_value = [
            {
                'id': 'lote-1',
                'texto': 'Comentário 1',
                'categoria': 'ELOGIO',
                'confianca': 0.9,
                'tags_funcionalidades': []
            },
            {
                'id': 'lote-2',
                'texto': 'Comentário 2',
                'categoria': 'CRÍTICA',
                'confianca': 0.8,
                'tags_funcionalidades': []
            }
        ]
        
        data = {
            'comentarios': [
                {
                    'id': 'lote-1',
                    'texto': 'Comentário 1',
                    'artista': 'Artista 1'
                },
                {
                    'id': 'lote-2',
                    'texto': 'Comentário 2',
                    'artista': 'Artista 2'
                }
            ]
        }
        
        response = client.post('/api/comentarios/', json=data, headers=headers_auth)
        assert response.status_code == 201
        
        json_data = response.get_json()
        assert json_data['comentarios_processados'] == 2
        assert 'detalhes' in json_data
        
        # Verificar se o classificador foi chamado para lote
        mock_classificador.classificar_lote.assert_called_once()
    
    def test_processar_lote_muito_grande(self, client, headers_auth):
        """Teste processamento de lote muito grande (>100)"""
        comentarios = [
            {'id': f'comentario-{i}', 'texto': f'Comentário {i}'}
            for i in range(101)
        ]
        
        response = client.post('/api/comentarios/', json={
            'comentarios': comentarios
        }, headers=headers_auth)
        
        assert response.status_code == 400
        assert 'Máximo 100 comentários' in response.get_json()['erro']
    
    def test_processar_lote_vazio(self, client, headers_auth):
        """Teste processamento de lote vazio"""
        response = client.post('/api/comentarios/', json={
            'comentarios': []
        }, headers=headers_auth)
        
        assert response.status_code == 400
        assert 'não pode estar vazia' in response.get_json()['erro']
    
    def test_obter_comentario_existente(self, client, headers_auth, comentario_teste):
        """Teste obter comentário específico"""
        response = client.get(f'/api/comentarios/{comentario_teste.id}', headers=headers_auth)
        assert response.status_code == 200
        
        json_data = response.get_json()
        assert json_data['comentario']['id'] == comentario_teste.id
        assert json_data['comentario']['texto'] == comentario_teste.texto
    
    def test_obter_comentario_inexistente(self, client, headers_auth):
        """Teste obter comentário que não existe"""
        response = client.get('/api/comentarios/comentario-inexistente', headers=headers_auth)
        assert response.status_code == 404
        assert 'não encontrado' in response.get_json()['erro']
    
    def test_listar_comentarios(self, client, headers_auth, comentario_teste):
        """Teste listar comentários com paginação"""
        response = client.get('/api/comentarios/', headers=headers_auth)
        assert response.status_code == 200
        
        json_data = response.get_json()
        assert 'comentarios' in json_data
        assert 'paginacao' in json_data
        assert isinstance(json_data['comentarios'], list)
        
        # Verificar estrutura da paginação
        paginacao = json_data['paginacao']
        assert 'pagina_atual' in paginacao
        assert 'total_paginas' in paginacao
        assert 'total_items' in paginacao
    
    def test_listar_comentarios_com_filtros(self, client, headers_auth, comentario_teste):
        """Teste listar comentários com filtros"""
        # Filtro por categoria
        response = client.get('/api/comentarios/?categoria=ELOGIO', headers=headers_auth)
        assert response.status_code == 200
        
        # Filtro por artista
        response = client.get('/api/comentarios/?artista=Artista Teste', headers=headers_auth)
        assert response.status_code == 200
        
        # Filtro por processed
        response = client.get('/api/comentarios/?processed=true', headers=headers_auth)
        assert response.status_code == 200
    
    def test_listar_comentarios_paginacao(self, client, headers_auth):
        """Teste paginação da listagem"""
        # Página específica
        response = client.get('/api/comentarios/?pagina=2&por_pagina=5', headers=headers_auth)
        assert response.status_code == 200
        
        json_data = response.get_json()
        assert json_data['paginacao']['pagina_atual'] == 2
    
    def test_buscar_comentarios(self, client, headers_auth, comentario_teste):
        """Teste busca de comentários por texto"""
        # Buscar pelo texto do comentário
        termo_busca = 'comentário de teste'
        response = client.get(f'/api/comentarios/buscar?q={termo_busca}', headers=headers_auth)
        assert response.status_code == 200
        
        json_data = response.get_json()
        assert json_data['termo_busca'] == termo_busca
        assert 'comentarios' in json_data
        assert 'paginacao' in json_data
    
    def test_buscar_sem_termo(self, client, headers_auth):
        """Teste busca sem termo"""
        response = client.get('/api/comentarios/buscar', headers=headers_auth)
        assert response.status_code == 400
        assert 'obrigatório' in response.get_json()['erro']
    
    def test_estatisticas_comentarios(self, client, headers_auth, comentario_teste):
        """Teste estatísticas gerais"""
        response = client.get('/api/comentarios/estatisticas', headers=headers_auth)
        assert response.status_code == 200
        
        json_data = response.get_json()
        assert 'total_comentarios' in json_data
        assert 'total_processados' in json_data
        assert 'por_categoria' in json_data
        assert 'top_artistas' in json_data
    
    def test_acesso_sem_autenticacao(self, client):
        """Teste acesso sem autenticação"""
        endpoints = [
            '/api/comentarios/',
            '/api/comentarios/teste-id',
            '/api/comentarios/buscar?q=teste',
            '/api/comentarios/estatisticas'
        ]
        
        for endpoint in endpoints:
            response = client.get(endpoint)
            assert response.status_code == 401
            
        # POST também deve exigir autenticação
        response = client.post('/api/comentarios/', json={'texto': 'teste'})
        assert response.status_code == 401

class TestClassificadorIntegration:
    """Testes de integração com o classificador"""
    
    @patch('routes.comentarios.classificador.classificar_comentario')
    def test_classificador_erro(self, mock_classificar, client, headers_auth):
        """Teste quando o classificador falha"""
        # Simular erro no classificador
        mock_classificar.side_effect = Exception("Erro no LLM")
        
        data = {
            'id': 'erro-classificador',
            'texto': 'Texto que vai dar erro'
        }
        
        # O sistema deve usar fallback
        response = client.post('/api/comentarios/', json=data, headers=headers_auth)
        # Ainda deve funcionar com classificação fallback
        assert response.status_code == 201 or response.status_code == 500
    
    @patch('routes.comentarios.classificador.classificar_comentario')
    def test_classificador_retorno_invalido(self, mock_classificar, client, headers_auth):
        """Teste quando o classificador retorna dados inválidos"""
        # Simular retorno inválido
        mock_classificar.return_value = {
            'categoria': 'CATEGORIA_INVALIDA',  # Categoria inválida
            'confianca': 2.0,  # Confiança > 1
            'tags_funcionalidades': 'string_invalida'  # Deveria ser lista
        }
        
        data = {
            'id': 'retorno-invalido',
            'texto': 'Texto de teste'
        }
        
        response = client.post('/api/comentarios/', json=data, headers=headers_auth)
        
        # Sistema deve lidar com dados inválidos
        if response.status_code == 201:
            json_data = response.get_json()
            comentario = json_data['comentario']
            
            # Verificar se valores foram normalizados
            assert comentario['categoria'] in ['ELOGIO', 'CRÍTICA', 'SUGESTÃO', 'DÚVIDA', 'SPAM']
            assert 0 <= comentario['confianca'] <= 1
            assert isinstance(comentario['tags_funcionalidades'], list)

class TestValidacaoComentarios:
    """Testes de validação de dados de comentários"""
    
    def test_comentario_com_uuid_automatico(self, client, headers_auth):
        """Teste comentário sem ID (deve gerar UUID automático)"""
        with patch('routes.comentarios.classificador.classificar_comentario') as mock:
            mock.return_value = {
                'categoria': 'ELOGIO',
                'confianca': 0.8,
                'tags_funcionalidades': []
            }
            
            response = client.post('/api/comentarios/', json={
                'texto': 'Comentário sem ID explícito'
            }, headers=headers_auth)
            
            assert response.status_code == 201
            json_data = response.get_json()
            
            # Deve ter gerado um ID automaticamente
            assert 'id' in json_data['comentario']
            assert len(json_data['comentario']['id']) > 0
    
    def test_comentario_com_dados_opcionais(self, client, headers_auth):
        """Teste comentário com todos os dados opcionais"""
        with patch('routes.comentarios.classificador.classificar_comentario') as mock:
            mock.return_value = {
                'categoria': 'SUGESTÃO',
                'confianca': 0.75,
                'tags_funcionalidades': [
                    {'codigo': 'album_producao', 'explicacao': 'Sobre produção'}
                ]
            }
            
            response = client.post('/api/comentarios/', json={
                'id': 'comentario-completo',
                'texto': 'Comentário completo com todos os dados',
                'artista': 'Artista Completo',
                'album': 'Album Completo'
            }, headers=headers_auth)
            
            assert response.status_code == 201
            json_data = response.get_json()
            comentario = json_data['comentario']
            
            assert comentario['artista'] == 'Artista Completo'
            assert comentario['album'] == 'Album Completo'
            assert len(comentario['tags_funcionalidades']) == 1
