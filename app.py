import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from pipeline import (
    gerar_dados_bronze,
    executar_etl_silver,
    construir_gold_sqlite,
    consultar_gold
)

st.set_page_config(
    page_title="BI Comercial & Financeiro",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ==========================================
# ESTILIZAÇÃO CLEAN & EXECUTIVE (LIGHT MODE)
# ==========================================
st.markdown("""
<style>
    .stApp { background-color: #F8FAFC; color: #0F172A; }
    section[data-testid="stSidebar"] {
        background-color: #FFFFFF;
        border-right: 1px solid #E2E8F0;
    }
    .block-container {
        padding-top: 1.5rem;
        padding-bottom: 2.5rem;
        max-width: 1400px;
    }
    /* Estilo dos contêineres com borda viram cards brancos */
    div[data-testid="stVerticalBlockBorderWrapper"] {
        background-color: #FFFFFF;
        border: 1px solid #E2E8F0 !important;
        border-radius: 12px !important;
        box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
        padding: 4px 8px;
    }
    /* Abas mais limpas e corporativas */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
        background-color: #FFFFFF;
        padding: 6px 10px;
        border-radius: 10px;
        border: 1px solid #E2E8F0;
        margin-bottom: 16px;
    }
    .stTabs [data-baseweb="tab"] {
        height: 38px;
        border-radius: 6px;
        padding: 0 16px;
        font-weight: 600;
        color: #64748B;
    }
    .stTabs [aria-selected="true"] {
        background-color: #EFF6FF !important;
        color: #1E3A8A !important;
    }
</style>
""", unsafe_allow_html=True)

def fmt_brl(valor: float) -> str:
    return f"R$ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")

def kpi_card(titulo: str, valor: str, subtitulo: str = "", cor_borda: str = "#1E3A8A", cor_sub: str = "#64748B") -> str:
    return f"""
    <div style="background:#FFFFFF; border:1px solid #E2E8F0; border-top:4px solid {cor_borda};
                border-radius:12px; padding:16px 20px; box-shadow:0 1px 3px rgba(15,23,42,0.04);
                margin-bottom:10px;">
        <div style="font-size:0.75rem; font-weight:700; text-transform:uppercase;
                    letter-spacing:0.06em; color:#64748B; margin-bottom:6px;">{titulo}</div>
        <div style="font-size:1.6rem; font-weight:700; color:#0F172A; line-height:1.2;">{valor}</div>
        <div style="font-size:0.80rem; font-weight:500; color:{cor_sub}; margin-top:6px;">{subtitulo}</div>
    </div>
    """

DB_PATH = "bi_vendas.db"
if 'data_version' not in st.session_state:
    st.session_state['data_version'] = 0

@st.cache_data
def carregar_ambiente(version: int, custom_df_json: str = None):
    if custom_df_json:
        df_bronze = pd.read_json(custom_df_json, orient='split')
    else:
        df_bronze = gerar_dados_bronze()

    df_silver, df_quarentena, df_auditoria, dq_score = executar_etl_silver(df_bronze)
    construir_gold_sqlite(df_silver, DB_PATH)
    gold = consultar_gold(DB_PATH)
    return df_bronze, df_quarentena, df_auditoria, dq_score, gold

# ==========================================
# SIDEBAR: FILTROS & SELF-SERVICE ETL
# ==========================================
with st.sidebar:
    st.markdown("### Filtros de Análise")
    custom_json = st.session_state.get('custom_df_json', None)
    df_bronze, df_quarentena, df_auditoria, dq_score, gold = carregar_ambiente(
        st.session_state['data_version'], custom_json
    )

    df_obt = gold['obt']
    meses_disp = sorted(df_obt['ano_mes'].unique())
    canais_disp = sorted(df_obt['canal_venda'].unique())
    ufs_disp = sorted(df_obt['uf'].unique())

    sel_meses = st.multiselect("Período (Ano-Mês)", meses_disp, default=meses_disp)
    sel_canais = st.multiselect("Canal de Venda", canais_disp, default=canais_disp)
    sel_ufs = st.multiselect("Estado (UF)", ufs_disp, default=ufs_disp)

    st.divider()
    with st.expander("Testar Nova Planilha (ETL)"):
        st.caption("Faça o download da base bruta ou envie um CSV para processar ao vivo.")
        st.download_button(
            "Baixar CSV Bruto Exemplo",
            data=df_bronze.to_csv(index=False).encode('utf-8'),
            file_name="vendas_brutas_exemplo.csv",
            mime="text/csv",
            use_container_width=True
        )
        arquivo_up = st.file_uploader("Enviar CSV para limpar", type=["csv"])
        if arquivo_up is not None:
            df_up = pd.read_csv(arquivo_up, dtype=str)
            st.session_state['custom_df_json'] = df_up.to_json(orient='split')
            st.session_state['data_version'] += 1
            st.rerun()

        if st.button("Restaurar Base Simulada", use_container_width=True):
            st.session_state['custom_df_json'] = None
            st.session_state['data_version'] += 1
            st.rerun()

