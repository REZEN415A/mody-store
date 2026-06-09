/* ─────────────────────────────────────────────
   MODY STORE — الجافاسكريبت الرئيسي (عربي)
   ───────────────────────────────────────────── */

function updateCartBadge(count) {
  const badge = document.getElementById('cart-badge');
  if (badge) {
    badge.textContent = count;
    badge.style.transform = 'scale(1.4)';
    setTimeout(() => badge.style.transform = 'scale(1)', 300);
  }
}

function showToast(message, type = 'success') {
  const container = document.getElementById('toast-container');
  if (!container) return;
  const toast = document.createElement('div');
  toast.className = `toast toast-${type}`;
  toast.textContent = message;
  container.appendChild(toast);
  setTimeout(() => {
    toast.style.opacity = '0';
    toast.style.transform = 'translateY(20px)';
    toast.style.transition = '0.3s ease';
    setTimeout(() => toast.remove(), 300);
  }, 3000);
}

function openModal(id) {
  const modal = document.getElementById(id);
  if (modal) modal.classList.remove('hidden');
}
function closeModal(id) {
  const modal = document.getElementById(id);
  if (modal) modal.classList.add('hidden');
}
document.addEventListener('keydown', e => {
  if (e.key === 'Escape') {
    document.querySelectorAll('.modal:not(.hidden)').forEach(m => m.classList.add('hidden'));
  }
});

function quickAdd(productId, name) {
  fetch('/cart/add', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ product_id: productId, color: '', size: '', quantity: 1 })
  })
    .then(r => r.json())
    .then(d => {
      if (d.error === 'login_required') {
        openModal('login-modal');
        return;
      }
      if (d.success) {
        updateCartBadge(d.cart_count);
        showToast(`تمت إضافة "${name}" إلى السلة!`, 'success');
      } else {
        showToast(d.error || 'تعذّرت إضافة المنتج', 'error');
      }
    })
    .catch(() => showToast('خطأ في الاتصال. حاول مرة أخرى.', 'error'));
}

function slideLeft(trackId) {
  const track = document.getElementById(trackId);
  if (track) track.scrollBy({ left: 900, behavior: 'smooth' });
}
function slideRight(trackId) {
  const track = document.getElementById(trackId);
  if (track) track.scrollBy({ left: -900, behavior: 'smooth' });
}

function togglePassword(fieldId, btn) {
  const field = document.getElementById(fieldId);
  if (!field) return;
  const isText = field.type === 'text';
  field.type = isText ? 'password' : 'text';
  const icon = btn.querySelector('i');
  if (icon) {
    icon.classList.toggle('fa-eye', isText);
    icon.classList.toggle('fa-eye-slash', !isText);
  }
}

document.addEventListener('DOMContentLoaded', () => {
  const flashes = document.querySelectorAll('.flash');
  flashes.forEach((flash, i) => {
    setTimeout(() => {
      flash.style.opacity = '0';
      flash.style.transform = 'translateX(-100%)';
      flash.style.transition = '0.4s ease';
      setTimeout(() => flash.remove(), 400);
    }, 4000 + i * 500);
  });
});

if ('IntersectionObserver' in window) {
  const observer = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
      if (entry.isIntersecting) {
        entry.target.style.opacity = '1';
        entry.target.style.transform = 'translateY(0)';
      }
    });
  }, { threshold: 0.1 });
  document.querySelectorAll('.product-card, .stat-card, .review-card').forEach(el => {
    el.style.opacity = '0';
    el.style.transform = 'translateY(20px)';
    el.style.transition = 'opacity 0.4s ease, transform 0.4s ease';
    observer.observe(el);
  });
}

let lastScroll = 0;
window.addEventListener('scroll', () => {
  const header = document.querySelector('.site-header');
  if (!header) return;
  const current = window.scrollY;
  if (current > 200 && current > lastScroll) {
    header.style.transform = 'translateY(-100%)';
    header.style.transition = 'transform 0.3s ease';
  } else {
    header.style.transform = 'translateY(0)';
  }
  lastScroll = current;
});
