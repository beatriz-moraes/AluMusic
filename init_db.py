#!/usr/bin/env python3
"""
Script para inicializar o banco de dados com dados de teste
"""
from app import app, db
from models import Usuario, Comentario
from datetime import datetime
import sys

def init_database():
    """Inicializa o banco de dados com dados de exemplo"""
    try:
        with app.app_context():
            print("🗃️  Criando tabelas...")
            db.create_all()
            
            # Verificar se já existe usuário admin
            admin = Usuario.query.filter_by(username='admin').first()
            if not admin:
                print("👤 Criando usuário administrador...")
                admin = Usuario(
                    username='admin',
                    email='admin@alumusic.com',
                    is_admin=True
                )
                admin.set_password('admin123')
                db.session.add(admin)
            
            # Verificar se já existe usuário normal
            user = Usuario.query.filter_by(username='user').first()
            if not user:
                print("👤 Criando usuário normal...")
                user = Usuario(
                    username='user',
                    email='user@alumusic.com',
                    is_admin=False
                )
                user.set_password('user123')
                db.session.add(user)
            
            # Criar comentários de exemplo se não existem
            if Comentario.query.count() == 0:
                print("💬 Criando comentários de exemplo...")
                comentarios_exemplo = [
                    {
                        'texto': 'Adorei essa música! A melodia é incrível.',
                        'artista': 'Taylor Swift',
                        'album': '1989',
                        'categoria': 'ELOGIO',
                        'confianca': 0.95
                    },
                    {
                        'texto': 'Essa música está muito repetitiva, esperava mais criatividade.',
                        'artista': 'Dua Lipa',
                        'album': 'Future Nostalgia',
                        'categoria': 'CRITICA',
                        'confianca': 0.87
                    },
                    {
                        'texto': 'Seria legal se vocês adicionassem mais variações no refrão.',
                        'artista': 'The Weeknd',
                        'album': 'After Hours',
                        'categoria': 'SUGESTAO',
                        'confianca': 0.78
                    },
                    {
                        'texto': 'Como posso encontrar mais músicas parecidas com essa?',
                        'artista': 'Billie Eilish',
                        'album': 'Happier Than Ever',
                        'categoria': 'DUVIDA',
                        'confianca': 0.92
                    },
                    {
                        'texto': 'CLIQUE AQUI PARA GANHAR DINHEIRO FÁCIL!!!',
                        'artista': '',
                        'album': '',
                        'categoria': 'SPAM',
                        'confianca': 0.99
                    }
                ]
                
                for dados in comentarios_exemplo:
                    comentario = Comentario(
                        texto=dados['texto'],
                        artista=dados.get('artista'),
                        album=dados.get('album'),
                        categoria=dados.get('categoria'),
                        confianca=dados.get('confianca'),
                        processed=True,
                        created_at=datetime.now(),
                        updated_at=datetime.now()
                    )
                    comentario.set_tags(['exemplo', 'teste'])
                    db.session.add(comentario)
            
            db.session.commit()
            print("\n✅ Banco de dados inicializado com sucesso!")
            print(f"📊 Total de usuários: {Usuario.query.count()}")
            print(f"💬 Total de comentários: {Comentario.query.count()}")
            
            print("\n🔑 Credenciais de acesso:")
            print("   Admin: username=admin, password=admin123")
            print("   User:  username=user,  password=user123")
            
    except Exception as e:
        print(f"❌ Erro ao inicializar banco: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    return True

if __name__ == '__main__':
    success = init_database()
    sys.exit(0 if success else 1)
