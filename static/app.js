/* app.js – TravelMind shared utilities */

/* ── Toast ─────────────────────────────────────────────────────── */
function showToast(msg, duration = 3000) {
  const t = document.getElementById('toast');
  if (!t) return;
  t.textContent = msg;
  t.classList.add('show');
  clearTimeout(t._tid);
  t._tid = setTimeout(() => t.classList.remove('show'), duration);
}

/* ── Animate bars on load ───────────────────────────────────────── */
document.addEventListener('DOMContentLoaded', () => {
  animateBars();
});

function animateBars() {
  document.querySelectorAll('.bfill').forEach((el, i) => {
    const w = el.style.width;
    el.style.width = '0';
    setTimeout(() => { el.style.width = w; }, 60 + i * 45);
  });
}

/* ── Helper: slider value display ──────────────────────────────── */
function sv(id, val, dec) {
  const el = document.getElementById(id);
  if (el) el.textContent = parseFloat(val).toFixed(dec);
}

/* ── Helper: Confirm navigation ─────────────────────────────────── */
function confirmNav(msg, url) {
  if (confirm(msg)) window.location.href = url;
}
