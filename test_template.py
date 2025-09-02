#!/usr/bin/env python3
"""
Teste do template de comentários para identificar o erro 500
"""
from flask import Flask, render_template
from app import app, db
from models import Comentario
from sqlalchemy import desc

def test_template():
    """Testa renderização do template de comentários"""
    with app.app_context():
        try:
            print("🔍 Testando renderização do template...")
            
            # Simular a query da rota original
            query = Comentario.query.order_by(desc(Comentario.created_at))
            comentarios_paginados = query.paginate(
                page=1,
                per_page=25,
                error_out=False
            )
            
            print(f"✅ Query executada: {comentarios_paginados.total} comentários")
            
            # Tentar renderizar o template
            html = render_template('dashboard/comentarios.html',
                                 usuario='admin',
                                 is_admin=True,
                                 comentarios=comentarios_paginados)
            
            print(f"✅ Template renderizado com sucesso! ({len(html)} caracteres)")
            
            # Verificar se tem os elementos básicos
            if '<table' in html:
                print("✅ Tabela encontrada no HTML")
            else:
                print("⚠️  Tabela não encontrada no HTML")
                
            if 'comentários)' in html:
                print("✅ Total de comentários mostrado")
            else:
                print("⚠️  Total de comentários não mostrado")
            
            return True
            
        except Exception as e:
            print(f"❌ Erro ao renderizar template: {e}")
            import traceback
            traceback.print_exc()
            return False

if __name__ == "__main__":
    resultado = test_template()
    if resultado:
        print("🎉 Template renderiza corretamente!")
    else:
        print("💥 Problema no template encontrado!")
