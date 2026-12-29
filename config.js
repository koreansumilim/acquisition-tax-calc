/* ==========================================================================
   첫등기 계산소 — 2027 주택 취득세 계산기 · 생애최초·출산양육 감면
   --------------------------------------------------------------------------
   이 파일만 수정하면 사이트에 바로 반영됩니다. (빌드 과정 없음)

   1) siteUrl — 배포 주소 (canonical · og:url · og:image · 공유 링크)
   2) paidKit — 결과 하단 AI 부수익 1분 진단기 배너 (2026-12-22 첫 배포부터 활성)
   3) coupangMidBanner — 계산기 카드 아래 첫 화면 상시 노출 '에디터 추천 팁' 카드
      · 본문 파스텔 톤에 녹아든 네이티브 카드 · 카드 전체가 링크
      · 쿠팡 파트너스 대가성 문구는 카드 하단 11px 회색 캡션
      · 1팀 쿠팡 파트너스 단축 링크를 받으면 url 입력 후 enabled: true 로 변경
   4) coupangBanner — 페이지 하단 배너 슬롯 (2026-12-22 라이브 활성)
   5) 계산 기준(2027 취득세율·감면·부대세목)은 app.js 상단 POLICY 객체에 정리
   ========================================================================== */

window.ACQUISITION_TAX_CONFIG = {
  siteName: '2027 주택 취득세 계산기 · 생애최초·출산양육 감면',
  publisherName: '첫등기 계산소',

  /* 배포 주소 */
  siteUrl: 'https://koreansumilim.github.io/acquisition-tax-calc/',

  /* AI 부수익 1분 진단기 연결 배너 슬롯 (결과 하단 · 2026-12-22 라이브 활성) */
  paidKit: {
    enabled: true,
    badge: '집 계약 전에 한 번쯤',
    title: '목돈 나가는 일 있으면 같이 보면 좋은 것 — 내게 맞는 AI 부수익 루트 1분 진단',
    description: '집값·세금 부담이 클수록 작은 현금흐름이 힘이 돼요. 얼굴·인스타 없이 집에서 시작하는 AI 부업 유형을 6문항으로 확인해 보세요.',
    bullets: [],
    priceLabel: '',
    priceNote: '',
    ctaLabel: '1분 무료 진단 해보기',
    url: 'https://koreansumilim.github.io/ai-income-finder/',
    note: '무료 · 회원가입 없음 · 답변은 브라우저에만 저장',
    rel: 'noopener'
  },

  /* 쿠팡 파트너스 중간 추천 카드 (계산기 카드 아래 · 첫 화면 상시 노출 · 네이티브 팁 카드)
     ※ 1팀 쿠팡 파트너스 단축 링크 연결 완료(2026-12-22) — 탐사 고급 오토락 자동 줄자 5m · 라이브 활성 */
  coupangMidBanner: {
    enabled: true,
    kicker: '💡 계약·잔금·입주 전에 같이 챙기는 것',
    title: '첫 집 입주, 등기 끝나고 급하게 사는 것보다 미리 재 두는 치수가 편해요',
    description: '신발장·커튼·가전 자리처럼 이사 전에 줄자로 미리 재 두면 좋은 것들. 계약 후 60일 안에 취득세 신고도 잊지 마세요.',
    ctaLabel: '입주 준비용품 살펴보기',
    url: 'https://link.coupang.com/a/jFJkpVbIVo?subid=webtool',
    disclosure: '이 포스팅은 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.'
  },

  /* 쿠팡 파트너스 하단 배너 슬롯 (페이지 하단 · 2026-12-22 라이브 활성)
     ※ 부동산 상식사전(6차 개정판) — 부동산·세금 안내서 추천 */
  coupangBanner: {
    enabled: true,
    badge: '쿠팡 파트너스',
    title: '내 집 마련 전에 읽어 두면 좋은 부동산·세금 안내서',
    description: '취득세·등기·대출 흐름을 한 번에 정리한 첫 집 입문서 추천',
    imageUrl: '',
    ctaLabel: '쿠팡에서 보기',
    url: 'https://link.coupang.com/a/jFJmkeea8y?subid=webtool',
    disclosure: '이 포스팅은 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.'
  }
};
