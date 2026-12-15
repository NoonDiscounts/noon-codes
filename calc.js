/* حاسبة خصم نون — كل القيم من codes.json */
(function () {
  var root = document.getElementById('calculator');
  if (!root) return;
  var sel = document.getElementById('calcCode');
  var market = document.getElementById('calcMarket');
  var basketIn = document.getElementById('calcBasket');
  var curName = document.getElementById('calcCurName');
  var termsEl = document.getElementById('calcTerms');
  var basketOut = document.getElementById('calcBasketOut');
  var discLabel = document.getElementById('calcDiscLabel');
  var discOut = document.getElementById('calcDiscOut');
  var payOut = document.getElementById('calcPayOut');
  var savedEl = document.getElementById('calcSaved');
  var capLine = document.getElementById('calcCapLine');
  var noteEl = document.getElementById('calcNote');
  var errorEl = document.getElementById('calcError');
  var typeBtns = root.querySelectorAll('[data-type]');
  var curBtns = root.querySelectorAll('[data-cur]');
  var NAMES = { EGP: 'جنيه', SAR: 'ريال', AED: 'درهم' };
  var codes = {};
  var type = 'new';
  var currency = root.getAttribute('data-default-currency') || null;

  function fmt(n) {
    var r = Math.round(n * 100) / 100;
    return (r % 1 === 0 ? String(r) : r.toFixed(2)) ;
  }
  function money(n, cur) { return fmt(n) + ' ' + (NAMES[cur] || cur); }

  function current() { return codes[sel.value] || null; }

  function render() {
    var c = current();
    if (!c) return;
    var dual = c.store === 'noon-ksa-uae';
    market.hidden = !dual;
    if (dual && currency !== 'SAR' && currency !== 'AED') currency = c.currency;
    if (!dual) currency = c.currency;
    curBtns.forEach(function (b) {
      var on = b.getAttribute('data-cur') === currency;
      b.classList.toggle('is-on', on);
      b.setAttribute('aria-pressed', on ? 'true' : 'false');
    });
    curName.textContent = NAMES[currency] || currency;
    termsEl.textContent = 'شروط \u2068' + c.code + '\u2069: ' + c.terms;
    var pct = type === 'new' ? c.new_pct : c.repeat_pct;
    var cap = type === 'new' ? c.new_cap : c.repeat_cap;
    var cashback = type === 'repeat' && c.repeat_is_cashback;
    var basket = parseFloat(basketIn.value);
    if (isNaN(basket) || basket < 0) basket = 0;
    var disc = basket * pct / 100;
    if (cap != null && disc > cap) disc = cap;
    var pay = cashback ? basket : basket - disc;
    basketOut.textContent = money(basket, currency);
    discLabel.textContent = cashback ? 'الكاش باك' : 'الخصم';
    discOut.textContent = money(disc, currency);
    payOut.textContent = money(pay, currency);
    savedEl.textContent = 'وفّرت ' + money(disc, currency) + (cashback ? ' كاش باك' : '');
    if (cap != null && pct) {
      var at = cap * 100 / pct;
      capLine.textContent = 'الحد الأقصى ' + money(cap, currency) + ' بيتحقق لما السلة توصل ' +
        money(at, currency) + ' أو أكتر، وأي زيادة بعد كده مش هتزود الخصم.';
    } else {
      capLine.textContent = '';
    }
    if (cashback) {
      noteEl.textContent = 'مبلغ العميل المتكرر في السعودية والإمارات بيوصل كاش باك في محفظة نون بعد الطلب، مش خصم فوري من مبلغ الدفع.';
    } else if (type === 'repeat') {
      noteEl.textContent = 'خصم العميل المتكرر في مصر خصم فوري بيظهر في ملخص الطلب قبل الدفع.';
    } else {
      noteEl.textContent = '';
    }
  }

  sel.addEventListener('change', render);
  basketIn.addEventListener('input', render);
  typeBtns.forEach(function (b) {
    b.addEventListener('click', function () {
      type = b.getAttribute('data-type');
      typeBtns.forEach(function (x) {
        var on = x === b;
        x.classList.toggle('is-on', on);
        x.setAttribute('aria-pressed', on ? 'true' : 'false');
      });
      render();
    });
  });
  curBtns.forEach(function (b) {
    b.addEventListener('click', function () {
      currency = b.getAttribute('data-cur');
      render();
    });
  });

  fetch('codes.json')
    .then(function (r) { if (!r.ok) throw new Error('bad'); return r.json(); })
    .then(function (list) {
      list.forEach(function (c) { codes[c.code] = c; });
      render();
    })
    .catch(function () {
      errorEl.hidden = false;
      sel.disabled = true;
      basketIn.disabled = true;
    });
})();
