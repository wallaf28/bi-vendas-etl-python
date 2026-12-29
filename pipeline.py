import os
import sqlite3
import random
import unicodedata
from datetime import datetime, timedelta
import numpy as np
import pandas as pd

# ==========================================
# FUNÇÕES PURAS DE LIMPEZA (TESTÁVEIS)
# ==========================================
def normalizar_texto(val: str) -> str:
    if pd.isna(val):
        return ''
    s = str(val).strip().lower()
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode('utf-8')
    return ' '.join(s.split())

def limpar_data(val: str) -> pd.Timestamp:
    if pd.isna(val) or str(val).strip() == '':
        return pd.NaT
    val = str(val).strip()
    for fmt in ('%d/%m/%Y', '%Y-%m-%d', '%d-%m-%y', '%d.%m.%Y'):
        try:
            return pd.to_datetime(val, format=fmt)
        except ValueError:
            continue
    return pd.NaT

def limpar_moeda(val) -> float:
    if pd.isna(val):
        return np.nan
    if isinstance(val, (int, float)):
        return float(val)
    s = str(val).replace('R$', '').strip()
    if ',' in s and '.' in s:
        s = s.replace('.', '').replace(',', '.')
    elif ',' in s:
        s = s.replace(',', '.')
    try:
        return float(s)
    except ValueError:
        return np.nan

