#!/usr/bin/env python3
"""
Script de exemplo para cadastrar comentários na API
"""
import requests
import json

def fazer_login():
    """Faz login e obtém o token JWT"""
    url_login = "http://localhost:5000/api/auth/login"
    
    dados_login = {
        "username": "admin",
        "password": "admin123"
    }
    
    response = requests.post(url_login, json=dados_login)
    
    if response.status_code == 200:
        token = response.json()['access_token']
        print("✅ Login realizado com sucesso!")
        return token
    else:
        print(f"❌ Erro no login: {response.text}")
        return None

def cadastrar_comentario(token, texto, artista=None, album=None):
    """Cadastra um novo comentário"""
    url_comentarios = "http://localhost:5000/api/comentarios/"
    
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    
    dados_comentario = {
        "texto": texto,
        "artista": artista,
        "album": album
    }
    
    response = requests.post(url_comentarios, headers=headers, json=dados_comentario)
    
    if response.status_code == 201:
        resultado = response.json()
        print(f"✅ Comentário cadastrado com sucesso!")
        print(f"   ID: {resultado['comentario']['id']}")
        print(f"   Categoria: {resultado['comentario']['categoria']}")
        print(f"   Confiança: {resultado['comentario']['confianca']:.2f}")
        return resultado
    else:
        print(f"❌ Erro ao cadastrar: {response.text}")
        return None

def cadastrar_varios_comentarios():
    """Cadastra vários comentários de exemplo"""
    
    # 1. Fazer login
    token = fazer_login()
    if not token:
        return
    
    # 2. Lista de comentários para cadastrar
    comentarios_exemplo = [
        {
            "texto": "Essa música nova do Bruno Mars está incrível! A batida é viciante.",
            "artista": "Bruno Mars",
            "album": "24K Magic"
        },
        {
            "texto": "Não gostei da nova música da Taylor Swift, achei muito repetitiva.",
            "artista": "Taylor Swift", 
            "album": "Midnights"
        },
        {
            "texto": "Vocês poderiam fazer mais colaborações entre artistas brasileiros?",
            "artista": "Anitta",
            "album": "Versions of Me"
        },
        {
            "texto": "Como faço para encontrar mais músicas como essa?",
            "artista": "The Weeknd",
            "album": "Dawn FM"
        },
        {
            "texto": "CLIQUE AQUI para ganhar dinheiro fácil com música!!!",
            "artista": "exemplo",
            "album": "exemplo"
        }
    ]
    
    print(f"\n🎵 Cadastrando {len(comentarios_exemplo)} comentários...\n")
    
    # 3. Cadastrar cada comentário
    for i, comentario in enumerate(comentarios_exemplo, 1):
        print(f"📝 Comentário {i}/5:")
        print(f"   Texto: {comentario['texto'][:50]}...")
        
        resultado = cadastrar_comentario(
            token=token,
            texto=comentario['texto'],
            artista=comentario['artista'] if comentario['artista'] else None,
            album=comentario['album'] if comentario['album'] else None
        )
        
        print()  # Linha em branco
    
    print("🎉 Cadastro concluído! Acesse http://localhost:5000/dashboard/comentarios para ver os resultados.")

if __name__ == "__main__":
    cadastrar_varios_comentarios()
