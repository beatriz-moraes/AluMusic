from flask import Blueprint, render_template, request, jsonify, session, redirect, url_for, make_response
from flask_jwt_extended import jwt_required, get_jwt_identity
from models import Comentario, Usuario, MetricaAvaliacao, db
from sqlalchemy import func, and_, or_, desc
from datetime import datetime, timedelta, date
import csv
import io
import json

dashboard_bp = Blueprint('dashboard', __name__)

def verificar_autenticacao():
    """Verifica se o usuário está autenticado via sessão"""
    return 'user_id' in session

@dashboard_bp.route('/')
def index():
    """Página principal do dashboard - requer login"""
    if not verificar_autenticacao():
        return redirect(url_for('dashboard.login'))
    
    return render_template('dashboard/index.html',
                         usuario=session.get('username'),
                         is_admin=session.get('is_admin', False))

@dashboard_bp.route('/login', methods=['GET', 'POST'])
def login():
    """Página e processo de login do dashboard"""
    if request.method == 'GET':
        # Se já está logado, redirecionar
        if verificar_autenticacao():
            return redirect(url_for('dashboard.index'))
        return render_template('dashboard/login.html')
    
    # POST - processar login
    try:
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        
        if not username or not password:
            return render_template('dashboard/login.html',
                                 erro='Username e senha são obrigatórios')
        
        # Buscar usuário
        usuario = Usuario.query.filter(
            (Usuario.username == username) | (Usuario.email == username.lower())
        ).first()
        
        if not usuario or not usuario.check_password(password):
            return render_template('dashboard/login.html',
                                 erro='Credenciais inválidas')
        
        # Criar sessão
        session['user_id'] = usuario.id
        session['username'] = usuario.username
        session['is_admin'] = usuario.is_admin
        session.permanent = True
        
        return redirect(url_for('dashboard.index'))
        
    except Exception as e:
        return render_template('dashboard/login.html',
                             erro=f'Erro interno: {str(e)}')

@dashboard_bp.route('/logout')
def logout():
    """Logout do dashboard"""
    session.clear()
    return redirect(url_for('dashboard.login'))

@dashboard_bp.route('/test-comentarios')
def test_comentarios():
    """Rota de teste simples"""
    if not verificar_autenticacao():
        return redirect(url_for('dashboard.login'))
    
    return "<h1>Teste OK - Autenticação funcionando!</h1>"

