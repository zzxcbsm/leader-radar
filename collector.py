"""
주도주 데이터 수집기 (GitHub Actions에서 매일 자동 실행)

- 앱에서 조건을 더 엄격하게 거를 수 있도록, 수집은 넉넉한 기준(거래대금 1,000억 / 등락률 5%)으로 합니다.
- KRX 데이터는 로그인이 필요하므로 환경변수 KRX_ID, KRX_PW가 설정되어 있어야 합니다.

사용법:
    python collector.py --days 7      # 최근 7일 중 아직 수집 안 한 날짜만
    python collector.py --days 180    # 처음 한 번, 6개월 치 채우기
"""
import argparse
import os
import sys
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pandas as pd

CSV_FILE = "주도주_누적데이터.csv"
DONE_FILE = "수집완료일.txt"  # 조건 맞는 종목이 0개였던 날도 기록해서 다시 수집하지 않도록
KST = ZoneInfo("Asia/Seoul")

COLLECT_MIN_VALUE_EOK = 1000  # 수집 기준 거래대금(억)
COLLECT_MIN_CHANGE = 5.0      # 수집 기준 등락률(%)

COLUMNS = ["날짜", "종목코드", "종목명", "종가", "등락률(%)", "거래대금(억)"]


def load_data() -> pd.DataFrame:
    if not os.path.exists(CSV_FILE):
        return pd.DataFrame(columns=COLUMNS)
    df = pd.read_csv(CSV_FILE, dtype={"종목코드": str})
    df["종목코드"] = df["종목코드"].str.zfill(6)
    return df


def load_done_dates() -> set:
    done = set()
    if os.path.exists(DONE_FILE):
        with open(DONE_FILE, encoding="utf-8") as f:
            done = {line.strip() for line in f if line.strip()}
    # 예전 방식으로 쌓인 CSV의 날짜도 완료로 간주
    done |= set(load_data()["날짜"].astype(str).unique())
    return done


def save_done_dates(done: set) -> None:
    with open(DONE_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(sorted(done)) + "\n")


def collect(days: int, force_today: bool = False) -> int:
    from pykrx import stock  # 환경변수 설정 후 import

    now = datetime.now(KST)
    today = now.date()
    # 장 마감(15:30) 데이터가 확정되기 전이면 오늘은 제외
    last_day = today if (now.hour, now.minute) >= (16, 0) or force_today else today - timedelta(days=1)
    start = today - timedelta(days=days)

    dates = [d.date() for d in pd.date_range(start, last_day) if d.weekday() < 5]
    done = load_done_dates()
    targets = [d for d in dates if d.strftime("%Y-%m-%d") not in done]
    print(f"대상 {len(targets)}일 (이미 수집 {len(dates) - len(targets)}일 건너뜀)")

    min_value = COLLECT_MIN_VALUE_EOK * 100_000_000
    rows, errors = [], []

    for d in targets:
        day_str = d.strftime("%Y-%m-%d")
        try:
            df = stock.get_market_ohlcv_by_ticker(d.strftime("%Y%m%d"), market="ALL")
        except Exception as e:  # 로그인 실패, 네트워크 오류 등
            errors.append(f"{day_str}: {e}")
            print(f"  ✗ {day_str} 오류: {e}")
            continue

        if df is None or df.empty or df["거래대금"].sum() == 0:
            print(f"  - {day_str} 휴장일")
            done.add(day_str)
            continue

        cond = (
            (df["거래대금"] >= min_value)
            & (df["등락률"] >= COLLECT_MIN_CHANGE)
            & (df["종가"] > df["시가"])
        )
        picked = df[cond]
        for ticker, row in picked.iterrows():
            try:
                name = stock.get_market_ticker_name(ticker)
            except Exception:
                name = str(ticker)
            rows.append({
                "날짜": day_str,
                "종목코드": str(ticker).zfill(6),
                "종목명": name,
                "종가": int(row["종가"]),
                "등락률(%)": round(float(row["등락률"]), 2),
                "거래대금(억)": round(float(row["거래대금"]) / 100_000_000, 1),
            })
        done.add(day_str)
        print(f"  ✓ {day_str} {len(picked)}종목")

    if rows:
        combined = pd.concat([load_data(), pd.DataFrame(rows)], ignore_index=True)
        combined.drop_duplicates(subset=["날짜", "종목코드"], keep="last", inplace=True)
        combined.sort_values(by=["날짜", "거래대금(억)"], ascending=[False, False], inplace=True)
        combined.to_csv(CSV_FILE, index=False, encoding="utf-8-sig")
    save_done_dates(done)

    print(f"완료: {len(rows)}건 추가, 오류 {len(errors)}일")
    # 모든 날짜가 실패했다면(대개 KRX 로그인 문제) Actions에서 실패로 보이도록
    if targets and len(errors) == len(targets):
        print("모든 날짜 수집에 실패했습니다. GitHub Secrets의 KRX_ID / KRX_PW를 확인하세요.")
        sys.exit(1)
    return len(rows)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--days", type=int, default=7, help="오늘로부터 며칠 전까지 수집할지")
    p.add_argument("--force-today", action="store_true", help="16시 이전이어도 오늘 포함")
    args = p.parse_args()
    if not (os.environ.get("KRX_ID") and os.environ.get("KRX_PW")):
        print("⚠️ KRX_ID / KRX_PW 환경변수가 없습니다. KRX 로그인이 필요해 수집이 실패할 수 있습니다.")
    collect(args.days, args.force_today)