df_filt = df_obt[
    (df_obt['ano_mes'].isin(sel_meses)) &
    (df_obt['canal_venda'].isin(sel_canais)) &
    (df_obt['uf'].isin(sel_ufs))
].copy()

# ==========================================
# CABEÇALHO EXECUTIVO CLEAN
# ==========================================
st.markdown(f"""
<div style="background:#FFFFFF; border:1px solid #E2E8F0; border-left:6px solid #1E3A8A;
            border-radius:12px; padding:18px 24px; margin-bottom:16px;
            display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:12px;">
    <div>
        <h2 style="margin:0; font-size:1.45rem; font-weight:700; color:#0F172A;">
            Painel Executivo Comercial & Financeiro
        </h2>
        <p style="margin:4px 0 0 0; font-size:0.88rem; color:#64748B;">
            Arquitetura Medallion (Python + SQLite Star Schema) • Saneamento Automatizado & Alertas
        </p>
    </div>
    <div style="background:#EFF6FF; border:1px solid #BFDBFE; color:#1E3A8A;
                padding:8px 14px; border-radius:999px; font-size:0.82rem; font-weight:600;">
        Qualidade da Base Bruta: {dq_score}% &nbsp;|&nbsp; Base Silver: 100% Íntegra
    </div>
</div>
""", unsafe_allow_html=True)

tab1, tab2, tab3, tab4 = st.tabs([
    "Visão Executiva",
    "Produtos & Curva ABC",
    "Clientes & Retenção (RFM)",
    "Governança & Qualidade"
])

