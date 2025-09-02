import pytest
import json
from datetime import datetime
from models import Usuario, Comentario, ResumoSemanal, MetricaAvaliacao, InsightQuery

class TestUsuario:
    """Testes para o modelo Usuario"""
    
    def test_criar_usuario(self, app_context):
        """Teste criação de usuário"""
        usuario = Usuario(
            username='test_user',
            email='test@example.com',
            is_admin=False
        )
        usuario.set_password('senha123')
        
        assert usuario.username == 'test_user'
        assert usuario.email == 'test@example.com'
        assert usuario.is_admin == False
        assert usuario.check_password('senha123') == True
        assert usuario.check_password('senha_errada') == False
    
    def test_usuario_to_dict(self, usuario_teste):
        """Teste serialização do usuário"""
        data = usuario_teste.to_dict()
        
        assert 'id' in data
        assert data['username'] == 'teste_user'
        assert data['email'] == 'teste@example.com'
        assert data['is_admin'] == False
        assert 'created_at' in data
        assert 'password_hash' not in data  # Senha não deve ser exposta
    
    def test_senha_hash_segura(self, app_context):
        """Teste se a senha é hasheada de forma segura"""
        usuario = Usuario(username='test', email='test@test.com')
        usuario.set_password('minha_senha')
        
        # Hash não deve ser igual à senha original
        assert usuario.password_hash != 'minha_senha'
        
        # Hash deve ser diferente a cada execução
        usuario2 = Usuario(username='test2', email='test2@test.com')
        usuario2.set_password('minha_senha')
        
        assert usuario.password_hash != usuario2.password_hash

class TestComentario:
    """Testes para o modelo Comentario"""
    
    def test_criar_comentario(self, app_context):
        """Teste criação de comentário"""
        comentario = Comentario(
            id='test-uuid',
            texto='Comentário de teste',
            artista='Artista Teste',
            categoria='ELOGIO',
            confianca=0.85,
            processed=True
        )
        
        assert comentario.id == 'test-uuid'
        assert comentario.texto == 'Comentário de teste'
        assert comentario.artista == 'Artista Teste'
        assert comentario.categoria == 'ELOGIO'
        assert comentario.confianca == 0.85
        assert comentario.processed == True
    
    def test_comentario_tags(self, app_context):
        """Teste manipulação de tags"""
        comentario = Comentario(
            id='test-tags',
            texto='Teste tags'
        )
        
        tags = [
            {'codigo': 'feat_vocal', 'explicacao': 'Performance vocal'},
            {'codigo': 'show_ambiente', 'explicacao': 'Ambiente do show'}
        ]
        
        comentario.set_tags(tags)
        tags_recuperadas = comentario.get_tags()
        
        assert len(tags_recuperadas) == 2
        assert tags_recuperadas[0]['codigo'] == 'feat_vocal'
        assert tags_recuperadas[1]['codigo'] == 'show_ambiente'
    
    def test_comentario_to_dict(self, comentario_teste):
        """Teste serialização do comentário"""
        data = comentario_teste.to_dict()
        
        assert data['id'] == 'teste-uuid-123'
        assert data['texto'] == 'Este é um comentário de teste muito interessante'
        assert data['artista'] == 'Artista Teste'
        assert data['categoria'] == 'ELOGIO'
        assert data['confianca'] == 0.85
        assert data['processed'] == True
        assert len(data['tags_funcionalidades']) == 2
        assert 'created_at' in data
        assert 'updated_at' in data
    
    def test_comentario_sem_tags(self, app_context):
        """Teste comentário sem tags"""
        comentario = Comentario(id='sem-tags', texto='Sem tags')
        
        tags = comentario.get_tags()
        assert tags == []

