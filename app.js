const menuButton = document.querySelector('.menu-toggle');
const navigation = document.querySelector('.primary-nav');
const navItems = [...document.querySelectorAll('.nav-item')];

document.addEventListener('click', (event) => {
  const target = event.target.closest('button, .button, [role="button"]');
  if (!target || target.matches(':disabled, [aria-disabled="true"]')) return;
  target.classList.remove('is-clicking');
  void target.offsetWidth;
  target.classList.add('is-clicking');
  window.setTimeout(() => target.classList.remove('is-clicking'), 260);
});

function setDropdown(item, open) {
  item.classList.toggle('is-open', open);
  item.querySelector('.nav-trigger').setAttribute('aria-expanded', String(open));
}

function closeDropdowns(except = null) {
  navItems.forEach((item) => {
    if (item !== except) setDropdown(item, false);
  });
}

function updateActiveLink() {
  const currentHash = location.hash || '#home';
  const links = [...navigation.querySelectorAll('a[href^="#"]')];
  links.forEach((link) => link.removeAttribute('aria-current'));
  navigation.querySelectorAll('.nav-item').forEach((item) => item.classList.remove('is-active'));
  const activeLink = links.find((link) => link.getAttribute('href') === currentHash) || links[0];
  activeLink.setAttribute('aria-current', 'page');
  activeLink.closest('.nav-item')?.classList.add('is-active');
}

menuButton.addEventListener('click', () => {
  const expanded = menuButton.getAttribute('aria-expanded') === 'true';
  menuButton.setAttribute('aria-expanded', String(!expanded));
  menuButton.setAttribute('aria-label', expanded ? 'Open navigation' : 'Close navigation');
  navigation.classList.toggle('open', !expanded);
  if (expanded) closeDropdowns();
});

navItems.forEach((item) => {
  const trigger = item.querySelector('.nav-trigger');
  trigger.addEventListener('click', () => {
    const open = !item.classList.contains('is-open');
    closeDropdowns(item);
    setDropdown(item, open);
  });

  item.addEventListener('pointerenter', () => {
    if (window.matchMedia('(hover: hover) and (pointer: fine)').matches) {
      closeDropdowns(item);
      setDropdown(item, true);
    }
  });
  item.addEventListener('pointerleave', () => {
    if (!item.matches(':focus-within')) setDropdown(item, false);
  });
  item.addEventListener('focusout', (event) => {
    if (!item.contains(event.relatedTarget)) setDropdown(item, false);
  });
});

navigation.querySelectorAll('a').forEach((link) => {
  link.addEventListener('click', () => {
    closeDropdowns();
    navigation.classList.remove('open');
    menuButton.setAttribute('aria-expanded', 'false');
    menuButton.setAttribute('aria-label', 'Open navigation');
    updateActiveLink();
  });
});

window.addEventListener('hashchange', updateActiveLink);
document.addEventListener('keydown', (event) => {
  if (event.key === 'Escape') {
    const openItem = navItems.find((item) => item.classList.contains('is-open'));
    if (openItem) {
      setDropdown(openItem, false);
      openItem.querySelector('.nav-trigger').focus();
    } else if (navigation.classList.contains('open')) {
      navigation.classList.remove('open');
      menuButton.setAttribute('aria-expanded', 'false');
      menuButton.setAttribute('aria-label', 'Open navigation');
      menuButton.focus();
    }
  }
});
document.addEventListener('pointerdown', (event) => {
  if (!navigation.contains(event.target) && !menuButton.contains(event.target)) closeDropdowns();
  if (!navigation.contains(event.target) && !menuButton.contains(event.target) && navigation.classList.contains('open')) {
    navigation.classList.remove('open');
    menuButton.setAttribute('aria-expanded', 'false');
    menuButton.setAttribute('aria-label', 'Open navigation');
  }
});
updateActiveLink();

document.querySelectorAll('[data-open-modal]').forEach((button) => {
  button.addEventListener('click', () => {
    const modal = document.getElementById(button.dataset.openModal);
    if (modal && typeof modal.showModal === 'function') modal.showModal();
  });
});

document.querySelectorAll('.site-modal').forEach((modal) => {
  modal.querySelector('.modal-close').addEventListener('click', () => modal.close());
  modal.querySelectorAll('a[href^="#"]').forEach((link) => {
    link.addEventListener('click', () => modal.close());
  });
  modal.addEventListener('click', (event) => {
    if (event.target === modal) modal.close();
  });
});

const contactForm = document.querySelector('#contact-form');
const toast = document.querySelector('.toast');

function announce(message) {
  toast.textContent = message;
  toast.classList.add('show');
  window.clearTimeout(announce.timeout);
  announce.timeout = window.setTimeout(() => toast.classList.remove('show'), 4500);
}

const chatToggle = document.querySelector('.chat-toggle');
const chatPanel = document.querySelector('#chat-panel');
const chatInput = document.querySelector('#chat-input');
const chatMessages = document.querySelector('#chat-messages');
const chatForm = document.querySelector('#chat-form');

