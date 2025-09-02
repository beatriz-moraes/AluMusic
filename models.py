from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
import uuid
import json

db = SQLAlchemy()

class Usuario(db.Model):
    __tablename__ = 'usuarios'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    is_admin = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def set_password(self, password):
        # Usar método pbkdf2:sha256 para compatibilidade com Python 3.9
        self.password_hash = generate_password_hash(password, method='pbkdf2:sha256')
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'is_admin': self.is_admin,
            'created_at': self.created_at.isoformat()
        }

class Comentario(db.Model):
    __tablename__ = 'comentarios'
    
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    texto = db.Column(db.Text, nullable=False)
    artista = db.Column(db.String(200))
    album = db.Column(db.String(200))
    categoria = db.Column(db.Enum('ELOGIO', 'CRITICA', 'SUGESTAO', 'DUVIDA', 'SPAM', name='categoria_enum'))
    confianca = db.Column(db.Float)
    tags_funcionalidades = db.Column(db.Text)  # JSON string
    processed = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def set_tags(self, tags_list):
        self.tags_funcionalidades = json.dumps(tags_list)
    
    def get_tags(self):
        if self.tags_funcionalidades:
            return json.loads(self.tags_funcionalidades)
        return []
    
    def to_dict(self):
        return {
            'id': self.id,
            'texto': self.texto,
            'artista': self.artista,
            'album': self.album,
            'categoria': self.categoria,
            'confianca': self.confianca,
            'tags_funcionalidades': self.get_tags(),
            'processed': self.processed,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat()
        }

class ResumoSemanal(db.Model):
    __tablename__ = 'resumos_semanais'
    
    id = db.Column(db.Integer, primary_key=True)
    semana = db.Column(db.String(10), nullable=False, unique=True)  # formato: 2025-W30
    resumo_texto = db.Column(db.Text, nullable=False)
    tendencias = db.Column(db.Text)  # JSON string
    metricas = db.Column(db.Text)  # JSON string
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def set_tendencias(self, tendencias_list):
        self.tendencias = json.dumps(tendencias_list)
    
    def get_tendencias(self):
        if self.tendencias:
            return json.loads(self.tendencias)
        return []
    
    def set_metricas(self, metricas_dict):
        self.metricas = json.dumps(metricas_dict)
    
    def get_metricas(self):
        if self.metricas:
            return json.loads(self.metricas)
        return {}
    
    def to_dict(self):
        return {
            'id': self.id,
            'semana': self.semana,
            'resumo_texto': self.resumo_texto,
            'tendencias': self.get_tendencias(),
            'metricas': self.get_metricas(),
            'created_at': self.created_at.isoformat()
        }

class MetricaAvaliacao(db.Model):
    __tablename__ = 'metricas_avaliacao'
    
    id = db.Column(db.Integer, primary_key=True)
    data_avaliacao = db.Column(db.DateTime, default=datetime.utcnow)
    precision = db.Column(db.Float)
    recall = db.Column(db.Float)
    f1_score = db.Column(db.Float)
    accuracy = db.Column(db.Float)
    confusion_matrix = db.Column(db.Text)  # JSON string
    detalhes = db.Column(db.Text)  # JSON string com detalhes adicionais
    
    def set_confusion_matrix(self, matrix):
        self.confusion_matrix = json.dumps(matrix)
    
    def get_confusion_matrix(self):
        if self.confusion_matrix:
            return json.loads(self.confusion_matrix)
        return []
    
    def set_detalhes(self, detalhes_dict):
        self.detalhes = json.dumps(detalhes_dict)
    
    def get_detalhes(self):
        if self.detalhes:
            return json.loads(self.detalhes)
        return {}
    
    def to_dict(self):
        return {
            'id': self.id,
            'data_avaliacao': self.data_avaliacao.isoformat(),
            'precision': self.precision,
            'recall': self.recall,
            'f1_score': self.f1_score,
            'accuracy': self.accuracy,
            'confusion_matrix': self.get_confusion_matrix(),
            'detalhes': self.get_detalhes()
        }

class InsightQuery(db.Model):
    __tablename__ = 'insight_queries'
    
    id = db.Column(db.Integer, primary_key=True)
    usuario_id = db.Column(db.Integer, db.ForeignKey('usuarios.id'), nullable=False)
    pergunta = db.Column(db.Text, nullable=False)
    resposta = db.Column(db.Text, nullable=False)
    semanas_fonte = db.Column(db.Text)  # JSON string com semanas usadas como fonte
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    usuario = db.relationship('Usuario', backref=db.backref('insights', lazy=True))
    
    def set_semanas_fonte(self, semanas_list):
        self.semanas_fonte = json.dumps(semanas_list)
    
    def get_semanas_fonte(self):
        if self.semanas_fonte:
            return json.loads(self.semanas_fonte)
        return []
    
    def to_dict(self):
        return {
            'id': self.id,
            'usuario_id': self.usuario_id,
            'pergunta': self.pergunta,
            'resposta': self.resposta,
            'semanas_fonte': self.get_semanas_fonte(),
            'created_at': self.created_at.isoformat()
        }