# ==========================================
# CAMADA BRONZE: GERADOR DE DADOS BRUTOS
# ==========================================
def gerar_dados_bronze(seed: int = 42) -> pd.DataFrame:
    np.random.seed(seed)
    random.seed(seed)

    produtos = [
        ('P001', 'Notebook Pro 15', 'Eletrônicos', 3200.0, 4500.0),
        ('P002', 'Monitor 27 4K', 'Eletrônicos', 1100.0, 1750.0),
        ('P003', 'Teclado Mecânico RGB', 'Periféricos', 180.0, 340.0),
        ('P004', 'Mouse Ergonômico', 'Periféricos', 90.0, 185.0),
        ('P005', 'Cadeira Escritório Mesh', 'Móveis', 650.0, 1150.0),
        ('P006', 'Mesa Gamer 140cm', 'Móveis', 480.0, 890.0),
        ('P007', 'Headset Noise Cancel', 'Áudio', 260.0, 490.0),
        ('P008', 'Webcam Full HD', 'Periféricos', 140.0, 270.0),
        ('P009', 'SSD NVMe 1TB', 'Armazenamento', 290.0, 460.0),
        ('P010', 'Hub USB-C 8 em 1', 'Acessórios', 85.0, 175.0),
    ]

    cat_suja = {
        'Eletrônicos': ['Eletrônicos', 'Eletronicos', 'ELETRÔNICOS ', '  eletronicos'],
        'Periféricos': ['Periféricos', 'Perifericos', 'perifericos ', 'PERIFÉRICOS'],
        'Móveis': ['Móveis', 'Moveis', 'moveis', 'MÓVEIS '],
        'Áudio': ['Áudio', 'Audio', 'audio '],
        'Armazenamento': ['Armazenamento', 'armazenamento', 'ARMAZENAMENTO '],
        'Acessórios': ['Acessórios', 'Acessorios', 'acessorios']
    }

    cidades_sujas = [
        ('São Paulo', 'SP', ['São Paulo', 'Sao Paulo', 'sao paulo ', 'SAO PAULO']),
        ('Goiânia', 'GO', ['Goiânia', 'Goiania', 'goiania ']),
        ('Belo Horizonte', 'MG', ['Belo Horizonte', 'BH', 'belo horizonte ']),
        ('Curitiba', 'PR', ['Curitiba', 'curitiba ', 'CURITIBA']),
        ('Campinas', 'SP', ['Campinas', 'campinas']),
        ('Rio de Janeiro', 'RJ', ['Rio de Janeiro', 'RJ', 'rio de janeiro ']),
    ]

    canais = ['E-commerce', 'WhatsApp', 'Marketplace', 'Representante']
    clientes = [f'C{str(i).zfill(4)}' for i in range(1, 181)]
    nomes_clientes = {c: f'Empresa Cliente {c[1:]}' for c in clientes}
    mapa_cidade_cliente = {c: random.choice(cidades_sujas) for c in clientes}

    inicio = datetime(2026, 1, 1)
    linhas = []

    for i in range(1, 2601):
        dias_offset = random.randint(0, 360)
        data_dt = inicio + timedelta(days=dias_offset)

        if data_dt.month in [11, 12] and random.random() < 0.30:
            dias_offset = random.randint(0, 290)
            data_dt = inicio + timedelta(days=dias_offset)

        cliente_id = random.choice(clientes)
        if cliente_id in clientes[:15] and data_dt > datetime(2026, 9, 25):
            data_dt = data_dt - timedelta(days=110)

        fmt_choice = random.random()
        if fmt_choice < 0.50:
            data_str = data_dt.strftime('%d/%m/%Y')
        elif fmt_choice < 0.75:
            data_str = data_dt.strftime('%Y-%m-%d')
        elif fmt_choice < 0.90:
            data_str = data_dt.strftime('%d-%m-%y')
        elif fmt_choice < 0.96:
            data_str = data_dt.strftime('%d.%m.%Y')
        else:
            data_str = random.choice(['32/13/2026', '', '2029-08-15'])

        cid_real, uf_real, cid_variacoes = mapa_cidade_cliente[cliente_id]
        prod_id, prod_nome, cat_real, custo_base, preco_tabela = random.choice(produtos)

        qtd = random.choice([1, 1, 1, 2, 2, 3, 4, 5])
        r_qtd = random.random()
        if r_qtd < 0.012:
            qtd = -qtd
        elif r_qtd < 0.016:
            qtd = 999

        desconto = random.choice([0, 0, 0.05, 0.10, 0.15])
        if prod_id == 'P009' and data_dt.month >= 9:
            desconto = 0.45

        preco_unit = round(preco_tabela * (1 - desconto), 2)
        if random.random() < 0.006:
            preco_unit = 0.0

        custo_unit = custo_base if random.random() > 0.04 else np.nan

        p_fmt = random.random()
        if p_fmt < 0.45:
            preco_str = f"R$ {preco_unit:,.2f}".replace(',', 'X').replace('.', ',').replace('X', '.')
        elif p_fmt < 0.85:
            preco_str = str(preco_unit)
        else:
            preco_str = f" {preco_unit:.2f} ".replace('.', ',')

        status = random.choices(
            ['Concluído', 'concluido', 'CONCLUÍDO', 'Cancelado', 'Devolvido'],
            weights=[50, 20, 15, 10, 5]
        )[0]

        linhas.append({
            'pedido_id': f'PED-{10000 + i}',
            'data_pedido': data_str,
            'cliente_id': cliente_id,
            'cliente_nome': nomes_clientes[cliente_id] if random.random() > 0.03 else '  ' + nomes_clientes[cliente_id].lower(),
            'cidade': random.choice(cid_variacoes),
            'uf': uf_real if random.random() > 0.05 else uf_real.lower(),
            'canal_venda': random.choice(canais),
            'produto_id': prod_id,
            'produto_nome': prod_nome,
            'categoria': random.choice(cat_suja[cat_real]),
            'quantidade': qtd,
            'preco_tabela': preco_tabela,
            'preco_unitario': preco_str,
            'custo_unitario': custo_unit,
            'status': status
        })

    df_bruto = pd.DataFrame(linhas)
    duplicatas = df_bruto.sample(80, random_state=seed)
    return pd.concat([df_bruto, duplicatas], ignore_index=True)

