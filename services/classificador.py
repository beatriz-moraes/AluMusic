import os
import json
from typing import Dict, List, Tuple
import re
import random
from concurrent.futures import ThreadPoolExecutor, as_completed

# Import opcional do OpenAI
try:
    import openai
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False
    print("⚠️  OpenAI não disponível, usando classificador mock")

class ClassificadorComentarios:
    def __init__(self):
        if OPENAI_AVAILABLE:
            openai.api_key = os.getenv('OPENAI_API_KEY')
        self.use_mock = not OPENAI_AVAILABLE or not os.getenv('OPENAI_API_KEY')
        self.modelo = 'gpt-3.5-turbo'
        
        # Lista de tags funcionais possíveis
        self.tags_disponiveis = [
            {'codigo': 'feat_autotune', 'explicacao': 'Comentário sobre uso de autotune'},
            {'codigo': 'feat_instrumental', 'explicacao': 'Comentário sobre parte instrumental'},
            {'codigo': 'feat_vocal', 'explicacao': 'Comentário sobre performance vocal'},
            {'codigo': 'feat_letra', 'explicacao': 'Comentário sobre letra da música'},
            {'codigo': 'clip_narrativa', 'explicacao': 'Comentário sobre narrativa do clipe'},
            {'codigo': 'clip_visual', 'explicacao': 'Comentário sobre aspectos visuais do clipe'},
            {'codigo': 'clip_edicao', 'explicacao': 'Comentário sobre edição do clipe'},
            {'codigo': 'show_duracao', 'explicacao': 'Comentário sobre duração do show'},
            {'codigo': 'show_setlist', 'explicacao': 'Comentário sobre repertório do show'},
            {'codigo': 'show_ambiente', 'explicacao': 'Comentário sobre ambiente/local do show'},
            {'codigo': 'album_producao', 'explicacao': 'Comentário sobre produção do álbum'},
            {'codigo': 'album_sequencia', 'explicacao': 'Comentário sobre ordem das faixas'},
            {'codigo': 'artista_estilo', 'explicacao': 'Comentário sobre estilo musical do artista'},
            {'codigo': 'artista_persona', 'explicacao': 'Comentário sobre personalidade/imagem do artista'}
        ]
    
    def _criar_prompt_classificacao(self, texto: str) -> str:
        """Cria o prompt para classificação do comentário"""
        tags_str = "\n".join([f"- {tag['codigo']}: {tag['explicacao']}" for tag in self.tags_disponiveis])
        
        return f"""
Você é um especialista em análise de sentimentos musicais. Classifique o comentário abaixo seguindo estas regras:

CATEGORIAS POSSÍVEIS:
- ELOGIO: Comentários positivos, elogios, aprovação
- CRITICA: Comentários negativos, críticas construtivas ou destrutivas  
- SUGESTÃO: Sugestões, ideias, propostas de melhoria
- DÚVIDA: Perguntas, questionamentos, pedidos de informação
- SPAM: Comentários irrelevantes, promocionais, fora de contexto

TAGS FUNCIONAIS DISPONÍVEIS:
{tags_str}

COMENTÁRIO A ANALISAR:
"{texto}"

RESPONDA APENAS EM JSON com a estrutura:
{{
    "categoria": "CATEGORIA_ESCOLHIDA",
    "tags_funcionalidades": [
        {{"codigo": "tag1", "explicacao": "explicação da tag"}},
        {{"codigo": "tag2", "explicacao": "explicação da tag"}}
    ],
    "confianca": 0.95,
    "justificativa": "breve explicação da classificação"
}}

Seja preciso na classificação e selecione apenas as tags mais relevantes (máximo 3).
"""

    def classificar_comentario(self, texto: str) -> Dict:
        """Classifica um único comentário"""
        if self.use_mock:
            return self._classificar_mock(texto)
            
        try:
            prompt = self._criar_prompt_classificacao(texto)
            
            response = openai.ChatCompletion.create(
                model=self.modelo,
                messages=[
                    {"role": "system", "content": "Você é um especialista em análise de sentimentos musicais."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1,
                max_tokens=300
            )
            
            resultado_texto = response.choices[0].message.content.strip()
            
            # Extrair JSON da resposta
            try:
                # Procurar por JSON na resposta
                json_match = re.search(r'\{.*\}', resultado_texto, re.DOTALL)
                if json_match:
                    resultado = json.loads(json_match.group())
                else:
                    resultado = json.loads(resultado_texto)
                
                # Validar categoria
                categorias_validas = ['ELOGIO', 'CRITICA', 'SUGESTAO', 'DUVIDA', 'SPAM']
                if resultado.get('categoria') not in categorias_validas:
                    resultado['categoria'] = 'DUVIDA'
                
                # Validar confiança
                if not 0 <= resultado.get('confianca', 0) <= 1:
                    resultado['confianca'] = 0.5
                
                # Validar tags
                if not isinstance(resultado.get('tags_funcionalidades'), list):
                    resultado['tags_funcionalidades'] = []
                
                return resultado
                
            except json.JSONDecodeError:
                # Fallback para classificação básica
                return self._classificacao_fallback(texto)
                
        except Exception as e:
            print(f"Erro na classificação: {str(e)}")
            return self._classificacao_fallback(texto)
    
    def _classificacao_fallback(self, texto: str) -> Dict:
        """Classificação básica usando palavras-chave quando LLM falha"""
        texto_lower = texto.lower()
        
        # Palavras-chave para cada categoria
        palavras_elogio = ['incrível', 'fantástico', 'perfeito', 'amei', 'maravilhoso', 'top', 'excelente']
        palavras_critica = ['ruim', 'péssimo', 'horrível', 'não gostei', 'decepção', 'fraco']
        palavras_sugestao = ['deveria', 'poderia', 'seria legal', 'sugestão', 'ideia', 'proposta']
        palavras_duvida = ['quando', 'como', 'onde', 'por que', 'será que', '?']
        palavras_spam = ['link', 'compre', 'venda', 'promoção', 'desconto', 'clique']
        
        if any(palavra in texto_lower for palavra in palavras_elogio):
            categoria = 'ELOGIO'
            confianca = 0.6
        elif any(palavra in texto_lower for palavra in palavras_critica):
            categoria = 'CRITICA'
            confianca = 0.6
        elif any(palavra in texto_lower for palavra in palavras_sugestao):
            categoria = 'SUGESTÃO'
            confianca = 0.6
        elif any(palavra in texto_lower for palavra in palavras_duvida):
            categoria = 'DÚVIDA'
            confianca = 0.6
        elif any(palavra in texto_lower for palavra in palavras_spam):
            categoria = 'SPAM'
            confianca = 0.7
        else:
            categoria = 'DÚVIDA'
            confianca = 0.3
        
        return {
            'categoria': categoria,
            'tags_funcionalidades': [],
            'confianca': confianca,
            'justificativa': 'Classificação baseada em palavras-chave (fallback)'
        }
    
    def classificar_lote(self, comentarios: List[Dict], max_workers: int = 5) -> List[Dict]:
        """Classifica múltiplos comentários em paralelo"""
        resultados = []
        
        def processar_comentario(comentario):
            resultado = self.classificar_comentario(comentario['texto'])
            return {
                'id': comentario['id'],
                'texto': comentario['texto'],
                **resultado
            }
        
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            # Enviar tarefas
            futuros = {executor.submit(processar_comentario, comentario): comentario 
                      for comentario in comentarios}
            
            # Coletar resultados
            for futuro in as_completed(futuros):
                try:
                    resultado = futuro.result()
                    resultados.append(resultado)
                except Exception as e:
                    comentario = futuros[futuro]
                    print(f"Erro ao processar comentário {comentario['id']}: {str(e)}")
                    # Adicionar resultado de fallback
                    resultados.append({
                        'id': comentario['id'],
                        'texto': comentario['texto'],
                        **self._classificacao_fallback(comentario['texto'])
                    })
        
        return resultados

    def _classificar_mock(self, texto: str) -> Dict:
        """Classificação mock para testes (quando OpenAI não disponível)"""
        # Classificação baseada em palavras-chave simples
        texto_lower = texto.lower()
        
        # Detectar categoria baseada em palavras-chave
        if any(palavra in texto_lower for palavra in ['spam', 'click', 'ganhar', 'dinheiro', '!!!', 'clique']):
            categoria = 'SPAM'
            confianca = 0.95
        elif any(palavra in texto_lower for palavra in ['adorei', 'amo', 'incrível', 'perfeito', 'maravilhoso', 'ótimo']):
            categoria = 'ELOGIO'
            confianca = 0.85
        elif any(palavra in texto_lower for palavra in ['ruim', 'terrível', 'horrível', 'péssimo', 'odiei']):
            categoria = 'CRITICA'
            confianca = 0.82
        elif any(palavra in texto_lower for palavra in ['poderia', 'deveria', 'seria legal', 'sugestão', 'melhorar']):
            categoria = 'SUGESTAO'
            confianca = 0.78
        elif any(palavra in texto_lower for palavra in ['como', 'onde', 'quando', 'por que', '?']):
            categoria = 'DUVIDA'
            confianca = 0.80
        else:
            # Categoria aleatória para casos ambíguos
            categoria = random.choice(['ELOGIO', 'CRITICA', 'DUVIDA'])
            confianca = 0.65
        
        # Tags mock baseadas no conteúdo
        tags_mock = []
        if any(palavra in texto_lower for palavra in ['voz', 'vocal', 'cantar']):
            tags_mock.append('feat_vocal')
        if any(palavra in texto_lower for palavra in ['letra', 'texto']):
            tags_mock.append('feat_letra')
        if any(palavra in texto_lower for palavra in ['música', 'melodia', 'som']):
            tags_mock.append('feat_instrumental')
        
        # Se não encontrou nenhuma tag, adiciona uma genérica
        if not tags_mock:
            tags_mock = ['geral']
        
        return {
            'categoria': categoria,
            'confianca': confianca,
            'tags_funcionalidades': tags_mock[:3],  # Máximo 3 tags
            'justificativa': f'Classificação automática baseada em palavras-chave (modo teste)'
        }

    def _classificacao_fallback(self, texto: str) -> Dict:
        """Fallback para quando a classificação LLM falha"""
        return self._classificar_mock(texto)
