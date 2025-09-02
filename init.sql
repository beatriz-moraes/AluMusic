-- Configuração inicial do banco PostgreSQL para AluMusic
-- Este arquivo é executado automaticamente na primeira inicialização

-- Configurações de encoding e locale
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;

-- Extensões úteis
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";

-- Função para criar índices de busca textual
CREATE OR REPLACE FUNCTION create_search_indexes() RETURNS void AS $$
BEGIN
    -- Criar índice GIN para busca textual nos comentários
    IF NOT EXISTS (SELECT 1 FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace 
                   WHERE c.relname = 'idx_comentarios_texto_gin' AND n.nspname = 'public') THEN
        CREATE INDEX idx_comentarios_texto_gin ON comentarios USING gin(to_tsvector('portuguese', texto));
    END IF;
    
    -- Índice para busca por artista
    IF NOT EXISTS (SELECT 1 FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace 
                   WHERE c.relname = 'idx_comentarios_artista_gin' AND n.nspname = 'public') THEN
        CREATE INDEX idx_comentarios_artista_gin ON comentarios USING gin(artista gin_trgm_ops);
    END IF;
    
    -- Índice para busca por data
    IF NOT EXISTS (SELECT 1 FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace 
                   WHERE c.relname = 'idx_comentarios_created_at' AND n.nspname = 'public') THEN
        CREATE INDEX idx_comentarios_created_at ON comentarios(created_at);
    END IF;
    
    -- Índice para busca por categoria
    IF NOT EXISTS (SELECT 1 FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace 
                   WHERE c.relname = 'idx_comentarios_categoria' AND n.nspname = 'public') THEN
        CREATE INDEX idx_comentarios_categoria ON comentarios(categoria);
    END IF;
    
    -- Índice para busca por processed
    IF NOT EXISTS (SELECT 1 FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace 
                   WHERE c.relname = 'idx_comentarios_processed' AND n.nspname = 'public') THEN
        CREATE INDEX idx_comentarios_processed ON comentarios(processed);
    END IF;
END;
$$ LANGUAGE plpgsql;

-- Função para otimizar queries de relatórios
CREATE OR REPLACE FUNCTION create_reporting_indexes() RETURNS void AS $$
BEGIN
    -- Índice composto para relatórios semanais
    IF NOT EXISTS (SELECT 1 FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace 
                   WHERE c.relname = 'idx_comentarios_relatorio_semanal' AND n.nspname = 'public') THEN
        CREATE INDEX idx_comentarios_relatorio_semanal ON comentarios(created_at, categoria, processed) 
        WHERE processed = true;
    END IF;
    
    -- Índice para confiança
    IF NOT EXISTS (SELECT 1 FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace 
                   WHERE c.relname = 'idx_comentarios_confianca' AND n.nspname = 'public') THEN
        CREATE INDEX idx_comentarios_confianca ON comentarios(confianca) WHERE confianca IS NOT NULL;
    END IF;
END;
$$ LANGUAGE plpgsql;

-- Função para estatísticas avançadas
CREATE OR REPLACE FUNCTION get_weekly_stats(semana_param text DEFAULT NULL) 
RETURNS TABLE(
    categoria_nome text,
    total_comentarios bigint,
    confianca_media numeric,
    artista_top text,
    artista_count bigint
) AS $$
DECLARE
    data_inicio date;
    data_fim date;
BEGIN
    -- Se semana não especificada, usar semana atual
    IF semana_param IS NULL THEN
        semana_param := to_char(CURRENT_DATE, 'IYYY-IW');
    END IF;
    
    -- Calcular datas da semana
    SELECT 
        (semana_param || '-1')::date AS inicio,
        (semana_param || '-1')::date + interval '6 days' AS fim
    INTO data_inicio, data_fim;
    
    RETURN QUERY
    WITH stats_por_categoria AS (
        SELECT 
            c.categoria,
            COUNT(*) as total,
            AVG(c.confianca) as confianca_avg,
            c.artista,
            COUNT(*) OVER (PARTITION BY c.categoria, c.artista) as artista_mentions
        FROM comentarios c
        WHERE c.created_at >= data_inicio 
          AND c.created_at <= data_fim
          AND c.processed = true
        GROUP BY c.categoria, c.artista
    ),
    top_artista_por_categoria AS (
        SELECT DISTINCT ON (categoria)
            categoria,
            artista,
            artista_mentions,
            total,
            confianca_avg
        FROM stats_por_categoria
        ORDER BY categoria, artista_mentions DESC, total DESC
    )
    SELECT 
        s.categoria::text,
        s.total,
        ROUND(s.confianca_avg, 3),
        COALESCE(s.artista, 'N/A')::text,
        s.artista_mentions
    FROM top_artista_por_categoria s
    ORDER BY s.total DESC;
