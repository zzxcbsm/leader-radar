# 📈 주도주 레이더 (휴대폰 앱)

매일 장 마감 후 **GitHub가 자동으로 데이터를 모으고**, 휴대폰에서는 **Streamlit 웹앱**으로 봅니다.
컴퓨터를 켜 둘 필요가 없고, 모두 무료입니다.

```
[GitHub Actions] 평일 16:40 자동 수집 → CSV 저장 → [Streamlit Cloud] 앱 자동 갱신 → 📱 휴대폰
```

## 파일 구성
| 파일 | 역할 |
|---|---|
| `app.py` | 휴대폰 화면 (랭킹 / 최근 포착 / 기록 검색) |
| `collector.py` | KRX 데이터 수집 (거래대금 1,000억·등락률 5% 이상 양봉) |
| `.github/workflows/collect.yml` | 평일 자동 수집 일정 |
| `requirements.txt`, `.streamlit/config.toml` | 앱 설정 |

---

## 설정 방법 (처음 한 번, 약 15분)

### 1. KRX 회원가입
pykrx가 이제 **KRX 로그인**이 있어야 데이터를 받을 수 있습니다.
[data.krx.co.kr](https://data.krx.co.kr)에서 회원가입하고 아이디/비밀번호를 준비하세요.

### 2. GitHub에 올리기
1. [github.com](https://github.com) 가입 → 오른쪽 위 **+ → New repository**
2. 이름 예: `leader-radar`, **Public** 선택 → Create
3. **uploading an existing file** 클릭 → 이 폴더의 파일을 **폴더째 전부** 끌어다 놓기 → Commit
   - `.github`, `.streamlit` 처럼 점(.)으로 시작하는 폴더가 빠지지 않았는지 확인하세요.
   - 기존 PC에서 쓰던 `주도주_누적데이터.csv`가 있으면 같이 올려도 됩니다.

### 3. KRX 계정을 비밀 값으로 등록
저장소 → **Settings → Secrets and variables → Actions → New repository secret**
- `KRX_ID` = KRX 아이디
- `KRX_PW` = KRX 비밀번호

(Secrets는 암호화되어 코드나 다른 사람에게 보이지 않습니다.)

### 4. 6개월 치 데이터 처음 채우기
저장소 → **Actions** 탭 → (처음이면 활성화 버튼 클릭) → **주도주 데이터 수집** → **Run workflow**
→ `days`에 **180** 입력 → Run. 몇 분 뒤 초록색 ✓가 뜨면 성공.

❌ 빨간색이면 로그를 열어 보세요. "KRX_ID / KRX_PW를 확인하세요"가 보이면 3번을 다시 확인하세요.

### 5. 앱 배포
1. [share.streamlit.io](https://share.streamlit.io) → **GitHub로 로그인**
2. **Create app** → 저장소 `leader-radar`, 브랜치 `main`, 파일 `app.py` → **Deploy**
3. 생성된 주소(예: `https://leader-radar.streamlit.app`)를 휴대폰으로 열기

### 6. 휴대폰 홈 화면에 추가
- **아이폰(Safari)**: 공유 버튼 → **홈 화면에 추가**
- **안드로이드(Chrome)**: ⋮ 메뉴 → **홈 화면에 추가**

이제 아이콘을 누르면 앱처럼 열립니다.

---

## 알아두면 좋은 것
- **자동 수집**: 평일 오후 4시 40분쯤 실행됩니다(GitHub 사정으로 수십 분 늦을 수 있음). 앱은 새 데이터가 올라오면 자동으로 갱신됩니다.
- **수동 수집**: GitHub 앱/웹의 Actions → Run workflow (`days` 기본 7).
- **조건 변경**: 앱 상단 **⚙️ 조건 설정**에서 거래대금·등락률을 바꿀 수 있습니다. 수집 기준(1,000억 / 5%)보다 엄격한 조건만 가능하며, 기준 자체를 낮추려면 `collector.py`와 `app.py`의 `COLLECT_MIN_*` 값을 함께 바꾸세요.
- **앱이 잠들어 있을 때**: 며칠 안 쓰면 Streamlit 무료 앱이 잠들어 "Yes, get this app back up" 버튼이 뜹니다. 누르고 30초쯤 기다리면 됩니다.
- 차트 링크는 네이버 증권 **모바일** 페이지로 열립니다.
