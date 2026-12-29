# 📊 BI Comercial & Financeiro | Arquitetura Medallion 100% Python

Solução ponta a ponta de Engenharia de Dados e Business Intelligence construída para transformar planilhas operacionais despadronizadas em um painel executivo interativo com detecção automática de riscos financeiros e churn.

## 🏗️ Arquitetura (Medallion + Analytics as Code)
- **Camada Bronze (`pipeline.py`):** Ingestão de base comercial com inconsistências reais (datas em múltiplos formatos, moeda em texto, duplicatas, custos ausentes, outliers e texto despadronizado).
- **Camada Silver (`pipeline.py`):** Pipeline de saneamento com normalização Unicode, imputação de custos por mediana, **Tabela de Quarentena** para registros rejeitados, cálculo de **Data Quality Score (%)** e **Contratos de Dados (`assert`)**.
- **Camada Gold (`pipeline.py`):** Modelagem dimensional **Star Schema em SQLite** (`fato_vendas`, `dim_cliente`, `dim_produto`, `dim_calendario`) com chaves primárias/estrangeiras e consultas analíticas avançadas (**Curva ABC 80/20**, **Média Móvel 3M**, **Score RFM com `NTILE(5)`** e **Motor de Alertas**).
- **Testes Automatizados (`test_pipeline.py`):** Suíte unitária com `pytest` validando parsers, contratos de integridade e alertas.
- **Aplicação Web (`app.py`):** Dashboard executivo de 4 abas em **Streamlit + Plotly**, com filtros dinâmicos, download de listas acionáveis em CSV e módulo *Self-Service ETL* para upload de novas planilhas.
