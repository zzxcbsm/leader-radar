"""
주도주 레이더 - 휴대폰용 화면
데이터는 GitHub Actions(collector.py)가 매일 장 마감 후 자동으로 채워 넣습니다.
"""
import os
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st

st.set_page_config(page_title="주도주 레이더", page_icon="📈", layout="centered",
                   initial_sidebar_state="collapsed")

CSV_FILE = "주도주_누적데이터.csv"
KST = ZoneInfo("Asia/Seoul")
COLLECT_MIN_VALUE_EOK = 1000  # collector.py의 수집 기준과 같아야 함
COLLECT_MIN_CHANGE = 5.0

# 휴대폰에서 여백 줄이기
st.markdown("""
<style>
.block-container {padding-top: 1.2rem; padding-bottom: 2rem; padding-left: .8rem; padding-right: .8rem;}
[data-testid="stMetricValue"] {font-size: 1.25rem;}
[data-testid="stMetricLabel"] p {font-size: .8rem;}
</style>
""", unsafe_allow_html=True)


def naver_link(code: pd.Series) -> pd.Series:
    return "https://m.stock.naver.com/domestic/stock/" + code + "/total"


@st.cache_data(show_spinner=False)
def load_data(mtime: float) -> pd.DataFrame:
    df = pd.read_csv(CSV_FILE, dtype={"종목코드": str})
    df["종목코드"] = df["종목코드"].str.zfill(6)
    df["날짜"] = df["날짜"].astype(str)
    return df


st.title("📈 주도주 레이더")

if not os.path.exists(CSV_FILE):
    st.info("아직 데이터가 없습니다. GitHub의 Actions 탭에서 **주도주 데이터 수집**을 "
            "`days = 180`으로 한 번 실행해 주세요.")
    st.stop()

df_all = load_data(os.path.getmtime(CSV_FILE))
if df_all.empty:
    st.info("수집된 종목이 아직 없습니다.")
    st.stop()

# ================= 조건 설정 =================
today = datetime.now(KST).date()
period_map = {"1개월": 30, "3개월": 90, "6개월": 180, "전체": 99999}

with st.expander("⚙️ 조건 설정", expanded=False):
    min_val = st.number_input("최소 거래대금 (억)", min_value=COLLECT_MIN_VALUE_EOK,
                              value=2000, step=500)
    min_chg = st.number_input("최소 등락률 (%)", min_value=COLLECT_MIN_CHANGE,
                              value=8.0, step=1.0)
    st.caption(f"데이터는 거래대금 {COLLECT_MIN_VALUE_EOK:,}억 · 등락률 {COLLECT_MIN_CHANGE:g}% 이상 "
               "양봉 기준으로 수집되어 있어, 그보다 엄격한 조건만 설정할 수 있어요.")

period = st.segmented_control("기간", list(period_map.keys()), default="6개월",
                              label_visibility="collapsed") or "6개월"
st.caption(f"거래대금 {min_val:,}억 이상 · {min_chg:g}% 이상 양봉 · 최근 {period}")

cutoff = (today - timedelta(days=period_map[period])).strftime("%Y-%m-%d")
df = df_all[(df_all["날짜"] >= cutoff)
            & (df_all["거래대금(억)"] >= min_val)
            & (df_all["등락률(%)"] >= min_chg)].copy()

if df.empty:
    st.warning("조건에 맞는 종목이 없습니다.")
    st.stop()

# ================= 요약 =================
latest_date = df["날짜"].max()
latest_count = (df["날짜"] == latest_date).sum()
counts = df["종목명"].value_counts()

c1, c2 = st.columns(2)
c1.metric("누적 포착", f"{len(df):,}건", f"고유 {df['종목명'].nunique()}종목", delta_color="off")
c2.metric("최근 포착일", latest_date[5:].replace("-", "/"), f"{latest_count}종목", delta_color="off")
rank = (
    df.groupby(["종목코드", "종목명"], as_index=False)
    .agg(횟수=("날짜", "count"), 최근=("날짜", "max"),
         평균등락=("등락률(%)", "mean"), 누적대금=("거래대금(억)", "sum"))
    .sort_values(["횟수", "누적대금"], ascending=[False, False])
    .reset_index(drop=True)
)


