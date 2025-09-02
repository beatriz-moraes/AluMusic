from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from models import Comentario, Usuario, db
from services.classificador import ClassificadorComentarios
import uuid
from datetime import datetime
import json

comentarios_bp = Blueprint('comentarios', __name__)
classificador = ClassificadorComentarios()

@comentarios_bp.route('/', methods=['POST'])
@jwt_required()
def processar_comentarios():
    """
    Endpoint principal para ingestão de comentários
    Aceita comentário individual ou lote
    """
    try:
        user_id = get_jwt_identity()
        usuario = Usuario.query.get(user_id)
        
        if not usuario:
            return jsonify({'erro': 'Usuário não encontrado'}), 404
        
        dados = request.get_json()
        if not dados:
            return jsonify({'erro': 'Dados JSON requeridos'}), 400
        
        # Verificar se é um lote ou comentário individual
        if 'comentarios' in dados:
            # Processamento em lote
            return processar_lote(dados['comentarios'])
        else:
            # Comentário individual
            return processar_individual(dados)
            
    except Exception as e:
        return jsonify({'erro': f'Erro interno: {str(e)}'}), 500

def processar_individual(dados):
    """Processa um comentário individual"""
    try:
        # Validar dados obrigatórios
        texto = dados.get('texto', '').strip()
        if not texto:
            return jsonify({'erro': 'Campo texto é obrigatório'}), 400
        
        # Dados opcionais
        comentario_id = dados.get('id', str(uuid.uuid4()))
        artista = dados.get('artista', '').strip()
        album = dados.get('album', '').strip()
        
        # Verificar se já existe
        if Comentario.query.get(comentario_id):
            return jsonify({'erro': 'Comentário com este ID já existe'}), 400
        
        # Criar comentário no banco
        comentario = Comentario(
            id=comentario_id,
            texto=texto,
            artista=artista if artista else None,
            album=album if album else None
        )
        
        db.session.add(comentario)
        db.session.commit()
        
        # Classificar usando LLM
        resultado_classificacao = classificador.classificar_comentario(texto)
        
        # Atualizar comentário com classificação
        comentario.categoria = resultado_classificacao['categoria']
        comentario.confianca = resultado_classificacao['confianca']
        comentario.set_tags(resultado_classificacao['tags_funcionalidades'])
        comentario.processed = True
        
        db.session.commit()
        
        return jsonify({
            'mensagem': 'Comentário processado com sucesso',
            'comentario': comentario.to_dict(),
            'classificacao': resultado_classificacao
        }), 201
        
    except Exception as e:
        db.session.rollback()
        raise e

def processar_lote(comentarios_dados):
    """Processa múltiplos comentários em lote"""
    try:
        if not isinstance(comentarios_dados, list):
            return jsonify({'erro': 'Lista de comentários esperada'}), 400
        
        if len(comentarios_dados) == 0:
            return jsonify({'erro': 'Lista de comentários não pode estar vazia'}), 400
        
        if len(comentarios_dados) > 100:
            return jsonify({'erro': 'Máximo 100 comentários por lote'}), 400
        
        # Validar e preparar comentários
        comentarios_para_processar = []
        comentarios_criados = []
        
        for dados in comentarios_dados:
            texto = dados.get('texto', '').strip()
            if not texto:
                continue
            
            comentario_id = dados.get('id', str(uuid.uuid4()))
            artista = dados.get('artista', '').strip()
            album = dados.get('album', '').strip()
            
            # Pular se já existe
            if Comentario.query.get(comentario_id):
                continue
            
            comentario = Comentario(
                id=comentario_id,
                texto=texto,
                artista=artista if artista else None,
                album=album if album else None
            )
            
            comentarios_criados.append(comentario)
            comentarios_para_processar.append({
                'id': comentario_id,
                'texto': texto
            })
        
        if not comentarios_para_processar:
            return jsonify({'erro': 'Nenhum comentário válido para processar'}), 400
        
        # Salvar comentários no banco
        for comentario in comentarios_criados:
            db.session.add(comentario)
        
        db.session.commit()
        
        # Classificar em paralelo
        resultados_classificacao = classificador.classificar_lote(comentarios_para_processar)
        
        # Atualizar comentários com classificações
        comentarios_processados = []
        for resultado in resultados_classificacao:
            comentario = Comentario.query.get(resultado['id'])
            if comentario:
                comentario.categoria = resultado['categoria']
                comentario.confianca = resultado['confianca']
                comentario.set_tags(resultado['tags_funcionalidades'])
                comentario.processed = True
                comentarios_processados.append(comentario.to_dict())
        
        db.session.commit()
        
        return jsonify({
            'mensagem': f'{len(comentarios_processados)} comentários processados com sucesso',
            'comentarios_processados': len(comentarios_processados),
            'detalhes': comentarios_processados
        }), 201
        
    except Exception as e:
        db.session.rollback()
        raise e