# ==========================================
# CAMADA SILVER: ETL + QUARENTENA + CONTRATOS
# ==========================================
def executar_etl_silver(df_bruto: pd.DataFrame):
    df = df_bruto.copy()
    total_inicial = len(df)

    df = df.drop_duplicates(subset=['pedido_id'], keep='first').copy()
    duplicatas_removidas = total_inicial - len(df)

    df['data_dt'] = df['data_pedido'].apply(limpar_data)
    df['preco_unitario'] = df['preco_unitario'].apply(limpar_moeda)
    df['preco_tabela'] = pd.to_numeric(df['preco_tabela'], errors='coerce').fillna(df['preco_unitario'])
    df['custo_unitario'] = pd.to_numeric(df['custo_unitario'], errors='coerce')
    df['quantidade'] = pd.to_numeric(df['quantidade'], errors='coerce')

    cond_data_inv = df['data_dt'].isna() | (df['data_dt'] > pd.Timestamp('2026-12-31')) | (df['data_dt'] < pd.Timestamp('2026-01-01'))
    cond_preco_inv = df['preco_unitario'].isna() | (df['preco_unitario'] <= 0)
    cond_outlier = df['quantidade'].isna() | (df['quantidade'].abs() > 100) | (df['quantidade'] == 0)

    df['motivo_rejeicao'] = ''
    df.loc[cond_data_inv, 'motivo_rejeicao'] += 'Data inválida/futura; '
    df.loc[cond_preco_inv, 'motivo_rejeicao'] += 'Preço zerado/nulo; '
    df.loc[cond_outlier, 'motivo_rejeicao'] += 'Outlier de quantidade (>100 ou 0); '

    mask_quarentena = df['motivo_rejeicao'] != ''
    df_quarentena = df[mask_quarentena][['pedido_id', 'data_pedido', 'cliente_id', 'produto_id', 'quantidade', 'preco_unitario', 'motivo_rejeicao']].copy()
    df_quarentena['motivo_rejeicao'] = df_quarentena['motivo_rejeicao'].str.strip('; ')

    df_silver = df[~mask_quarentena].drop(columns=['motivo_rejeicao']).copy()

    qtd_negativas = int((df_silver['quantidade'] < 0).sum())
    df_silver['quantidade'] = df_silver['quantidade'].abs().astype(int)

    custos_nulos_antes = int(df_silver['custo_unitario'].isna().sum())
    df_silver['custo_unitario'] = df_silver.groupby('produto_id')['custo_unitario'].transform(
        lambda x: x.fillna(x.median())
    )
    df_silver['custo_unitario'] = df_silver['custo_unitario'].fillna(df_silver['preco_unitario'] * 0.65)

    mapa_cat = {
        'eletronicos': 'Eletrônicos', 'perifericos': 'Periféricos',
        'moveis': 'Móveis', 'audio': 'Áudio',
        'armazenamento': 'Armazenamento', 'acessorios': 'Acessórios'
    }
    mapa_cid = {
        'sao paulo': 'São Paulo', 'goiania': 'Goiânia',
        'bh': 'Belo Horizonte', 'belo horizonte': 'Belo Horizonte',
        'curitiba': 'Curitiba', 'campinas': 'Campinas',
        'rj': 'Rio de Janeiro', 'rio de janeiro': 'Rio de Janeiro'
    }
    mapa_status = {
        'concluido': 'Concluído', 'cancelado': 'Cancelado', 'devolvido': 'Devolvido'
    }

    df_silver['categoria'] = df_silver['categoria'].apply(normalizar_texto).map(mapa_cat).fillna(df_silver['categoria'].str.strip().str.title())
    df_silver['cidade'] = df_silver['cidade'].apply(normalizar_texto).map(mapa_cid).fillna(df_silver['cidade'].str.strip().str.title())
    df_silver['uf'] = df_silver['uf'].astype(str).str.strip().str.upper()
    df_silver['status'] = df_silver['status'].apply(normalizar_texto).map(mapa_status).fillna('Concluído')
    df_silver['cliente_nome'] = df_silver['cliente_nome'].astype(str).str.strip().str.title()

    df_silver['receita_tabela'] = (df_silver['quantidade'] * df_silver['preco_tabela']).round(2)
    df_silver['receita_bruta'] = (df_silver['quantidade'] * df_silver['preco_unitario']).round(2)
    df_silver['desconto_total'] = (df_silver['receita_tabela'] - df_silver['receita_bruta']).clip(lower=0).round(2)
    df_silver['custo_total'] = (df_silver['quantidade'] * df_silver['custo_unitario']).round(2)
    df_silver['lucro_bruto'] = (df_silver['receita_bruta'] - df_silver['custo_total']).round(2)
    df_silver['margem_pct'] = np.where(df_silver['receita_bruta'] > 0, (df_silver['lucro_bruto'] / df_silver['receita_bruta']).round(4), 0.0)
    df_silver['data_iso'] = df_silver['data_dt'].dt.strftime('%Y-%m-%d')
    df_silver['ano_mes'] = df_silver['data_dt'].dt.strftime('%Y-%m')

    # Contratos de Dados (Data Contracts)
    assert df_silver['pedido_id'].is_unique, "pedido_id duplicado na Silver!"
    assert df_silver['data_dt'].notna().all(), "Datas nulas na Silver!"
    assert (df_silver['preco_unitario'] > 0).all(), "Preço <= 0 na Silver!"
    assert (df_silver['quantidade'] > 0).all(), "Quantidade <= 0 na Silver!"
    assert df_silver['custo_unitario'].notna().all(), "Custo nulo na Silver!"

    total_problemas = duplicatas_removidas + len(df_quarentena) + qtd_negativas + custos_nulos_antes
    dq_score_bruto = round((1 - (total_problemas / max(total_inicial, 1))) * 100, 2)

    auditoria = pd.DataFrame([
        {'Etapa': '1. Entrada Bruta', 'Metrica': 'Registros Recebidos (Bronze)', 'Quantidade': float(total_inicial)},
        {'Etapa': '2. Deduplicação', 'Metrica': 'Duplicatas Removidas', 'Quantidade': float(duplicatas_removidas)},
        {'Etapa': '3. Quarentena', 'Metrica': 'Registros Rejeitados (Data/Preço/Outlier)', 'Quantidade': float(len(df_quarentena))},
        {'Etapa': '4. Autocorreção', 'Metrica': 'Quantidades Negativas Corrigidas', 'Quantidade': float(qtd_negativas)},
        {'Etapa': '4. Autocorreção', 'Metrica': 'Custos Nulos Imputados (Mediana)', 'Quantidade': float(custos_nulos_antes)},
        {'Etapa': '5. Saída Silver', 'Metrica': 'Registros Aprovados (100% Íntegros)', 'Quantidade': float(len(df_silver))},
        {'Etapa': '6. Governança', 'Metrica': 'Data Quality Score Original (%)', 'Quantidade': float(dq_score_bruto)}
    ])

    return df_silver, df_quarentena, auditoria, dq_score_bruto

