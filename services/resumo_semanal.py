import openai
import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, timedelta
from models import Comentario, ResumoSemanal, db
from sqlalchemy import func, and_
import json

class GeradorResumoSemanal:
    """Serviço para gerar resumos semanais automáticos"""
    
    def __init__(self):
        openai.api_key = os.getenv('OPENAI_API_KEY')
        self.modelo = 'gpt-3.5-turbo'
        
        # Configurações de email
        self.smtp_server = os.getenv('SMTP_SERVER', 'smtp.gmail.com')
        self.smtp_port = int(os.getenv('SMTP_PORT', 587))
        self.smtp_username = os.getenv('SMTP_USERNAME')
        self.smtp_password = os.getenv('SMTP_PASSWORD')
        self.email_from = os.getenv('EMAIL_FROM', 'noreply@alumusic.com')
        
        # Lista de stakeholders (pode vir de config ou banco)
        self.stakeholders = os.getenv('STAKEHOLDERS_EMAILS', '').split(',')
        self.stakeholders = [email.strip() for email in self.stakeholders if email.strip()]
    
    def obter_semana_atual(self) -> str:
        """Obtém string da semana atual no formato YYYY-WXX"""
        agora = datetime.now()
        ano = agora.year
        semana = agora.isocalendar()[1]
        return f"{ano}-W{semana:02d}"
    
    def obter_semana_anterior(self) -> str:
        """Obtém string da semana anterior"""
        semana_passada = datetime.now() - timedelta(days=7)
        ano = semana_passada.year
        semana = semana_passada.isocalendar()[1]
        return f"{ano}-W{semana:02d}"
    
    def coletar_dados_semana(self, semana: str = None) -> dict:
        """Coleta dados da semana especificada"""
        if not semana:
            semana = self.obter_semana_anterior()
        
        # Calcular datas da semana
        ano, semana_num = semana.split('-W')
        ano = int(ano)
        semana_num = int(semana_num)
        
        # Primeiro dia da semana (segunda-feira)
        primeiro_dia = datetime.strptime(f'{ano}-W{semana_num}-1', '%Y-W%W-%w')
        ultimo_dia = primeiro_dia + timedelta(days=6)
        
        # Consultas ao banco
        comentarios_semana = Comentario.query.filter(
            and_(
                Comentario.created_at >= primeiro_dia,
                Comentario.created_at <= ultimo_dia,
                Comentario.processed == True
            )
        ).all()
        
        if not comentarios_semana:
            return {
                'semana': semana,
                'periodo': f"{primeiro_dia.strftime('%d/%m')} a {ultimo_dia.strftime('%d/%m/%Y')}",
                'total_comentarios': 0,
                'dados': {}
            }
        
        # Análises dos dados
        total_comentarios = len(comentarios_semana)
        
        # Por categoria
        categorias = {}
        for comentario in comentarios_semana:
            cat = comentario.categoria
            if cat not in categorias:
                categorias[cat] = 0
            categorias[cat] += 1
        
        # Por artista
        artistas = {}
        for comentario in comentarios_semana:
            if comentario.artista:
                art = comentario.artista
                if art not in artistas:
                    artistas[art] = 0
                artistas[art] += 1
        
        # Top artistas
        top_artistas = sorted(artistas.items(), key=lambda x: x[1], reverse=True)[:10]
        
        # Confiança média
        confiancas = [c.confianca for c in comentarios_semana if c.confianca]
        confianca_media = sum(confiancas) / len(confiancas) if confiancas else 0
        
        # Tags mais comuns
        todas_tags = {}
        for comentario in comentarios_semana:
            tags = comentario.get_tags()
            for tag in tags:
                if isinstance(tag, dict) and 'codigo' in tag:
                    codigo = tag['codigo']
                    if codigo not in todas_tags:
                        todas_tags[codigo] = 0
                    todas_tags[codigo] += 1
        
        top_tags = sorted(todas_tags.items(), key=lambda x: x[1], reverse=True)[:10]
        
        # Comentários mais longos (podem indicar feedback mais detalhado)
        comentarios_longos = sorted(comentarios_semana, key=lambda c: len(c.texto), reverse=True)[:5]
        
        return {
            'semana': semana,
            'periodo': f"{primeiro_dia.strftime('%d/%m')} a {ultimo_dia.strftime('%d/%m/%Y')}",
            'total_comentarios': total_comentarios,
            'dados': {
                'por_categoria': categorias,
                'top_artistas': top_artistas,
                'confianca_media': confianca_media,
                'top_tags': top_tags,
                'comentarios_detalhados': [
                    {
                        'texto': c.texto[:200] + ('...' if len(c.texto) > 200 else ''),
                        'artista': c.artista,
                        'categoria': c.categoria,
                        'confianca': c.confianca
                    }
                    for c in comentarios_longos
                ]
            }
        }
    
    def gerar_resumo_com_llm(self, dados: dict) -> str:
        """Gera resumo textual usando LLM"""
        
        # Preparar contexto para LLM
        contexto = f"""
DADOS DA SEMANA {dados['semana']} ({dados['periodo']}):

Total de comentários: {dados['total_comentarios']}
Confiança média das classificações: {dados['dados']['confianca_media']:.2f}

DISTRIBUIÇÃO POR CATEGORIA:
"""
        
        for categoria, count in dados['dados']['por_categoria'].items():
            porcentagem = (count / dados['total_comentarios']) * 100
            contexto += f"- {categoria}: {count} ({porcentagem:.1f}%)\n"
        
        contexto += "\nTOP ARTISTAS MAIS COMENTADOS:\n"
        for artista, count in dados['dados']['top_artistas'][:5]:
            contexto += f"- {artista}: {count} comentários\n"
        
        if dados['dados']['top_tags']:
            contexto += "\nTAGS FUNCIONAIS MAIS CITADAS:\n"
            for tag, count in dados['dados']['top_tags'][:5]:
                contexto += f"- {tag}: {count} menções\n"
        
        prompt = f"""
Você é um analista especializado em feedbacks musicais. Com base nos dados da semana, 
gere um resumo executivo destacando as principais tendências e insights.

{contexto}

Instruções:
- Máximo 300 palavras
- Destaque tendências importantes
- Identifique padrões interessantes
- Use linguagem profissional mas acessível
- Foque em insights acionáveis para a equipe de curadoria

RESUMO EXECUTIVO DA SEMANA:
"""
        
        try:
            response = openai.ChatCompletion.create(
                model=self.modelo,
                messages=[
                    {"role": "system", "content": "Você é um especialista em análise de dados musicais."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                max_tokens=400
            )
            
            return response.choices[0].message.content.strip()
            
        except Exception as e:
            print(f"Erro ao gerar resumo com LLM: {str(e)}")
            
            # Fallback para resumo básico
            return self.gerar_resumo_fallback(dados)
    
    def gerar_resumo_fallback(self, dados: dict) -> str:
        """Gera resumo básico sem LLM"""
        total = dados['total_comentarios']
        
        if total == 0:
            return f"Semana {dados['semana']}: Nenhum comentário processado neste período."
        
        # Categoria dominante
        categorias = dados['dados']['por_categoria']
        categoria_top = max(categorias.items(), key=lambda x: x[1])
        
        # Artista top
        top_artista = dados['dados']['top_artistas'][0] if dados['dados']['top_artistas'] else None
        
        resumo = f"""Resumo da Semana {dados['semana']} ({dados['periodo']}):

Total de {total} comentários processados com confiança média de {dados['dados']['confianca_media']:.2f}.

A categoria '{categoria_top[0]}' dominou com {categoria_top[1]} comentários ({(categoria_top[1]/total)*100:.1f}%).

"""
        
        if top_artista:
            resumo += f"O artista mais comentado foi '{top_artista[0]}' com {top_artista[1]} menções.\n\n"
        
        if dados['dados']['top_tags']:
            tag_top = dados['dados']['top_tags'][0]
            resumo += f"A tag funcional mais citada foi '{tag_top[0]}' ({tag_top[1]} vezes).\n"
        
        return resumo
    
    def salvar_resumo_no_banco(self, semana: str, resumo_texto: str, dados: dict) -> ResumoSemanal:
        """Salva o resumo no banco de dados"""
        
        # Verificar se já existe
        resumo_existente = ResumoSemanal.query.filter_by(semana=semana).first()
        
        if resumo_existente:
            # Atualizar existente
            resumo_existente.resumo_texto = resumo_texto
            resumo_existente.set_metricas(dados['dados'])
            
            # Extrair tendências principais
            tendencias = self.extrair_tendencias(dados)
            resumo_existente.set_tendencias(tendencias)
            
            resumo = resumo_existente
        else:
            # Criar novo
            resumo = ResumoSemanal(
                semana=semana,
                resumo_texto=resumo_texto
            )
            resumo.set_metricas(dados['dados'])
            
            tendencias = self.extrair_tendencias(dados)
            resumo.set_tendencias(tendencias)
            
            db.session.add(resumo)
        
        db.session.commit()
        return resumo
    
    def extrair_tendencias(self, dados: dict) -> list:
        """Extrai tendências principais dos dados"""
        tendencias = []
        
        total = dados['total_comentarios']
        if total == 0:
            return ['Nenhuma atividade significativa']
        
        # Tendência por categoria
        categorias = dados['dados']['por_categoria']
        categoria_dominante = max(categorias.items(), key=lambda x: x[1])
        if categoria_dominante[1] / total > 0.4:
            tendencias.append(f"Predomínio de {categoria_dominante[0]} ({(categoria_dominante[1]/total)*100:.0f}%)")
        
        # Tendência por confiança
        confianca = dados['dados']['confianca_media']
        if confianca > 0.85:
            tendencias.append("Alta confiança nas classificações")
        elif confianca < 0.6:
            tendencias.append("Baixa confiança - revisar modelo")
        
        # Tendência por artistas
        if dados['dados']['top_artistas']:
            top_artista = dados['dados']['top_artistas'][0]
            if top_artista[1] / total > 0.2:
                tendencias.append(f"Destaque para {top_artista[0]}")
        
        # Tendência por tags
        if dados['dados']['top_tags']:
            top_tag = dados['dados']['top_tags'][0]
            if top_tag[1] > total * 0.15:
                tendencias.append(f"Foco em {top_tag[0]}")
        
        return tendencias[:5]  # Máximo 5 tendências
    
    def enviar_email(self, destinatarios: list, assunto: str, conteudo: str) -> bool:
        """Envia email com o resumo"""
        
        if not self.smtp_username or not self.smtp_password:
            print("Configurações de email não definidas")
            return False
        
        if not destinatarios:
            print("Nenhum destinatário definido")
            return False
        
        try:
            # Criar mensagem
            msg = MIMEMultipart()
            msg['From'] = self.email_from
            msg['To'] = ', '.join(destinatarios)
            msg['Subject'] = assunto
            
            # Conteúdo HTML
            html_content = f"""
            <html>
            <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
                <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                    <h2 style="color: #6c5ce7; border-bottom: 2px solid #6c5ce7; padding-bottom: 10px;">
                        🎵 AluMusic - Resumo Semanal
                    </h2>
                    
                    <div style="background-color: #f8f9fa; padding: 20px; border-radius: 8px; margin: 20px 0;">
                        <pre style="white-space: pre-wrap; font-family: Georgia, serif;">{conteudo}</pre>
                    </div>
                    
                    <div style="margin-top: 30px; padding: 15px; background-color: #e3f2fd; border-radius: 5px;">
                        <p><strong>💡 Próximos passos sugeridos:</strong></p>
                        <ul>
                            <li>Revisar comentários com baixa confiança</li>
                            <li>Investigar tendências emergentes</li>
                            <li>Considerar ações baseadas nos insights</li>
                        </ul>
                    </div>
                    
                    <hr style="margin: 30px 0; border: none; border-top: 1px solid #eee;">
                    
                    <p style="font-size: 12px; color: #666;">
                        Este é um relatório automático gerado pelo sistema AluMusic.<br>
                        Para mais detalhes, acesse o <a href="http://localhost:5000/dashboard/">dashboard</a>.
                    </p>
                </div>
            </body>
            </html>
            """
            
            msg.attach(MIMEText(html_content, 'html'))
            
            # Enviar
            server = smtplib.SMTP(self.smtp_server, self.smtp_port)
            server.starttls()
            server.login(self.smtp_username, self.smtp_password)
            server.send_message(msg)
            server.quit()
            
            print(f"Email enviado com sucesso para {len(destinatarios)} destinatários")
            return True
            
        except Exception as e:
            print(f"Erro ao enviar email: {str(e)}")
            return False
    
    def gerar_e_enviar_resumo_semanal(self, semana: str = None) -> dict:
        """Processo completo: gerar e enviar resumo semanal"""
        
        if not semana:
            semana = self.obter_semana_anterior()
        
        print(f"Iniciando geração do resumo semanal para {semana}")
        
        # 1. Coletar dados
        dados = self.coletar_dados_semana(semana)
        
        if dados['total_comentarios'] == 0:
            print(f"Nenhum comentário encontrado para a semana {semana}")
            return {
                'sucesso': True,
                'mensagem': 'Nenhum dado para processar',
                'semana': semana,
                'email_enviado': False
            }
        
        # 2. Gerar resumo com LLM
        resumo_texto = self.gerar_resumo_com_llm(dados)
        
        # 3. Salvar no banco
        resumo_salvo = self.salvar_resumo_no_banco(semana, resumo_texto, dados)
        
        # 4. Enviar por email
        email_enviado = False
        if self.stakeholders:
            assunto = f"AluMusic - Resumo Semanal {semana}"
            email_enviado = self.enviar_email(self.stakeholders, assunto, resumo_texto)
        else:
            print("Nenhum stakeholder configurado para envio de email")
        
        return {
            'sucesso': True,
            'semana': semana,
            'resumo_id': resumo_salvo.id,
            'total_comentarios': dados['total_comentarios'],
            'email_enviado': email_enviado,
            'destinatarios': len(self.stakeholders),
            'resumo_texto': resumo_texto[:200] + '...' if len(resumo_texto) > 200 else resumo_texto
        }
