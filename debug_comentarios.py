#!/usr/bin/env python3
"""
Script para debug do erro na rota de comentários
"""
from app import app, db
from models import Comentario
from sqlalchemy import desc

def debug_comentarios():
    """Testa a query de comentários para identificar o erro"""
    with app.app_context():
        try:
            print("🔍 Testando queries de comentários...")
            
            # Teste 1: Count básico
            total = Comentario.query.count()
            print(f"✅ Total de comentários: {total}")
            
            # Teste 2: Query simples
            comentarios = Comentario.query.limit(5).all()
            print(f"✅ Primeiros 5 comentários: {len(comentarios)}")
            
            # Teste 3: Query com order_by
            comentarios_ordenados = Comentario.query.order_by(desc(Comentario.created_at)).limit(5).all()
            print(f"✅ Comentários ordenados: {len(comentarios_ordenados)}")
            
            # Teste 4: Paginação
            try:
                paginacao = Comentario.query.paginate(
                    page=1,
                    per_page=10,
                    error_out=False
                )
                print(f"✅ Paginação funcionou: {paginacao.total} total, {len(paginacao.items)} items")
                
                # Teste 5: Verificar estrutura dos comentários
                if paginacao.items:
                    primeiro = paginacao.items[0]
                    print(f"✅ Primeiro comentário:")
                    print(f"   ID: {primeiro.id}")
                    print(f"   Texto: {primeiro.texto[:50]}...")
                    print(f"   Categoria: {primeiro.categoria}")
                    print(f"   Created_at: {primeiro.created_at}")
                    
                return paginacao
                
            except Exception as e:
                print(f"❌ Erro na paginação: {e}")
                import traceback
                traceback.print_exc()
                return None
                
        except Exception as e:
            print(f"❌ Erro geral: {e}")
            import traceback
            traceback.print_exc()
            return None

if __name__ == "__main__":
    resultado = debug_comentarios()
    if resultado:
        print("\n🎉 Debug concluído - queries funcionando!")
    else:
        print("\n💥 Debug falhou - há problema nas queries")
