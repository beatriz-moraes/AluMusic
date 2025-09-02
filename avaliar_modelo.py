#!/usr/bin/env python3
"""
Script para executar avaliação completa do modelo de classificação
Uso: python avaliar_modelo.py
"""

import os
import sys
from datetime import datetime

# Adicionar o diretório raiz ao path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app import app, db
from services.avaliador import AvaliadorModelo

def main():
    """Função principal para executar a avaliação"""
    
    print("=== SISTEMA DE AVALIAÇÃO ALUMUSIC ===")
    print(f"Iniciado em: {datetime.now().strftime('%d/%m/%Y às %H:%M:%S')}")
    print("")
    
    try:
        # Configurar contexto da aplicação
        with app.app_context():
            # Verificar conexão com banco
            try:
                db.engine.execute('SELECT 1')
                print("✓ Conexão com banco de dados estabelecida")
            except Exception as e:
                print(f"✗ Erro na conexão com banco: {str(e)}")
                print("Verifique se o PostgreSQL está rodando e as configurações estão corretas")
                return 1
            
            # Inicializar avaliador
            avaliador = AvaliadorModelo()
            
            print("✓ Avaliador inicializado")
            print("")
            
            # Executar avaliação completa
            print("Executando avaliação completa do modelo...")
            print("Isso pode levar alguns minutos dependendo do tamanho da base de dados.")
            print("")
            
            resultado = avaliador.executar_avaliacao_completa()
            
            # Verificar se houve erro
            if 'erro' in resultado:
                print(f"✗ Erro durante avaliação: {resultado['erro']}")
                return 1
            
            # Mostrar resultados principais
            if 'avaliacoes' in resultado and 'dataset_teste' in resultado['avaliacoes']:
                dataset_teste = resultado['avaliacoes']['dataset_teste']
                
                print("=== RESULTADOS PRINCIPAIS ===")
                print(f"Acurácia: {dataset_teste['accuracy']:.3f} ({dataset_teste['accuracy']*100:.1f}%)")
                print(f"Precisão: {dataset_teste['precision']:.3f}")
                print(f"Recall: {dataset_teste['recall']:.3f}")
                print(f"F1-Score: {dataset_teste['f1_score']:.3f}")
                print(f"Confiança Média: {dataset_teste['confianca_media']:.3f}")
                print(f"Total de Exemplos Testados: {dataset_teste['total_exemplos']}")
                print(f"Acertos: {dataset_teste['acertos']}/{dataset_teste['total_exemplos']}")
                print("")
            
            # Mostrar análise de consistência
            if 'avaliacoes' in resultado and 'consistencia' in resultado['avaliacoes']:
                consistencia = resultado['avaliacoes']['consistencia']
                if 'taxa_consistencia' in consistencia:
                    print("=== ANÁLISE DE CONSISTÊNCIA ===")
                    print(f"Taxa de Consistência: {consistencia['taxa_consistencia']:.3f} ({consistencia['taxa_consistencia']*100:.1f}%)")
                    print(f"Diferença Média de Confiança: {consistencia['diferenca_confianca_media']:.3f}")
                    print("")
            
            # Mostrar análise de tags
            if 'avaliacoes' in resultado and 'qualidade_tags' in resultado['avaliacoes']:
                tags = resultado['avaliacoes']['qualidade_tags']
                print("=== ANÁLISE DE TAGS ===")
                print(f"Total de Tags Únicas: {tags['total_tags_unicas']}")
                print(f"Média de Tags por Comentário: {tags['media_tags_por_comentario']:.1f}")
                
                if 'tags_mais_comuns' in tags and tags['tags_mais_comuns']:
                    print("\nTags Mais Comuns:")
                    for i, (tag, count) in enumerate(tags['tags_mais_comuns'][:5], 1):
                        print(f"  {i}. {tag}: {count} vezes")
                print("")
            
            # Gerar e mostrar relatório completo
            print("=== GERANDO RELATÓRIO COMPLETO ===")
            relatorio = avaliador.gerar_relatorio_metricas()
            
            # Salvar relatório em arquivo
            nome_arquivo = f"relatorio_metricas_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
            
            try:
                with open(nome_arquivo, 'w', encoding='utf-8') as f:
                    f.write(relatorio)
                print(f"✓ Relatório salvo em: {nome_arquivo}")
            except Exception as e:
                print(f"✗ Erro ao salvar relatório: {str(e)}")
            
            # Mostrar avaliação final
            if 'avaliacoes' in resultado and 'dataset_teste' in resultado['avaliacoes']:
                accuracy = resultado['avaliacoes']['dataset_teste']['accuracy']
                
                print("\n=== AVALIAÇÃO FINAL ===")
                if accuracy >= 0.8:
                    print("🟢 EXCELENTE: Modelo apresenta alta acurácia")
                elif accuracy >= 0.7:
                    print("🟡 BOM: Modelo apresenta acurácia aceitável")
                elif accuracy >= 0.6:
                    print("🟠 REGULAR: Modelo apresenta acurácia razoável, considere melhorias")
                else:
                    print("🔴 BAIXO: Modelo apresenta baixa acurácia, necessita ajustes")
                
                print(f"Métrica salva no banco com ID: {resultado.get('metrica_id', 'N/A')}")
            
            print(f"\n✓ Avaliação concluída em: {datetime.now().strftime('%d/%m/%Y às %H:%M:%S')}")
            return 0
            
    except KeyboardInterrupt:
        print("\n✗ Avaliação interrompida pelo usuário")
        return 1
    except Exception as e:
        print(f"\n✗ Erro inesperado: {str(e)}")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == '__main__':
    exit_code = main()
    sys.exit(exit_code)