# ==========================================
# CAMADA GOLD: STAR SCHEMA SQLITE + QUERIES
# ==========================================
def construir_gold_sqlite(df_silver: pd.DataFrame, db_path: str = 'bi_vendas.db'):
    os.makedirs(os.path.dirname(db_path) or '.', exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON;")

    dim_cliente = df_silver[['cliente_id', 'cliente_nome', 'cidade', 'uf']].drop_duplicates(subset=['cliente_id'])
    dim_produto = df_silver[['produto_id', 'produto_nome', 'categoria', 'preco_tabela']].drop_duplicates(subset=['produto_id'])

    datas_range = pd.date_range(start='2026-01-01', end='2026-12-31', freq='D')
    meses_pt = {1:'Jan', 2:'Fev', 3:'Mar', 4:'Abr', 5:'Mai', 6:'Jun', 7:'Jul', 8:'Ago', 9:'Set', 10:'Out', 11:'Nov', 12:'Dez'}
    dias_pt = {0:'Seg', 1:'Ter', 2:'Qua', 3:'Qui', 4:'Sex', 5:'Sáb', 6:'Dom'}

    dim_calendario = pd.DataFrame({
        'data_iso': datas_range.strftime('%Y-%m-%d'),
        'ano': datas_range.year,
        'mes_num': datas_range.month,
        'mes_nome': datas_range.month.map(meses_pt),
        'ano_mes': datas_range.strftime('%Y-%m'),
        'trimestre': 'T' + datas_range.quarter.astype(str),
        'dia_semana': datas_range.weekday.map(dias_pt),
        'eh_fim_de_semana': datas_range.weekday.isin([5, 6]).astype(int)
    })

    fato_vendas = df_silver[[
        'pedido_id', 'data_iso', 'ano_mes', 'cliente_id', 'produto_id',
        'canal_venda', 'status', 'quantidade', 'preco_unitario', 'custo_unitario',
        'receita_tabela', 'receita_bruta', 'desconto_total', 'custo_total', 'lucro_bruto', 'margem_pct'
    ]]

    conn.executescript("""
        DROP TABLE IF EXISTS fato_vendas;
        DROP TABLE IF EXISTS dim_cliente;
        DROP TABLE IF EXISTS dim_produto;
        DROP TABLE IF EXISTS dim_calendario;

        CREATE TABLE dim_cliente (
            cliente_id TEXT PRIMARY KEY,
            cliente_nome TEXT NOT NULL,
            cidade TEXT,
            uf TEXT
        );
        CREATE TABLE dim_produto (
            produto_id TEXT PRIMARY KEY,
            produto_nome TEXT NOT NULL,
            categoria TEXT,
            preco_tabela REAL
        );
        CREATE TABLE dim_calendario (
            data_iso TEXT PRIMARY KEY,
            ano INTEGER,
            mes_num INTEGER,
            mes_nome TEXT,
            ano_mes TEXT,
            trimestre TEXT,
            dia_semana TEXT,
            eh_fim_de_semana INTEGER
        );
        CREATE TABLE fato_vendas (
            pedido_id TEXT PRIMARY KEY,
            data_iso TEXT NOT NULL,
            ano_mes TEXT,
            cliente_id TEXT NOT NULL,
            produto_id TEXT NOT NULL,
            canal_venda TEXT,
            status TEXT,
            quantidade INTEGER,
            preco_unitario REAL,
            custo_unitario REAL,
            receita_tabela REAL,
            receita_bruta REAL,
            desconto_total REAL,
            custo_total REAL,
            lucro_bruto REAL,
            margem_pct REAL,
            FOREIGN KEY (data_iso) REFERENCES dim_calendario(data_iso),
            FOREIGN KEY (cliente_id) REFERENCES dim_cliente(cliente_id),
            FOREIGN KEY (produto_id) REFERENCES dim_produto(produto_id)
        );
        CREATE INDEX idx_fato_data ON fato_vendas(data_iso);
        CREATE INDEX idx_fato_cliente ON fato_vendas(cliente_id);
        CREATE INDEX idx_fato_produto ON fato_vendas(produto_id);
    """)

    dim_cliente.to_sql('dim_cliente', conn, if_exists='append', index=False)
    dim_produto.to_sql('dim_produto', conn, if_exists='append', index=False)
    dim_calendario.to_sql('dim_calendario', conn, if_exists='append', index=False)
    fato_vendas.to_sql('fato_vendas', conn, if_exists='append', index=False)
    conn.close()

def consulting_gold(db_path: str = 'bi_vendas.db') -> dict:
    conn = sqlite3.connect(db_path)

    query_mensal = """
        WITH base AS (
            SELECT
                c.ano_mes, c.trimestre,
                COUNT(DISTINCT CASE WHEN f.status = 'Concluído' THEN f.pedido_id END) AS pedidos_concluidos,
                ROUND(SUM(CASE WHEN f.status = 'Concluído' THEN f.receita_bruta ELSE 0 END), 2) AS faturamento_liquido,
                ROUND(SUM(CASE WHEN f.status != 'Concluído' THEN f.receita_bruta ELSE 0 END), 2) AS valor_cancelado_devolvido,
                ROUND(SUM(CASE WHEN f.status = 'Concluído' THEN f.desconto_total ELSE 0 END), 2) AS desconto_concedido,
                ROUND(SUM(CASE WHEN f.status = 'Concluído' THEN f.lucro_bruto ELSE 0 END), 2) AS lucro_bruto
            FROM fato_vendas f
            JOIN dim_calendario c ON f.data_iso = c.data_iso
            GROUP BY c.ano_mes, c.trimestre
        )
        SELECT
            ano_mes, trimestre, pedidos_concluidos, faturamento_liquido,
            valor_cancelado_devolvido, desconto_concedido, lucro_bruto,
            ROUND(lucro_bruto * 100.0 / NULLIF(faturamento_liquido, 0), 2) AS margem_pct,
            ROUND(AVG(faturamento_liquido) OVER (ORDER BY ano_mes ROWS BETWEEN 2 PRECEDING AND CURRENT ROW), 2) AS media_movel_3m,
            ROUND((faturamento_liquido - LAG(faturamento_liquido) OVER (ORDER BY ano_mes)) * 100.0
                  / NULLIF(LAG(faturamento_liquido) OVER (ORDER BY ano_mes), 0), 2) AS variacao_mom_pct
        FROM base ORDER BY ano_mes;
    """

    query_abc = """
        WITH prod_agg AS (
            SELECT
                p.produto_id, p.produto_nome, p.categoria, p.preco_tabela,
                SUM(f.quantidade) AS unidades_vendidas,
                ROUND(SUM(f.receita_bruta), 2) AS receita_total,
                ROUND(SUM(f.desconto_total), 2) AS desconto_total,
                ROUND(SUM(f.lucro_bruto), 2) AS lucro_total,
                SUM(CASE WHEN f.lucro_bruto < 0 THEN 1 ELSE 0 END) AS vendas_com_prejuizo
            FROM fato_vendas f
            JOIN dim_produto p ON f.produto_id = p.produto_id
            WHERE f.status = 'Concluído'
            GROUP BY p.produto_id, p.produto_nome, p.categoria, p.preco_tabela
        ),
        acumulado AS (
            SELECT *,
                ROUND(lucro_total * 100.0 / NULLIF(receita_total, 0), 2) AS margem_media_pct,
                ROUND(receita_total * 100.0 / SUM(receita_total) OVER (), 2) AS share_receita_pct,
                ROUND(SUM(receita_total) OVER (ORDER BY receita_total DESC ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) * 100.0 / SUM(receita_total) OVER (), 2) AS receita_acumulada_pct
            FROM prod_agg
        )
        SELECT *,
            CASE
                WHEN (receita_acumulada_pct - share_receita_pct) < 80.0 THEN 'Classe A (80%)'
                WHEN (receita_acumulada_pct - share_receita_pct) < 95.0 THEN 'Classe B (15%)'
                ELSE 'Classe C (5%)'
            END AS curva_abc
        FROM acumulado ORDER BY receita_total DESC;
    """

    query_rfm = """
        WITH max_dt AS (SELECT MAX(data_iso) AS ref_data FROM fato_vendas),
        clientes_agg AS (
            SELECT
                f.cliente_id, c.cliente_nome, c.cidade, c.uf,
                CAST(julianday((SELECT ref_data FROM max_dt)) - julianday(MAX(f.data_iso)) AS INTEGER) AS recencia_dias,
                COUNT(DISTINCT f.pedido_id) AS frequencia,
                ROUND(SUM(f.receita_bruta), 2) AS valor_total,
                ROUND(AVG(f.receita_bruta), 2) AS ticket_medio
            FROM fato_vendas f
            JOIN dim_cliente c ON f.cliente_id = c.cliente_id
            WHERE f.status = 'Concluído'
            GROUP BY f.cliente_id, c.cliente_nome, c.cidade, c.uf
        ),
        rfm_scores AS (
            SELECT *,
                NTILE(5) OVER (ORDER BY recencia_dias DESC) AS r_score,
                NTILE(5) OVER (ORDER BY frequencia ASC) AS f_score,
                NTILE(5) OVER (ORDER BY valor_total ASC) AS m_score
            FROM clientes_agg
        )
        SELECT *, (r_score + f_score + m_score) AS rfm_pontuacao,
            CASE
                WHEN valor_total >= 15000 AND recencia_dias > 60 THEN 'ALERTA: VIP em Risco'
                WHEN valor_total >= 15000 AND recencia_dias <= 60 THEN 'VIP Campeão'
                WHEN recencia_dias > 90 THEN 'Inativo / Churn'
                WHEN r_score >= 4 AND f_score >= 4 THEN 'Cliente Fiel'
                ELSE 'Regular'
            END AS segmento_rfm
        FROM rfm_scores ORDER BY valor_total DESC;
    """

    query_canais = """
        SELECT
            canal_venda,
            COUNT(DISTINCT pedido_id) AS total_pedidos,
            COUNT(DISTINCT CASE WHEN status != 'Concluído' THEN pedido_id END) AS pedidos_perdidos,
            ROUND(COUNT(DISTINCT CASE WHEN status != 'Concluído' THEN pedido_id END) * 100.0 / COUNT(DISTINCT pedido_id), 2) AS taxa_cancelamento_pct,
            ROUND(SUM(CASE WHEN status = 'Concluído' THEN receita_bruta ELSE 0 END), 2) AS receita_liquida,
            ROUND(SUM(CASE WHEN status = 'Concluído' THEN lucro_bruto ELSE 0 END), 2) AS lucro_liquido,
            ROUND(SUM(CASE WHEN status = 'Concluído' THEN lucro_bruto ELSE 0 END) * 100.0 / NULLIF(SUM(CASE WHEN status = 'Concluído' THEN receita_bruta ELSE 0 END), 0), 2) AS margem_pct
        FROM fato_vendas GROUP BY canal_venda ORDER BY receita_liquida DESC;
    """

    query_obt = """
        SELECT
            f.pedido_id, f.data_iso, c.ano_mes, c.trimestre, c.mes_nome, c.dia_semana,
            f.canal_venda, f.status,
            cl.cliente_id, cl.cliente_nome, cl.cidade, cl.uf,
            p.produto_id, p.produto_nome, p.categoria,
            f.quantidade, f.preco_unitario, f.custo_unitario,
            f.receita_tabela, f.receita_bruta, f.desconto_total, f.custo_total, f.lucro_bruto
        FROM fato_vendas f
        JOIN dim_calendario c ON f.data_iso = c.data_iso
        JOIN dim_cliente cl ON f.cliente_id = cl.cliente_id
        JOIN dim_produto p ON f.produto_id = p.produto_id;
    """

    df_mensal = pd.read_sql_query(query_mensal, conn)
    df_produtos = pd.read_sql_query(query_abc, conn)
    df_rfm = pd.read_sql_query(query_rfm, conn)
    df_canais = pd.read_sql_query(query_canais, conn)
    df_obt = pd.read_sql_query(query_obt, conn)
    conn.close()

    # Motor de Alertas Executivos
    alertas = []
    for _, r in df_mensal.dropna(subset=['variacao_mom_pct']).iterrows():
        if r['variacao_mom_pct'] <= -15:
            alertas.append({
                'Tipo_Alerta': 'Queda de Faturamento',
                'Severidade': 'Alta',
                'Entidade': r['ano_mes'],
                'Impacto_Financeiro_R$': round(float(r['valor_cancelado_devolvido']), 2),
                'Detalhe': f"Queda de {r['variacao_mom_pct']}% no mês (Cancelamentos: R$ {r['valor_cancelado_devolvido']:,.2f})"
            })

    for _, r in df_produtos.iterrows():
        if r['vendas_com_prejuizo'] > 0:
            alertas.append({
                'Tipo_Alerta': 'Margem Negativa (Prejuízo)',
                'Severidade': 'Crítica',
                'Entidade': r['produto_nome'],
                'Impacto_Financeiro_R$': round(float(r['desconto_total']), 2),
                'Detalhe': f"{int(r['vendas_com_prejuizo'])} pedidos abaixo do custo | Descontos: R$ {r['desconto_total']:,.2f}"
            })

    vips_risco = df_rfm[df_rfm['segmento_rfm'] == 'ALERTA: VIP em Risco']
    if len(vips_risco) > 0:
        receita_risco = float(vips_risco['valor_total'].sum())
        alertas.append({
            'Tipo_Alerta': 'Churn de Clientes VIP',
            'Severidade': 'Alta',
            'Entidade': f'{len(vips_risco)} Clientes VIP',
            'Impacto_Financeiro_R$': round(receita_risco, 2),
            'Detalhe': f"Receita histórica em risco: R$ {receita_risco:,.2f} sem compras há +60 dias"
        })

    df_alertas = pd.DataFrame(alertas)

    return {
        'mensal': df_mensal,
        'produtos': df_produtos,
        'rfm': df_rfm,
        'canais': df_canais,
        'obt': df_obt,
        'alertas': df_alertas
    }

# Alias para manter a compatibilidade com a suite de testes
consultar_gold = consulting_gold