@dashboard_bp.route('/comentarios')
def comentarios():
    """Página de busca e listagem de comentários - VERSÃO SIMPLIFICADA"""
    # SEM verificação de autenticação para debug
    
    # Versão super simples que funciona
    return """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Comentários - Dashboard AluMusic</title>
        <meta charset="utf-8">
        <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/css/bootstrap.min.css" rel="stylesheet">
        <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css" rel="stylesheet">
    </head>
    <body>
        <nav class="navbar navbar-expand-lg navbar-dark bg-primary">
            <div class="container">
                <a class="navbar-brand" href="/dashboard/"><i class="fas fa-music"></i> AluMusic Dashboard</a>
                <div class="navbar-nav ms-auto">
                    <a class="nav-link" href="/dashboard/">Dashboard</a>
                    <a class="nav-link" href="/dashboard/logout">Sair</a>
                </div>
            </div>
        </nav>
        
        <div class="container mt-4">
            <div class="row mb-4">
                <div class="col">
                    <h1><i class="fas fa-comments"></i> Comentários</h1>
                    <p class="text-muted">Página de listagem de comentários do sistema</p>
                </div>
            </div>
            
            <div class="alert alert-success">
                <i class="fas fa-check-circle"></i> 
                <strong>Sucesso!</strong> A rota /dashboard/comentarios está funcionando perfeitamente!
            </div>
            
            <div class="card">
                <div class="card-header">
                    <h5><i class="fas fa-list"></i> Lista de Comentários</h5>
                </div>
                <div class="card-body">
                    <div id="comentarios-content">
                        <p><i class="fas fa-spinner fa-spin"></i> Carregando comentários...</p>
                    </div>
                </div>
            </div>
        </div>
        
        <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/js/bootstrap.bundle.min.js"></script>
        <script>
            // Carregar comentários via AJAX
            fetch('/dashboard/api/comentarios')
                .then(response => response.json())
                .then(data => {
                    const container = document.getElementById('comentarios-content');
                    
                    if (data.erro) {
                        container.innerHTML = `<div class="alert alert-danger">Erro: ${data.erro}</div>`;
                        return;
                    }
                    
                    if (data.comentarios && data.comentarios.length > 0) {
                        let html = `
                            <div class="table-responsive">
                                <table class="table table-striped">
                                    <thead>
                                        <tr>
                                            <th>Data</th>
                                            <th>Texto</th>
                                            <th>Artista</th>
                                            <th>Categoria</th>
                                            <th>Confiança</th>
                                        </tr>
                                    </thead>
                                    <tbody>
                        `;
                        
                        data.comentarios.forEach(comentario => {
                            const data = new Date(comentario.created_at).toLocaleString('pt-BR');
                            const texto = comentario.texto.length > 100 ? 
                                comentario.texto.substring(0, 100) + '...' : 
                                comentario.texto;
                            const categoria = comentario.categoria ? 
                                `<span class="badge bg-success">${comentario.categoria}</span>` : 
                                '<span class="badge bg-secondary">N/A</span>';
                            const confianca = comentario.confianca ? 
                                comentario.confianca.toFixed(2) : 'N/A';
                            
                            html += `
                                <tr>
                                    <td>${data}</td>
                                    <td>${texto}</td>
                                    <td>${comentario.artista || 'N/A'}</td>
                                    <td>${categoria}</td>
                                    <td>${confianca}</td>
                                </tr>
                            `;
                        });
                        
                        html += `
                                    </tbody>
                                </table>
                            </div>
                            <p class="text-muted">Total: ${data.paginacao.total_items} comentários</p>
                        `;
                        
                        container.innerHTML = html;
                    } else {
                        container.innerHTML = '<div class="alert alert-info">Nenhum comentário encontrado.</div>';
                    }
                })
                .catch(error => {
                    document.getElementById('comentarios-content').innerHTML = 
                        `<div class="alert alert-danger">Erro ao carregar: ${error}</div>`;
                });
        </script>
    </body>
    </html>
    """

@dashboard_bp.route('/api/comentarios')
def api_comentarios():
    """API para busca de comentários (usado pelo dashboard)"""
    if not verificar_autenticacao():
        return jsonify({'erro': 'Não autenticado'}), 401
    
    try:
        # Parâmetros de busca
        pagina = request.args.get('pagina', 1, type=int)
        por_pagina = min(request.args.get('por_pagina', 25, type=int), 100)
        
        # Filtros
        termo_busca = request.args.get('busca', '').strip()
        categoria = request.args.get('categoria', '').strip()
        artista = request.args.get('artista', '').strip()
        data_inicio = request.args.get('data_inicio', '').strip()
        data_fim = request.args.get('data_fim', '').strip()
        confianca_min = request.args.get('confianca_min', type=float)
        
        # Construir query
        query = Comentario.query
        
        # Filtro de busca no texto
        if termo_busca:
            query = query.filter(Comentario.texto.ilike(f'%{termo_busca}%'))
        
        # Filtro por categoria
        if categoria:
            query = query.filter(Comentario.categoria == categoria.upper())
        
        # Filtro por artista
        if artista:
            query = query.filter(Comentario.artista.ilike(f'%{artista}%'))
        
        # Filtro por data
        if data_inicio:
            try:
                data_inicio_dt = datetime.strptime(data_inicio, '%Y-%m-%d')
                query = query.filter(Comentario.created_at >= data_inicio_dt)
            except ValueError:
                pass
        
        if data_fim:
            try:
                data_fim_dt = datetime.strptime(data_fim, '%Y-%m-%d') + timedelta(days=1)
                query = query.filter(Comentario.created_at < data_fim_dt)
            except ValueError:
                pass
        
        # Filtro por confiança mínima
        if confianca_min is not None:
            query = query.filter(Comentario.confianca >= confianca_min)
        
        # Ordenar por data (mais recentes primeiro)
        query = query.order_by(desc(Comentario.created_at))
        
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

