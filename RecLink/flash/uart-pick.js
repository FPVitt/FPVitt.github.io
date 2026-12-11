// The flight controller UART the ESP32 is soldered to: one choice, shared by the installer and the
// mod page. Keeps every <select class="uart-sel"> in step and writes the number into every
// <span class="uartn"> (shown as "x" until chosen).
(function () {
  var KEY = 'rl-fc-uart';
  var sels = document.querySelectorAll('select.uart-sel');
  function apply(n) {
    var chosen = '';
    sels.forEach(function (s) { s.value = n; if (s.value === n) chosen = n; else s.value = ''; });
    document.querySelectorAll('.uartn').forEach(function (e) { e.textContent = chosen || 'x'; });
  }
  sels.forEach(function (s) {
    s.addEventListener('change', function () {
      try { localStorage.setItem(KEY, s.value); } catch (e) { /* private mode: not remembered */ }
      apply(s.value);
    });
  });
  var saved = '';
  try { saved = localStorage.getItem(KEY) || ''; } catch (e) { /* private mode */ }
  apply(saved);
})();
