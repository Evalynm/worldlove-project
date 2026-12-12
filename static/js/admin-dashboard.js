const sidebar = document.querySelector('#dashboard-sidebar');
const menuButton = document.querySelector('.mobile-menu-button');
const scrim = document.querySelector('[data-close-sidebar]');

function setSidebarOpen(open) {
  document.body.classList.toggle('sidebar-open', open);
  menuButton?.setAttribute('aria-expanded', String(open));
  menuButton?.setAttribute('aria-label', open ? 'Close dashboard navigation' : 'Open dashboard navigation');
  if (open) sidebar?.querySelector('a')?.focus();
}

menuButton?.addEventListener('click', () => {
  setSidebarOpen(menuButton.getAttribute('aria-expanded') !== 'true');
});

scrim?.addEventListener('click', () => setSidebarOpen(false));
sidebar?.querySelectorAll('a').forEach((link) => {
  link.addEventListener('click', () => setSidebarOpen(false));
});

document.addEventListener('keydown', (event) => {
  if (event.key === 'Escape' && document.body.classList.contains('sidebar-open')) {
    setSidebarOpen(false);
    menuButton?.focus();
  }
});