def show_history(code: str, name: str) -> None:
    """한 종목이 언제언제 포착됐는지 보여주기"""
    h = df[df["종목코드"] == code].sort_values("날짜", ascending=False).copy()
    st.markdown(f"**{name}** · {period} 동안 **{len(h)}회** 포착")
    h["날짜"] = h["날짜"].str.replace("-", "/")
    st.dataframe(
        h[["날짜", "등락률(%)", "거래대금(억)", "종가"]],
        hide_index=True, use_container_width=True,
        column_config={
            "등락률(%)": st.column_config.NumberColumn("등락", format="+%.1f%%"),
            "거래대금(억)": st.column_config.NumberColumn("대금", format="%.0f억"),
            "종가": st.column_config.NumberColumn(format="%d원"),
        },
    )
    st.link_button("네이버 증권에서 차트 보기 ↗", naver_link(pd.Series([code])).iloc[0],
                   use_container_width=True)


top = rank.iloc[0]
c3, c4 = st.columns(2)
with c3:
    st.metric("최다 포착", top["종목명"], f"{top['횟수']}회", delta_color="off")
    with st.popover("📅 포착일 보기", use_container_width=True):
        show_history(top["종목코드"], top["종목명"])
c4.metric("데이터 최종일", df_all["날짜"].max()[5:].replace("-", "/"))

# ================= 탭 =================
tab1, tab2, tab3 = st.tabs(["🏆 랭킹", "✨ 최근 포착", "📋 기록"])

with tab1:
    rank["종목"] = rank.apply(lambda r: f"🔥 {r['종목명']}" if r["횟수"] >= 3 else r["종목명"], axis=1)
    rank["최근"] = rank["최근"].str[5:].str.replace("-", "/")
    rank["차트"] = naver_link(rank["종목코드"])

    st.caption("상위 10종목 포착 횟수")
    st.bar_chart(rank.head(10).set_index("종목명")["횟수"], horizontal=True, height=300)

    st.caption("🔥 = 3회 이상 반복 포착 · 표 아래에서 종목을 고르면 포착 날짜가 나와요")
    event = st.dataframe(
        rank[["종목", "횟수", "평균등락", "최근", "차트"]],
        hide_index=True, use_container_width=True, height=440,
        on_select="rerun", selection_mode="single-row", key="rank_table",
        column_config={
            "횟수": st.column_config.NumberColumn(format="%d회", width="small"),
            "평균등락": st.column_config.NumberColumn("평균", format="+%.1f%%", width="small"),
            "최근": st.column_config.TextColumn(width="small"),
            "차트": st.column_config.LinkColumn(display_text="↗", width="small"),
        },
    )
    # 표에서 행을 골랐으면 그 종목, 아니면 1위 종목을 기본으로
    rows = event.selection.rows
    picked = st.selectbox(
        "🔎 포착 날짜 볼 종목",
        options=range(len(rank)),
        index=rows[0] if rows else 0,
        format_func=lambda i: f"{rank.at[i, '종목명']} ({rank.at[i, '횟수']}회)",
        key=f"pick_{rows[0] if rows else 'none'}",
    )
    sel = rank.iloc[picked]
    show_history(sel["종목코드"], sel["종목명"])

with tab2:
    st.caption(f"{latest_date} 조건을 만족한 종목")
    latest = df[df["날짜"] == latest_date].sort_values("거래대금(억)", ascending=False).copy()
    latest["차트"] = naver_link(latest["종목코드"])
    st.dataframe(
        latest[["종목명", "등락률(%)", "거래대금(억)", "종가", "차트"]],
        hide_index=True, use_container_width=True,
        column_config={
            "종목명": "종목",
            "등락률(%)": st.column_config.NumberColumn("등락", format="+%.1f%%"),
            "거래대금(억)": st.column_config.NumberColumn("대금", format="%.0f억"),
            "종가": st.column_config.NumberColumn(format="%d원"),
            "차트": st.column_config.LinkColumn(display_text="↗", width="small"),
        },
    )

with tab3:
    q = st.text_input("🔍 종목명 검색", placeholder="예: 삼성")
    view = df if not q else df[df["종목명"].str.contains(q, case=False, na=False)]
    view = view.copy()
    view["날짜"] = view["날짜"].str[2:].str.replace("-", "/")
    view["차트"] = naver_link(view["종목코드"])
    st.dataframe(
        view[["날짜", "종목명", "등락률(%)", "거래대금(억)", "차트"]],
        hide_index=True, use_container_width=True, height=500,
        column_config={
            "종목명": "종목",
            "등락률(%)": st.column_config.NumberColumn("등락", format="+%.1f%%"),
            "거래대금(억)": st.column_config.NumberColumn("대금", format="%.0f억"),
            "차트": st.column_config.LinkColumn(display_text="↗", width="small"),
        },
    )
