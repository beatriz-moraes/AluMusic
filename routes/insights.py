from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from models import Usuario, ResumoSemanal, InsightQuery, db
from datetime import datetime, timedelta
import os
import re

# Import opcional do OpenAI
try:
    import openai
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False
    print("⚠️  OpenAI não disponível em insights, funcionalidade desabilitada")

insights_bp = Blueprint('insights', __name__)

class GeradorInsights:
    def __init__(self):
        if OPENAI_AVAILABLE:
            openai.api_key = os.getenv('OPENAI_API_KEY')
        self.modelo = 'gpt-3.5-turbo'
        self.use_mock = not OPENAI_AVAILABLE or not os.getenv('OPENAI_API_KEY')
    
    def obter_resumos_recentes(self, numero_semanas: int = 8) -> list:
        """Obtém os resumos semanais mais recentes"""
        resumos = ResumoSemanal.query.order_by(
            ResumoSemanal.created_at.desc()
        ).limit(numero_semanas).all()
        
        return resumos
    
    def criar_contexto_resumos(self, resumos: list) -> str:
        """Cria contexto concatenando resumos semanais"""
        if not resumos:
            return "Nenhum resumo semanal disponível."
        
        contexto = "RESUMOS SEMANAIS DOS FEEDBACKS MUSICAIS:\n\n"
        
        for resumo in resumos:
            contexto += f"SEMANA {resumo.semana}:\n"
            contexto += f"{resumo.resumo_texto}\n"
            
            # Adicionar tendências se disponíveis
            tendencias = resumo.get_tendencias()
            if tendencias:
                contexto += "Principais tendências:\n"
                for tendencia in tendencias[:3]:  # Limitar a 3 tendências
                    contexto += f"- {tendencia}\n"
            
            contexto += "\n" + "-"*50 + "\n\n"
        
        return contexto
    
    def responder_pergunta(self, pergunta: str, contexto: str) -> dict:
        """Usa LLM para responder pergunta baseada no contexto"""
        
        if self.use_mock:
            return self._responder_mock(pergunta, contexto)
        
        prompt = f"""
Você é um analista especializado em feedbacks musicais. Com base nos resumos semanais abaixo, responda à pergunta do stakeholder.

INSTRUÇÕES:
- Responda em até 150 palavras
- Seja objetivo e baseie-se nos dados fornecidos
- Se não houver informação suficiente, diga claramente
- Cite as semanas relevantes quando aplicável
- Use linguagem profissional mas acessível

CONTEXTO DOS RESUMOS SEMANAIS:
{contexto}

PERGUNTA DO STAKEHOLDER:
{pergunta}

RESPOSTA:
"""
        
        try:
            response = openai.ChatCompletion.create(
                model=self.modelo,
                messages=[
                    {"role": "system", "content": "Você é um analista especializado em feedbacks musicais."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                max_tokens=250
            )
            
            resposta = response.choices[0].message.content.strip()
            
            # Extrair semanas mencionadas na resposta
            semanas_mencionadas = self.extrair_semanas_mencionadas(resposta, [r.semana for r in ResumoSemanal.query.all()])
            
            return {
                'resposta': resposta,
                'semanas_fonte': semanas_mencionadas,
                'sucesso': True
            }
            
        except Exception as e:
            return {
                'resposta': f"Desculpe, não foi possível processar sua pergunta devido a um erro técnico: {str(e)}",
                'semanas_fonte': [],
                'sucesso': False,
                'erro': str(e)
            }
    
    def extrair_semanas_mencionadas(self, texto: str, semanas_disponiveis: list) -> list:
        """Extrai semanas mencionadas na resposta"""
        semanas_encontradas = []
        
        # Padrões para encontrar semanas
        padroes = [
            r'semana\s+(\d{4}-W\d{2})',  # semana 2025-W30
            r'(\d{4}-W\d{2})',           # 2025-W30
            r'W(\d{2})',                 # W30
        ]
        
        for padrao in padroes:
            matches = re.findall(padrao, texto, re.IGNORECASE)
            for match in matches:
                # Normalizar formato da semana
                if match.startswith('2'):  # Formato completo
                    semana = match
                else:  # Apenas número da semana
                    ano_atual = datetime.now().year
                    semana = f"{ano_atual}-W{match.zfill(2)}"
                
                if semana in semanas_disponiveis and semana not in semanas_encontradas:
                    semanas_encontradas.append(semana)
        
        return semanas_encontradas

    def _responder_mock(self, pergunta: str, contexto: str) -> dict:
        """Resposta mock quando OpenAI não está disponível"""
        import random
        
        # Respostas mock baseadas em palavras-chave
        pergunta_lower = pergunta.lower()
        
        if any(palavra in pergunta_lower for palavra in ['tendência', 'tendencias', 'alta', 'popularidade']):
            resposta = "Com base nos dados disponíveis, as principais tendências observadas incluem um aumento no interesse por música eletrônica e pop alternativo. Nota-se também uma crescente demanda por colaborações entre artistas de diferentes gêneros."
        elif any(palavra in pergunta_lower for palavra in ['crítica', 'criticas', 'negativo', 'problema']):
            resposta = "Analisando os feedbacks, as principais críticas se concentram na qualidade de mixagem de algumas faixas e questões relacionadas à duração de certas músicas. Os usuários também mencionaram a necessidade de mais variação nos arranjos."
        elif any(palavra in pergunta_lower for palavra in ['artista', 'cantor', 'banda', 'músico']):
            resposta = "Entre os artistas mais mencionados, destacam-se aqueles com lançamentos recentes que geraram grande engajamento. O feedback geral tem sido positivo, especialmente para colaborações e experimentações sonoras."
        elif any(palavra in pergunta_lower for palavra in ['sugestão', 'sugestao', 'melhoria', 'ideia']):
            resposta = "As principais sugestões dos usuários incluem a criação de playlists temáticas, versões acústicas de hits populares e mais interação dos artistas com o público através de lives e Q&As."
        else:
            respostas_genericas = [
                "Com base nos resumos semanais analisados, observamos padrões interessantes nos feedbacks dos usuários que indicam uma evolução positiva na qualidade geral do conteúdo musical.",
                "Os dados coletados mostram uma tendência crescente de engajamento dos usuários, com feedback construtivo que tem ajudado na melhoria contínua da experiência musical.",
                "Analisando o período em questão, notamos uma diversificação nos tipos de feedback, indicando um público cada vez mais engajado e com opiniões bem fundamentadas."
            ]
            resposta = random.choice(respostas_genericas)
        
        resposta += " (Resposta gerada em modo de teste - funcionalidade completa requer configuração do OpenAI API)"
        
        return {
            'resposta': resposta,
            'semanas_fonte': ['2024-W01', '2024-W02'],  # Mock de semanas
            'sucesso': True
        }

@insights_bp.route('/perguntar', methods=['POST'])
@jwt_required()
def perguntar_insight():
    """
    Endpoint para fazer perguntas sobre insights dos últimas 8 semanas
    """
    try:
        user_id = get_jwt_identity()
        usuario = Usuario.query.get(user_id)
        
        if not usuario:
            return jsonify({'erro': 'Usuário não encontrado'}), 404
        
        dados = request.get_json()
        if not dados:
            return jsonify({'erro': 'Dados JSON requeridos'}), 400
        
        pergunta = dados.get('pergunta', '').strip()
        
        # Validações
        if not pergunta:
            return jsonify({'erro': 'Campo pergunta é obrigatório'}), 400
        
        if len(pergunta) < 10:
            return jsonify({'erro': 'Pergunta muito curta. Mínimo 10 caracteres'}), 400
        
        if len(pergunta) > 500:
            return jsonify({'erro': 'Pergunta muito longa. Máximo 500 caracteres'}), 400
        
        # Inicializar gerador de insights
        gerador = GeradorInsights()
        
        # Obter resumos das últimas 8 semanas
        resumos_recentes = gerador.obter_resumos_recentes(8)
        
        if not resumos_recentes:
            return jsonify({
                'erro': 'Nenhum resumo semanal disponível ainda',
                'sugestao': 'Aguarde a geração dos primeiros resumos semanais'
            }), 400
        
        # Criar contexto
        contexto = gerador.criar_contexto_resumos(resumos_recentes)
        
        # Gerar resposta
        resultado_llm = gerador.responder_pergunta(pergunta, contexto)
        
        # Salvar query no banco
        insight_query = InsightQuery(
            usuario_id=user_id,
            pergunta=pergunta,
            resposta=resultado_llm['resposta']
        )
        insight_query.set_semanas_fonte(resultado_llm['semanas_fonte'])
        
        db.session.add(insight_query)
        db.session.commit()
        
        return jsonify({
            'pergunta': pergunta,
            'resposta': resultado_llm['resposta'],
            'semanas_fonte': resultado_llm['semanas_fonte'],
            'total_resumos_consultados': len(resumos_recentes),
            'query_id': insight_query.id,
            'timestamp': datetime.now().isoformat(),
            'sucesso': resultado_llm['sucesso']
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'erro': f'Erro interno: {str(e)}'}), 500

@insights_bp.route('/historico', methods=['GET'])
@jwt_required()
def historico_insights():
    """Obter histórico de perguntas do usuário"""
    try:
        user_id = get_jwt_identity()
        
        pagina = request.args.get('pagina', 1, type=int)
        por_pagina = min(request.args.get('por_pagina', 10, type=int), 50)
        
        # Buscar queries do usuário
        queries_paginadas = InsightQuery.query.filter_by(
            usuario_id=user_id
        ).order_by(
            InsightQuery.created_at.desc()
        ).paginate(
            page=pagina,
            per_page=por_pagina,
            error_out=False
        )
        
        return jsonify({
            'historico': [q.to_dict() for q in queries_paginadas.items],
            'paginacao': {
                'pagina_atual': queries_paginadas.page,
                'total_paginas': queries_paginadas.pages,
                'total_items': queries_paginadas.total,
                'por_pagina': por_pagina,
                'tem_proxima': queries_paginadas.has_next,
                'tem_anterior': queries_paginadas.has_prev
            }
        }), 200
        
    except Exception as e:
        return jsonify({'erro': f'Erro interno: {str(e)}'}), 500

@insights_bp.route('/exemplos', methods=['GET'])
def exemplos_perguntas():
    """Retorna exemplos de perguntas que podem ser feitas"""
    
    exemplos = [
        {
            'categoria': 'Tendências',
            'perguntas': [
                'Quais foram as principais tendências musicais nas últimas semanas?',
                'Houve mudança nos gostos do público recentemente?',
                'Que gêneros musicais estão em alta?'
            ]
        },
        {
            'categoria': 'Artistas',
            'perguntas': [
                'Quais artistas receberam mais feedback positivo?',
                'Houve algum artista com muitas críticas recentemente?',
                'Como está a recepção dos novos lançamentos?'
            ]
        },
        {
            'categoria': 'Críticas',
            'perguntas': [
                'Quais foram os principais pontos de crítica dos ouvintes?',
                'Os shows têm recebido bons feedbacks?',
                'Há reclamações recorrentes sobre algo específico?'
            ]
        },
        {
            'categoria': 'Sugestões',
            'perguntas': [
                'Que tipo de sugestões o público tem dado?',
                'Há demanda por algum tipo específico de conteúdo?',
                'O que os fãs mais pedem dos artistas?'
            ]
        },
        {
            'categoria': 'Qualidade',
            'perguntas': [
                'Como está a qualidade geral dos feedbacks?',
                'Há muito spam ou comentários irrelevantes?',
                'Os comentários têm sido construtivos?'
            ]
        }
    ]
    
    return jsonify({
        'exemplos': exemplos,
        'dicas': [
            'Faça perguntas específicas para respostas mais precisas',
            'Mencione períodos de tempo se relevante',
            'Use linguagem natural e clara',
            'Evite perguntas muito amplas'
        ],
        'limitacoes': [
            'Respostas baseadas apenas nos últimos resumos semanais',
            'Máximo de 150 palavras por resposta',
            'Informações limitadas ao que foi coletado'
        ]
    }), 200

@insights_bp.route('/estatisticas', methods=['GET'])
@jwt_required()
def estatisticas_insights():
    """Estatísticas sobre o uso do sistema de insights"""
    try:
        user_id = get_jwt_identity()
        usuario = Usuario.query.get(user_id)
        
        # Verificar se é admin para ver stats gerais
        if not usuario or not usuario.is_admin:
            return jsonify({'erro': 'Acesso negado'}), 403
        
        from sqlalchemy import func
        
        # Estatísticas gerais
        total_queries = InsightQuery.query.count()
        usuarios_ativos = db.session.query(func.count(func.distinct(InsightQuery.usuario_id))).scalar()
        
        # Últimos 30 dias
        data_limite = datetime.now() - timedelta(days=30)
        queries_recentes = InsightQuery.query.filter(
            InsightQuery.created_at >= data_limite
        ).count()
        
        # Top usuários
        top_usuarios = db.session.query(
            Usuario.username,
            func.count(InsightQuery.id).label('total_queries')
        ).join(
            InsightQuery
        ).group_by(
            Usuario.username
        ).order_by(
            func.count(InsightQuery.id).desc()
        ).limit(5).all()
        
        # Resumos mais consultados
        total_resumos = ResumoSemanal.query.count()
        
        return jsonify({
            'estatisticas_gerais': {
                'total_queries': total_queries,
                'usuarios_ativos': usuarios_ativos,
                'queries_ultimos_30_dias': queries_recentes,
                'total_resumos_disponiveis': total_resumos
            },
            'top_usuarios': [
                {'username': username, 'total_queries': total}
                for username, total in top_usuarios
            ],
            'periodo_analise': '30 dias',
            'timestamp': datetime.now().isoformat()
        }), 200
        
    except Exception as e:
        return jsonify({'erro': f'Erro interno: {str(e)}'}), 500