# ==========================================
# ABA 1: VISÃO EXECUTIVA
# ==========================================
with tab1:
    if df_filt.empty:
        st.warning("Nenhum registro encontrado para os filtros selecionados.")
    else:
        df_conc = df_filt[df_filt['status'] == 'Concluído']
        rec_liq = float(df_conc['receita_bruta'].sum())
        lucro_liq = float(df_conc['lucro_bruto'].sum())
        margem = (lucro_liq / rec_liq * 100) if rec_liq > 0 else 0.0
        tot_ped = df_filt['pedido_id'].nunique()
        ped_concl = df_conc['pedido_id'].nunique()
        ped_perd = df_filt[df_filt['status'] != 'Concluído']['pedido_id'].nunique()
        tx_canc = (ped_perd / tot_ped * 100) if tot_ped > 0 else 0.0

        c1, c2, c3, c4 = st.columns(4)
        c1.markdown(kpi_card("Faturamento Líquido", fmt_brl(rec_liq), f"{ped_concl:,} pedidos concluídos".replace(",", "."), "#1E3A8A"), unsafe_allow_html=True)
        c2.markdown(kpi_card("Lucro Bruto", fmt_brl(lucro_liq), "Receita líquida menos custos", "#059669", "#059669"), unsafe_allow_html=True)
        c3.markdown(kpi_card("Margem Real", f"{margem:.2f}%".replace(".", ","), "Margem ponderada sobre vendas", "#2563EB"), unsafe_allow_html=True)
        c4.markdown(kpi_card("Cancelamentos / Devol.", f"{tx_canc:.2f}%".replace(".", ","), f"{ped_perd} pedidos perdidos no período", "#DC2626", "#DC2626"), unsafe_allow_html=True)

        col_esq, col_dir = st.columns([1.65, 1])

        with col_esq:
            with st.container(border=True):
                st.markdown("**Evolução Mensal vs. Média Móvel (3 Meses)**")
                st.caption("Comparativo entre faturamento mensal e tendência suavizada")
                df_m = gold['mensal']
                fig_m = go.Figure()
                fig_m.add_trace(go.Bar(
                    x=df_m['ano_mes'], y=df_m['faturamento_liquido'],
                    name='Faturamento Líquido', marker_color='#1E3A8A', marker_cornerradius=4
                ))
                fig_m.add_trace(go.Scatter(
                    x=df_m['ano_mes'], y=df_m['media_movel_3m'],
                    name='Média Móvel 3M', mode='lines+markers',
                    line=dict(color='#D97706', width=3), marker=dict(size=6)
                ))
                fig_m.update_layout(
                    template="plotly_white",
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)",
                    hovermode="x unified",
                    height=340,
                    margin=dict(l=10, r=10, t=10, b=10),
                    legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
                    xaxis=dict(showgrid=False),
                    yaxis=dict(gridcolor="#F1F5F9")
                )
                st.plotly_chart(fig_m, use_container_width=True)

        with col_dir:
            with st.container(border=True):
                st.markdown("**Faturamento por Canal**")
                st.caption("Participação dos canais conforme filtros ativos")
                df_canal_f = df_conc.groupby('canal_venda', as_index=False)['receita_bruta'].sum().sort_values('receita_bruta')
                fig_c = px.bar(
                    df_canal_f, x='receita_bruta', y='canal_venda', orientation='h',
                    text_auto='.2s', color_discrete_sequence=['#2563EB']
                )
                fig_c.update_traces(textposition='inside', cliponaxis=False, marker_cornerradius=4)
                fig_c.update_layout(
                    template="plotly_white",
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)",
                    height=340,
                    margin=dict(l=10, r=35, t=10, b=10),
                    yaxis_title="", xaxis_title="",
                    xaxis=dict(gridcolor="#F1F5F9"),
                    yaxis=dict(showgrid=False)
                )
                st.plotly_chart(fig_c, use_container_width=True)

        with st.container(border=True):
            st.markdown("**Motor de Alertas Executivos (Detecção Automática)**")
            st.caption("Anomalias financeiras e de retenção identificadas automaticamente via SQL")
            df_al = gold['alertas']
            if df_al.empty:
                st.success("Nenhum alerta crítico detectado no período.")
            else:
                df_al_view = df_al.rename(columns={
                    'Tipo_Alerta': 'Tipo de Alerta',
                    'Impacto_Financeiro_R$': 'Impacto (R$)',
                    'Detalhe': 'Diagnóstico'
                })
                def cor_alerta(row):
                    if row['Severidade'] == 'Crítica':
                        return ['background-color: #FEF2F2; color: #991B1B; font-weight: 600'] * len(row)
                    return ['background-color: #FFFBEB; color: #92400E'] * len(row)

                st.dataframe(
                    df_al_view.style.apply(cor_alerta, axis=1).format({'Impacto (R$)': 'R$ {:,.2f}'}),
                    use_container_width=True, hide_index=True
                )

