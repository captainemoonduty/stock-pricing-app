import streamlit as st
from FinMind.data import DataLoader
from datetime import datetime, timedelta
import pandas as pd
import plotly.graph_objects as go

# 1. 網頁基本配置
st.set_page_config(page_title="M5 均線分析儀表板", layout="wide")
st.title("📈 台股多週期均線技術分析工具")

# 初始化 FinMind DataLoader
dl = DataLoader()

# 2. 側邊欄設定
st.sidebar.header("搜尋設定")
# 修改提示語，讓使用者知道可以輸入代碼或名稱
user_input = st.sidebar.text_input("輸入台股代號或名稱", value="2330").strip()

# 點擊按鈕開始執行
if st.sidebar.button("執行均線與 K 線分析"):
    
    with st.spinner('正在查詢股票資訊與計算均線...'):
        # ─── 步驟 A：取得全台股資訊並進行名稱/代碼比對 ───
        stock_info_df = dl.taiwan_stock_info()
        
        # 進行模糊比對，同時搜尋 stock_id (代碼) 與 stock_name (名稱)
        matched_stock = stock_info_df[
            (stock_info_df['stock_id'] == user_input) | 
            (stock_info_df['stock_name'].str.contains(user_input, case=False, na=False))
        ]
        
        if matched_stock.empty:
            st.error(f"❌ 找不到與「{user_input}」相符的股票代號或名稱，請重新輸入。")
        else:
            # 取得比對成功的第一筆資料（避免名稱太模糊對應到多檔）
            target_id = matched_stock.iloc[0]['stock_id']
            target_name = matched_stock.iloc[0]['stock_name']
            
            # 組合出同時包含代碼與名稱的字串
            full_stock_title = f"[{target_id}] {target_name}"
            
            # ─── 步驟 B：抓取該代碼的 K 線數據 ───
            today_str = datetime.today().strftime('%Y-%m-%d')
            start_str = (datetime.today() - timedelta(days=500)).strftime('%Y-%m-%d')
            
            df = dl.taiwan_stock_daily(
                stock_id=target_id,
                start_date=start_str,
                end_date=today_str
            )
            
            if df.empty:
                st.error(f"❌ 雖然找到 {full_stock_title}，但此時間區間無交易資料。")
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
                
                # 同時顯示代碼及名稱
                st.success(f"📊 {full_stock_title} 數據計算完成！最新交易日期：{latest['date']}")
                
                # =========================================================
                # 區塊一：專業均線指標卡片 (Metric Cards)
                # =========================================================
                st.subheader(f"📋 執行當天現況：{full_stock_title} 各週期均線價格")
                
                def get_delta_str(ma_val):
                    if pd.isna(ma_val): return "資料不足"
                    bias = ((current_price - ma_val) / ma_val) * 100
                    return f"{'+' if bias >= 0 else ''}{bias:.2f}% (站上)" if bias >= 0 else f"{bias:.2f}% (跌破)"

                row1_col1, row1_col2, row1_col3 = st.columns(3)
                row2_col1, row2_col2, row2_col3 = st.columns(3)
                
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

                st.markdown(f"**💡 當前收盤價：** `${current_price}` 元。")
                st.write("---")
                
                # =========================================================
                # 區塊二：K 線與技術指標圖表
                # =========================================================
                st.subheader(f"📉 {full_stock_title} 互動式 K 線與多週期均線走勢圖")
                plot_df = df.tail(120)
                
                fig = go.Figure()
                
                fig.add_trace(go.Candlestick(
                    x=plot_df['date'], open=plot_df['open'], high=plot_df['max'],
                    low=plot_df['min'], close=plot_df['close'], name='日K線'
                ))
                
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
    st.info("💡 請在左側輸入股票代號或中文名稱（例如：2330 或 台積電），並點擊執行按鈕。")
