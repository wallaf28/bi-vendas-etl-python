import pytest
import pandas as pd
import numpy as np
from projeto_bi_python.pipeline import (
    normalizar_texto,
    limpar_data,
    limpar_moeda,
    executar_etl_silver,
    construir_gold_sqlite,
    consultar_gold
)

def test_limpar_moeda_formatos():
    assert limpar_moeda("R$ 1.250,50") == 1250.50
    assert limpar_moeda(" 460,00 ") == 460.00
    assert limpar_moeda("3200.0") == 3200.00
    assert np.isnan(limpar_moeda("invalido"))

def test_limpar_data_formatos():
    assert limpar_data("25/03/2026") == pd.Timestamp("2026-03-25")
    assert limpar_data("2026-03-25") == pd.Timestamp("2026-03-25")
    assert limpar_data("25-03-26") == pd.Timestamp("2026-03-25")
    assert limpar_data("25.03.2026") == pd.Timestamp("2026-03-25")
    assert pd.isna(limpar_data("32/13/2026 "))
    assert pd.isna(limpar_data(""))

def test_normalizar_texto():
    assert normalizar_texto("  ELETRÔNICOS ") == "eletronicos"
    assert normalizar_texto("São   Paulo") == "sao paulo"

def test_etl_silver_quarentena_e_contratos():
    df_mini = pd.DataFrame([
        {
            'pedido_id': 'PED-1', 'data_pedido': '15/05/2026', 'cliente_id': 'C0001',
            'cliente_nome': ' empresa a', 'cidade': 'BH', 'uf': 'mg', 'canal_venda': 'E-commerce',
            'produto_id': 'P001', 'produto_nome': 'Notebook', 'categoria': 'eletronicos ',
            'quantidade': -2, 'preco_tabela': 1000.0, 'preco_unitario': 'R$ 900,00',
            'custo_unitario': np.nan, 'status': 'concluido'
        },
        {
            'pedido_id': 'PED-1', 'data_pedido': '15/05/2026', 'cliente_id': 'C0001',
            'cliente_nome': 'empresa a', 'cidade': 'BH', 'uf': 'mg', 'canal_venda': 'E-commerce',
            'produto_id': 'P001', 'produto_nome': 'Notebook', 'categoria': 'eletronicos',
            'quantidade': 2, 'preco_tabela': 1000.0, 'preco_unitario': '900.00',
            'custo_unitario': 600.0, 'status': 'concluido'
        },
        {
            'pedido_id': 'PED-2', 'data_pedido': '32/13/2026', 'cliente_id': 'C0002',
            'cliente_nome': 'Empresa B', 'cidade': 'Curitiba', 'uf': 'PR', 'canal_venda': 'WhatsApp',
            'produto_id': 'P001', 'produto_nome': 'Notebook', 'categoria': 'Eletrônicos',
            'quantidade': 999, 'preco_tabela': 1000.0, 'preco_unitario': '0.00',
            'custo_unitario': 600.0, 'status': 'Concluído'
        }
    ])

    df_silver, df_quarentena, auditoria, dq_score = executar_etl_silver(df_mini)

    assert len(df_silver) == 1
    assert len(df_quarentena) == 1
    assert df_silver.iloc[0]['quantidade'] == 2
    assert df_silver.iloc[0]['cidade'] == 'Belo Horizonte'
    assert df_silver.iloc[0]['categoria'] == 'Eletrônicos'
    assert df_silver.iloc[0]['receita_bruta'] == 1800.00
    assert -100 <= dq_score <= 100

def test_gold_sqlite_e_alertas(tmp_path):
    df_mini = pd.DataFrame([
        {
            'pedido_id': 'PED-10', 'data_pedido': '10/09/2026', 'cliente_id': 'C0001',
            'cliente_nome': 'Empresa VIP', 'cidade': 'São Paulo', 'uf': 'SP', 'canal_venda': 'E-commerce',
            'produto_id': 'P009', 'produto_nome': 'SSD NVMe 1TB', 'categoria': 'Armazenamento',
            'quantidade': 1, 'preco_tabela': 460.0, 'preco_unitario': '253.00',
            'custo_unitario': 290.0, 'status': 'Concluído'
        }
    ])
    df_silver, _, _, _ = executar_etl_silver(df_mini)
    db_file = str(tmp_path / "test_bi.db")
    construir_gold_sqlite(df_silver, db_file)
    dados = consultar_gold(db_file)

    assert len(dados['produtos']) == 1
    assert dados['produtos'].iloc[0]['vendas_com_prejuizo'] == 1
    assert 'Margem Negativa (Prejuízo)' in dados['alertas']['Tipo_Alerta'].values