# ==========================================
# ABA 2: PRODUTOS & CURVA ABC
# ==========================================
with tab2:
    df_prod = gold['produtos']
    df_can = gold['canais']

    col_p1, col_p2 = st.columns([1.4, 1])
    with col_p1:
        with st.container(border=True):
            st.markdown("**Curva ABC (Pareto 80/20 de Receita)**")
            st.caption("Produtos agrupados por relevância no faturamento acumulado")
            fig_abc = px.bar(
                df_prod, x='produto_nome', y='receita_total', color='curva_abc',
                color_discrete_map={'Classe A (80%)': '#1E3A8A', 'Classe B (15%)': '#3B82F6', 'Classe C (5%)': '#94A3B8'},
                text_auto='.2s'
            )
            fig_abc.update_traces(textposition='outside', cliponaxis=False, marker_cornerradius=4)
            fig_abc.update_layout(
                template="plotly_white",
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                height=370, xaxis_title="", yaxis_title="Receita (R$)",
                legend_title="",
                legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
                margin=dict(l=10, r=10, t=25, b=10),
                yaxis=dict(gridcolor="#F1F5F9")
            )
            st.plotly_chart(fig_abc, use_container_width=True)

    with col_p2:
        with st.container(border=True):
            st.markdown("**Eficiência por Canal de Venda**")
            st.caption("Rentabilidade e taxa de cancelamento por canal")
            df_can_view = df_can.rename(columns={
                'canal_venda': 'Canal',
                'total_pedidos': 'Pedidos',
                'pedidos_perdidos': 'Perdidos',
                'taxa_cancelamento_pct': 'Cancel. (%)',
                'receita_liquida': 'Receita Líquida',
                'lucro_liquido': 'Lucro Líquido',
                'margem_pct': 'Margem (%)'
            })
            st.dataframe(
                df_can_view[['Canal', 'Pedidos', 'Receita Líquida', 'Margem (%)', 'Cancel. (%)']],
                column_config={
                    "Receita Líquida": st.column_config.NumberColumn(format="R$ %.2f"),
                    "Margem (%)": st.column_config.NumberColumn(format="%.2f%%"),
                    "Cancel. (%)": st.column_config.NumberColumn(format="%.2f%%"),
                },
                use_container_width=True, hide_index=True, height=340
            )

    with st.container(border=True):
        st.markdown("**Raio-X de Rentabilidade & Vazamento por Desconto**")
        st.caption("Linhas destacadas em vermelho indicam produtos vendidos abaixo do custo")
        df_prod_view = df_prod[[
            'produto_nome', 'categoria', 'curva_abc', 'unidades_vendidas',
            'receita_total', 'desconto_total', 'lucro_total', 'margem_media_pct', 'vendas_com_prejuizo'
        ]].rename(columns={
            'produto_nome': 'Produto',
            'categoria': 'Categoria',
            'curva_abc': 'Curva ABC',
            'unidades_vendidas': 'Unidades',
            'receita_total': 'Receita',
            'desconto_total': 'Descontos',
            'lucro_total': 'Lucro',
            'margem_media_pct': 'Margem (%)',
            'vendas_com_prejuizo': 'Pedidos c/ Prejuízo'
        })

        def destacar_prejuizo(row):
            if row['Pedidos c/ Prejuízo'] > 0:
                return ['background-color: #FEF2F2; color: #991B1B; font-weight: 600'] * len(row)
            return [''] * len(row)

        st.dataframe(
            df_prod_view.style.apply(destacar_prejuizo, axis=1).format({
                'Receita': 'R$ {:,.2f}',
                'Descontos': 'R$ {:,.2f}',
                'Lucro': 'R$ {:,.2f}',
                'Margem (%)': '{:.2f}%'
            }),
            use_container_width=True, hide_index=True
        )

# ==========================================
# ABA 3: CLIENTES & RFM
# ==========================================
with tab3:
    df_rfm = gold['rfm']
    vips_risco = df_rfm[df_rfm['segmento_rfm'] == 'ALERTA: VIP em Risco']

    k1, k2, k3 = st.columns(3)
    k1.markdown(kpi_card("Base de Clientes Ativos", f"{len(df_rfm)}", "Clientes com compras concluídas", "#1E3A8A"), unsafe_allow_html=True)
    k2.markdown(kpi_card("Clientes VIP em Risco", f"{len(vips_risco)}", "Sem comprar há mais de 60 dias", "#DC2626", "#DC2626"), unsafe_allow_html=True)
    k3.markdown(kpi_card("Receita Histórica em Risco", fmt_brl(float(vips_risco['valor_total'].sum())), "Potencial de recuperação imediata", "#D97706", "#D97706"), unsafe_allow_html=True)

    c_rfm1, c_rfm2 = st.columns([1, 1.5])
    with c_rfm1:
        with st.container(border=True):
            st.markdown("**Segmentação da Carteira (RFM)**")
            st.caption("Proporção de clientes por perfil de compra")
            df_seg = df_rfm.groupby('segmento_rfm', as_index=False)['cliente_id'].count()
            fig_donut = px.pie(
                df_seg, names='segmento_rfm', values='cliente_id', hole=0.55,
                color='segmento_rfm',
                color_discrete_map={
                    'ALERTA: VIP em Risco': '#DC2626',
                    'VIP Campeão': '#059669',
                    'Cliente Fiel': '#2563EB',
                    'Inativo / Churn': '#64748B',
                    'Regular': '#CBD5E1'
                }
            )
            fig_donut.update_layout(
                template="plotly_white",
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                height=340, margin=dict(l=10, r=10, t=10, b=10),
                legend=dict(orientation="h", yanchor="bottom", y=-0.2, x=0)
            )
            st.plotly_chart(fig_donut, use_container_width=True)

    with c_rfm2:
        with st.container(border=True):
            st.markdown("**Matriz Recência vs. Valor Histórico**")
            st.caption("Clientes no quadrante superior direito exigem contato urgente")
            fig_scat = px.scatter(
                df_rfm, x='recencia_dias', y='valor_total', size='frequencia',
                color='segmento_rfm', hover_name='cliente_nome',
                color_discrete_map={
                    'ALERTA: VIP em Risco': '#DC2626',
                    'VIP Campeão': '#059669',
                    'Cliente Fiel': '#2563EB',
                    'Inativo / Churn': '#64748B',
                    'Regular': '#94A3B8'
                }
            )
            fig_scat.update_layout(
                template="plotly_white",
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                height=340, margin=dict(l=10, r=10, t=10, b=10),
                xaxis_title="Dias desde a última compra", yaxis_title="Valor Total (R$)",
                legend_title="",
                xaxis=dict(gridcolor="#F1F5F9"),
                yaxis=dict(gridcolor="#F1F5F9")
            )
            st.plotly_chart(fig_scat, use_container_width=True)

    with st.container(border=True):
        col_title, col_btn = st.columns([3, 1])
        with col_title:
            st.markdown("**Lista de Ação Comercial: VIPs em Risco de Churn**")
            st.caption("Lista priorizada por valor histórico para abordagem do time comercial")
        with col_btn:
            st.download_button(
                "Baixar Lista VIP (CSV)",
                data=vips_risco.to_csv(index=False).encode('utf-8'),
                file_name="clientes_vip_risco_churn.csv",
                mime="text/csv",
                use_container_width=True
            )

        vips_view = vips_risco[['cliente_nome', 'cidade', 'uf', 'recencia_dias', 'frequencia', 'ticket_medio', 'valor_total']].rename(columns={
            'cliente_nome': 'Cliente',
            'cidade': 'Cidade',
            'uf': 'UF',
            'recencia_dias': 'Dias Inativo',
            'frequencia': 'Pedidos',
            'ticket_medio': 'Ticket Médio',
            'valor_total': 'Valor Histórico'
        })
        st.dataframe(
            vips_view,
            column_config={
                "Ticket Médio": st.column_config.NumberColumn(format="R$ %.2f"),
                "Valor Histórico": st.column_config.NumberColumn(format="R$ %.2f"),
            },
            use_container_width=True, hide_index=True
        )