function setChatOpen(open) {
  if (!chatToggle || !chatPanel) return;
  chatToggle.setAttribute('aria-expanded', String(open));
  chatPanel.hidden = !open;
  chatPanel.setAttribute('aria-hidden', String(!open));
  if (open) chatInput.focus();
  else chatToggle.focus();
}

function addChatMessage(text, type, link = null) {
  const message = document.createElement('div');
  message.className = `chat-message ${type}-message`;
  const paragraph = document.createElement('p');
  paragraph.textContent = text;
  message.append(paragraph);
  if (link) {
    const action = document.createElement('a');
    action.className = 'chat-action';
    action.href = link.href;
    action.textContent = link.label;
    const icon = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    icon.classList.add('ui-icon');
    icon.setAttribute('aria-hidden', 'true');
    const use = document.createElementNS('http://www.w3.org/2000/svg', 'use');
    use.setAttribute('href', '#icon-arrow-up-right');
    icon.append(use);
    action.append(icon);
    message.append(action);
  }
  chatMessages.append(message);
  chatMessages.scrollTop = chatMessages.scrollHeight;
}

function getChatReply(question) {
  const text = question.toLowerCase();
  if (/donat|mpesa|m-pesa|payment|give money|contribut/.test(text)) {
    return { text: 'The website is not accepting donations yet. M-Pesa checkout is not active, so please do not send money using unverified instructions.', link: { label: 'See donation information', href: '#give' } };
  }
  if (/volunteer|volunteering|join the team|sign up/.test(text)) {
    return { text: 'Volunteer applications are not open yet. The site explains that a safe application process is still being prepared.', link: { label: 'Explore ways to get involved', href: '#get-involved' } };
  }
  if (/partner|partnership|organization|organisation/.test(text)) {
    return { text: 'The partner section lists organizations approved for display. Specific shared activities are pending confirmation, and partnership applications are not being collected until secure storage is configured.', link: { label: 'View our partners', href: '#partners' } };
  }
  if (/cause|homeless|street child|children|refugee|war|family|families|help people|support people/.test(text)) {
    return { text: 'The causes section describes support areas including homelessness, street-connected children, conflict-affected communities, refugees, and vulnerable families. These pages describe intended areas of support, not verified live programs.', link: { label: 'Explore our causes', href: '#causes' } };
  }
  if (/founder|founders|leadership|director/.test(text)) {
    return { text: 'Founder names, titles, portraits, and biographies have not been supplied for publication. The section contains unpublished profile templates.', link: { label: 'Meet our founders', href: '#team' } };
  }
  if (/contact|email|phone|message|reach you/.test(text)) {
    return { text: 'Email WORLD LOVE at ngugimichael187@gmail.com, or use the WhatsApp contact details on the Contact section. Please do not include sensitive personal information.', link: { label: 'View contact information', href: '#contact' } };
  }
  if (/privacy|policy|policies|terms|data/.test(text)) {
    return { text: 'The policies page is a draft for organizational and legal review. It describes current website limitations and needs confirmed organization contact and legal details before final publication.', link: { label: 'Read draft policies', href: 'policies.html' } };
  }
  if (/story|stories|news|photo|gallery|success/.test(text)) {
    return { text: 'The stories and gallery sections share the organization’s approach. Images are illustrative and are not presented as evidence of a specific WORLD LOVE program.', link: { label: 'Browse stories and gallery', href: '#stories' } };
  }
  if (/campaign|fundrais|raised|impact|result/.test(text)) {
    return { text: 'No verified live fundraising campaigns or campaign totals are published yet. Updates will appear when confirmed records are available.', link: { label: 'See campaign information', href: '#campaigns' } };
  }
  if (/hello|hi\b|hey\b|help/.test(text)) {
    return { text: 'I can help with causes, donations, volunteering, partnerships, founders, stories, and policies. Ask me about one of those topics.' };
  }
  return { text: 'I can help you find information about causes, donations, volunteering, partnerships, founders, stories, and policies. I don’t have details beyond what is published on this website.' };
}

function submitChatQuestion(question) {
  const cleaned = question.trim();
  if (!cleaned) return;
  addChatMessage(cleaned, 'user');
  const reply = getChatReply(cleaned);
  addChatMessage(reply.text, 'bot', reply.link);
}

chatToggle?.addEventListener('click', () => setChatOpen(chatToggle.getAttribute('aria-expanded') !== 'true'));
document.querySelector('.chat-close')?.addEventListener('click', () => setChatOpen(false));
chatForm?.addEventListener('submit', (event) => {
  event.preventDefault();
  submitChatQuestion(chatInput.value);
  chatForm.reset();
  chatInput.focus();
});
document.querySelectorAll('[data-chat-question]').forEach((button) => {
  button.addEventListener('click', () => submitChatQuestion(button.dataset.chatQuestion));
});
document.addEventListener('keydown', (event) => {
  if (event.key === 'Escape' && chatPanel && !chatPanel.hidden) setChatOpen(false);
});
document.addEventListener('pointerdown', (event) => {
  if (chatPanel && !chatPanel.hidden && !document.querySelector('#website-chat').contains(event.target)) setChatOpen(false);
});

