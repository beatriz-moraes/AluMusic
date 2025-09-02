from flask import Blueprint, jsonify, render_template, request
from models import Comentario, db
from sqlalchemy import func, and_, or_
from datetime import datetime, timedelta
import io
import base64
from collections import defaultdict

# Importações opcionais para gráficos
try:
    import matplotlib.pyplot as plt
    import matplotlib
    matplotlib.use('Agg')  # Para evitar problemas com GUI
    import seaborn as sns
    import pandas as pd
    GRAFICOS_AVAILABLE = True
except ImportError:
    GRAFICOS_AVAILABLE = False
    print("⚠️  Matplotlib/Seaborn não disponíveis, gráficos desabilitados")
import json

relatorio_bp = Blueprint('relatorio', __name__)

# Cache simples para os dados (renovado a cada 60s)
cache_relatorio = {
    'dados': None,
    'timestamp': None,
    'validade': 60  # segundos
}

def cache_valido():
    """Verifica se o cache ainda é válido"""
    if cache_relatorio['timestamp'] is None:
        return False
    
    tempo_decorrido = (datetime.now() - cache_relatorio['timestamp']).total_seconds()
    return tempo_decorrido < cache_relatorio['validade']

def gerar_grafico_base64(fig):
    """Converte um gráfico matplotlib em string base64"""
    img = io.BytesIO()
    fig.savefig(img, format='png', bbox_inches='tight', dpi=150)
    img.seek(0)
    grafico_base64 = base64.b64encode(img.getvalue()).decode()
    plt.close(fig)
    return f"data:image/png;base64,{grafico_base64}"

def obter_dados_relatorio():
    """Obtém e processa dados para o relatório"""
    if cache_valido():
        return cache_relatorio['dados']
    
    try:
        # Data de referência (última semana)
        data_limite = datetime.now() - timedelta(days=7)
        
        # 1. Categorias mais frequentes por artista
        categorias_artista = db.session.query(
            Comentario.artista,
            Comentario.categoria,
            func.count(Comentario.id).label('total')
        ).filter(
            and_(
                Comentario.processed == True,
                Comentario.artista.isnot(None),
                Comentario.artista != '',
                Comentario.created_at >= data_limite
            )
        ).group_by(
            Comentario.artista,
            Comentario.categoria
        ).all()
        
        # 2. Evolução de críticas por dia
        evolucao_criticas = db.session.query(
            func.date(Comentario.created_at).label('data'),
            func.count(Comentario.id).label('total')
        ).filter(
            and_(
                Comentario.processed == True,
                Comentario.categoria == 'CRITICA',
                Comentario.created_at >= data_limite
            )
        ).group_by(
            func.date(Comentario.created_at)
        ).order_by(
            func.date(Comentario.created_at)
        ).all()
        
        # 3. Tags mais citadas nas últimas 48h
        data_48h = datetime.now() - timedelta(hours=48)
        comentarios_recentes = Comentario.query.filter(
            and_(
                Comentario.processed == True,
                Comentario.created_at >= data_48h,
                Comentario.tags_funcionalidades.isnot(None)
            )
        ).all()
        
        contagem_tags = defaultdict(int)
        for comentario in comentarios_recentes:
            tags = comentario.get_tags()
            for tag in tags:
                if isinstance(tag, dict) and 'codigo' in tag:
                    contagem_tags[tag['codigo']] += 1
        
        # 4. Distribuição geral de categorias
        distribuicao_categorias = db.session.query(
            Comentario.categoria,
            func.count(Comentario.id).label('total')
        ).filter(
            and_(
                Comentario.processed == True,
                Comentario.created_at >= data_limite
            )
        ).group_by(
            Comentario.categoria
        ).all()
        
        # 5. Nível de confiança por categoria
        confianca_categoria = db.session.query(
            Comentario.categoria,
            func.avg(Comentario.confianca).label('confianca_media'),
            func.count(Comentario.id).label('total')
        ).filter(
            and_(
                Comentario.processed == True,
                Comentario.confianca.isnot(None),
                Comentario.created_at >= data_limite
            )
        ).group_by(
            Comentario.categoria
        ).all()
        
        dados = {
            'categorias_artista': categorias_artista,
            'evolucao_criticas': evolucao_criticas,
            'tags_recentes': dict(contagem_tags),
            'distribuicao_categorias': distribuicao_categorias,
            'confianca_categoria': confianca_categoria,
            'periodo': f"Últimos 7 dias (desde {data_limite.strftime('%d/%m/%Y')})"
        }
        
        # Atualizar cache
        cache_relatorio['dados'] = dados
        cache_relatorio['timestamp'] = datetime.now()
        
        return dados
        
    except Exception as e:
        print(f"Erro ao obter dados do relatório: {str(e)}")
        return None