@comentarios_bp.route('/<comentario_id>', methods=['GET'])
@jwt_required()
def obter_comentario(comentario_id):
    """Obter um comentário específico"""
    try:
        comentario = Comentario.query.get(comentario_id)
        
        if not comentario:
            return jsonify({'erro': 'Comentário não encontrado'}), 404
        
        return jsonify({
            'comentario': comentario.to_dict()
        }), 200
        
    except Exception as e:
        return jsonify({'erro': f'Erro interno: {str(e)}'}), 500

@comentarios_bp.route('/', methods=['GET'])
@jwt_required()
def listar_comentarios():
    """Listar comentários com filtros e paginação"""
    try:
        # Parâmetros de consulta
        pagina = request.args.get('pagina', 1, type=int)
        por_pagina = min(request.args.get('por_pagina', 20, type=int), 100)
        categoria = request.args.get('categoria')
        artista = request.args.get('artista')
        processed = request.args.get('processed')
        
        # Construir query
        query = Comentario.query
        
        if categoria:
            query = query.filter(Comentario.categoria == categoria.upper())
        
        if artista:
            query = query.filter(Comentario.artista.ilike(f'%{artista}%'))
        
        if processed is not None:
            query = query.filter(Comentario.processed == (processed.lower() == 'true'))
        
        # Ordenar por data (mais recentes primeiro)
        query = query.order_by(Comentario.created_at.desc())
        
        # Paginação
        comentarios_paginados = query.paginate(
            page=pagina,
            per_page=por_pagina,
            error_out=False
        )
        
        return jsonify({
            'comentarios': [c.to_dict() for c in comentarios_paginados.items],
            'paginacao': {
                'pagina_atual': comentarios_paginados.page,
                'total_paginas': comentarios_paginados.pages,
                'total_items': comentarios_paginados.total,
                'por_pagina': por_pagina,
                'tem_proxima': comentarios_paginados.has_next,
                'tem_anterior': comentarios_paginados.has_prev
            }
        }), 200
        
    except Exception as e:
        return jsonify({'erro': f'Erro interno: {str(e)}'}), 500

@comentarios_bp.route('/buscar', methods=['GET'])
@jwt_required()
def buscar_comentarios():
    """Buscar comentários por texto"""
    try:
        termo = request.args.get('q', '').strip()
        if not termo:
            return jsonify({'erro': 'Parâmetro q (termo de busca) é obrigatório'}), 400
        
        pagina = request.args.get('pagina', 1, type=int)
        por_pagina = min(request.args.get('por_pagina', 20, type=int), 100)
        
        # Buscar no texto do comentário
        comentarios_paginados = Comentario.query.filter(
            Comentario.texto.ilike(f'%{termo}%')
        ).order_by(
            Comentario.created_at.desc()
        ).paginate(
            page=pagina,
            per_page=por_pagina,
            error_out=False
        )
        
        return jsonify({
            'termo_busca': termo,
            'comentarios': [c.to_dict() for c in comentarios_paginados.items],
            'paginacao': {
                'pagina_atual': comentarios_paginados.page,
                'total_paginas': comentarios_paginados.pages,
                'total_items': comentarios_paginados.total,
                'por_pagina': por_pagina,
                'tem_proxima': comentarios_paginados.has_next,
                'tem_anterior': comentarios_paginados.has_prev
            }
        }), 200
        
    except Exception as e:
        return jsonify({'erro': f'Erro interno: {str(e)}'}), 500

@comentarios_bp.route('/estatisticas', methods=['GET'])
@jwt_required()
def estatisticas_comentarios():
    """Obter estatísticas gerais dos comentários"""
    try:
        # Contar por categoria
        from sqlalchemy import func
        
        stats_categoria = db.session.query(
            Comentario.categoria,
            func.count(Comentario.id).label('total')
        ).filter(
            Comentario.processed == True
        ).group_by(
            Comentario.categoria
        ).all()
        
        # Total de comentários
        total_comentarios = Comentario.query.count()
        total_processados = Comentario.query.filter_by(processed=True).count()
        
        # Top artistas
        top_artistas = db.session.query(
            Comentario.artista,
            func.count(Comentario.id).label('total')
        ).filter(
            Comentario.artista.isnot(None),
            Comentario.artista != ''
        ).group_by(
            Comentario.artista
        ).order_by(
            func.count(Comentario.id).desc()
        ).limit(10).all()
        
        return jsonify({
            'total_comentarios': total_comentarios,
            'total_processados': total_processados,
            'por_categoria': {categoria: total for categoria, total in stats_categoria},
            'top_artistas': [{'artista': artista, 'total': total} for artista, total in top_artistas]
        }), 200
        
    except Exception as e:
        return jsonify({'erro': f'Erro interno: {str(e)}'}), 500
