import streamlit as st
import sdmx
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

st.set_page_config(page_title="IMF Financial Dashboard", layout="wide", page_icon="📈", initial_sidebar_state="expanded")

# Custom CSS for styling
st.markdown("""
<style>
    .reportview-container {
        background: #0E1117;
    }
    div[data-testid="stMetricValue"] {
        font-size: 28px;
        color: #f7f7f7;
    }
    div[data-testid="stMetricLabel"] {
        font-size: 14px;
        color: #A0AEC0;
    }
    /* Add a nice glow to charts */
    .js-plotly-plot {
        filter: drop-shadow(0px 4px 10px rgba(0, 0, 0, 0.4));
    }
    /* Remove padding at top */
    .block-container {
        padding-top: 2rem;
    }
</style>
""", unsafe_allow_html=True)

st.title("🌐 Khảo sát Kinh tế Vĩ mô - IMF Web Dashboard")
st.markdown("Dashboard tổng hợp phân tích dữ liệu kinh tế vĩ mô từ dữ liệu IMF (Quỹ Tiền tệ Quốc tế). Ứng dụng này sử dụng thư viện `sdmx1` để lấy dữ liệu trực tiếp từ API của IMF.")

# Sidebar info
with st.sidebar:
    st.header("Thông tin")
    st.info("Ứng dụng này được tạo để trực quan hóa dữ liệu từ báo cáo tài chính dự theo notebook: `IMF_DATA_ha.ipynb`. Sử dụng Plotly để phân tích đồ thị tương tác.")
    st.caption("Trạng thái: Máy chủ hoạt động bình thường ✅")

# Fetch data
@st.cache_data(ttl=3600*24, show_spinner=False)
def get_gdp_data():
    client = sdmx.Client('IMF_DATA')
    msg = client.data('WEO', key='VNM.NGDPD.A', params={'startPeriod': 2010, 'endPeriod': 2028})
    df = sdmx.to_pandas(msg)
    df.index = df.index.get_level_values('TIME_PERIOD')
    df.name = 'GDP (USD)'
    return pd.DataFrame(df).reset_index()

@st.cache_data(ttl=3600*24, show_spinner=False)
def get_gov_debt_data():
    client = sdmx.Client('IMF_DATA')
    msg = client.data('FM', key='VNM.G63G_S13_POGDP_PT.A', params={'startPeriod': 2017, 'endPeriod': 2026})
    df = sdmx.to_pandas(msg)
    df.index = df.index.get_level_values('TIME_PERIOD')
    df.name = 'Gov Debt (% GDP)'
    return pd.DataFrame(df).reset_index()

@st.cache_data(ttl=3600*24, show_spinner=False)
def get_us_ppi_data():
    client = sdmx.Client('IMF_DATA')
    try:
        msg = client.data('PPI', key='USA.PPI.YOY_PCH_PT.Q', params={'startPeriod': 2010, 'endPeriod': 2028})
        df = sdmx.to_pandas(msg)
        df.index = df.index.get_level_values('TIME_PERIOD')
        df.name = 'US PPI (YoY %)'
        df_new = pd.DataFrame(df).reset_index()
        df_new['TIME_PERIOD'] = df_new['TIME_PERIOD'].astype(str)
    except:
        # Fallback empty dataframe if PPI fails
        df_new = pd.DataFrame({'TIME_PERIOD': [], 'US PPI (YoY %)': []})
    return df_new

@st.cache_data(ttl=3600*24, show_spinner=False)
def get_bop_data():
    client = sdmx.Client('IMF_DATA')
    df_full = pd.DataFrame()
    for key in ['VNM.A_T.R_F.USD.A', 'VNM.A_T.R_FR2.USD.A']:
        try:
            msg = client.data('BOP', key=key, params={'startPeriod': 2010, 'endPeriod': 2028})
            df = sdmx.to_pandas(msg)
            df.index = df.index.get_level_values("TIME_PERIOD")
            df_full = pd.concat([df_full, df], axis=1)
        except:
            pass
    
    if len(df_full.columns) == 2:
        df_full.columns = ['Reserve Assets (R_F)', 'Foreign Exchange (R_FR2)']
    elif len(df_full.columns) == 1:
        df_full.columns = ['Reserve Assets (R_F)']
        
    return df_full.reset_index()

# Load all data with spinners
with st.spinner("Đang tải dữ liệu GDP từ IMF..."):
    df_gdp = get_gdp_data()
with st.spinner("Đang tải dữ liệu Nợ công từ IMF..."):
    df_debt = get_gov_debt_data()
with st.spinner("Đang tải dữ liệu Chỉ số PPI từ IMF..."):
    df_ppi = get_us_ppi_data()
with st.spinner("Đang tải dữ liệu Cán cân Thanh toán (BOP) từ IMF..."):
    df_bop = get_bop_data()

# Latest Metrics
st.markdown("### 📊 Tổng Quan Chỉ Số Gần Nhất")
m1, m2, m3, m4 = st.columns(4)
latest_gdp = df_gdp.iloc[-1]['GDP (USD)'] if not df_gdp.empty else 0
latest_gdp_year = df_gdp.iloc[-1]['TIME_PERIOD'] if not df_gdp.empty else "-"