# ==========================================
# ABA 4: GOVERNANÇA & QUALIDADE (ETL)
# ==========================================
with tab4:
    g1, g2, g3 = st.columns(3)
    aprovados_silver = int(df_auditoria.loc[df_auditoria['Metrica'].str.contains('Aprovados'), 'Quantidade'].iloc[0])
    g1.markdown(kpi_card("Data Quality Score Bruto", f"{dq_score}%", "Integridade da base antes do ETL", "#1E3A8A"), unsafe_allow_html=True)
    g2.markdown(kpi_card("Registros Aprovados (Silver)", f"{aprovados_silver:,}".replace(",", "."), "100% validados por contratos", "#059669", "#059669"), unsafe_allow_html=True)
    g3.markdown(kpi_card("Registros em Quarentena", f"{len(df_quarentena)}", "Isolados para correção operacional", "#DC2626", "#DC2626"), unsafe_allow_html=True)

    col_g1, col_g2 = st.columns([1, 1.4])
    with col_g1:
        with st.container(border=True):
            st.markdown("**Auditoria do Pipeline (ETL)**")
            st.caption("Resumo das transformações e saneamento executados")
            df_aud_view = df_auditoria.rename(columns={'Metrica': 'Métrica de Qualidade'})
            st.dataframe(df_aud_view, use_container_width=True, hide_index=True, height=360)

    with col_g2:
        with st.container(border=True):
            c_q1, c_q2 = st.columns([2, 1])
            with c_q1:
                st.markdown("**Tabela de Quarentena (Erros Graves)**")
                st.caption("Pedidos bloqueados antes de contaminar o BI")
            with c_q2:
                st.download_button(
                    "Baixar Quarentena",
                    data=df_quarentena.to_csv(index=False).encode('utf-8'),
                    file_name="quarentena_erros.csv",
                    mime="text/csv",
                    use_container_width=True
                )

            df_q_view = df_quarentena.rename(columns={
                'pedido_id': 'Pedido',
                'data_pedido': 'Data Original',
                'cliente_id': 'Cliente',
                'produto_id': 'Produto',
                'quantidade': 'Qtd.',
                'preco_unitario': 'Preço Unit.',
                'motivo_rejeicao': 'Motivo da Rejeição'
            })
            st.dataframe(df_q_view, use_container_width=True, hide_index=True, height=310)
