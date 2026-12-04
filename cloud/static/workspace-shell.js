/* Workspace shell: workflow-ordered navigation, page context and accessibility state.
   Presentation only. Section IDs, form controls, requests and payroll logic are untouched. */
'use strict';
(() => {
    const nav = document.querySelector('body > .nav');
    if (!nav) return;
    const PRODUCT = 'AttendSift AI';
    // Reading order: overview, the three steps in the order they are done, then reference pages.
    const GROUPS = [
        {keys: ['overview']},
        {label: 'Quy trình', keys: ['employees', 'sync', 'export'], numbered: true},
        {label: 'Tra cứu và thiết lập', keys: ['history', 'settings']},
    ];
    const TITLES = {
        overview: 'Tổng quan', employees: 'Nhân viên', sync: 'Đồng bộ tin nhắn',
        export: 'Xuất chấm công', history: 'Lịch sử hành động', settings: 'Thiết lập',
    };
    const find = key => key === 'overview'
        ? nav.querySelector('#dashboard-nav')
        : nav.querySelector('.nav-item[data-section="' + key + '"]');
    const keyOf = button => button.id === 'dashboard-nav' ? 'overview' : button.dataset.section;

    for (const group of GROUPS) {
        const buttons = group.keys.map(find).filter(Boolean);
        if (!buttons.length) continue;
        if (group.label) {
            const label = document.createElement('span');
            label.className = 'nav-group-label';
            label.textContent = group.label;
            nav.append(label);
        }
        buttons.forEach((button, index) => {
            if (group.numbered) button.dataset.step = String(index + 1);
            nav.append(button);
        });
    }

    const pageLabel = document.getElementById('pageLabel');
    const skipLink = document.querySelector('.skip-link');
    const dashboard = document.getElementById('control-dashboard');
    const pages = [...document.querySelectorAll('.page')].filter(page => page.id);

    // The page on screen is the source of truth: the overview when it is open, otherwise the one
    // function page that is not hidden. Deriving the state from the DOM (not from which script
    // toggled `.active` last) keeps the marker right on the first click away from the overview.
    function currentButton() {
        if (dashboard && !dashboard.hidden) return find('overview');
        const page = pages.find(item => !item.hidden);
        return (page && find(page.id.replace(/-section$/, ''))) || nav.querySelector('.nav-item.active');
    }

    // Exactly one current page, exposed to assistive technology, the header and the tab title.
    function syncState() {
        const current = currentButton();
        nav.querySelectorAll('.nav-item').forEach(button => {
            const isCurrent = button === current;
            if (button.classList.contains('active') !== isCurrent) button.classList.toggle('active', isCurrent);
            if (!isCurrent) button.removeAttribute('aria-current');
            else if (button.getAttribute('aria-current') !== 'page') button.setAttribute('aria-current', 'page');
        });
        if (current) {
            const title = TITLES[keyOf(current)] || current.textContent.trim();
            if (pageLabel && pageLabel.textContent !== title) pageLabel.textContent = title;
            const documentTitle = title + ' · ' + PRODUCT;
            if (document.title !== documentTitle) document.title = documentTitle;
        }
        // The skip link must land on the region that is actually visible.
        if (skipLink) skipLink.setAttribute('href', dashboard && !dashboard.hidden ? '#control-dashboard' : '#main-content');
    }

    const observer = new MutationObserver(syncState);
    observer.observe(nav, {subtree: true, attributes: true, attributeFilter: ['class']});
    [dashboard, ...pages].filter(Boolean).forEach(node => observer.observe(node, {attributes: true, attributeFilter: ['hidden']}));
    window.addEventListener('pagehide', event => { if (!event.persisted) observer.disconnect(); });
    syncState();
})();