async function postJsonForm(form) {
  const csrfToken = form.querySelector('[name="csrfmiddlewaretoken"]')?.value;
  const response = await fetch(form.dataset.endpoint, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrfToken || '' },
    body: JSON.stringify(Object.fromEntries(new FormData(form)))
  });
  const result = await response.json();
  if (!response.ok || !result.ok) {
    const fieldErrors = Object.values(result.errors || {}).flat().map((item) => item.message).find(Boolean);
    throw new Error(result.message || fieldErrors || 'The request could not be completed.');
  }
  return result;
}

function bindAsyncForm(form, status, pendingMessage) {
  if (!form || !status) return;
  const submitButton = form.querySelector('[type="submit"]');
  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    if (!form.reportValidity()) return;
    submitButton.disabled = true;
    status.textContent = pendingMessage;
    try {
      const result = await postJsonForm(form);
      status.textContent = result.message;
      form.reset();
    } catch (error) {
      status.textContent = error.message;
    } finally {
      submitButton.disabled = false;
    }
  });
}

bindAsyncForm(contactForm, document.querySelector('#form-status'), 'Sending your message...');
bindAsyncForm(document.querySelector('#partner-form'), document.querySelector('#partner-form-status'), 'Submitting your enquiry...');
bindAsyncForm(document.querySelector('#volunteer-form'), document.querySelector('#volunteer-form-status'), 'Submitting your application...');
bindAsyncForm(document.querySelector('#donation-form'), document.querySelector('#donation-form-status'), 'Sending a secure M-Pesa prompt...');
const shareUrl = /^https?:$/.test(window.location.protocol) ? window.location.href : '';
const shareText = 'WORLD LOVE — Love has no borders.';
document.querySelectorAll('[data-share-platform]').forEach((link) => {
  const platform = link.dataset.sharePlatform;
  const shareTargets = {
    facebook: `https://www.facebook.com/sharer/sharer.php?u=${encodeURIComponent(shareUrl)}`,
    x: `https://twitter.com/intent/tweet?text=${encodeURIComponent(shareText)}&url=${encodeURIComponent(shareUrl)}`,
    whatsapp: `https://wa.me/?text=${encodeURIComponent(`${shareText} ${shareUrl}`)}`
  };
  if (shareTargets[platform] && shareUrl) {
    link.href = shareTargets[platform];
  } else {
    link.href = '#contact';
    link.setAttribute('aria-disabled', 'true');
    link.addEventListener('click', (event) => {
      event.preventDefault();
      announce('Social sharing links will activate when the website is hosted publicly.');
    });
  }
});

const revealTargets = document.querySelectorAll(
  '.proof-strip article, .organization-grid article, .founder-card, .founder-message, .cause-card, .campaign-art, .campaign-copy, .campaign-status, .story-card, .story-updates article, .gallery-grid figure, .values-grid article, .volunteer-inner, .involved-copy, .fundraise-note, .contact-form-panel'
);

if (
  'IntersectionObserver' in window &&
  !window.matchMedia('(prefers-reduced-motion: reduce)').matches
) {
  const revealObserver = new IntersectionObserver((entries, observer) => {
    entries.forEach((entry) => {
      if (entry.isIntersecting) {
        entry.target.classList.remove('is-pending');
        entry.target.classList.add('is-visible');
        observer.unobserve(entry.target);
      }
    });
  }, { threshold: 0.12, rootMargin: '0px 0px -32px 0px' });

  revealTargets.forEach((element, index) => {
    element.classList.add('reveal-item', 'is-pending');
    element.style.setProperty('--reveal-delay', `${(index % 4) * 70}ms`);
    revealObserver.observe(element);
  });
}

const impactCounters = document.querySelectorAll('[data-count]');
const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

function showImpactTotals() {
  impactCounters.forEach((counter) => {
    const total = Number(counter.dataset.count);
    if (!Number.isFinite(total)) return;
    if (reducedMotion) {
      counter.textContent = `${total}+`;
      return;
    }

    const duration = 1600;
    const start = performance.now();
    function updateCount(now) {
      const progress = Math.min((now - start) / duration, 1);
      const easedProgress = 1 - (1 - progress) ** 3;
      counter.textContent = `${Math.round(total * easedProgress)}+`;
      if (progress < 1) window.requestAnimationFrame(updateCount);
    }
    window.requestAnimationFrame(updateCount);
  });
}

const impactSection = document.querySelector('.impact-band');
if (impactSection && impactCounters.length) {
  if ('IntersectionObserver' in window && !reducedMotion) {
    const counterObserver = new IntersectionObserver((entries, observer) => {
      if (entries.some((entry) => entry.isIntersecting)) {
        showImpactTotals();
        observer.disconnect();
      }
    }, { threshold: 0.25 });
    counterObserver.observe(impactSection);
  } else {
    showImpactTotals();
  }
}

document.getElementById('year').textContent = new Date().getFullYear();