def gerar_graficos(dados):
    """Gera os 5 gráficos obrigatórios"""
    if not GRAFICOS_AVAILABLE:
        return gerar_graficos_mock()
    
    graficos = {}
    
    try:
        # Configurar estilo
        plt.style.use('seaborn-v0_8')
        sns.set_palette("husl")
        
        # 1. Top 10 Artistas por Categoria Mais Frequente
        fig1, ax1 = plt.subplots(figsize=(12, 8))
        
        # Processar dados para o gráfico
        artistas_dados = defaultdict(lambda: defaultdict(int))
        for artista, categoria, total in dados['categorias_artista']:
            artistas_dados[artista][categoria] = total
        
        # Pegar top 10 artistas por total de comentários
        artistas_total = {artista: sum(cats.values()) for artista, cats in artistas_dados.items()}
        top_artistas = sorted(artistas_total.items(), key=lambda x: x[1], reverse=True)[:10]
        
        if top_artistas:
            # Preparar dados para stacked bar chart
            categorias = ['ELOGIO', 'CRITICA', 'SUGESTAO', 'DUVIDA', 'SPAM']
            artistas_nomes = [artista for artista, _ in top_artistas]
            
            dados_categorias = {cat: [] for cat in categorias}
            for artista, _ in top_artistas:
                for cat in categorias:
                    dados_categorias[cat].append(artistas_dados[artista][cat])
            
            # Criar gráfico empilhado
            bottom = [0] * len(artistas_nomes)
            for cat in categorias:
                ax1.bar(artistas_nomes, dados_categorias[cat], bottom=bottom, label=cat)
                bottom = [sum(x) for x in zip(bottom, dados_categorias[cat])]
            
            ax1.set_title('Top 10 Artistas - Distribuição por Categoria', fontsize=14, fontweight='bold')
            ax1.set_ylabel('Número de Comentários')
            ax1.legend(bbox_to_anchor=(1.05, 1), loc='upper left')
            plt.xticks(rotation=45, ha='right')
        
        graficos['categorias_artista'] = gerar_grafico_base64(fig1)
        
        # 2. Evolução de Críticas ao Longo da Semana
        fig2, ax2 = plt.subplots(figsize=(12, 6))
        
        if dados['evolucao_criticas']:
            datas = [str(data) for data, _ in dados['evolucao_criticas']]
            totais = [total for _, total in dados['evolucao_criticas']]
            
            ax2.plot(datas, totais, marker='o', linewidth=2, markersize=6)
            ax2.set_title('Evolução de Críticas - Últimos 7 Dias', fontsize=14, fontweight='bold')
            ax2.set_ylabel('Número de Críticas')
            ax2.set_xlabel('Data')
            plt.xticks(rotation=45)
            ax2.grid(True, alpha=0.3)
        else:
            ax2.text(0.5, 0.5, 'Sem dados de críticas no período', 
                    horizontalalignment='center', verticalalignment='center', 
                    transform=ax2.transAxes, fontsize=12)
        
        graficos['evolucao_criticas'] = gerar_grafico_base64(fig2)
        
        # 3. Top Tags Mais Citadas (Últimas 48h)
        fig3, ax3 = plt.subplots(figsize=(12, 8))
        
        if dados['tags_recentes']:
            # Top 15 tags
            tags_ordenadas = sorted(dados['tags_recentes'].items(), key=lambda x: x[1], reverse=True)[:15]
            
            if tags_ordenadas:
                tags, counts = zip(*tags_ordenadas)
                
                bars = ax3.barh(range(len(tags)), counts)
                ax3.set_yticks(range(len(tags)))
                ax3.set_yticklabels(tags)
                ax3.set_xlabel('Número de Menções')
                ax3.set_title('Top 15 Tags Funcionais - Últimas 48 Horas', fontsize=14, fontweight='bold')
                
                # Adicionar valores nas barras
                for i, bar in enumerate(bars):
                    width = bar.get_width()
                    ax3.text(width + 0.1, bar.get_y() + bar.get_height()/2, 
                            str(counts[i]), ha='left', va='center')
        
        graficos['tags_recentes'] = gerar_grafico_base64(fig3)
        
        # 4. Distribuição Geral de Categorias
        fig4, ax4 = plt.subplots(figsize=(10, 8))
        
        if dados['distribuicao_categorias']:
            categorias, totais = zip(*dados['distribuicao_categorias'])
            
            # Criar gráfico de pizza
            cores = plt.cm.Set3(range(len(categorias)))
            wedges, texts, autotexts = ax4.pie(totais, labels=categorias, autopct='%1.1f%%',
                                              colors=cores, startangle=90)
            
            # Melhorar aparência
            for autotext in autotexts:
                autotext.set_color('white')
                autotext.set_fontweight('bold')
            
            ax4.set_title('Distribuição de Categorias - Última Semana', fontsize=14, fontweight='bold')
        
        graficos['distribuicao_categorias'] = gerar_grafico_base64(fig4)
        
        # 5. Confiança Média por Categoria
        fig5, ax5 = plt.subplots(figsize=(10, 6))
        
        if dados['confianca_categoria']:
            categorias, confiancas, totais = zip(*dados['confianca_categoria'])
            
            # Criar gráfico de barras com cores baseadas na confiança
            bars = ax5.bar(categorias, confiancas)
            
            # Colorir barras baseado na confiança
            for bar, confianca in zip(bars, confiancas):
                if confianca >= 0.8:
                    bar.set_color('green')
                elif confianca >= 0.6:
                    bar.set_color('yellow')
                else:
                    bar.set_color('red')
            
            ax5.set_ylim(0, 1)
            ax5.set_ylabel('Confiança Média')
            ax5.set_title('Nível de Confiança Médio por Categoria', fontsize=14, fontweight='bold')
            
            # Adicionar linha de referência
            ax5.axhline(y=0.7, color='orange', linestyle='--', alpha=0.7, label='Limite Aceitável (0.7)')
            ax5.legend()
            
            # Adicionar valores nas barras
            for bar, confianca, total in zip(bars, confiancas, totais):
                ax5.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.01,
                        f'{confianca:.2f}\n({total} amostras)', 
                        ha='center', va='bottom', fontsize=9)
        
        graficos['confianca_categoria'] = gerar_grafico_base64(fig5)
        
        return graficos
        
    except Exception as e:
        print(f"Erro ao gerar gráficos: {str(e)}")
        return {}

