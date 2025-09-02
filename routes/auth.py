from flask import Blueprint, request, jsonify, session
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity
from models import Usuario, db
import re

auth_bp = Blueprint('auth', __name__)

def validar_email(email):
    """Valida formato do email"""
    padrao = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(padrao, email) is not None

def validar_senha(senha):
    """Valida força da senha"""
    if len(senha) < 8:
        return False, "Senha deve ter pelo menos 8 caracteres"
    if not re.search(r'[A-Z]', senha):
        return False, "Senha deve ter pelo menos uma letra maiúscula"
    if not re.search(r'[a-z]', senha):
        return False, "Senha deve ter pelo menos uma letra minúscula"
    if not re.search(r'\d', senha):
        return False, "Senha deve ter pelo menos um número"
    return True, "Senha válida"

@auth_bp.route('/registro', methods=['POST'])
def registro():
    """Registrar novo usuário"""
    try:
        dados = request.get_json()
        
        if not dados:
            return jsonify({'erro': 'Dados JSON requeridos'}), 400
        
        username = dados.get('username', '').strip()
        email = dados.get('email', '').strip().lower()
        password = dados.get('password', '')
        is_admin = dados.get('is_admin', False)
        
        # Validações
        if not username or len(username) < 3:
            return jsonify({'erro': 'Username deve ter pelo menos 3 caracteres'}), 400
        
        if not email or not validar_email(email):
            return jsonify({'erro': 'Email inválido'}), 400
        
        senha_valida, mensagem_senha = validar_senha(password)
        if not senha_valida:
            return jsonify({'erro': mensagem_senha}), 400
        
        # Verificar se usuário já existe
        if Usuario.query.filter_by(username=username).first():
            return jsonify({'erro': 'Username já existe'}), 400
        
        if Usuario.query.filter_by(email=email).first():
            return jsonify({'erro': 'Email já está registrado'}), 400
        
        # Criar usuário
        novo_usuario = Usuario(
            username=username,
            email=email,
            is_admin=is_admin
        )
        novo_usuario.set_password(password)
        
        db.session.add(novo_usuario)
        db.session.commit()
        
        return jsonify({
            'mensagem': 'Usuário registrado com sucesso',
            'usuario': novo_usuario.to_dict()
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'erro': f'Erro interno: {str(e)}'}), 500

@auth_bp.route('/login', methods=['POST'])
def login():
    """Login do usuário"""
    try:
        dados = request.get_json()
        
        if not dados:
            return jsonify({'erro': 'Dados JSON requeridos'}), 400
        
        username = dados.get('username', '').strip()
        password = dados.get('password', '')
        
        if not username or not password:
            return jsonify({'erro': 'Username e senha são obrigatórios'}), 400
        
        # Buscar usuário (por username ou email)
        usuario = Usuario.query.filter(
            (Usuario.username == username) | (Usuario.email == username.lower())
        ).first()
        
        if not usuario or not usuario.check_password(password):
            return jsonify({'erro': 'Credenciais inválidas'}), 401
        
        # Criar token JWT
        access_token = create_access_token(
            identity=str(usuario.id),
            additional_claims={
                'username': usuario.username,
                'email': usuario.email,
                'is_admin': usuario.is_admin
            }
        )
        
        # Salvar na sessão também
        session['user_id'] = usuario.id
        session['username'] = usuario.username
        session['is_admin'] = usuario.is_admin
        
        return jsonify({
            'mensagem': 'Login realizado com sucesso',
            'access_token': access_token,
            'usuario': usuario.to_dict()
        }), 200
        
    except Exception as e:
        return jsonify({'erro': f'Erro interno: {str(e)}'}), 500

@auth_bp.route('/logout', methods=['POST'])
@jwt_required()
def logout():
    """Logout do usuário"""
    try:
        # Limpar sessão
        session.clear()
        
        return jsonify({'mensagem': 'Logout realizado com sucesso'}), 200
        
    except Exception as e:
        return jsonify({'erro': f'Erro interno: {str(e)}'}), 500

@auth_bp.route('/perfil', methods=['GET'])
@jwt_required()
def perfil():
    """Obter perfil do usuário logado"""
    try:
        user_id = get_jwt_identity()
        usuario = Usuario.query.get(user_id)
        
        if not usuario:
            return jsonify({'erro': 'Usuário não encontrado'}), 404
        
        return jsonify({
            'usuario': usuario.to_dict()
        }), 200
        
    except Exception as e:
        return jsonify({'erro': f'Erro interno: {str(e)}'}), 500

@auth_bp.route('/usuarios', methods=['GET'])
@jwt_required()
def listar_usuarios():
    """Listar todos os usuários (somente admins)"""
    try:
        user_id = get_jwt_identity()
        usuario_atual = Usuario.query.get(user_id)
        
        if not usuario_atual or not usuario_atual.is_admin:
            return jsonify({'erro': 'Acesso negado. Apenas administradores.'}), 403
        
        usuarios = Usuario.query.all()
        
        return jsonify({
            'usuarios': [u.to_dict() for u in usuarios]
        }), 200
        
    except Exception as e:
        return jsonify({'erro': f'Erro interno: {str(e)}'}), 500

@auth_bp.route('/usuarios/<int:user_id>/admin', methods=['PATCH'])
@jwt_required()
def alterar_admin(user_id):
    """Alterar status de admin do usuário (somente admins)"""
    try:
        current_user_id = get_jwt_identity()
        usuario_atual = Usuario.query.get(current_user_id)
        
        if not usuario_atual or not usuario_atual.is_admin:
            return jsonify({'erro': 'Acesso negado. Apenas administradores.'}), 403
        
        dados = request.get_json()
        if not dados or 'is_admin' not in dados:
            return jsonify({'erro': 'Campo is_admin é obrigatório'}), 400
        
        usuario = Usuario.query.get(user_id)
        if not usuario:
            return jsonify({'erro': 'Usuário não encontrado'}), 404
        
        usuario.is_admin = bool(dados['is_admin'])
        db.session.commit()
        
        return jsonify({
            'mensagem': 'Status de admin alterado com sucesso',
            'usuario': usuario.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'erro': f'Erro interno: {str(e)}'}), 500
