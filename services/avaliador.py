import numpy as np
from sklearn.metrics import accuracy_score, precision_recall_fscore_support, confusion_matrix
from sklearn.model_selection import train_test_split
from models import Comentario, MetricaAvaliacao, db
from services.classificador import ClassificadorComentarios
from datetime import datetime
import json
import random
from typing import List, Dict, Tuple

class AvaliadorModelo:
    """Sistema de avaliação do modelo de classificação"""
    
    def __init__(self):
        self.classificador = ClassificadorComentarios()
        self.categorias = ['ELOGIO', 'CRITICA', 'SUGESTAO', 'DUVIDA', 'SPAM']
        
        # Dataset de teste manual (exemplos conhecidos para validação)
        self.dataset_teste = [
            {'texto': 'Música incrível, amei demais!', 'categoria_esperada': 'ELOGIO'},
            {'texto': 'Show fantástico, recomendo muito', 'categoria_esperada': 'ELOGIO'},
            {'texto': 'Perfeito, essa música é top demais', 'categoria_esperada': 'ELOGIO'},
            {'texto': 'Que música ruim, não gostei nada', 'categoria_esperada': 'CRITICA'},
            {'texto': 'Decepcionante, esperava mais', 'categoria_esperada': 'CRITICA'},
            {'texto': 'Péssima qualidade de som no show', 'categoria_esperada': 'CRITICA'},
            {'texto': 'Deveria fazer uma música com violino', 'categoria_esperada': 'SUGESTÃO'},
            {'texto': 'Seria legal se fizesse um remix', 'categoria_esperada': 'SUGESTÃO'},
            {'texto': 'Poderia colaborar com outros artistas', 'categoria_esperada': 'SUGESTÃO'},
            {'texto': 'Quando sai o próximo álbum?', 'categoria_esperada': 'DÚVIDA'},
            {'texto': 'Como compro ingresso para o show?', 'categoria_esperada': 'DÚVIDA'},
            {'texto': 'Onde posso encontrar as letras?', 'categoria_esperada': 'DÚVIDA'},
            {'texto': 'Clique aqui para desconto em produtos', 'categoria_esperada': 'SPAM'},
            {'texto': 'Venda de ingressos falsificados link aqui', 'categoria_esperada': 'SPAM'},
            {'texto': 'Promoção imperdível, compre já', 'categoria_esperada': 'SPAM'}
        ]
    
    def avaliar_dataset_teste(self) -> Dict:
        """Avalia o modelo usando dataset de teste pré-definido"""
        resultados = []
        categorias_esperadas = []
        categorias_preditas = []
        confiancas = []
        detalhes = []
        
        print("Avaliando modelo com dataset de teste...")
        
        for i, exemplo in enumerate(self.dataset_teste):
            print(f"Processando exemplo {i+1}/{len(self.dataset_teste)}")
            
            # Classificar
            resultado = self.classificador.classificar_comentario(exemplo['texto'])
            
            categoria_esperada = exemplo['categoria_esperada']
            categoria_predita = resultado['categoria']
            confianca = resultado['confianca']
            
            categorias_esperadas.append(categoria_esperada)
            categorias_preditas.append(categoria_predita)
            confiancas.append(confianca)
            
            # Verificar se acertou
            acertou = categoria_esperada == categoria_predita
            
            detalhes.append({
                'texto': exemplo['texto'],
                'categoria_esperada': categoria_esperada,
                'categoria_predita': categoria_predita,
                'confianca': confianca,
                'acertou': acertou,
                'tags_preditas': resultado.get('tags_funcionalidades', []),
                'justificativa': resultado.get('justificativa', '')
            })
        
        # Calcular métricas
        accuracy = accuracy_score(categorias_esperadas, categorias_preditas)
        precision, recall, f1, support = precision_recall_fscore_support(
            categorias_esperadas, categorias_preditas, average='weighted', zero_division=0
        )
        
        # Matriz de confusão
        cm = confusion_matrix(categorias_esperadas, categorias_preditas, labels=self.categorias)
        
        # Métricas por categoria
        precision_cat, recall_cat, f1_cat, support_cat = precision_recall_fscore_support(
            categorias_esperadas, categorias_preditas, average=None, labels=self.categorias, zero_division=0
        )
        
        metricas_por_categoria = {}
        for i, categoria in enumerate(self.categorias):
            metricas_por_categoria[categoria] = {
                'precision': float(precision_cat[i]) if i < len(precision_cat) else 0.0,
                'recall': float(recall_cat[i]) if i < len(recall_cat) else 0.0,
                'f1_score': float(f1_cat[i]) if i < len(f1_cat) else 0.0,
                'support': int(support_cat[i]) if i < len(support_cat) else 0
            }
        
        # Análise de confiança
        confianca_media = np.mean(confiancas)
        confianca_std = np.std(confiancas)
        
        resultado_avaliacao = {
            'accuracy': float(accuracy),
            'precision': float(precision),
            'recall': float(recall),
            'f1_score': float(f1),
            'confusion_matrix': cm.tolist(),
            'metricas_por_categoria': metricas_por_categoria,
            'confianca_media': float(confianca_media),
            'confianca_std': float(confianca_std),
            'total_exemplos': len(self.dataset_teste),
            'acertos': sum(1 for d in detalhes if d['acertou']),
            'detalhes_exemplos': detalhes
        }
        
        return resultado_avaliacao
    
    def avaliar_comentarios_rotulados(self, tamanho_amostra: int = 100) -> Dict:
        """Avalia usando comentários já processados no banco (cross-validation)"""
        
        # Buscar comentários processados
        comentarios_processados = Comentario.query.filter_by(processed=True).all()
        
        if len(comentarios_processados) < tamanho_amostra:
            print(f"Aviso: Apenas {len(comentarios_processados)} comentários disponíveis, menos que a amostra solicitada de {tamanho_amostra}")
            tamanho_amostra = len(comentarios_processados)
        
        if tamanho_amostra < 10:
            return {
                'erro': 'Muito poucos comentários processados para avaliação',
                'comentarios_disponiveis': len(comentarios_processados)
            }
        
        # Selecionar amostra aleatória
        amostra = random.sample(comentarios_processados, tamanho_amostra)
        
        # Re-classificar os comentários
        resultados = []
        categorias_originais = []
        categorias_novas = []
        confiancas_originais = []
        confiancas_novas = []
        
        print(f"Re-classificando {len(amostra)} comentários para avaliação...")
        
        for i, comentario in enumerate(amostra):
            if i % 10 == 0:
                print(f"Processando {i+1}/{len(amostra)}")
            
            # Re-classificar
            resultado = self.classificador.classificar_comentario(comentario.texto)
            
            categoria_original = comentario.categoria
            categoria_nova = resultado['categoria']
            confianca_original = comentario.confianca or 0.0
            confianca_nova = resultado['confianca']
            
            categorias_originais.append(categoria_original)
            categorias_novas.append(categoria_nova)
            confiancas_originais.append(confianca_original)
            confiancas_novas.append(confianca_nova)
            
            resultados.append({
                'id': comentario.id,
                'texto': comentario.texto[:100] + '...' if len(comentario.texto) > 100 else comentario.texto,
                'categoria_original': categoria_original,
                'categoria_nova': categoria_nova,
                'confianca_original': confianca_original,
                'confianca_nova': confianca_nova,
                'consistente': categoria_original == categoria_nova,
                'diferenca_confianca': abs(confianca_nova - confianca_original)
            })
        
        # Calcular consistência
        taxa_consistencia = sum(1 for r in resultados if r['consistente']) / len(resultados)
        
        # Análise de mudanças na confiança
        diferencas_confianca = [r['diferenca_confianca'] for r in resultados]
        diferenca_media = np.mean(diferencas_confianca)
        diferenca_std = np.std(diferencas_confianca)
        
        # Distribuição das mudanças
        mudancas_por_categoria = {}
        for categoria in self.categorias:
            mudancas_categoria = [r for r in resultados if r['categoria_original'] == categoria]
            if mudancas_categoria:
                consistencia_categoria = sum(1 for r in mudancas_categoria if r['consistente']) / len(mudancas_categoria)
                mudancas_por_categoria[categoria] = {
                    'total': len(mudancas_categoria),
                    'consistencia': float(consistencia_categoria),
                    'mudancas_principais': {}
                }
                
                # Analisar para onde mudaram
                for r in mudancas_categoria:
                    if not r['consistente']:
                        categoria_nova = r['categoria_nova']
                        if categoria_nova not in mudancas_por_categoria[categoria]['mudancas_principais']:
                            mudancas_por_categoria[categoria]['mudancas_principais'][categoria_nova] = 0
                        mudancas_por_categoria[categoria]['mudancas_principais'][categoria_nova] += 1
        
        return {
            'taxa_consistencia': float(taxa_consistencia),
            'diferenca_confianca_media': float(diferenca_media),
            'diferenca_confianca_std': float(diferenca_std),
            'tamanho_amostra': len(amostra),
            'mudancas_por_categoria': mudancas_por_categoria,
            'exemplos_inconsistentes': [r for r in resultados if not r['consistente']][:10],  # Top 10
            'confianca_original_media': float(np.mean(confiancas_originais)),
            'confianca_nova_media': float(np.mean(confiancas_novas))
        }
    
    def avaliar_qualidade_tags(self, tamanho_amostra: int = 50) -> Dict:
        """Avalia a qualidade das tags funcionais"""
        
        comentarios_com_tags = Comentario.query.filter(
            and_(
                Comentario.processed == True,
                Comentario.tags_funcionalidades.isnot(None),
                Comentario.tags_funcionalidades != '[]'
            )
        ).limit(tamanho_amostra * 2).all()  # Buscar mais para ter certeza
        
        if len(comentarios_com_tags) < tamanho_amostra:
            tamanho_amostra = len(comentarios_com_tags)
        
        amostra = random.sample(comentarios_com_tags, min(tamanho_amostra, len(comentarios_com_tags)))
        
        # Análise das tags
        todas_tags = {}
        tags_por_categoria = {}
        
        for comentario in amostra:
            tags = comentario.get_tags()
            categoria = comentario.categoria
            
            if categoria not in tags_por_categoria:
                tags_por_categoria[categoria] = {}
            
            for tag in tags:
                if isinstance(tag, dict) and 'codigo' in tag:
                    codigo = tag['codigo']
                    
                    # Contar globalmente
                    if codigo not in todas_tags:
                        todas_tags[codigo] = 0
                    todas_tags[codigo] += 1
                    
                    # Contar por categoria
                    if codigo not in tags_por_categoria[categoria]:
                        tags_por_categoria[categoria][codigo] = 0
                    tags_por_categoria[categoria][codigo] += 1
        
        # Tags mais comuns
        tags_mais_comuns = sorted(todas_tags.items(), key=lambda x: x[1], reverse=True)
        
        # Diversidade de tags
        total_tags_unicas = len(todas_tags)
        media_tags_por_comentario = np.mean([len(c.get_tags()) for c in amostra])
        
        return {
            'total_comentarios_analisados': len(amostra),
            'total_tags_unicas': total_tags_unicas,
            'media_tags_por_comentario': float(media_tags_por_comentario),
            'tags_mais_comuns': tags_mais_comuns[:10],
            'distribuicao_por_categoria': tags_por_categoria,
            'cobertura_tags': float(len(amostra) / len(comentarios_com_tags)) if comentarios_com_tags else 0.0
        }
    
    def executar_avaliacao_completa(self) -> Dict:
        """Executa todas as avaliações e salva no banco"""
        
        print("=== Iniciando Avaliação Completa do Modelo ===")
        
        resultado_final = {
            'timestamp': datetime.now().isoformat(),
            'avaliacoes': {}
        }
        
        try:
            # 1. Avaliação com dataset de teste
            print("\n1. Avaliando com dataset de teste pré-definido...")
            resultado_final['avaliacoes']['dataset_teste'] = self.avaliar_dataset_teste()
            
            # 2. Avaliação de consistência
            print("\n2. Avaliando consistência com comentários rotulados...")
            resultado_final['avaliacoes']['consistencia'] = self.avaliar_comentarios_rotulados()
            
            # 3. Avaliação de tags
            print("\n3. Avaliando qualidade das tags...")
            resultado_final['avaliacoes']['qualidade_tags'] = self.avaliar_qualidade_tags()
            
            # 4. Salvar no banco
            dataset_teste = resultado_final['avaliacoes']['dataset_teste']
            if 'accuracy' in dataset_teste:
                metrica = MetricaAvaliacao(
                    precision=dataset_teste['precision'],
                    recall=dataset_teste['recall'],
                    f1_score=dataset_teste['f1_score'],
                    accuracy=dataset_teste['accuracy']
                )
                metrica.set_confusion_matrix(dataset_teste['confusion_matrix'])
                metrica.set_detalhes(resultado_final)
                
                db.session.add(metrica)
                db.session.commit()
                
                resultado_final['metrica_id'] = metrica.id
            
            print("\n=== Avaliação Completa Finalizada ===")
            
        except Exception as e:
            print(f"Erro durante avaliação: {str(e)}")
            resultado_final['erro'] = str(e)
        
        return resultado_final
    
    def gerar_relatorio_metricas(self) -> str:
        """Gera relatório textual das métricas"""
        
        # Buscar última avaliação
        ultima_metrica = MetricaAvaliacao.query.order_by(
            MetricaAvaliacao.data_avaliacao.desc()
        ).first()
        
        if not ultima_metrica:
            return "Nenhuma métrica de avaliação encontrada. Execute a avaliação primeiro."
        
        detalhes = ultima_metrica.get_detalhes()
        
        relatorio = f"""
=== RELATÓRIO DE MÉTRICAS DO MODELO ALUMUSIC ===
Data da Avaliação: {ultima_metrica.data_avaliacao.strftime('%d/%m/%Y às %H:%M:%S')}

MÉTRICAS GERAIS:
- Acurácia: {ultima_metrica.accuracy:.3f} ({ultima_metrica.accuracy*100:.1f}%)
- Precisão: {ultima_metrica.precision:.3f}
- Recall: {ultima_metrica.recall:.3f}
- F1-Score: {ultima_metrica.f1_score:.3f}

DESEMPENHO POR CATEGORIA:
"""
        
        if 'avaliacoes' in detalhes and 'dataset_teste' in detalhes['avaliacoes']:
            metricas_cat = detalhes['avaliacoes']['dataset_teste'].get('metricas_por_categoria', {})
            
            for categoria, metricas in metricas_cat.items():
                relatorio += f"""
{categoria}:
  - Precisão: {metricas['precision']:.3f}
  - Recall: {metricas['recall']:.3f}
  - F1-Score: {metricas['f1_score']:.3f}
  - Amostras: {metricas['support']}
"""
        
        # Análise de consistência
        if 'consistencia' in detalhes['avaliacoes']:
            consistencia = detalhes['avaliacoes']['consistencia']
            relatorio += f"""
ANÁLISE DE CONSISTÊNCIA:
- Taxa de Consistência: {consistencia.get('taxa_consistencia', 0):.3f} ({consistencia.get('taxa_consistencia', 0)*100:.1f}%)
- Diferença Média de Confiança: {consistencia.get('diferenca_confianca_media', 0):.3f}
"""
        
        # Análise de tags
        if 'qualidade_tags' in detalhes['avaliacoes']:
            tags = detalhes['avaliacoes']['qualidade_tags']
            relatorio += f"""
ANÁLISE DE TAGS:
- Total de Tags Únicas: {tags.get('total_tags_unicas', 0)}
- Média de Tags por Comentário: {tags.get('media_tags_por_comentario', 0):.1f}
"""
            
            if 'tags_mais_comuns' in tags:
                relatorio += "\nTAGS MAIS COMUNS:\n"
                for tag, count in tags['tags_mais_comuns'][:5]:
                    relatorio += f"  - {tag}: {count} vezes\n"
        
        relatorio += f"""
RESUMO:
O modelo apresenta {'boa' if ultima_metrica.accuracy >= 0.8 else 'razoável' if ultima_metrica.accuracy >= 0.6 else 'baixa'} acurácia geral.
{'Recomenda-se ajustes no modelo.' if ultima_metrica.accuracy < 0.7 else 'Performance aceitável para produção.'}

=== FIM DO RELATÓRIO ===
"""
        
        return relatorio