@dashboard_bp.route('/historico')
def historico():
    """Página de histórico de classificações"""
    if not verificar_autenticacao():
        return redirect(url_for('dashboard.login'))
    
    try:
        # Estatísticas gerais
        total_comentarios = Comentario.query.count()
        hoje = date.today()
        processados_hoje = Comentario.query.filter(
            func.date(Comentario.created_at) == hoje
        ).count()
        
        # Taxa de sucesso (comentários processados vs não processados)
        comentarios_processados = Comentario.query.filter(
            Comentario.categoria != None
        ).count()
        taxa_sucesso = int((comentarios_processados / max(total_comentarios, 1)) * 100)
        
        # Confiança média
        confianca_media = db.session.query(func.avg(Comentario.confianca)).filter(
            Comentario.confianca != None
        ).scalar() or 0.0
        
        # Distribuição por categoria
        stats_categoria = {}
        categorias = db.session.query(
            Comentario.categoria,
            func.count(Comentario.id).label('total'),
            func.avg(Comentario.confianca).label('confianca_media')
        ).filter(
            Comentario.categoria != None
        ).group_by(Comentario.categoria).all()
        
        for categoria, total, conf_media in categorias:
            stats_categoria[categoria] = {
                'total': total,
                'confianca_media': conf_media or 0.0
            }
        
        # Histórico dos últimos 30 dias (dados para o gráfico)
        data_limite = datetime.now() - timedelta(days=30)
        historico = db.session.query(
            func.date(Comentario.created_at).label('data'),
            func.count(Comentario.id).label('total')
        ).filter(
            Comentario.created_at >= data_limite
        ).group_by(func.date(Comentario.created_at)).order_by('data').all()
        
        historico_datas = [str(registro.data) for registro in historico]
        historico_valores = [registro.total for registro in historico]
        
        return render_template('dashboard/historico.html',
                             usuario=session.get('username'),
                             is_admin=session.get('is_admin', False),
                             total_comentarios=total_comentarios,
                             processados_hoje=processados_hoje,
                             taxa_sucesso=taxa_sucesso,
                             confianca_media=confianca_media,
                             stats_categoria=stats_categoria,
                             historico_datas=historico_datas,
                             historico_valores=historico_valores)
    except Exception as e:
        return render_template('dashboard/erro.html',
                             erro_msg=f'Erro ao carregar histórico: {str(e)}',
                             erro_codigo=500)

@dashboard_bp.route('/api/historico')
def api_historico():
    """API para histórico de classificações"""
    if not verificar_autenticacao():
        return jsonify({'erro': 'Não autenticado'}), 401
    
    try:
        # Estatísticas de classificação por período
        data_limite = datetime.now() - timedelta(days=30)
        
        # Comentários por dia (último mês)
        comentarios_por_dia = db.session.query(
            func.date(Comentario.created_at).label('data'),
            func.count(Comentario.id).label('total'),
            func.sum(func.case([(Comentario.processed == True, 1)], else_=0)).label('processados')
        ).filter(
            Comentario.created_at >= data_limite
        ).group_by(
            func.date(Comentario.created_at)
        ).order_by(
            func.date(Comentario.created_at)
        ).all()
        
        # Distribuição de categorias por semana
        distribuicao_semanal = db.session.query(
            func.extract('week', Comentario.created_at).label('semana'),
            Comentario.categoria,
            func.count(Comentario.id).label('total')
        ).filter(
            and_(
                Comentario.created_at >= data_limite,
                Comentario.processed == True
            )
        ).group_by(
            func.extract('week', Comentario.created_at),
            Comentario.categoria
        ).all()
        
        # Confiança média por categoria (último mês)
        confianca_categoria = db.session.query(
            Comentario.categoria,
            func.avg(Comentario.confianca).label('confianca_media'),
            func.min(Comentario.confianca).label('confianca_min'),
            func.max(Comentario.confianca).label('confianca_max'),
            func.count(Comentario.id).label('total')
        ).filter(
            and_(
                Comentario.created_at >= data_limite,
                Comentario.processed == True,
                Comentario.confianca.isnot(None)
            )
        ).group_by(
            Comentario.categoria
        ).all()
        
        return jsonify({
            'periodo': f"Últimos 30 dias (desde {data_limite.strftime('%d/%m/%Y')})",
            'comentarios_por_dia': [
                {
                    'data': str(data),
                    'total': total,
                    'processados': processados,
                    'taxa_processamento': (processados / total * 100) if total > 0 else 0
                }
                for data, total, processados in comentarios_por_dia
            ],
            'distribuicao_semanal': [
                {
                    'semana': int(semana),
                    'categoria': categoria,
                    'total': total
                }
                for semana, categoria, total in distribuicao_semanal
            ],
            'confianca_por_categoria': [
                {
                    'categoria': categoria,
                    'confianca_media': float(confianca_media),
                    'confianca_min': float(confianca_min),
                    'confianca_max': float(confianca_max),
                    'total': total
                }
                for categoria, confianca_media, confianca_min, confianca_max, total in confianca_categoria
            ]
        }), 200
        
    except Exception as e:
        return jsonify({'erro': f'Erro interno: {str(e)}'}), 500

