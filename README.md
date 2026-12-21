# 첫등기 계산소 — 2027 주택 취득세 계산기 · 생애최초·출산양육 감면

- 라이브: https://koreansumilim.github.io/acquisition-tax-calc/
- 영문 슬러그: `acquisition-tax-calc`
- 2026-12-22 배포

## 기능

- 취득가액·주택 수·조정대상지역·일시적 2주택·전용 85㎡ 초과·감면 조건을 넣으면
  **취득세 · 지방교육세 · 농어촌특별세**와 감면 후 **총 납부세액**을 영수증 형식으로 계산.
- 취득세율(지방세법 제11조 제1항 제8호): 6억 이하 1% · 6억 초과 9억 이하 `(취득가 ÷ 3억 × 2 − 3)%`
  (7억 1.67% · 8억 2.33%) · 9억 초과 3%.
- 다주택 중과(제13조의2): 조정대상지역 2주택 8%·3주택 이상 12% / 비조정 3주택 8%·4주택 이상 12% / 일시적 2주택 제외.
- 부대세목: 지방교육세(표준 취득세율의 10% · 중과 0.4%), 농어촌특별세(85㎡ 초과 0.2% · 8% 중과 0.6% · 12% 중과 1.0%).
- 감면:
  - 생애최초(지특법 제36조의3): 12억 이하 · 일반 200만원 · 소형 비아파트/인구감소지역 300만원 · 2028-12-31까지
  - 출산·양육(제36조의5): 12억 이하 · 1가구 1주택 · 500만원
  - **신혼부부 전용 감면(제36조의2)은 2020-12-31 취득분까지로 종료** (가이드에 명시)
  - 2027 개편안(2026-12-21 행안위·법사위 통과, 본회의·공포 전): 40세 미만 300만원 한도 — 선택 체크박스로만 반영

## 화면 구성

- 레이아웃: **단일 컬럼 매거진 · 취득세 납부 영수증형** (입력 카드 → 팁 카드 → 영수증)
- 팔레트: 살구빛 종이 · 코랄 · 세이지 · 버터 · 스카이
- 배너 슬롯(한국어 웹툴 규칙):
  - 결과 하단 `paidKit` → `https://koreansumilim.github.io/ai-income-finder/` (`enabled: true`)
  - 입력 카드 바로 아래 `coupangMidBanner`(에디터 추천 팁 카드, 11px 회색 대가성 캡션) — **현재 `enabled: false`, url 대기**
  - 하단 `coupangBanner` — **현재 `enabled: false`, url 대기**
- SEO: title/description/keywords, canonical, OG/Twitter, JSON-LD FAQPage(10)·WebApplication,
  `google-site-verification`, `robots.txt`, `sitemap.xml`

## 파일 구조

```
index.html   · 정적 페이지 (세율표/감면 가이드/FAQ 10/출처/면책)
styles.css   · 살구빛 단일 컬럼 · 영수증 스타일
app.js       · POLICY · baseRate / calcAcquisition · 슬롯 렌더
config.js    · 배너·링크 설정 (빌드 없음)
tests/verify.py · 로컬 Playwright 검증 (73/73)
previews/    · og.png·rates.png·result.png 등
```

## 검증

```bash
python3 tests/verify.py   # 73/73 통과 (2026-12-22)
```

## 배너 켜기 (1팀 링크 수령 후)

`config.js`의 `coupangMidBanner.url` / `coupangBanner.url`에 단축 링크를 넣고 `enabled: true`로 바꾼 뒤 커밋·푸시.

## 기준 출처

- 국가법령정보센터 지방세법 제11조·제13조의2·제151조: https://www.law.go.kr/LSW/lsLinkCommonInfo.do?chrClsCd=010202&lsJoLnkSeq=1031174823
- 지방세특례제한법 제36조의3(생애최초): https://www.law.go.kr/lsLinkProc.do?joNo=003603&lsClsCd=L&lsNm=%EC%A7%80%EB%B0%A9%EC%84%B8%ED%8A%B9%EB%A1%80%EC%A0%9C%ED%95%9C%EB%B2%95&mode=11
- 2026년 지방세제 개편안(정책브리핑): https://www.korea.kr/multi/visualNewsView.do?newsId=148970786
- 연합뉴스 행안위 의결(2026-12-21): https://www.yna.co.kr/view/AKR20261221073300001
- 서울시 ETAX 부동산 취득세 모의계산: https://etax.seoul.go.kr/jsp/AcqutaxCalcAction.view?gnb_id=0610&lnb_id=0610
- 위택스: https://www.wetax.go.kr
