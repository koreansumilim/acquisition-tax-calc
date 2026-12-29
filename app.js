/* ==========================================================================
   첫등기 계산소 — 2027 주택 취득세 계산기 · 생애최초·출산양육 감면
   계산 로직 + UI
   --------------------------------------------------------------------------
   기준일: 2026-12-22
   - 지방세법 제11조 제1항 제8호: 6억 이하 1% · 6억 초과~9억 이하
     (취득당시가액 ÷ 3억 × 2 − 3)% · 9억 초과 3% (반올림 소수 넷째 자리)
   - 지방세법 제13조의2: 조정대상지역 2주택 8% · 3주택 이상 12%
     비조정대상지역 3주택 8% · 4주택 이상 12% · 일시적 2주택 제외
   - 지방교육세: 표준세율 구간 취득세율의 10%, 중과 0.4%
   - 농어촌특별세(전용 85㎡ 초과): 표준 0.2% · 8% 중과 0.6% · 12% 중과 1.0%
   - 생애최초 감면(지특법 제36조의3): 12억 이하 · 일반 200만원 ·
     소형 비아파트/인구감소지역 300만원 · 2028-12-31까지
   - 출산·양육 감면(지특법 제36조의5): 12억 이하 · 1가구 1주택 · 500만원
   - 신혼부부 전용 감면(제36조의2)은 2020-12-31 취득분까지로 종료
   - 2027 개편안(2026-12-21 행안위·법사위 통과, 본회의·공포 전):
     오피스텔 포함 · 40세 미만 청년 300만원 한도
   ※ 금액 단위는 만원(원화 표기 시 ×10,000)입니다.
   ========================================================================== */
