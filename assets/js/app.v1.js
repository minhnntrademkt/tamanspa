/* Tâm An Spa — Interactive UI Logic (v1)
 * Vanilla JS, zero dependencies, accessible keyboard & screen-reader support
 */
(function () {
  'use strict';

  // 1. Mobile Navigation Drawer
  var menuBtn = document.querySelector('[data-menu-open]');
  var closeBtn = document.querySelector('[data-menu-close]');
  var drawer = document.getElementById('mobile-drawer');

  function setDrawerOpen(open) {
    if (!drawer || !menuBtn) return;
    drawer.classList.toggle('is-open', open);
    drawer.setAttribute('aria-hidden', open ? 'false' : 'true');
    menuBtn.setAttribute('aria-expanded', open ? 'true' : 'false');
    document.body.style.overflow = open ? 'hidden' : '';
    if (open && closeBtn) {
      closeBtn.focus();
    } else if (!open) {
      menuBtn.focus();
    }
  }

  if (menuBtn && drawer) {
    menuBtn.addEventListener('click', function () { setDrawerOpen(true); });
    if (closeBtn) closeBtn.addEventListener('click', function () { setDrawerOpen(false); });
    drawer.addEventListener('click', function (e) {
      if (e.target === drawer) setDrawerOpen(false);
    });
    drawer.querySelectorAll('a').forEach(function (link) {
      link.addEventListener('click', function () { setDrawerOpen(false); });
    });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && drawer.classList.contains('is-open')) {
        setDrawerOpen(false);
      }
    });
  }

  // 2. Service Category Tabs (with Left/Right keyboard nav)
  var tabs = Array.prototype.slice.call(document.querySelectorAll('[role="tab"][data-service-tab]'));
  var panels = Array.prototype.slice.call(document.querySelectorAll('[role="tabpanel"][data-service-panel]'));

  function activateTab(tabId, moveFocus) {
    tabs.forEach(function (tab) {
      var active = tab.getAttribute('data-service-tab') === tabId;
      tab.setAttribute('aria-selected', active ? 'true' : 'false');
      tab.setAttribute('tabindex', active ? '0' : '-1');
      if (active && moveFocus) tab.focus();
    });
    panels.forEach(function (panel) {
      var active = panel.getAttribute('data-service-panel') === tabId;
      panel.classList.toggle('is-active', active);
      if (active) {
        panel.removeAttribute('hidden');
      } else {
        panel.setAttribute('hidden', '');
      }
    });
  }

  tabs.forEach(function (tab, idx) {
    tab.addEventListener('click', function () {
      activateTab(tab.getAttribute('data-service-tab'), false);
    });
    tab.addEventListener('keydown', function (e) {
      var nextIdx = null;
      if (e.key === 'ArrowRight') nextIdx = (idx + 1) % tabs.length;
      if (e.key === 'ArrowLeft') nextIdx = (idx - 1 + tabs.length) % tabs.length;
      if (e.key === 'Home') nextIdx = 0;
      if (e.key === 'End') nextIdx = tabs.length - 1;
      if (nextIdx !== null) {
        e.preventDefault();
        activateTab(tabs[nextIdx].getAttribute('data-service-tab'), true);
      }
    });
  });

  // Jump links from Pain -> Solution cards to specific service tab
  document.querySelectorAll('[data-open-service]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      var targetId = btn.getAttribute('data-open-service');
      activateTab(targetId, false);
      var sec = document.getElementById('dich-vu');
      if (sec) sec.scrollIntoView({ behavior: 'smooth', block: 'start' });
    });
  });

  // 3. Pre-fill booking form from Service cards & Branch buttons
  var bookingSection = document.getElementById('dat-lich');
  var branchSelect = document.getElementById('booking-branch');
  var serviceSelect = document.getElementById('booking-service');
  var nameInput = document.getElementById('booking-name');
  var formEl = document.getElementById('booking-form');
  var successBox = document.getElementById('booking-success');

  function scrollToBooking(focusField) {
    if (formEl && successBox) {
      formEl.style.display = '';
      successBox.classList.remove('is-visible');
    }
    if (bookingSection) {
      bookingSection.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
    if (focusField) {
      window.setTimeout(function () { focusField.focus({ preventScroll: true }); }, 420);
    }
  }

  document.querySelectorAll('[data-select-service]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      var svc = btn.getAttribute('data-select-service');
      if (serviceSelect && svc) {
        var matched = Array.prototype.some.call(serviceSelect.options, function (opt) {
          return opt.value === svc;
        });
        if (matched) serviceSelect.value = svc;
      }
      scrollToBooking(nameInput);
    });
  });

  document.querySelectorAll('[data-select-branch]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      var br = btn.getAttribute('data-select-branch');
      if (branchSelect && br) branchSelect.value = br;
      scrollToBooking(nameInput);
    });
  });

  // 4. FAQ Accordion
  document.querySelectorAll('.faq-trigger').forEach(function (trigger) {
    trigger.addEventListener('click', function () {
      var item = trigger.closest('.faq-item');
      var expanded = trigger.getAttribute('aria-expanded') === 'true';
      trigger.setAttribute('aria-expanded', expanded ? 'false' : 'true');
      if (item) item.classList.toggle('is-open', !expanded);
    });
  });

  // 5. Minimal Booking Form Validation & Confirmation (Zero external secrets)
  if (formEl && successBox) {
    var phoneInput = document.getElementById('booking-phone');
    var noteInput = document.getElementById('booking-note');
    var errorEl = document.getElementById('booking-error');
    var summaryEl = document.getElementById('booking-summary');
    var zaloBtn = document.getElementById('booking-zalo-btn');
    var resetBtn = document.getElementById('booking-reset-btn');
    var copyBtn = document.getElementById('booking-copy-btn');
    var lastMessageText = '';

    formEl.addEventListener('submit', function (e) {
      e.preventDefault();
      var nameVal = (nameInput ? nameInput.value : '').trim();
      var phoneRaw = (phoneInput ? phoneInput.value : '').replace(/[\s.\-()]/g, '');
      var branchText = branchSelect ? branchSelect.options[branchSelect.selectedIndex].text : '';
      var serviceText = serviceSelect ? serviceSelect.options[serviceSelect.selectedIndex].text : '';
      var noteVal = (noteInput ? noteInput.value : '').trim();

      if (nameVal.length < 2) {
        if (errorEl) errorEl.textContent = 'Vui lòng nhập họ tên để Tâm An Spa xưng hô thuận tiện.';
        if (nameInput) nameInput.focus();
        return;
      }

      var vnPhoneOk = /^(0|\+84)[35789][0-9]{8}$/.test(phoneRaw);
      if (!vnPhoneOk) {
        if (errorEl) errorEl.textContent = 'Vui lòng nhập số điện thoại Việt Nam hợp lệ (10 số, bắt đầu bằng 0).';
        if (phoneInput) phoneInput.focus();
        return;
      }

      if (errorEl) errorEl.textContent = '';

      lastMessageText =
        'Đặt lịch Tâm An Spa\n' +
        '- Họ tên: ' + nameVal + '\n' +
        '- SĐT/Zalo: ' + phoneRaw + '\n' +
        '- Chi nhánh: ' + branchText + '\n' +
        '- Dịch vụ quan tâm: ' + serviceText +
        (noteVal ? '\n- Khung giờ / Ghi chú: ' + noteVal : '');

      if (summaryEl) {
        summaryEl.innerHTML = '';
        var rows = [
          ['Khách hàng', nameVal],
          ['SĐT / Zalo', phoneRaw],
          ['Chi nhánh', branchText],
          ['Dịch vụ', serviceText]
        ];
        if (noteVal) rows.push(['Ghi chú', noteVal]);
        rows.forEach(function (pair) {
          var line = document.createElement('div');
          var strong = document.createElement('strong');
          strong.textContent = pair[0] + ': ';
          line.appendChild(strong);
          line.appendChild(document.createTextNode(pair[1]));
          summaryEl.appendChild(line);
        });
      }

      if (zaloBtn) {
        var zaloBase = zaloBtn.getAttribute('data-zalo-base') || 'https://zalo.me/0704090351';
        zaloBtn.setAttribute('href', zaloBase);
      }

      formEl.style.display = 'none';
      successBox.classList.add('is-visible');
      successBox.focus();
    });

    if (copyBtn) {
      copyBtn.addEventListener('click', function () {
        if (!lastMessageText) return;
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(lastMessageText).then(function () {
            copyBtn.textContent = 'Đã sao chép nội dung';
            window.setTimeout(function () { copyBtn.textContent = 'Sao chép nội dung đặt lịch'; }, 2400);
          }).catch(function () {});
        }
      });
    }

    if (resetBtn) {
      resetBtn.addEventListener('click', function () {
        formEl.reset();
        formEl.style.display = '';
        successBox.classList.remove('is-visible');
        if (nameInput) nameInput.focus();
      });
    }
  }
})();
