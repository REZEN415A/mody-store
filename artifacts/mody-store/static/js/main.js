/* ─────────────────────────────────────────────
   MODY STORE — MAIN JAVASCRIPT
   ───────────────────────────────────────────── */

// ── CART BADGE ──
function updateCartBadge(count) {
  const badge = document.getElementById('cart-badge');
  if (badge) {
    badge.textContent = count;
    badge.style.transform = 'scale(1.4)';
    setTimeout(() => badge.style.transform = 'scale(1)', 300);
  }
}

// ── TOAST ──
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

// ── MODAL ──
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

// ── QUICK ADD (no size/color selection needed) ──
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
        showToast(`${name} added to cart!`, 'success');
      } else {
        showToast(d.error || 'Could not add item', 'error');
      }
    })
    .catch(() => showToast('Network error. Please try again.', 'error'));
}

// ── SLIDER ──
function slideLeft(trackId) {
  const track = document.getElementById(trackId);
  if (track) track.scrollBy({ left: -900, behavior: 'smooth' });
}
function slideRight(trackId) {
  const track = document.getElementById(trackId);
  if (track) track.scrollBy({ left: 900, behavior: 'smooth' });
}

// ── PASSWORD TOGGLE ──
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

// ── AUTO DISMISS FLASH ──
document.addEventListener('DOMContentLoaded', () => {
  const flashes = document.querySelectorAll('.flash');
  flashes.forEach((flash, i) => {
    setTimeout(() => {
      flash.style.opacity = '0';
      flash.style.transform = 'translateX(100%)';
      flash.style.transition = '0.4s ease';
      setTimeout(() => flash.remove(), 400);
    }, 4000 + i * 500);
  });
});

// ── LAZY LOAD ──
if ('IntersectionObserver' in window) {
  const io = new IntersectionObserver((entries, obs) => {
    entries.forEach(entry => {
      if (entry.isIntersecting) {
        const img = entry.target;
        if (img.dataset.src) {
          img.src = img.dataset.src;
          img.removeAttribute('data-src');
        }
        obs.unobserve(img);
      }
    });
  });
  document.querySelectorAll('img[data-src]').forEach(img => io.observe(img));
}

// ── SMOOTH SCROLL ──
document.querySelectorAll('a[href^="#"]').forEach(a => {
  a.addEventListener('click', e => {
    const target = document.querySelector(a.getAttribute('href'));
    if (target) {
      e.preventDefault();
      target.scrollIntoView({ behavior: 'smooth' });
    }
  });
});

// ── HEADER SCROLL ──
let lastScroll = 0;
window.addEventListener('scroll', () => {
  const header = document.querySelector('.site-header');
  if (!header) return;
  const current = window.scrollY;
  if (current > 200 && current > lastScroll) {
    header.style.transform = 'translateY(-100%)';
  } else {
    header.style.transform = 'translateY(0)';
  }
  lastScroll = current;
});

// ── CARD ANIMATIONS ──
document.addEventListener('DOMContentLoaded', () => {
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
});

// ── SEARCH AUTOCOMPLETE HINT ──
const searchInput = document.querySelector('.search-form input');
if (searchInput) {
  let timer;
  searchInput.addEventListener('input', () => {
    clearTimeout(timer);
  });
}