END;
$$ LANGUAGE plpgsql;

-- View para relatórios de performance
CREATE OR REPLACE VIEW vw_performance_diaria AS
SELECT 
    DATE(created_at) as data,
    COUNT(*) as total_comentarios,
    COUNT(*) FILTER (WHERE processed = true) as comentarios_processados,
    ROUND(
        COUNT(*) FILTER (WHERE processed = true)::numeric / 
        NULLIF(COUNT(*), 0) * 100, 2
    ) as taxa_processamento,
    ROUND(AVG(confianca) FILTER (WHERE confianca IS NOT NULL), 3) as confianca_media,
    COUNT(DISTINCT artista) FILTER (WHERE artista IS NOT NULL) as artistas_unicos
FROM comentarios
WHERE created_at >= CURRENT_DATE - interval '30 days'
GROUP BY DATE(created_at)
ORDER BY data DESC;

-- View para análise de tags
CREATE OR REPLACE VIEW vw_analise_tags AS
WITH tag_extraction AS (
    SELECT 
        id,
        artista,
        categoria,
        created_at,
        jsonb_array_elements(tags_funcionalidades::jsonb) as tag_obj
    FROM comentarios 
    WHERE tags_funcionalidades IS NOT NULL 
      AND tags_funcionalidades != '[]'
      AND processed = true
)
SELECT 
    tag_obj->>'codigo' as tag_codigo,
    tag_obj->>'explicacao' as tag_explicacao,
    COUNT(*) as total_mencoes,
    COUNT(DISTINCT artista) as artistas_unicos,
    MODE() WITHIN GROUP (ORDER BY categoria) as categoria_mais_comum,
    DATE_TRUNC('week', created_at) as semana
FROM tag_extraction
WHERE tag_obj->>'codigo' IS NOT NULL
GROUP BY tag_obj->>'codigo', tag_obj->>'explicacao', DATE_TRUNC('week', created_at)
ORDER BY total_mencoes DESC;

-- Função de limpeza para manutenção
CREATE OR REPLACE FUNCTION cleanup_old_data() RETURNS void AS $$
BEGIN
    -- Remover comentários muito antigos não processados (90+ dias)
    DELETE FROM comentarios 
    WHERE processed = false 
      AND created_at < CURRENT_DATE - interval '90 days';
    
    -- Vacuum nas tabelas principais
    VACUUM ANALYZE comentarios;
    VACUUM ANALYZE resumos_semanais;
    VACUUM ANALYZE metricas_avaliacao;
    
    -- Reindex para manter performance
    REINDEX INDEX CONCURRENTLY idx_comentarios_texto_gin;
    REINDEX INDEX CONCURRENTLY idx_comentarios_created_at;
END;
$$ LANGUAGE plpgsql;

-- Configurações de performance
ALTER SYSTEM SET shared_preload_libraries = 'pg_stat_statements';
ALTER SYSTEM SET log_statement = 'mod';
ALTER SYSTEM SET log_min_duration_statement = 1000;
ALTER SYSTEM SET effective_cache_size = '256MB';
ALTER SYSTEM SET random_page_cost = 1.1;

-- Comentários para documentação
COMMENT ON FUNCTION get_weekly_stats IS 'Retorna estatísticas detalhadas de uma semana específica';
COMMENT ON VIEW vw_performance_diaria IS 'View com métricas de performance diárias dos últimos 30 dias';
COMMENT ON VIEW vw_analise_tags IS 'Análise detalhada das tags funcionais por semana';
COMMENT ON FUNCTION cleanup_old_data IS 'Função de manutenção para limpeza de dados antigos';

-- Executar funções de criação de índices
-- (Serão executadas após a criação das tabelas pelo SQLAlchemy)

-- Inserir dados de exemplo para desenvolvimento (apenas se estiver vazio)
DO $$
BEGIN
    -- Verificar se já existem dados
    IF NOT EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = 'usuarios') THEN
        -- Tabelas ainda não foram criadas pelo SQLAlchemy
        RAISE NOTICE 'Tabelas ainda não criadas. Índices serão criados após inicialização da aplicação.';
    END IF;
END;
$$;