latest_debt = df_debt.iloc[-1]['Gov Debt (% GDP)'] if not df_debt.empty else 0
latest_debt_year = df_debt.iloc[-1]['TIME_PERIOD'] if not df_debt.empty else "-"

latest_ppi = df_ppi.iloc[-1]['US PPI (YoY %)'] if not df_ppi.empty else 0
latest_ppi_quarter = df_ppi.iloc[-1]['TIME_PERIOD'] if not df_ppi.empty else "-"

m1.metric(label=f"GDP Việt Nam ({latest_gdp_year})", value=f"${latest_gdp / 1e9:.2f} Tỷ USD")
m2.metric(label=f"Nợ Công Việt Nam ({latest_debt_year})", value=f"{latest_debt:.2f}% GDP")
m3.metric(label=f"US PPI Khảo sát ({latest_ppi_quarter})", value=f"{latest_ppi:.2f}% YoY")
if 'Reserve Assets (R_F)' in df_bop.columns and not df_bop.empty:
    latest_reserve = df_bop['Reserve Assets (R_F)'].dropna().iloc[-1]
    m4.metric(label="Dự Trữ Ngoại Hối (Có sẵn)", value=f"${latest_reserve / 1e9:.2f} Tỷ USD")
else:
    m4.metric(label="Dự Trữ Ngoại Hối", value="N/A")

st.divider()

# Charts
st.markdown("### 📈 Biểu Đồ Phân Tích Chuyên Sâu")
col1, col2 = st.columns(2)

with col1:
    fig1 = px.bar(df_gdp, x="TIME_PERIOD", y="GDP (USD)", 
                  title="Biến Động GDP Việt Nam (2010 - 2028)",
                  labels={'TIME_PERIOD': 'Năm', 'GDP (USD)': 'Tổng Sản Phẩm Quốc Nội (USD)'},
                  color="GDP (USD)", color_continuous_scale="Blues")
    fig1.update_layout(xaxis_type='category', paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
                       title_font=dict(size=20, color='#A0AEC0'), margin=dict(t=40, b=40, l=40, r=40))
    st.plotly_chart(fig1, use_container_width=True)

with col2:
    fig2 = px.line(df_debt, x="TIME_PERIOD", y="Gov Debt (% GDP)", 
                   title="Nợ Công Việt Nam theo % GDP", markers=True,
                   labels={'TIME_PERIOD': 'Năm', 'Gov Debt (% GDP)': 'Tỷ lệ % GDP'})
    fig2.update_traces(line_color='#ef4444', marker=dict(size=8, color='#ef4444'), line=dict(width=3))
    fig2.update_layout(xaxis_type='category', paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
                       title_font=dict(size=20, color='#A0AEC0'), margin=dict(t=40, b=40, l=40, r=40))
    st.plotly_chart(fig2, use_container_width=True)

col3, col4 = st.columns(2)

with col3:
    fig3 = px.area(df_ppi, x="TIME_PERIOD", y="US PPI (YoY %)",
                   title="Chỉ Số Giá Sản Xuất (PPI) Hoa Kỳ - YoY %",
                   labels={'TIME_PERIOD': 'Quý', 'US PPI (YoY %)': 'Biến động (%)'})
    fig3.update_traces(line_color='#10b981', fillcolor='rgba(16, 185, 129, 0.4)')
    fig3.update_layout(xaxis_type='category', paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
                       xaxis_tickangle=-45, title_font=dict(size=20, color='#A0AEC0'), margin=dict(t=40, b=40, l=40, r=40))
    st.plotly_chart(fig3, use_container_width=True)

with col4:
    y_cols = [c for c in df_bop.columns if c != 'TIME_PERIOD']
    fig4 = px.line(df_bop, x="TIME_PERIOD", y=y_cols,
                   title="Dự Trữ Ngoại Hối & Giá Trị Ngoại Tệ Ròng", markers=True,
                   labels={'TIME_PERIOD': 'Năm', 'value': 'USD', 'variable': 'Chỉ số'})
    fig4.update_layout(xaxis_type='category', paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
                       title_font=dict(size=20, color='#A0AEC0'), margin=dict(t=40, b=40, l=40, r=40),
                       legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1))
    st.plotly_chart(fig4, use_container_width=True)

# Data Tables Expander
st.divider()
with st.expander("📂 Xem dữ liệu định dạng Bảng (Tables)"):
    tc1, tc2 = st.columns(2)
    with tc1:
        st.write("**Bảng GDP**")
        st.dataframe(df_gdp, use_container_width=True, hide_index=True)
    with tc2:
        st.write("**Bảng Nợ Công**")
        st.dataframe(df_debt, use_container_width=True, hide_index=True)

st.caption("© 2026 IMF Macroeconomic Dashboard | Phát triển bởi Chuyên gia thiết kế Web tài chính.")
