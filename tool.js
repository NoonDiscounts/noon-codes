(function () {
  var root = document.getElementById('tool');
  if (!root) { return; }

  var GROUPS = [
    { id: 'noon', name: 'نون', stores: ['noon-egypt', 'noon-ksa-uae', 'noon-gcc'] },
    { id: 'defacto', name: 'ديفاكتو', stores: ['defacto'] },
    { id: 'namshi', name: 'نمشي', stores: ['namshi'] },
    { id: 'mumzworld', name: 'ممزورلد', stores: ['mumzworld'] }
  ];
  var COUNTRIES = { EG: 'مصر', SA: 'السعودية', AE: 'الإمارات' };
  var CURRENCIES = { EG: 'جنيه', SA: 'ريال', AE: 'درهم' };
  var STORE_LINKS = {
    'noon:EG': { label: 'اذهب إلى نون مصر', url: 'https://www.noon.com/egypt-ar/' },
    'noon:SA': { label: 'اذهب إلى نون السعودية', url: 'https://www.noon.com/saudi-ar/' },
    'noon:AE': { label: 'اذهب إلى نون الإمارات', url: 'https://www.noon.com/uae-ar/' },
    'defacto:EG': { label: 'اذهب إلى ديفاكتو', url: 'https://www.defacto.com.eg/' },
    'namshi:SA': { label: 'اذهب إلى نمشي السعودية', url: 'https://www.namshi.com/saudi-ar/' },
    'namshi:AE': { label: 'اذهب إلى نمشي الإمارات', url: 'https://www.namshi.com/uae-ar/' },
    'mumzworld:AE': { label: 'اذهب إلى ممزورلد', url: 'https://www.mumzworld.com/ar' }
  };

  var country = root.getAttribute('data-default-country') || 'EG';
  var storeId = root.getAttribute('data-default-store') || 'noon';
  var type = 'new';
  var codes = null;

  var storeSelect = document.getElementById('toolStore');
  var basketInput = document.getElementById('toolBasket');
  var curLabel = document.getElementById('toolCur');
  var resultBox = root.querySelector('.tool-result');
  var tableBox = root.querySelector('.tool-table-wrap');
  var errorBox = document.getElementById('toolError');

  function fmt(n) {
    var r = Math.round(n * 100) / 100;
    var s = String(r);
    return s;
  }

  function groupById(id) {
    var i;
    for (i = 0; i < GROUPS.length; i++) {
      if (GROUPS[i].id === id) { return GROUPS[i]; }
    }
    return GROUPS[0];
  }

  function codesFor(group, ctry) {
    var out = [];
    var i;
    if (!codes) { return out; }
    for (i = 0; i < codes.length; i++) {
      if (group.stores.indexOf(codes[i].store) !== -1 && codes[i].markets && codes[i].markets[ctry]) {
        out.push({ code: codes[i], market: codes[i].markets[ctry], index: i });
      }
    }
    return out;
  }

  function storeButton(code) {
    var fam = code.store.indexOf('noon') === 0 ? 'noon' : code.store;
    var link = STORE_LINKS[fam + ':' + country];
    if (!link) { return ''; }
    return '<a class="btn btn-store" href="' + link.url + '" target="_blank" rel="noopener noreferrer sponsored">' + link.label + '</a>';
  }

  function discountText(entry) {
    var m = entry.market;
    if (m && m.new_pct !== null && m.new_pct !== undefined && m.new_cap) {
      return m.new_pct + '% حتى ' + m.new_cap + ' ' + CURRENCIES[country];
    }
    return entry.code.discount;
  }

  function buildStores() {
    var i, opt, available = [];
    for (i = 0; i < GROUPS.length; i++) {
      if (codesFor(GROUPS[i], country).length > 0) { available.push(GROUPS[i]); }
    }
    var keep = false;
    for (i = 0; i < available.length; i++) {
      if (available[i].id === storeId) { keep = true; }
    }
    if (!keep && available.length > 0) { storeId = available[0].id; }
    storeSelect.innerHTML = '';
    for (i = 0; i < available.length; i++) {
      opt = document.createElement('option');
      opt.value = available[i].id;
      opt.textContent = available[i].name;
      if (available[i].id === storeId) { opt.selected = true; }
      storeSelect.appendChild(opt);
    }
  }

  function syncButtons() {
    var btns = root.querySelectorAll('[data-country]');
    var i;
    for (i = 0; i < btns.length; i++) {
      var on = btns[i].getAttribute('data-country') === country;
      btns[i].classList.toggle('is-on', on);
      btns[i].setAttribute('aria-pressed', on ? 'true' : 'false');
    }
    btns = root.querySelectorAll('[data-type]');
    for (i = 0; i < btns.length; i++) {
      var onT = btns[i].getAttribute('data-type') === type;
      btns[i].classList.toggle('is-on', onT);
      btns[i].setAttribute('aria-pressed', onT ? 'true' : 'false');
    }
    if (curLabel) { curLabel.textContent = CURRENCIES[country]; }
  }

  function copyText(text, btn) {
    function done() {
      var old = btn.textContent;
      btn.textContent = 'تم ✓';
      btn.classList.add('is-copied');
      setTimeout(function () {
        btn.textContent = old;
        btn.classList.remove('is-copied');
      }, 2000);
    }
    function fallback() {
      var t = document.createElement('textarea');
      t.value = text;
      t.style.cssText = 'position:fixed;opacity:0';
      document.body.appendChild(t);
      t.select();
      try { document.execCommand('copy'); } catch (e) {}
      t.remove();
      done();
    }
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(done, fallback);
    } else {
      fallback();
    }
  }

  function bindCopy(scope) {
    var btns = scope.querySelectorAll('[data-copy]');
    var i;
    for (i = 0; i < btns.length; i++) {
      (function (btn) {
        btn.addEventListener('click', function () {
          copyText(btn.getAttribute('data-copy'), btn);
        });
      })(btns[i]);
    }
  }

  function evaluate(entry, basket) {
    var m = entry.market;
    var pct = type === 'new' ? m.new_pct : m.repeat_pct;
    var cap = type === 'new' ? m.new_cap : m.repeat_cap;
    var cashback = type === 'repeat' && m.repeat_is_cashback === true;
    var r = {
      entry: entry,
      pct: pct,
      cashback: cashback,
      saving: null,
      applicable: true,
      byProduct: pct === null || pct === undefined
    };
    if (basket > 0 && m.min_order !== null && m.min_order !== undefined && basket < m.min_order) {
      r.applicable = false;
    }
    if (!r.byProduct && basket > 0 && r.applicable) {
      var s = basket * pct / 100;
      if (cap !== null && cap !== undefined && s > cap) { s = cap; }
      r.saving = Math.round(s * 100) / 100;
    }
    return r;
  }

  function render() {
    syncButtons();
    if (!codes) { return; }
    buildStores();
    var group = groupById(storeId);
    var entries = codesFor(group, country);
    var basket = parseFloat(basketInput.value);
    if (isNaN(basket) || basket < 0) { basket = 0; }
    var cur = CURRENCIES[country];
    var i;

    if (entries.length === 0) {
      resultBox.innerHTML = '<p class="tool-msg">مفيش أكواد متاحة للمتجر ده دلوقتي.</p>';
      tableBox.innerHTML = '';
      return;
    }

    var results = [];
    for (i = 0; i < entries.length; i++) { results.push(evaluate(entries[i], basket)); }

    var applicable = [];
    var rest = [];
    for (i = 0; i < results.length; i++) {
      if (results[i].applicable && !results[i].byProduct) { applicable.push(results[i]); }
      else { rest.push(results[i]); }
    }
    applicable.sort(function (a, b) {
      var sa = a.saving === null ? -1 : a.saving;
      var sb = b.saving === null ? -1 : b.saving;
      if (sb !== sa) { return sb - sa; }
      var fa = a.entry.code.featured ? 0 : 1;
      var fb = b.entry.code.featured ? 0 : 1;
      if (fa !== fb) { return fa - fb; }
      return a.entry.index - b.entry.index;
    });
    var ordered = applicable.concat(rest);

    /* النتيجة */
    var allByProduct = true;
    var allBelowMin = basket > 0;
    var minOrder = null;
    for (i = 0; i < results.length; i++) {
      if (!results[i].byProduct) { allByProduct = false; }
      if (results[i].applicable) { allBelowMin = false; }
      var mo = results[i].entry.market.min_order;
      if (mo !== null && mo !== undefined && (minOrder === null || mo < minOrder)) { minOrder = mo; }
    }

    if (basket <= 0) {
      resultBox.innerHTML = '<p class="tool-msg">اكتب قيمة السلة الأول عشان نحسب التوفير.</p>';
    } else if (allBelowMin && minOrder !== null) {
      resultBox.innerHTML = '<p class="tool-msg">الكود ده محتاج طلب ' + fmt(minOrder) + ' ' + cur + ' على الأقل. كمّل السلة وجرّب تاني.</p>';
    } else if (allByProduct) {
      resultBox.innerHTML = '<p class="tool-msg">كود نمشي الخصم فيه حسب المنتج: 5% على المنتجات المخفضة و20% على غير المخفضة، فمش بيتحسب من قيمة السلة.</p>';
    } else if (applicable.length > 0) {
      var best = applicable[0];
      var ties = 0;
      for (i = 0; i < applicable.length; i++) {
        if (applicable[i].saving === best.saving) { ties++; }
      }
      var typeBadge = best.cashback ? 'كاش باك' : 'خصم فوري';
      var payLine;
      if (best.cashback) {
        payLine = 'هتدفع ' + fmt(basket) + ' ' + cur + ' كامل، وهيرجعلك ' + fmt(best.saving) + ' ' + cur + ' كاش باك في محفظة نون بعد الطلب.';
      } else {
        payLine = 'هتدفع ' + fmt(basket - best.saving) + ' ' + cur + ' بعد الخصم في ملخص الطلب.';
      }
      var html = '<p class="tool-result-title">أوفر كود ليك</p>' +
        '<div class="tool-best"><span class="tool-best-code" dir="ltr">' + best.entry.code.code + '</span>' +
        '<span class="tool-type-badge">' + typeBadge + '</span></div>' +
        '<p class="tool-saving">هيوفرلك ' + fmt(best.saving) + ' ' + cur + '</p>' +
        '<p class="tool-pay">' + payLine + '</p>';
      if (ties > 1) {
        html += '<p class="tool-tie">كل أكواد ' + group.name + ' في ' + COUNTRIES[country] + ' بتوفر نفس المبلغ النهاردة، فاستخدم أي واحد فيهم.</p>';
      }
      html += '<div class="tool-actions">' +
        '<button type="button" class="btn-copy" data-copy="' + best.entry.code.code + '">نسخ</button>' +
        storeButton(best.entry.code) +
        '</div>';
      resultBox.innerHTML = html;
    }

    /* الجدول */
    var rows = '';
    for (i = 0; i < ordered.length; i++) {
      var r = ordered[i];
      var saveCell, typeCell;
      if (r.byProduct) {
        saveCell = 'حسب المنتج';
        typeCell = 'حسب المنتج';
      } else if (!r.applicable) {
        saveCell = 'مش هيتطبق';
        typeCell = r.cashback ? 'كاش باك' : 'فوري';
      } else if (basket <= 0 || r.saving === null) {
        saveCell = '—';
        typeCell = r.cashback ? 'كاش باك' : 'فوري';
      } else {
        saveCell = fmt(r.saving) + ' ' + cur;
        typeCell = r.cashback ? 'كاش باك' : 'فوري';
      }
      rows += '<tr><td class="mono" data-label="الكود">' + r.entry.code.code + '</td>' +
        '<td data-label="الخصم">' + discountText(r.entry) + '</td>' +
        '<td data-label="هتوفر">' + saveCell + '</td>' +
        '<td data-label="النوع">' + typeCell + '</td>' +
        '<td data-label="نسخ"><button type="button" class="btn-copy" data-copy="' + r.entry.code.code + '">نسخ</button></td></tr>';
    }
    tableBox.innerHTML = '<table class="tool-table"><thead><tr><th>الكود</th><th>الخصم</th><th>هتوفر</th><th>النوع</th><th>نسخ</th></tr></thead><tbody>' + rows + '</tbody></table>';

    bindCopy(resultBox);
    bindCopy(tableBox);
  }

  var countryBtns = root.querySelectorAll('[data-country]');
  var i;
  for (i = 0; i < countryBtns.length; i++) {
    (function (btn) {
      btn.addEventListener('click', function () {
        country = btn.getAttribute('data-country');
        render();
      });
    })(countryBtns[i]);
  }
  var typeBtns = root.querySelectorAll('[data-type]');
  for (i = 0; i < typeBtns.length; i++) {
    (function (btn) {
      btn.addEventListener('click', function () {
        type = btn.getAttribute('data-type');
        render();
      });
    })(typeBtns[i]);
  }
  storeSelect.addEventListener('change', function () {
    storeId = storeSelect.value;
    render();
  });
  basketInput.addEventListener('input', render);

  syncButtons();
  fetch('codes.json', { cache: 'no-store' }).then(function (res) {
    if (!res.ok) { throw new Error('load'); }
    return res.json();
  }).then(function (data) {
    codes = data;
    render();
  }).catch(function () {
    if (errorBox) { errorBox.hidden = false; }
  });
})();
