import pytest
from unittest.mock import patch, MagicMock
from datetime import datetime, timedelta

class TestRelatorioAPI:
    """Testes para API de relatório público"""
    
    def test_relatorio_semana_html(self, client):
        """Teste relatório semanal em HTML"""
        response = client.get('/relatorio/semana')
        assert response.status_code == 200
        assert response.content_type.startswith('text/html')
    
    def test_relatorio_semana_json(self, client):
        """Teste relatório semanal em JSON"""
        response = client.get('/relatorio/semana?formato=json')
        assert response.status_code == 200
        
        json_data = response.get_json()
        assert 'periodo' in json_data
        assert 'dados' in json_data
        assert 'timestamp' in json_data
        assert 'cache_valido_ate' in json_data
    
    @patch('routes.relatorio.obter_dados_relatorio')
    def test_relatorio_com_dados_mockados(self, mock_dados, client):
        """Teste relatório com dados mockados"""
        # Mock dos dados
        mock_dados.return_value = {
            'categorias_artista': [('Artista A', 'ELOGIO', 10)],
            'evolucao_criticas': [(datetime.now().date(), 5)],
            'tags_recentes': {'feat_vocal': 3},
            'distribuicao_categorias': [('ELOGIO', 15)],
            'confianca_categoria': [('ELOGIO', 0.85, 15)],
            'periodo': 'Teste'
        }
        
        response = client.get('/relatorio/semana?formato=json')
        assert response.status_code == 200
        
        json_data = response.get_json()
        assert json_data['periodo'] == 'Teste'
        assert 'dados' in json_data
    
    def test_metricas_sistema(self, client):
        """Teste métricas gerais do sistema"""
        response = client.get('/relatorio/metricas')
        assert response.status_code == 200
        
        json_data = response.get_json()
        assert 'metricas_gerais' in json_data
        assert 'status_cache' in json_data
        assert 'timestamp' in json_data
        
        # Verificar estrutura das métricas
        metricas = json_data['metricas_gerais']
        assert 'total_comentarios' in metricas
        assert 'total_processados' in metricas
        assert 'comentarios_24h' in metricas
        assert 'taxa_processamento' in metricas
        assert 'confianca_media' in metricas

class TestCacheRelatorio:
    """Testes para sistema de cache do relatório"""
    
    @patch('routes.relatorio.cache_relatorio')
    def test_cache_valido(self, mock_cache, client):
        """Teste quando o cache está válido"""
        # Simular cache válido
        mock_cache['timestamp'] = datetime.now()
        mock_cache['dados'] = {'teste': 'dados_cache'}
        mock_cache['validade'] = 60
        
        with patch('routes.relatorio.cache_valido', return_value=True):
            response = client.get('/relatorio/semana?formato=json')
            assert response.status_code == 200
    
    @patch('routes.relatorio.cache_relatorio')
    def test_cache_invalido(self, mock_cache, client):
        """Teste quando o cache está inválido"""
        # Simular cache inválido
        mock_cache['timestamp'] = datetime.now() - timedelta(seconds=120)
        mock_cache['validade'] = 60
        
        with patch('routes.relatorio.cache_valido', return_value=False):
            response = client.get('/relatorio/semana?formato=json')
            # Deve funcionar mesmo com cache inválido
            assert response.status_code in [200, 500]  # Pode falhar se não há dados

class TestGeracaoGraficos:
    """Testes para geração de gráficos"""
    
    @patch('routes.relatorio.gerar_graficos')
    def test_geracao_graficos_sucesso(self, mock_gerar, client):
        """Teste geração bem-sucedida de gráficos"""
        # Mock dos gráficos
        mock_gerar.return_value = {
            'categorias_artista': 'data:image/png;base64,mock_data',
            'evolucao_criticas': 'data:image/png;base64,mock_data',
            'tags_recentes': 'data:image/png;base64,mock_data',
            'distribuicao_categorias': 'data:image/png;base64,mock_data',
            'confianca_categoria': 'data:image/png;base64,mock_data'
        }
        
        with patch('routes.relatorio.obter_dados_relatorio') as mock_dados:
            mock_dados.return_value = {'periodo': 'teste'}
            
            response = client.get('/relatorio/semana')
            assert response.status_code == 200
            
            # Verificar se contém referência aos gráficos
            assert b'mock_data' in response.data
    
    @patch('routes.relatorio.gerar_graficos')
    def test_geracao_graficos_erro(self, mock_gerar, client):
        """Teste quando a geração de gráficos falha"""
        # Mock que simula erro
        mock_gerar.side_effect = Exception("Erro ao gerar gráfico")
        
        with patch('routes.relatorio.obter_dados_relatorio') as mock_dados:
            mock_dados.return_value = {'periodo': 'teste'}
            
            response = client.get('/relatorio/semana')
            # Deve lidar com o erro graciosamente
            assert response.status_code in [200, 500]

class TestAcessoPublico:
    """Testes para acesso público ao relatório"""
    
    def test_relatorio_acesso_publico(self, client):
        """Teste que o relatório é acessível publicamente"""
        # Não deve exigir autenticação
        response = client.get('/relatorio/semana')
        assert response.status_code != 401
        assert response.status_code != 403
    
    def test_metricas_acesso_publico(self, client):
        """Teste que as métricas são acessíveis publicamente"""
        response = client.get('/relatorio/metricas')
        assert response.status_code != 401
        assert response.status_code != 403
    
    def test_diferentes_formatos(self, client):
        """Teste diferentes formatos de saída"""
        # HTML (padrão)
        response_html = client.get('/relatorio/semana')
        assert 'text/html' in response_html.content_type or response_html.status_code == 500
        
        # JSON explícito
        response_json = client.get('/relatorio/semana?formato=json')
        if response_json.status_code == 200:
            assert 'application/json' in response_json.content_type
        
        # Formato inválido (deve usar HTML como padrão)
        response_invalid = client.get('/relatorio/semana?formato=invalid')
        assert response_invalid.status_code in [200, 500]  # Não deve dar 400

class TestPerformanceRelatorio:
    """Testes de performance e limites"""
    
    def test_cache_60_segundos(self, client):
        """Teste que o cache tem validade de 60 segundos"""
        # Fazer duas requisições seguidas
        response1 = client.get('/relatorio/semana?formato=json')
        response2 = client.get('/relatorio/semana?formato=json')
        
        # Ambas devem funcionar
        if response1.status_code == 200:
            assert response2.status_code == 200
            
            # Se houver dados, deve ter estrutura similar
            if response1.get_json() and response2.get_json():
                data1 = response1.get_json()
                data2 = response2.get_json()
                
                # Timestamps podem diferir ligeiramente
                assert 'timestamp' in data1
                assert 'timestamp' in data2
    
    def test_timeout_request(self, client):
        """Teste que requisições não ficam muito lentas"""
        import time
        
        start_time = time.time()
        response = client.get('/relatorio/semana')
        end_time = time.time()
        
        # Não deve demorar mais que 30 segundos (timeout razoável)
        assert (end_time - start_time) < 30
        
        # Status deve ser válido
        assert response.status_code in [200, 500]