class TestResumoSemanal:
    """Testes para o modelo ResumoSemanal"""
    
    def test_criar_resumo(self, app_context):
        """Teste criação de resumo semanal"""
        resumo = ResumoSemanal(
            semana='2025-W01',
            resumo_texto='Resumo da primeira semana do ano'
        )
        
        assert resumo.semana == '2025-W01'
        assert resumo.resumo_texto == 'Resumo da primeira semana do ano'
    
    def test_resumo_tendencias_e_metricas(self, app_context):
        """Teste manipulação de tendências e métricas"""
        resumo = ResumoSemanal(semana='2025-W02', resumo_texto='Teste')
        
        tendencias = ['Aumento de críticas', 'Mais elogios a novos artistas']
        metricas = {'total_comentarios': 150, 'confianca_media': 0.82}
        
        resumo.set_tendencias(tendencias)
        resumo.set_metricas(metricas)
        
        assert resumo.get_tendencias() == tendencias
        assert resumo.get_metricas() == metricas
    
    def test_resumo_to_dict(self, app_context):
        """Teste serialização do resumo"""
        resumo = ResumoSemanal(
            semana='2025-W03',
            resumo_texto='Resumo teste'
        )
        resumo.set_tendencias(['Tendência 1', 'Tendência 2'])
        resumo.set_metricas({'total': 100})
        
        data = resumo.to_dict()
        
        assert data['semana'] == '2025-W03'
        assert data['resumo_texto'] == 'Resumo teste'
        assert len(data['tendencias']) == 2
        assert data['metricas']['total'] == 100
        assert 'created_at' in data

class TestMetricaAvaliacao:
    """Testes para o modelo MetricaAvaliacao"""
    
    def test_criar_metrica(self, app_context):
        """Teste criação de métrica de avaliação"""
        metrica = MetricaAvaliacao(
            precision=0.85,
            recall=0.80,
            f1_score=0.82,
            accuracy=0.83
        )
        
        assert metrica.precision == 0.85
        assert metrica.recall == 0.80
        assert metrica.f1_score == 0.82
        assert metrica.accuracy == 0.83
    
    def test_metrica_confusion_matrix(self, app_context):
        """Teste manipulação da matriz de confusão"""
        metrica = MetricaAvaliacao(accuracy=0.8)
        
        matrix = [[10, 2], [1, 7]]
        metrica.set_confusion_matrix(matrix)
        
        retrieved_matrix = metrica.get_confusion_matrix()
        assert retrieved_matrix == matrix
    
    def test_metrica_detalhes(self, app_context):
        """Teste manipulação dos detalhes"""
        metrica = MetricaAvaliacao(accuracy=0.8)
        
        detalhes = {
            'total_exemplos': 100,
            'acertos': 80,
            'falsos_positivos': 10
        }
        metrica.set_detalhes(detalhes)
        
        retrieved_detalhes = metrica.get_detalhes()
        assert retrieved_detalhes == detalhes
    
    def test_metrica_to_dict(self, app_context):
        """Teste serialização da métrica"""
        metrica = MetricaAvaliacao(
            precision=0.85,
            recall=0.80,
            f1_score=0.82,
            accuracy=0.83
        )
        metrica.set_confusion_matrix([[5, 1], [0, 4]])
        metrica.set_detalhes({'info': 'teste'})
        
        data = metrica.to_dict()
        
        assert data['precision'] == 0.85
        assert data['recall'] == 0.80
        assert data['f1_score'] == 0.82
        assert data['accuracy'] == 0.83
        assert len(data['confusion_matrix']) == 2
        assert data['detalhes']['info'] == 'teste'
        assert 'data_avaliacao' in data

class TestInsightQuery:
    """Testes para o modelo InsightQuery"""
    
    def test_criar_insight_query(self, app_context, usuario_teste):
        """Teste criação de query de insight"""
        query = InsightQuery(
            usuario_id=usuario_teste.id,
            pergunta='Qual a tendência principal?',
            resposta='A tendência principal é...'
        )
        
        assert query.usuario_id == usuario_teste.id
        assert query.pergunta == 'Qual a tendência principal?'
        assert query.resposta == 'A tendência principal é...'
    
    def test_insight_semanas_fonte(self, app_context, usuario_teste):
        """Teste manipulação de semanas fonte"""
        query = InsightQuery(
            usuario_id=usuario_teste.id,
            pergunta='Teste',
            resposta='Resposta teste'
        )
        
        semanas = ['2025-W01', '2025-W02', '2025-W03']
        query.set_semanas_fonte(semanas)
        
        semanas_recuperadas = query.get_semanas_fonte()
        assert semanas_recuperadas == semanas
    
    def test_insight_to_dict(self, app_context, usuario_teste):
        """Teste serialização da query de insight"""
        query = InsightQuery(
            usuario_id=usuario_teste.id,
            pergunta='Pergunta teste',
            resposta='Resposta teste'
        )
        query.set_semanas_fonte(['2025-W01'])
        
        data = query.to_dict()
        
        assert data['usuario_id'] == usuario_teste.id
        assert data['pergunta'] == 'Pergunta teste'
        assert data['resposta'] == 'Resposta teste'
        assert data['semanas_fonte'] == ['2025-W01']
        assert 'created_at' in data
