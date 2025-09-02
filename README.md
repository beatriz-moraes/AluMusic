# 🎵 AluMusic - Sistema Inteligente de Análise de Feedbacks Musicais

Sistema completo para classificação automática e análise de comentários sobre artistas, álbuns, clipes e shows, utilizando inteligência artificial e processamento de linguagem natural.

## 📋 Funcionalidades Principais

### 🤖 Classificação Automática de Comentários

- **Categorização**: ELOGIO, CRÍTICA, SUGESTÃO, DÚVIDA, SPAM
- **Tags funcionais**: Extração automática de aspectos específicos
- **Processamento em lote**: Até 100 comentários simultâneos
- **Alta confiança**: Sistema de confiança para cada classificação

### 📊 Relatório Público em Tempo Real

- **5 gráficos obrigatórios** atualizados a cada 60s
- **Acesso público** sem necessidade de login
- **Múltiplos formatos**: HTML interativo e JSON
- **Cache inteligente** para alta performance

### 🔐 Dashboard Privado

- **Interface completa** para equipe de curadoria
- **Busca avançada** com múltiplos filtros
- **Exportação de dados** em CSV e JSON
- **Histórico completo** de classificações

### 📈 Sistema de Avaliação

- **Métricas de qualidade** do modelo (precision, recall, F1-score)
- **Matriz de confusão** detalhada
- **Evals automáticos** com dataset de teste
- **Relatórios de performance** por categoria

### 📧 Resumos Semanais Automatizados

- **Geração automática** com LLM
- **Envio por email** para stakeholders
- **Análise de tendências** e insights
- **Armazenamento histórico** no banco

### 💬 Sistema de Insights Q&A

- **Perguntas em linguagem natural** sobre as últimas 8 semanas
- **Respostas inteligentes** baseadas em dados reais
- **Fontes transparentes** com referência às semanas
- **Histórico de consultas** por usuário

## 🏗️ Arquitetura

```
AluMusic/
├── app.py                     # Aplicação Flask principal
├── models.py                  # Modelos SQLAlchemy
├── conftest.py               # Configuração de testes
├── avaliar_modelo.py         # Script de avaliação do modelo
├── gerar_resumo_semanal.py   # Script de resumo semanal
├── requirements.txt          # Dependências Python
├── Dockerfile               # Configuração Docker
├── docker-compose.yml       # Orquestração de containers
├── nginx.conf               # Configuração Nginx
├── env.example              # Variáveis de ambiente exemplo
├── services/                # Serviços de negócio
│   ├── classificador.py     # Classificação com LLM
│   ├── avaliador.py         # Sistema de evals
│   └── resumo_semanal.py    # Geração de resumos
├── routes/                  # Endpoints da API
│   ├── auth.py              # Autenticação
│   ├── comentarios.py       # Gestão de comentários
│   ├── relatorio.py         # Relatórios públicos
│   ├── dashboard.py         # Dashboard privado
│   └── insights.py          # Sistema Q&A
├── templates/               # Templates HTML
│   ├── base.html            # Template base
│   ├── index.html           # Página inicial
│   ├── relatorio_semana.html # Relatório público
│   └── dashboard/           # Templates do dashboard
└── tests/                   # Testes automatizados
    ├── test_models.py       # Testes dos modelos
    ├── test_api_auth.py     # Testes de autenticação
    ├── test_api_comentarios.py # Testes da API principal
    └── test_relatorio.py    # Testes dos relatórios
```

## 🚀 Instalação e Configuração

### Pré-requisitos

- Python 3.10+
- Docker e Docker Compose
- PostgreSQL 15+
- OpenAI API Key

### 1. Clone do Repositório

```bash
git clone <repository-url>
cd bia
```

### 2. Configuração de Ambiente

```bash
# Copiar arquivo de configuração
cp env.example .env

# Editar configurações obrigatórias
nano .env
```

**Variáveis obrigatórias:**

```env
OPENAI_API_KEY=sk-sua-chave-da-openai-aqui
SECRET_KEY=sua-chave-secreta-super-segura-aqui
JWT_SECRET_KEY=sua-jwt-chave-secreta-aqui
```

### 3. Execução com Docker (Recomendado)

```bash
# Subir todos os serviços
docker-compose up -d

# Verificar status
docker-compose ps

# Logs da aplicação
docker-compose logs -f app
```

### 4. Execução Local (Desenvolvimento)

