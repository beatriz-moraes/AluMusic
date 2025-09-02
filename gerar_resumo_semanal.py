#!/usr/bin/env python3
"""
Script para gerar e enviar resumo semanal automaticamente
Uso: python gerar_resumo_semanal.py [semana]

Exemplos:
- python gerar_resumo_semanal.py          # Semana anterior (automático)
- python gerar_resumo_semanal.py 2025-W03 # Semana específica
"""

import os
import sys
import argparse
from datetime import datetime

# Adicionar o diretório raiz ao path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app import app, db
from services.resumo_semanal import GeradorResumoSemanal

def validar_formato_semana(semana_str):
    """Valida se a string está no formato correto YYYY-WXX"""
    if not semana_str:
        return False
    
    try:
        partes = semana_str.split('-W')
        if len(partes) != 2:
            return False
        
        ano = int(partes[0])
        semana = int(partes[1])
        
        # Validações básicas
        if ano < 2020 or ano > 2030:
            return False
        
        if semana < 1 or semana > 53:
            return False
        
        return True
    except (ValueError, IndexError):
        return False

def main():
    """Função principal"""
    parser = argparse.ArgumentParser(
        description='Gerador de Resumo Semanal AluMusic',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Exemplos de uso:
  python gerar_resumo_semanal.py                 # Semana anterior (automático)
  python gerar_resumo_semanal.py 2025-W01        # Semana específica
  python gerar_resumo_semanal.py --dry-run       # Apenas simular (não enviar email)
  python gerar_resumo_semanal.py --list-weeks    # Listar semanas disponíveis

Configuração de Email:
  Configure as seguintes variáveis de ambiente:
  - SMTP_SERVER (padrão: smtp.gmail.com)
  - SMTP_PORT (padrão: 587)
  - SMTP_USERNAME (seu email)
  - SMTP_PASSWORD (senha de app)
  - EMAIL_FROM (email remetente)
  - STAKEHOLDERS_EMAILS (emails separados por vírgula)
        """
    )
    
    parser.add_argument('semana', nargs='?', 
                       help='Semana no formato YYYY-WXX (ex: 2025-W01). Se omitido, usa semana anterior.')
    
    parser.add_argument('--dry-run', action='store_true',
                       help='Apenas gerar resumo, não enviar email')
    
    parser.add_argument('--list-weeks', action='store_true',
                       help='Listar semanas com dados disponíveis')
    
    parser.add_argument('--force', action='store_true',
                       help='Forçar geração mesmo se resumo já existe')
    
    parser.add_argument('--verbose', '-v', action='store_true',
                       help='Modo verboso com mais detalhes')
    
    args = parser.parse_args()
    
    print("=== GERADOR DE RESUMO SEMANAL ALUMUSIC ===")
    print(f"Iniciado em: {datetime.now().strftime('%d/%m/%Y às %H:%M:%S')}")
    print()
    
    try:
        with app.app_context():
            # Verificar conexão com banco
            try:
                db.engine.execute('SELECT 1')
                if args.verbose:
                    print("✓ Conexão com banco de dados estabelecida")
            except Exception as e:
                print(f"✗ Erro na conexão com banco: {str(e)}")
                return 1
            
            gerador = GeradorResumoSemanal()
            
            # Listar semanas disponíveis
            if args.list_weeks:
                from models import ResumoSemanal
                resumos_existentes = ResumoSemanal.query.order_by(ResumoSemanal.semana.desc()).limit(10).all()
                
                print("SEMANAS COM RESUMOS EXISTENTES:")
                if resumos_existentes:
                    for resumo in resumos_existentes:
                        print(f"  - {resumo.semana} (criado em {resumo.created_at.strftime('%d/%m/%Y')})")
                else:
                    print("  Nenhum resumo encontrado")
                
                # Mostrar semanas com dados disponíveis
                from models import Comentario
                from sqlalchemy import func, extract
                
                semanas_com_dados = db.session.query(
                    func.concat(
                        extract('year', Comentario.created_at),
                        '-W',
                        func.lpad(extract('week', Comentario.created_at), 2, '0')
                    ).label('semana'),
                    func.count(Comentario.id).label('total')
                ).filter(
                    Comentario.processed == True
                ).group_by(
                    'semana'
                ).order_by(
                    'semana'
                ).limit(20).all()
                
                print("\nSEMANAS COM DADOS DISPONÍVEIS:")
                if semanas_com_dados:
                    for semana, total in semanas_com_dados:
                        print(f"  - {semana}: {total} comentários")
                else:
                    print("  Nenhum dado encontrado")
                
                return 0
            
            # Validar semana se fornecida
            semana_alvo = args.semana
            if semana_alvo and not validar_formato_semana(semana_alvo):
                print(f"✗ Formato de semana inválido: {semana_alvo}")
                print("Use o formato YYYY-WXX (ex: 2025-W01)")
                return 1
            
            # Verificar se resumo já existe (a menos que --force)
            if semana_alvo and not args.force:
                from models import ResumoSemanal
                resumo_existente = ResumoSemanal.query.filter_by(semana=semana_alvo).first()
                if resumo_existente:
                    print(f"⚠️  Resumo para semana {semana_alvo} já existe")
                    print("Use --force para sobrescrever ou escolha outra semana")
                    return 0
            
            # Configurar modo dry-run
            if args.dry_run:
                print("🧪 MODO DRY-RUN: Resumo será gerado mas email não será enviado")
                gerador.stakeholders = []  # Limpar lista para não enviar
            
            # Verificar configuração de email
            if not args.dry_run:
                if not gerador.smtp_username or not gerador.smtp_password:
                    print("⚠️  Configuração de email não encontrada")
                    print("Defina as variáveis: SMTP_USERNAME, SMTP_PASSWORD")
                    print("Prosseguindo sem envio de email...")
                
                if not gerador.stakeholders:
                    print("⚠️  Nenhum stakeholder configurado (STAKEHOLDERS_EMAILS)")
                    print("Resumo será gerado mas não enviado por email")
            
            # Gerar resumo
            print(f"Gerando resumo semanal{f' para {semana_alvo}' if semana_alvo else ' (semana anterior)'}...")
            print()
            
            resultado = gerador.gerar_e_enviar_resumo_semanal(semana_alvo)
            
            if resultado['sucesso']:
                print("=== RESULTADO ===")
                print(f"✓ Semana processada: {resultado['semana']}")
                print(f"✓ Total de comentários: {resultado['total_comentarios']}")
                
                if resultado['total_comentarios'] > 0:
                    print(f"✓ Resumo salvo no banco (ID: {resultado['resumo_id']})")
                    
                    if resultado['email_enviado']:
                        print(f"✓ Email enviado para {resultado['destinatarios']} destinatários")
                    elif not args.dry_run:
                        print("⚠️  Email não foi enviado (verifique configurações)")
                    
                    if args.verbose:
                        print("\n=== PRÉVIA DO RESUMO ===")
                        print(resultado['resumo_texto'])
                        print("=== FIM DA PRÉVIA ===")
                else:
                    print("ℹ️  Nenhum comentário encontrado para o período")
                
                print(f"\n✓ Processo concluído em: {datetime.now().strftime('%d/%m/%Y às %H:%M:%S')}")
                return 0
            else:
                print("✗ Erro durante o processamento")
                return 1
    
    except KeyboardInterrupt:
        print("\n✗ Processo interrompido pelo usuário")
        return 1
    except Exception as e:
        print(f"\n✗ Erro inesperado: {str(e)}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        return 1

def setup_cron_job():
    """Função auxiliar para configurar cron job"""
    cron_command = f"0 9 * * 1 cd {os.path.dirname(os.path.abspath(__file__))} && python gerar_resumo_semanal.py >> /tmp/alumusic_resumo.log 2>&1"
    
    print("Para executar automaticamente toda segunda-feira às 9h, adicione ao crontab:")
    print(cron_command)
    print("\nComandos:")
    print("crontab -e                    # Editar crontab")
    print("crontab -l                    # Listar jobs ativos")

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == '--setup-cron':
        setup_cron_job()
    else:
        exit_code = main()
        sys.exit(exit_code)