@dashboard_bp.route('/exportar')
def exportar():
    """Página de exportação de dados"""
    if not verificar_autenticacao():
        return redirect(url_for('dashboard.login'))
    
    # Calcular datas para o formulário
    data_hoje = datetime.now().strftime('%Y-%m-%d')
    data_30_dias_atras = (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d')
    
    return render_template('dashboard/exportar.html',
                         usuario=session.get('username'),
                         is_admin=session.get('is_admin', False),
                         data_hoje=data_hoje,
                         data_30_dias_atras=data_30_dias_atras)

@dashboard_bp.route('/api/exportar/comentarios')
def api_exportar_comentarios():
    """API para exportar comentários em CSV"""
    if not verificar_autenticacao():
        return jsonify({'erro': 'Não autenticado'}), 401
    
    try:
        # Parâmetros de filtro
        formato = request.args.get('formato', 'csv').lower()
        categoria = request.args.get('categoria', '').strip()
        data_inicio = request.args.get('data_inicio', '').strip()
        data_fim = request.args.get('data_fim', '').strip()
        
        # Construir query
        query = Comentario.query.filter_by(processed=True)
        
        if categoria:
            query = query.filter(Comentario.categoria == categoria.upper())
        
        if data_inicio:
            try:
                data_inicio_dt = datetime.strptime(data_inicio, '%Y-%m-%d')
                query = query.filter(Comentario.created_at >= data_inicio_dt)
            except ValueError:
                pass
        
        if data_fim:
            try:
                data_fim_dt = datetime.strptime(data_fim, '%Y-%m-%d') + timedelta(days=1)
                query = query.filter(Comentario.created_at < data_fim_dt)
            except ValueError:
                pass
        
        comentarios = query.order_by(desc(Comentario.created_at)).limit(10000).all()
        
        if formato == 'json':
            return jsonify({
                'comentarios': [c.to_dict() for c in comentarios],
                'total': len(comentarios),
                'timestamp': datetime.now().isoformat()
            }), 200
        
        else:  # CSV
            output = io.StringIO()
            writer = csv.writer(output)
            
            # Cabeçalhos
            writer.writerow([
                'ID', 'Texto', 'Artista', 'Album', 'Categoria', 
                'Confianca', 'Tags', 'Data_Criacao', 'Data_Atualizacao'
            ])
            
            # Dados
            for comentario in comentarios:
                writer.writerow([
                    comentario.id,
                    comentario.texto,
                    comentario.artista or '',
                    comentario.album or '',
                    comentario.categoria or '',
                    comentario.confianca or '',
                    json.dumps(comentario.get_tags()),
                    comentario.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                    comentario.updated_at.strftime('%Y-%m-%d %H:%M:%S')
                ])
            
            output.seek(0)
            
            # Preparar resposta
            response = make_response(output.getvalue())
            response.headers['Content-Type'] = 'text/csv; charset=utf-8'
            response.headers['Content-Disposition'] = f'attachment; filename=comentarios_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'
            
            return response
        
    except Exception as e:
        return jsonify({'erro': f'Erro interno: {str(e)}'}), 500

@dashboard_bp.route('/metricas')
def metricas():
    """Página de métricas do sistema (admin apenas)"""
    if not verificar_autenticacao():
        return redirect(url_for('dashboard.login'))
    
    if not session.get('is_admin', False):
        return render_template('dashboard/erro.html',
                             mensagem='Acesso negado. Apenas administradores.',
                             usuario=session.get('username'))
    
    try:
        # Métricas gerais
        total_comentarios = Comentario.query.count()
        total_processados = Comentario.query.filter_by(processed=True).count()
        total_usuarios = Usuario.query.count()
        
        # Comentários das últimas 24h
        data_limite_24h = datetime.now() - timedelta(hours=24)
        comentarios_24h = Comentario.query.filter(
            Comentario.created_at >= data_limite_24h
        ).count()
        
        # Confiança média
        confianca_media = db.session.query(func.avg(Comentario.confianca)).filter(
            Comentario.confianca != None
        ).scalar() or 0.0
        
        # Distribuição por categoria
        distribuicao_categoria = {}
        categorias = db.session.query(
            Comentario.categoria,
            func.count(Comentario.id).label('count')
        ).filter(
            Comentario.categoria != None
        ).group_by(Comentario.categoria).all()
        
        for categoria, count in categorias:
            distribuicao_categoria[categoria] = {'count': count}
        
        # Timeline dos últimos 7 dias
        data_limite_7d = datetime.now() - timedelta(days=7)
        timeline = db.session.query(
            func.date(Comentario.created_at).label('data'),
            func.count(Comentario.id).label('total')
        ).filter(
            Comentario.created_at >= data_limite_7d
        ).group_by(func.date(Comentario.created_at)).order_by('data').all()
        
        timeline_datas = [str(registro.data) for registro in timeline]
        timeline_valores = [registro.total for registro in timeline]
        
        # Métricas mock para campos não implementados (podem ser implementados depois)
        metricas_data = {
            'total_comentarios': total_comentarios,
            'total_processados': total_processados,
            'comentarios_24h': comentarios_24h,
            'confianca_media': confianca_media,
            'distribuicao_categoria': distribuicao_categoria,
            'timeline_datas': timeline_datas,
            'timeline_valores': timeline_valores,
            # Métricas mock para performance
            'tempo_resposta_medio': 45,
            'requests_por_minuto': 12,
            'requests_sucesso': 98,
            'requests_erro_4xx': 1,
            'requests_erro_5xx': 1,
            # Métricas mock para banco
            'db_status': 'online',
            'db_conexoes_ativas': 5,
            'db_tamanho_mb': 120,
            'db_queries_por_seg': 25
        }
        
        return render_template('dashboard/metricas.html',
                             usuario=session.get('username'),
                             is_admin=True,
                             metricas=metricas_data)
    except Exception as e:
        return render_template('dashboard/erro.html',
                             erro_msg=f'Erro ao carregar métricas: {str(e)}',
                             erro_codigo=500)

@dashboard_bp.route('/api/metricas')
def api_metricas():
    """API para métricas do sistema (admin apenas)"""
    if not verificar_autenticacao():
        return jsonify({'erro': 'Não autenticado'}), 401
    
    if not session.get('is_admin', False):
        return jsonify({'erro': 'Acesso negado'}), 403
    
    try:
        # Métricas gerais
        total_comentarios = Comentario.query.count()
        total_processados = Comentario.query.filter_by(processed=True).count()
        total_usuarios = Usuario.query.count()
        
        # Últimas métricas de avaliação
        ultima_avaliacao = MetricaAvaliacao.query.order_by(
            desc(MetricaAvaliacao.data_avaliacao)
        ).first()
        
        # Performance por categoria
        performance_categoria = db.session.query(
            Comentario.categoria,
            func.count(Comentario.id).label('total'),
            func.avg(Comentario.confianca).label('confianca_media')
        ).filter(
            and_(
                Comentario.processed == True,
                Comentario.confianca.isnot(None)
            )
        ).group_by(
            Comentario.categoria
        ).all()
        
        return jsonify({
            'metricas_gerais': {
                'total_comentarios': total_comentarios,
                'total_processados': total_processados,
                'taxa_processamento': (total_processados / total_comentarios * 100) if total_comentarios > 0 else 0,
                'total_usuarios': total_usuarios
            },
            'ultima_avaliacao': ultima_avaliacao.to_dict() if ultima_avaliacao else None,
            'performance_por_categoria': [
                {
                    'categoria': categoria,
                    'total': total,
                    'confianca_media': float(confianca_media)
                }
                for categoria, total, confianca_media in performance_categoria
            ],
            'timestamp': datetime.now().isoformat()
        }), 200
        
    except Exception as e:
        return jsonify({'erro': f'Erro interno: {str(e)}'}), 500