```bash
# Instalar dependências
pip install -r requirements.txt

# Configurar banco PostgreSQL local
createdb alumusic

# Executar aplicação
python app.py
```

## 📡 API Endpoints

### Autenticação

- `POST /api/auth/registro` - Registrar usuário
- `POST /api/auth/login` - Login (retorna JWT)
- `GET /api/auth/perfil` - Perfil do usuário logado
- `POST /api/auth/logout` - Logout

### Comentários (Autenticado)

- `POST /api/comentarios/` - Processar comentários (individual/lote)
- `GET /api/comentarios/` - Listar com filtros e paginação
- `GET /api/comentarios/{id}` - Obter comentário específico
- `GET /api/comentarios/buscar` - Busca por texto
- `GET /api/comentarios/estatisticas` - Estatísticas gerais

### Relatórios Públicos

- `GET /relatorio/semana` - Relatório semanal (HTML/JSON)
- `GET /relatorio/metricas` - Métricas do sistema

### Dashboard (Autenticado)

- `GET /dashboard/` - Interface principal
- `GET /dashboard/api/comentarios` - API do dashboard
- `GET /dashboard/api/historico` - Histórico de classificações
- `GET /dashboard/exportar` - Exportação de dados

### Insights Q&A (Autenticado)

- `POST /insights/perguntar` - Fazer pergunta para IA
- `GET /insights/historico` - Histórico de consultas
- `GET /insights/exemplos` - Exemplos de perguntas

## 🔧 Comandos Úteis

### Avaliação do Modelo

```bash
# Executar avaliação completa
python avaliar_modelo.py

# Com detalhes verbosos
python avaliar_modelo.py --verbose
```

### Resumo Semanal

```bash
# Gerar resumo da semana anterior
python gerar_resumo_semanal.py

# Semana específica
python gerar_resumo_semanal.py 2025-W01

# Apenas testar (sem enviar email)
python gerar_resumo_semanal.py --dry-run

# Listar semanas disponíveis
python gerar_resumo_semanal.py --list-weeks
```

### Testes

```bash
# Executar todos os testes
pytest

# Com cobertura
pytest --cov=. --cov-report=html

# Testes específicos
pytest tests/test_models.py -v
```

## 📊 Exemplos de Uso da API
```bash
# Executar script dentro do attach shell apara popular o banco dentro do container
python exemplo_cadastro.py
```
### 1. Login e Obtenção de Token

```bash
curl -X POST http://localhost:5000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "username": "admin",
    "password": "admin123"
  }'
```

### 2. Processar Comentário Individual

```bash
curl -X POST http://localhost:5000/api/comentarios/ \
  -H "Authorization: Bearer SEU_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "id": "comentario-123",
    "texto": "Música incrível, amei demais!",
    "artista": "Artista Exemplo"
  }'
```

### 3. Processar Lote de Comentários

```bash
curl -X POST http://localhost:5000/api/comentarios/ \
  -H "Authorization: Bearer SEU_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "comentarios": [
      {
        "id": "c1",
        "texto": "Música incrível!",
        "artista": "Artista A"
      },
      {
        "id": "c2",
        "texto": "Não gostei nada",
        "artista": "Artista B"
      }
    ]
  }'
```

### 4. Obter Relatório Público

```bash
# HTML
curl http://localhost:5000/relatorio/semana

# JSON
curl http://localhost:5000/relatorio/semana?formato=json
```

### 5. Fazer Pergunta para IA

```bash
curl -X POST http://localhost:5000/insights/perguntar \
  -H "Authorization: Bearer SEU_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "pergunta": "Quais foram as principais tendências nas últimas semanas?"
  }'
```

## 📈 Métricas e Monitoramento

### Métricas do Modelo

- **Accuracy**: Precisão geral das classificações
- **Precision/Recall**: Por categoria de comentário
- **F1-Score**: Harmonia entre precisão e recall
- **Matriz de Confusão**: Análise detalhada de erros
- **Confiança Média**: Nível de certeza das classificações

### Métricas do Sistema

- Total de comentários processados
- Taxa de processamento (comentários/hora)
- Comentários por categoria
- Top artistas mais mencionados
- Performance do cache de relatórios

### Dashboard de Monitoramento

Acesse `http://localhost:5000/dashboard/metricas` (admin apenas) para:

- Visualizar métricas em tempo real
- Histórico de performance do modelo
- Alertas de qualidade
- Estatísticas de uso

## 🔐 Segurança

### Autenticação