(function () {
  'use strict';

  var CFG = window.ACQUISITION_TAX_CONFIG || {};

  var POLICY = {
    standardDate: '2026-12-22',
    standardRateLow: 0.01,
    standardRateHigh: 0.03,
    educationRateHeavy: 0.004,
    farmRate: { standard: 0.002, heavy8: 0.006, heavy12: 0.010 },
    limits: {
      firstGeneral: 2000000,
      firstSmall: 3000000,
      firstRegion: 3000000,
      firstYoung: 3000000,
      birth: 5000000,
      priceLimitMan: 120000
    },
    standardDisclosure: '이 포스팅은 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.'
  };

  /* ------------------------------------------------------------------ *
   *  유틸
   * ------------------------------------------------------------------ */
  function $(sel, root) { return (root || document).querySelector(sel); }
  function $all(sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); }

  function numOf(v) {
    var n = Number(String(v == null ? '' : v).replace(/[^0-9.\-]/g, ''));
    return isFinite(n) ? n : 0;
  }
  function clamp(v, min, max) { v = Number(v); if (!isFinite(v)) return min; return Math.max(min, Math.min(max, v)); }
  function floor10(x) { return Math.floor(x / 10 + 1e-9) * 10; }
  function esc(s) {
    return String(s == null ? '' : s)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  }
  function fmtWon(n) { return Math.round(Number(n) || 0).toLocaleString('ko-KR') + '원'; }
  function fmtMan(n) {
    n = Math.round(Number(n) || 0);
    var eok = Math.floor(n / 10000), man = n % 10000;
    if (eok > 0 && man > 0) return eok + '억 ' + man.toLocaleString('ko-KR') + '만원';
    if (eok > 0) return eok + '억원';
    return man.toLocaleString('ko-KR') + '만원';
  }
  function fmtRate(r) {
    var pct = r * 100;
    var s = (Math.round(pct * 100) / 100).toString();
    return s + '%';
  }

  /* ------------------------------------------------------------------ *
   *  순수 계산 로직
   * ------------------------------------------------------------------ */
  function baseRate(priceMan) {
    if (priceMan <= 60000) return 0.01;
    if (priceMan <= 90000) {
      var raw = (priceMan / 30000 * 2 - 3) / 100;          // 예: 7억 → 1.6667%
      return Math.round(raw * 10000 + 1e-9) / 10000;       // 소수 넷째 자리
    }
    return 0.03;
  }

  function calcAcquisition(raw) {
    raw = raw || {};
    var price = Math.max(0, numOf(raw.price));
    var over85 = !!raw.over85;
    var count = Math.round(clamp(numOf(raw.count) || 1, 1, 4));
    var adjusted = !!raw.adjusted;
    var temp2 = !!raw.temp2;
    var reduction = raw.reduction || 'none';
    var firstType = raw.firstType || 'general';
    var firstOk = raw.firstOk !== false;
    var firstYoung = !!raw.firstYoung;
    var birthOk = raw.birthOk !== false;

    var base = baseRate(price);
    var heavy = 0;
    var countNote = '';
    if (count >= 4) { heavy = 12; countNote = '4주택 이상'; }
    else if (count === 3) { heavy = adjusted ? 12 : 8; countNote = adjusted ? '조정대상지역 3주택 이상' : '비조정 3주택'; }
    else if (count === 2) {
      if (adjusted && !temp2) { heavy = 8; countNote = '조정대상지역 2주택'; }
      else { heavy = 0; countNote = temp2 ? '일시적 2주택' : '비조정 2주택'; }
    } else { heavy = 0; countNote = '1주택'; }

    var temp2Applied = (count === 2 && temp2);
    var rate = heavy ? heavy / 100 : base;
    var priceWon = price * 10000;
    var acqTax = floor10(priceWon * rate);
    var eduTax = heavy ? floor10(priceWon * POLICY.educationRateHeavy) : floor10(acqTax * 0.1);
    var farmTax = 0;
    if (over85) {
      var fr = heavy === 12 ? POLICY.farmRate.heavy12 : (heavy === 8 ? POLICY.farmRate.heavy8 : POLICY.farmRate.standard);
      farmTax = floor10(priceWon * fr);
    }

    var isSingleFamily = count === 1 || temp2Applied;
    var reductionLabel = '감면 없음';
    var reductionLimit = 0;
    var reductionReason = '';
    if (reduction === 'first') {
      reductionLabel = '생애최초';
      if (price > POLICY.limits.priceLimitMan) {
        reductionReason = '취득가액 12억원 초과 — 생애최초 감면 대상 아님';
      } else if (!isSingleFamily) {
        reductionReason = '취득 후 1가구 1주택 요건 미충족 — 감면 대상 아님';
      } else if (!firstOk) {
        reductionReason = '본인·배우자 무주택·거주 목적 요건 미충족 — 감면 대상 아님';
      } else {
        reductionLimit = POLICY.limits.firstGeneral;
        if (firstType === 'small') reductionLimit = POLICY.limits.firstSmall;
        else if (firstType === 'region') reductionLimit = POLICY.limits.firstRegion;
        if (firstYoung) reductionLimit = Math.max(reductionLimit, POLICY.limits.firstYoung);
      }
    } else if (reduction === 'birth') {
      reductionLabel = '출산·양육';
      if (price > POLICY.limits.priceLimitMan) {
        reductionReason = '취득가액 12억원 초과 — 출산·양육 감면 대상 아님';
      } else if (!isSingleFamily) {
        reductionReason = '취득 후 1가구 1주택 요건 미충족 — 감면 대상 아님';
      } else if (!birthOk) {
        reductionReason = '출산·1가구 1주택 요건 미충족 — 감면 대상 아님';
      } else {
        reductionLimit = POLICY.limits.birth;
      }
    }

    var reductionApplied = Math.min(acqTax, reductionLimit);
    var acqFinal = acqTax - reductionApplied;
    var total = acqFinal + eduTax + farmTax;
    var effectiveRate = priceWon > 0 ? total / priceWon : 0;

    return {
      input: { price: price, over85: over85, count: count, adjusted: adjusted, temp2: temp2, reduction: reduction, firstType: firstType, firstOk: firstOk, firstYoung: firstYoung, birthOk: birthOk },
      countNote: countNote,
      heavy: heavy,
      baseRate: base,
      rate: rate,
      acqTax: acqTax,
      eduTax: eduTax,
      farmTax: farmTax,
      reductionLabel: reductionLabel,
      reductionLimit: reductionLimit,
      reductionApplied: reductionApplied,
      reductionReason: reductionReason,
      acqFinal: acqFinal,
      total: total,
      effectiveRate: effectiveRate
    };
  }

  /* ------------------------------------------------------------------ *
   *  DOM
   * ------------------------------------------------------------------ */
  function readForm() {
    return {
      price: $('#acq-price') ? $('#acq-price').value : 0,
      over85: $('#acq-over85') ? $('#acq-over85').checked : false,
      count: $('#acq-count') ? $('#acq-count').value : 1,
      adjusted: $('#acq-adjusted') ? $('#acq-adjusted').checked : false,
      temp2: $('#acq-temp2') ? $('#acq-temp2').checked : false,
      reduction: $('#acq-reduction') ? $('#acq-reduction').value : 'none',
      firstType: $('#acq-first-type') ? $('#acq-first-type').value : 'general',
      firstOk: $('#acq-first-ok') ? $('#acq-first-ok').checked : true,
      firstYoung: $('#acq-first-young') ? $('#acq-first-young').checked : false,
      birthOk: $('#acq-birth-ok') ? $('#acq-birth-ok').checked : true
    };
  }

  function setText(sel, text) { var el = $(sel); if (el) el.textContent = text; }

  function toggleReductionFields(reduction) {
    var f = $('#first-fields'), b = $('#birth-fields');
    if (f) f.hidden = (reduction !== 'first');
    if (b) b.hidden = (reduction !== 'birth');
  }

  function render() {
    var raw = readForm();
    toggleReductionFields(raw.reduction);
    var res = calcAcquisition(raw);

    var badge = $('#tax-badge');
    if (badge) {
      if (res.heavy === 12) { badge.textContent = '중과 12% · ' + res.countNote; badge.className = 'badge badge-coral'; }
      else if (res.heavy === 8) { badge.textContent = '중과 8% · ' + res.countNote; badge.className = 'badge badge-coral'; }
      else if (res.input.count === 2 && res.input.temp2) { badge.textContent = '일시적 2주택 · 1주택 세율'; badge.className = 'badge badge-butter'; }
      else { badge.textContent = res.countNote + ' · 표준세율'; badge.className = 'badge'; }
    }

    var sub = $('#tax-sub');
    if (sub) {
      var parts = ['취득가액 <strong>' + esc(fmtMan(res.input.price)) + '</strong> 기준'];
      if (res.heavy) parts.push('중과 <strong>' + res.heavy + '%</strong>');
      if (res.reductionReason) parts.push(esc(res.reductionReason));
      sub.innerHTML = parts.join(' · ');
    }

    setText('#tax-rate', fmtRate(res.rate) + (res.heavy ? ' (중과)' : ''));
    setText('#tax-acq', fmtWon(res.acqTax));
    setText('#tax-reduction-label', res.reductionLabel);
    setText('#tax-reduction', '−' + fmtWon(res.reductionApplied));
    setText('#tax-acq-final', fmtWon(res.acqFinal));
    setText('#tax-edu', fmtWon(res.eduTax));
    setText('#tax-farm', fmtWon(res.farmTax));
    setText('#tax-farm-note', res.input.over85 ? '(전용 85㎡ 초과 과세)' : '(85㎡ 이하 비과세)');
    setText('#tax-total', fmtWon(res.total));
    setText('#tax-effective', '실효세율 ' + (Math.round(res.effectiveRate * 10000) / 100).toFixed(2) + '% · 취득세 등 합계');

    var redRow = $('#tax-reduction-row');
    if (redRow) redRow.hidden = (res.input.reduction === 'none');

    var note = $('#tax-note');
    if (note) {
      if (res.reductionReason) {
        note.textContent = res.reductionReason + '. 감면을 받지 못한 경우의 금액이에요.';
      } else if (res.reductionApplied > 0) {
        note.textContent = '감면은 취득세 본세(산출세액)에서만 빼요. 지방교육세·농어촌특별세는 감면 전 기준으로 계산합니다.' + (res.input.firstYoung && res.input.reduction === 'first' ? ' (40세 미만 300만원은 2027 개편안 · 법사위 통과·공포 전 기준)' : '');
      } else {
        note.textContent = '표준세율 구간의 지방교육세는 취득세율의 10%, 농어촌특별세는 전용 85㎡ 초과 시 0.2%예요.';
      }
    }
  }

  /* 공유 링크 */
  function b(v) { return v ? '1' : '0'; }
  function setUrlQuery() {
    if (!history.replaceState) return;
    var f = readForm();
    var q = [
      'p=' + Math.round(numOf(f.price)), 'o85=' + b(f.over85), 'cnt=' + Math.round(numOf(f.count) || 1),
      'adj=' + b(f.adjusted), 't2=' + b(f.temp2), 'red=' + encodeURIComponent(f.reduction),
      'ft=' + encodeURIComponent(f.firstType), 'fok=' + b(f.firstOk), 'fy=' + b(f.firstYoung), 'bok=' + b(f.birthOk)
    ].join('&');
    try { history.replaceState(null, '', '?' + q + location.hash); } catch (e) { /* ignore */ }
  }

  function setVal(sel, v) { var el = $(sel); if (el && v != null) el.value = v; }
  function setChk(sel, v) { var el = $(sel); if (el) el.checked = (v === '1'); }
  function applyQuery() {
    var p = new URLSearchParams(location.search);
    if (!p.toString()) return;
    if (p.has('p')) setVal('#acq-price', p.get('p'));
    if (p.has('o85')) setChk('#acq-over85', p.get('o85'));
    if (p.has('cnt')) setVal('#acq-count', p.get('cnt'));
    if (p.has('adj')) setChk('#acq-adjusted', p.get('adj'));
    if (p.has('t2')) setChk('#acq-temp2', p.get('t2'));
    if (p.has('red')) setVal('#acq-reduction', p.get('red'));
    if (p.has('ft')) setVal('#acq-first-type', p.get('ft'));
    if (p.has('fok')) setChk('#acq-first-ok', p.get('fok'));
    if (p.has('fy')) setChk('#acq-first-young', p.get('fy'));
    if (p.has('bok')) setChk('#acq-birth-ok', p.get('bok'));
  }

  function resetForm() {
    setVal('#acq-price', 60000);
    setChk('#acq-over85', '0');
    setVal('#acq-count', '1');
    setChk('#acq-adjusted', '0');
    setChk('#acq-temp2', '0');
    setVal('#acq-reduction', 'first');
    setVal('#acq-first-type', 'general');
    setChk('#acq-first-ok', '1');
    setChk('#acq-first-young', '0');
    setChk('#acq-birth-ok', '1');
    render(); setUrlQuery();
  }

  function toast(msg) {
    var el = $('#toast'); if (!el) return;
    el.textContent = msg; el.hidden = false;
    clearTimeout(toast._t);
    toast._t = setTimeout(function () { el.hidden = true; }, 2200);
  }
  function copyText(text, done) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(function () { toast(done); }, function () { fallbackCopy(text, done); });
    } else { fallbackCopy(text, done); }
  }
  function fallbackCopy(text, done) {
    try {
      var ta = document.createElement('textarea');
      ta.value = text; ta.setAttribute('readonly', '');
      ta.style.position = 'fixed'; ta.style.opacity = '0';
      document.body.appendChild(ta); ta.select();
      document.execCommand('copy'); document.body.removeChild(ta);
      toast(done);
    } catch (e) { toast('복사에 실패했어요. 직접 선택해 복사해 주세요.'); }
  }

  function summaryText() {
    var res = calcAcquisition(readForm());
    return [
      '2027 주택 취득세 — 첫등기 계산소',
      '취득가액 ' + fmtMan(res.input.price) + ' · ' + res.countNote + (res.heavy ? ' (중과 ' + res.heavy + '%)' : ''),
      '취득세율 ' + fmtRate(res.rate) + ' · 취득세 ' + fmtWon(res.acqTax) + (res.reductionApplied > 0 ? ' → ' + res.reductionLabel + ' 감면 −' + fmtWon(res.reductionApplied) + ' → ' + fmtWon(res.acqFinal) : ''),
      '지방교육세 ' + fmtWon(res.eduTax) + ' · 농어촌특별세 ' + fmtWon(res.farmTax),
      '총 납부세액 ' + fmtWon(res.total)
    ].join('\n');
  }

  /* 배너 슬롯 렌더 */
  function renderSlots() {
    var kit = CFG.paidKit || {};
    var kitSlot = document.getElementById('paid-kit-slot');
    if (kitSlot) {
      if (kit.enabled && kit.url) {
        kitSlot.hidden = false;
        kitSlot.setAttribute('data-slot-state', 'active');
        var bullets = Array.isArray(kit.bullets) && kit.bullets.length
          ? '<ul class="promo-bullets">' + kit.bullets.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul>' : '';
        kitSlot.innerHTML =
          '<aside class="promo-card promo-kit" id="paid-kit-card" aria-label="' + esc(kit.title || '연결 배너') + '">' +
            '<div class="promo-body">' +
              '<span class="promo-badge">' + esc(kit.badge || '추천') + '</span>' +
              '<h3 class="promo-title">' + esc(kit.title || '') + '</h3>' +
              '<p class="promo-desc">' + esc(kit.description || '') + '</p>' + bullets +
              (kit.note ? '<p class="promo-note">' + esc(kit.note) + '</p>' : '') +
            '</div>' +
            '<div class="promo-action">' +
              (kit.priceLabel ? '<p class="promo-price"><span>' + esc(kit.priceLabel) + '</span></p>' : '') +
              (kit.priceNote ? '<p class="promo-price-note">' + esc(kit.priceNote) + '</p>' : '') +
              '<a class="btn btn-primary" id="paid-kit-cta" href="' + esc(kit.url) + '" target="_blank" rel="' + esc(kit.rel || 'noopener') + '">' + esc(kit.ctaLabel || '보러 가기') + '</a>' +
            '</div>' +
          '</aside>';
      } else {
        kitSlot.hidden = true; kitSlot.setAttribute('data-slot-state', 'off'); kitSlot.innerHTML = '';
      }
    }

    var cp = CFG.coupangBanner || {};
    var cpSlot = document.getElementById('coupang-banner-slot');
    if (cpSlot) {
      if (cp.enabled && cp.url) {
        cpSlot.hidden = false; cpSlot.setAttribute('data-slot-state', 'active');
        cpSlot.innerHTML =
          '<aside class="promo-card promo-coupang" id="coupang-banner" aria-label="' + esc(cp.title || '쿠팡 파트너스 배너') + '">' +
            (cp.imageUrl ? '<img class="promo-image" src="' + esc(cp.imageUrl) + '" alt="" loading="lazy">' : '') +
            '<div class="promo-body">' +
              '<span class="promo-badge promo-badge-coupang">' + esc(cp.badge || '쿠팡 파트너스') + '</span>' +
              '<h3 class="promo-title">' + esc(cp.title || '') + '</h3>' +
              '<p class="promo-desc">' + esc(cp.description || '') + '</p>' +
              '<p class="promo-disclosure" id="coupang-disclosure">' + esc(cp.disclosure || '') + '</p>' +
            '</div>' +
            '<div class="promo-action"><a class="btn btn-primary" id="coupang-cta" href="' + esc(cp.url) + '" target="_blank" rel="noopener sponsored" data-goatcounter-click="coupang:acquisition-tax-calc-bottom">' + esc(cp.ctaLabel || '보러 가기') + '</a></div>' +
          '</aside>';
      } else {
        cpSlot.hidden = true; cpSlot.setAttribute('data-slot-state', 'off'); cpSlot.innerHTML = '';
      }
    }

    var cm = CFG.coupangMidBanner || {};
    var cmSlot = document.getElementById('coupang-mid-slot');
    if (cmSlot) {
      if (cm.enabled && cm.url) {
        cmSlot.hidden = false; cmSlot.setAttribute('data-slot-state', 'active');
        cmSlot.innerHTML =
          '<a class="tip-pick" id="coupang-mid-card" href="' + esc(cm.url) + '" target="_blank" rel="noopener sponsored" data-goatcounter-click="coupang:acquisition-tax-calc-mid">' +
            (cm.kicker ? '<span class="tip-pick-kicker">' + esc(cm.kicker) + '</span>' : '') +
            '<span class="tip-pick-title">' + esc(cm.title || '') + '</span>' +
            '<span class="tip-pick-desc">' + esc(cm.description || '') + '</span>' +
            '<span class="tip-pick-more" id="coupang-mid-cta">' + esc(cm.ctaLabel || '자세히 보기') + ' <span aria-hidden="true">→</span></span>' +
            '<span class="tip-pick-foot"><span class="tip-pick-partner">쿠팡 파트너스</span><span id="coupang-mid-disclosure">' + esc(cm.disclosure || '') + '</span></span>' +
          '</a>';
      } else {
        cmSlot.hidden = true; cmSlot.setAttribute('data-slot-state', 'off'); cmSlot.innerHTML = '';
      }
    }
  }

  function init() {
    if (!$('#calc-form')) return;
    applyQuery();

    var form = $('#calc-form');
    form.addEventListener('submit', function (e) { e.preventDefault(); render(); setUrlQuery(); });
    form.addEventListener('input', function () { render(); setUrlQuery(); });
    form.addEventListener('change', function () { render(); setUrlQuery(); });

    $all('.chip-btn[data-price]').forEach(function (btn) {
      btn.addEventListener('click', function () {
        setVal('#acq-price', btn.getAttribute('data-price')); render(); setUrlQuery();
      });
    });

    var reset = $('#calc-reset'); if (reset) reset.addEventListener('click', resetForm);
    var copyBtn = $('#copy-result'); if (copyBtn) copyBtn.addEventListener('click', function () { copyText(summaryText(), '결과를 복사했어요.'); });
    var linkBtn = $('#copy-link'); if (linkBtn) linkBtn.addEventListener('click', function () { copyText(location.href.split('#')[0] + location.search, '링크를 복사했어요.'); });

    renderSlots();
    render();
  }

  window.AcquisitionTaxCalc = {
    POLICY: POLICY,
    baseRate: baseRate,
    calcAcquisition: calcAcquisition,
    fmtWon: fmtWon
  };

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
