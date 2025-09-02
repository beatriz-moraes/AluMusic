#!/usr/bin/env python3
"""
Debug específico para testar o método get_tags() que pode estar causando erro 500
"""
from app import app, db
from models import Comentario

def debug_tags():
    """Testa o método get_tags dos comentários"""
    with app.app_context():
        try:
            print("🔍 Testando método get_tags()...")
            
            comentarios = Comentario.query.all()
            print(f"Total de comentários: {len(comentarios)}")
            
            for i, comentario in enumerate(comentarios, 1):
                print(f"\n📝 Comentário {i}:")
                print(f"   ID: {comentario.id}")
                print(f"   Texto: {comentario.texto[:30]}...")
                print(f"   tags_funcionalidades (raw): {comentario.tags_funcionalidades}")
                
                try:
                    tags = comentario.get_tags()
                    print(f"   Tags: {tags} (tipo: {type(tags)})")
                except Exception as e:
                    print(f"   ❌ Erro ao obter tags: {e}")
                    return False
                    
            print("\n✅ Todos os métodos get_tags() funcionaram!")
            return True
                    
        except Exception as e:
            print(f"❌ Erro geral: {e}")
            import traceback
            traceback.print_exc()
            return False

if __name__ == "__main__":
    resultado = debug_tags()
    if resultado:
        print("🎉 Debug de tags OK!")
    else:
        print("💥 Problema encontrado com tags!")