- **JWT tokens** com expiração de 24h
- **Senhas hasheadas** com bcrypt
- **Validação de entrada** em todos os endpoints
- **Rate limiting** via Nginx

### Autorização

- **Dois níveis**: usuários normais e administradores
- **Acesso baseado em roles** para funcionalidades sensíveis
- **Endpoints públicos** apenas para relatórios
- **Validação de permissões** em todas as rotas privadas

### Proteções

- **CORS configurado** para domínios específicos
- **Headers de segurança** via Nginx
- **Sanitização de dados** de entrada
- **Logs de auditoria** para ações sensíveis

## 🌟 Funcionalidades Avançadas

### Cache Inteligente

- **Cache de 60s** para relatórios públicos
- **Invalidação automática** quando necessário
- **Compressão gzip** para respostas grandes
- **Headers de cache** otimizados

### Processamento Paralelo

- **Celery workers** para tarefas em background
- **Classificação paralela** de lotes grandes
- **Queue system** para alta disponibilidade
- **Monitoramento de tasks** via Redis

### Escalabilidade

- **Arquitetura containerizada** com Docker
- **Load balancing** via Nginx
- **Database pooling** para alta concorrência
- **Horizontal scaling** suportado

### Observabilidade

- **Logs estruturados** em JSON
- **Métricas de aplicação** expostas
- **Health checks** em todos os serviços
- **Alertas automáticos** via webhooks

## 🔧 Configurações Avançadas

### Email (Resumos Semanais)

```env
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=seu-email@gmail.com
SMTP_PASSWORD=sua-senha-de-app
STAKEHOLDERS_EMAILS=gestor1@empresa.com,gestor2@empresa.com
```

### Automação (Cron Job)

```bash
# Executar todo domingo à meia-noite
0 0 * * 0 cd /path/to/alumusic && python gerar_resumo_semanal.py

# Avaliação do modelo toda segunda às 6h
0 6 * * 1 cd /path/to/alumusic && python avaliar_modelo.py
```

### Rate Limiting

```env
RATE_LIMIT_ENABLED=true
RATE_LIMIT_PER_MINUTE=60
```

### Cache Customizado

```env
CACHE_TTL_SECONDS=60
ENABLE_CACHE=true
REDIS_URL=redis://localhost:6379/0
```

## 🐛 Troubleshooting

### Problemas Comuns

**1. Erro de OpenAI API**

```
Erro: Unauthorized (401)
Solução: Verifique se OPENAI_API_KEY está correta
```

**2. Banco de Dados não Conecta**

```
Erro: could not connect to server
Solução: Verifique se PostgreSQL está rodando e DATABASE_URL está correta
```

**3. Email não Envia**

```
Erro: Authentication failed
Solução: Use senha de aplicativo, não a senha normal do Gmail
```

**4. Classificação com Baixa Confiança**

```
Problema: Modelo retorna confiança < 0.6 consistentemente
Solução: Execute python avaliar_modelo.py e revise o dataset de treino
```

### Debug Mode

```bash
# Executar em modo debug
FLASK_ENV=development python app.py

# Logs verbosos
LOG_LEVEL=DEBUG docker-compose up
```

## 📚 Documentação Adicional

### Arquivos de Configuração

- `env.example` - Template de variáveis de ambiente
- `docker-compose.yml` - Configuração de containers
- `nginx.conf` - Proxy reverso e load balancing
- `requirements.txt` - Dependências Python

### Scripts Utilitários

- `avaliar_modelo.py` - Avaliação de qualidade do modelo
- `gerar_resumo_semanal.py` - Automação de resumos
- `docker-entrypoint.sh` - Inicialização do container

### Testes

- `tests/test_*.py` - Suíte completa de testes
- `conftest.py` - Fixtures e configuração de testes

## 🤝 Contribuição

1. Fork do projeto
2. Criar branch para feature (`git checkout -b feature/nova-funcionalidade`)
3. Commit das mudanças (`git commit -m 'Adiciona nova funcionalidade'`)
4. Push para branch (`git push origin feature/nova-funcionalidade`)
5. Abrir Pull Request

## 📄 Licença

Este projeto foi desenvolvido como sistema proprietário para análise de feedbacks musicais.

## 📞 Suporte

Para suporte técnico ou dúvidas sobre implementação:

- 📧 Email: suporte@alumusic.com
- 📝 Issues: GitHub Issues
- 💬 Chat: @alumusic

---

**AluMusic** - Transformando feedbacks musicais em insights valiosos com inteligência artificial. 🎵✨
