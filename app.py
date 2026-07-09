import streamlit as st
from FinMind.data import DataLoader
from datetime import datetime, timedelta
import pandas as pd
import plotly.graph_objects as go

# 1. 網頁基本配置
st.set_page_config(page_title="M5 均線分析儀表板", layout="wide")
st.title("📈 台股多週期均線技術分析工具")

# 2. 側邊欄設定
st.sidebar.header("搜尋設定")
stock_id = st.sidebar.text_input("輸入台股代號", value="2330")

# 點擊按鈕開始執行
if st.sidebar.button("執行均線與 K 線分析"):
    
    with st.spinner('正在計算均線數據中...'):
        # 自動推算 500 天前，確保年線 (240MA) 數據足夠
        today_str = datetime.today().strftime('%Y-%m-%d')
        start_str = (datetime.today() - timedelta(days=500)).strftime('%Y-%m-%d')
        
        dl = DataLoader()
        df = dl.taiwan_stock_daily(
            stock_id=stock_id,
            start_date=start_str,
            end_date=today_str
        )
        
    if df.empty:
        st.error(f"找不到股票代號 {stock_id} 的資料，請重新輸入。")
    else:
        # 確保日期排序正確
        df = df.sort_values(by='date').reset_index(drop=True)
        
        # 計算各週期移動平均線 (MA)
        df['5MA'] = df['close'].rolling(window=5).mean()
        df['10MA'] = df['close'].rolling(window=10).mean()
        df['20MA'] = df['close'].rolling(window=20).mean()
        df['60MA'] = df['close'].rolling(window=60).mean()
        df['120MA'] = df['close'].rolling(window=120).mean()
        df['240MA'] = df['close'].rolling(window=240).mean()
        
        # 取得最新一天的交易數據
        latest = df.iloc[-1]
        current_price = latest['close']
        
        st.success(f"📊 數據計算完成！最新交易日期：{latest['date']}")
        
        # =========================================================
        # 區塊一：專業均線指標卡片 (Metric Cards)
        # =========================================================
        st.subheader("📋 執行當天現況：各週期均線價格")
        
        # 定義一個計算乖離率（現價相對於均線的漲跌幅%）的輔助函式
        def get_delta_str(ma_val):
            if pd.isna(ma_val): return "資料不足"
            bias = ((current_price - ma_val) / ma_val) * 100
            return f"{'+' if bias >= 0 else ''}{bias:.2f}% (站上)" if bias >= 0 else f"{bias:.2f}% (跌破)"

        # 建立兩排卡片，每排三個週期
        row1_col1, row1_col2, row1_col3 = st.columns(3)
        row2_col1, row2_col2, row2_col3 = st.columns(3)
        
        # 第一排：短中期均線
        with row1_col1:
            st.metric(label="🟢 周線 (5MA)", 
                      value=f"${latest['5MA']:.2f}" if not pd.isna(latest['5MA']) else "計算中",
                      delta=get_delta_str(latest['5MA']))
        with row1_col2:
            st.metric(label="🟢 雙周線 (10MA)", 
                      value=f"${latest['10MA']:.2f}" if not pd.isna(latest['10MA']) else "計算中",
                      delta=get_delta_str(latest['10MA']))
        with row1_col3:
            st.metric(label="🟡 月線 (20MA)", 
                      value=f"${latest['20MA']:.2f}" if not pd.isna(latest['20MA']) else "計算中",
                      delta=get_delta_str(latest['20MA']))
            
        # 第二排：中長期均線
        with row2_col1:
            st.metric(label="🔵 季線 (60MA)", 
                      value=f"${latest['60MA']:.2f}" if not pd.isna(latest['60MA']) else "計算中",
                      delta=get_delta_str(latest['60MA']))
        with row2_col2:
            st.metric(label="🟣 半年線 (120MA)", 
                      value=f"${latest['120MA']:.2f}" if not pd.isna(latest['120MA']) else "計算中",
                      delta=get_delta_str(latest['120MA']))
        with row2_col3:
            st.metric(label="🔴 年線 (240MA)", 
                      value=f"${latest['240MA']:.2f}" if not pd.isna(latest['240MA']) else "計算中",
                      delta=get_delta_str(latest['240MA']))

        st.markdown(f"**💡 當前收盤價：** `${current_price}` 元。*(百分比代表目前收盤價高於或低於該均線的幅度)*")
        st.write("---")
        
        # =========================================================
        # 區塊二：K 線與技術指標圖表 (我們只截取最近 120 天讓圖表更好看)
        # =========================================================
        st.subheader("📉 互動式 K 線與多週期均線走勢圖")
        plot_df = df.tail(120)  # 顯示最近半年的走勢，視覺效果最佳
        
        fig = go.Figure()
        
        # 主 K 線圖
        fig.add_trace(go.Candlestick(
            x=plot_df['date'], open=plot_df['open'], high=plot_df['max'],
            low=plot_df['min'], close=plot_df['close'], name='日K線'
        ))
        
        # 疊加各條均線
        fig.add_trace(go.Scatter(x=plot_df['date'], y=plot_df['5MA'], line=dict(color='#2ca02c', width=1.5), name='5MA(周)'))
        fig.add_trace(go.Scatter(x=plot_df['date'], y=plot_df['20MA'], line=dict(color='#ff7f0e', width=1.5), name='20MA(月)'))
        fig.add_trace(go.Scatter(x=plot_df['date'], y=plot_df['60MA'], line=dict(color='#1f77b4', width=2), name='60MA(季)'))
        fig.add_trace(go.Scatter(x=plot_df['date'], y=plot_df['240MA'], line=dict(color='#d62728', width=2.5), name='240MA(年)'))
        
        fig.update_layout(
            xaxis_rangeslider_visible=False,
            template="plotly_dark",
            height=550,
            margin=dict(l=10, r=10, t=10, b=10)
        )
        st.plotly_chart(fig, use_container_width=True)

else:
    st.info("💡 請在左側輸入股票代號，並點擊「執行均線與 K 線分析」按鈕。")
