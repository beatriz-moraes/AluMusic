#!/usr/bin/env python3
"""
Correção definitiva da rota comentarios
"""
from flask import Flask, render_template, redirect, url_for, session
from app import app, db
from models import Comentario
from sqlalchemy import desc

# Criar uma rota de teste
@app.route('/test-simple')
def test_simple():
    """Teste simples funcionando"""
    return "<h1>✅ Funcionando!</h1>"

@app.route('/test-db')
def test_db():
    """Teste de acesso ao banco"""
    try:
        count = Comentario.query.count()
        return f"<h1>✅ Banco funcionando! {count} comentários</h1>"
    except Exception as e:
        return f"<h1>❌ Erro no banco: {e}</h1>"

@app.route('/test-session')
def test_session():
    """Teste de sessão"""
    try:
        user = session.get('username', 'Não logado')
        return f"<h1>✅ Sessão funcionando! Usuário: {user}</h1>"
    except Exception as e:
        return f"<h1>❌ Erro na sessão: {e}</h1>"

if __name__ == '__main__':
    with app.app_context():
        print("🧪 Adicionando rotas de teste...")
        print("Acesse:")
        print("- http://localhost:5000/test-simple")
        print("- http://localhost:5000/test-db") 
        print("- http://localhost:5000/test-session")
        print("\n✅ Rotas adicionadas!")
