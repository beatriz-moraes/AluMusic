#!/usr/bin/env python3
"""
Teste final das rotas do dashboard para confirmar que não há mais erros 500
"""
import requests
import time
import sys

def testar_rotas():
    base_url = "http://localhost:5000"
    
    # Esperar um pouco para a aplicação inicializar
    print("⏳ Aguardando aplicação inicializar...")
    time.sleep(3)
    
    # Rotas para testar
    rotas_dashboard = [
        "/dashboard/",
        "/dashboard/login", 
        "/dashboard/comentarios",
        "/dashboard/exportar",
        "/dashboard/metricas",  
        "/dashboard/historico"
    ]
    
    print(f"🧪 Testando {len(rotas_dashboard)} rotas do dashboard...\n")
    
    sucessos = 0
    falhas = 0
    
    for rota in rotas_dashboard:
        try:
            url = f"{base_url}{rota}"
            response = requests.get(url, allow_redirects=True, timeout=5)
            
            if response.status_code == 500:
                print(f"❌ {rota}: ERRO 500 - {response.text[:100]}...")
                falhas += 1
            elif response.status_code in [200, 302]:
                print(f"✅ {rota}: OK ({response.status_code})")
                sucessos += 1
            else:
                print(f"⚠️  {rota}: Status {response.status_code}")
                sucessos += 1
                
        except requests.ConnectionError:
            print(f"❌ {rota}: Aplicação não está rodando")
            falhas += 1
        except requests.Timeout:
            print(f"⏰ {rota}: Timeout")
            falhas += 1
        except Exception as e:
            print(f"💥 {rota}: Erro - {str(e)}")
            falhas += 1
    
    print(f"\n📊 RESULTADO FINAL:")
    print(f"✅ Sucessos: {sucessos}")
    print(f"❌ Falhas: {falhas}")
    
    if falhas == 0:
        print("\n🎉 PARABÉNS! Todas as rotas do dashboard estão funcionando!")
        print("🚀 Não há mais erros 500 nas rotas do dashboard!")
        return True
    else:
        print(f"\n⚠️  Ainda há {falhas} rota(s) com problemas")
        return False

if __name__ == '__main__':
    sucesso = testar_rotas()
    sys.exit(0 if sucesso else 1)