@relatorio_bp.route('/semana', methods=['GET'])
def relatorio_semana():
    """Relatório público em tempo real com 5 gráficos obrigatórios"""
    try:
        formato = request.args.get('formato', 'html').lower()
        
        # Obter dados
        dados = obter_dados_relatorio()
        if not dados:
            return jsonify({'erro': 'Erro ao obter dados do relatório'}), 500
        
        if formato == 'json':
            # Retornar apenas dados em JSON
            return jsonify({
                'periodo': dados['periodo'],
                'dados': {
                    'categorias_por_artista': [
                        {'artista': artista, 'categoria': categoria, 'total': total}
                        for artista, categoria, total in dados['categorias_artista']
                    ],
                    'evolucao_criticas': [
                        {'data': str(data), 'total': total}
                        for data, total in dados['evolucao_criticas']
                    ],
                    'tags_recentes': dados['tags_recentes'],
                    'distribuicao_categorias': [
                        {'categoria': categoria, 'total': total}
                        for categoria, total in dados['distribuicao_categorias']
                    ],
                    'confianca_por_categoria': [
                        {'categoria': categoria, 'confianca_media': float(confianca), 'total': total}
                        for categoria, confianca, total in dados['confianca_categoria']
                    ]
                },
                'timestamp': datetime.now().isoformat(),
                'cache_valido_ate': (datetime.now() + timedelta(seconds=cache_relatorio['validade'])).isoformat()
            }), 200
        
        else:
            # Gerar gráficos e retornar HTML
            graficos = gerar_graficos(dados)
            
            return render_template('relatorio_semana.html',
                                 graficos=graficos,
                                 dados=dados,
                                 timestamp=datetime.now().strftime('%d/%m/%Y às %H:%M:%S'))
        
    except Exception as e:
        return jsonify({'erro': f'Erro interno: {str(e)}'}), 500

@relatorio_bp.route('/metricas', methods=['GET'])
def metricas_sistema():
    """Métricas gerais do sistema"""
    try:
        from sqlalchemy import func
        
        # Estatísticas básicas
        total_comentarios = Comentario.query.count()
        total_processados = Comentario.query.filter_by(processed=True).count()
        
        # Últimas 24 horas
        data_24h = datetime.now() - timedelta(hours=24)
        comentarios_24h = Comentario.query.filter(
            Comentario.created_at >= data_24h
        ).count()
        
        # Confiança média
        confianca_media = db.session.query(
            func.avg(Comentario.confianca)
        ).filter(
            Comentario.confianca.isnot(None)
        ).scalar()
        
        # Taxa de processamento
        taxa_processamento = (total_processados / total_comentarios * 100) if total_comentarios > 0 else 0
        
        return jsonify({
            'metricas_gerais': {
                'total_comentarios': total_comentarios,
                'total_processados': total_processados,
                'comentarios_24h': comentarios_24h,
                'taxa_processamento': round(taxa_processamento, 2),
                'confianca_media': round(float(confianca_media or 0), 3)
            },
            'status_cache': {
                'cache_ativo': cache_valido(),
                'ultima_atualizacao': cache_relatorio['timestamp'].isoformat() if cache_relatorio['timestamp'] else None,
                'proxima_atualizacao': (cache_relatorio['timestamp'] + timedelta(seconds=cache_relatorio['validade'])).isoformat() if cache_relatorio['timestamp'] else None
            },
            'timestamp': datetime.now().isoformat()
        }), 200
        
    except Exception as e:
        return jsonify({'erro': f'Erro interno: {str(e)}'}), 500

def gerar_graficos_mock():
    """Gera gráficos mock quando matplotlib não está disponível"""
    # Base64 de uma imagem simples de placeholder
    placeholder_base64 = (
        "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg=="
    )
    
    return {
        'categorias_artista': placeholder_base64,
        'evolucao_criticas': placeholder_base64,
        'tags_recentes': placeholder_base64,
        'sentimento_geral': placeholder_base64,
        'confianca_distribuicao': placeholder_base64
    }
