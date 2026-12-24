/* Counts on this site come from record.json, which is written from Youssef's
   private record page. If the file is missing or unreachable, the numbers
   already in the HTML stay as they are. */
(function () {
  var script = document.currentScript;
  if (!script || !script.src) return;

  var override = script.getAttribute('data-record-src');
  var url;
  try {
    url = override ? new URL(override, script.src).href : new URL('record.json', script.src).href;
  } catch (e) {
    return;
  }

  function unitFor(el, value) {
    var unit = el.getAttribute('data-record-unit');
    if (!unit) return '';
    if (value === 1) {
      var one = el.getAttribute('data-record-one');
      if (one) return one;
    }
    return unit;
  }

  function setLeadingText(el, text) {
    var nodes = el.childNodes;
    for (var i = 0; i < nodes.length; i++) {
      if (nodes[i].nodeType === 3 && nodes[i].nodeValue.trim() !== '') {
        nodes[i].nodeValue = text;
        return;
      }
    }
    el.insertBefore(document.createTextNode(text), el.firstChild);
  }

  function apply(data) {
    if (!data || typeof data !== 'object') return;
    var els = document.querySelectorAll('[data-record]');
    for (var i = 0; i < els.length; i++) {
      var el = els[i];
      var key = el.getAttribute('data-record');
      var value = data[key];
      if (value === null || value === undefined || value === '') continue;
      if (typeof value !== 'number') continue;

      var min = el.getAttribute('data-record-min');
      if (min !== null && value < Number(min)) continue;

      var unit = unitFor(el, value);
      setLeadingText(el, unit ? value + ' ' + unit : String(value));
      if (el.hasAttribute('data-count')) el.setAttribute('data-count', String(value));

      var box = el.closest ? el.closest('[data-record-hide]') : null;
      if (box && box.hasAttribute('hidden')) box.removeAttribute('hidden');
      if (box && box.style && box.style.display === 'none') box.style.display = '';
    }
  }

  function load() {
    fetch(url + '?t=' + Date.now(), { cache: 'no-store' })
      .then(function (res) {
        if (!res.ok) throw new Error('record.json ' + res.status);
        return res.json();
      })
      .then(function (data) {
        apply(data);
        /* The stat counters animate from data-count once they scroll into view.
           Re-apply after that window so an in-flight count cannot win. */
        setTimeout(function () { apply(data); }, 2200);
      })
      .catch(function () { /* keep the numbers already on the page */ });
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', load);
  else load();
})();
