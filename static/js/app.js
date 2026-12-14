const menuButton = document.querySelector('.menu-toggle');
const navigation = document.querySelector('.primary-nav');
const navItems = [...document.querySelectorAll('.nav-item')];

const heroSlides = [...document.querySelectorAll('.hero-image')];
if (heroSlides.length > 1) {
  let activeHeroSlide = 0;
  window.setInterval(() => {
    heroSlides[activeHeroSlide].classList.remove('is-active');
    heroSlides[activeHeroSlide].setAttribute('aria-hidden', 'true');
    activeHeroSlide = (activeHeroSlide + 1) % heroSlides.length;
    heroSlides[activeHeroSlide].classList.add('is-active');
    heroSlides[activeHeroSlide].setAttribute('aria-hidden', 'false');
  }, 3000);
}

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
    if (modal && typeof modal.showModal === 'function') {
      const campaignSelect = modal.querySelector('[name="campaign"]');
      if (campaignSelect) campaignSelect.value = button.dataset.campaign || '';
      modal.showModal();
    }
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
  const links = Array.isArray(link) ? link : (link ? [link] : []);
  if (links.length) {
    const actions = document.createElement('div');
    actions.className = 'chat-actions';
    links.forEach((item) => {
      const action = document.createElement('a');
      action.className = 'chat-action';
      action.href = item.href;
      action.textContent = item.label;
      const icon = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
      icon.classList.add('ui-icon');
      icon.setAttribute('aria-hidden', 'true');
      const use = document.createElementNS('http://www.w3.org/2000/svg', 'use');
      use.setAttribute('href', '#icon-arrow-up-right');
      icon.append(use);
      action.append(icon);
      actions.append(action);
    });
    message.append(actions);
  }
  chatMessages.append(message);
  chatMessages.scrollTop = chatMessages.scrollHeight;
}

function getChatReply(question) {
  const text = question.toLowerCase();
  if (/donat|mpesa|m-pesa|payment|give money|contribut/.test(text)) {
    return { text: 'Visit the Give section to see the current donation options. If payment instructions are not displayed there, online giving is not available yet. Never share your M-Pesa PIN.', link: { label: 'Go to Give', href: '#give' } };
  }
  if (/volunteer|volunteering|join the team|sign up/.test(text)) {
    return { text: 'Explore volunteer opportunities in Get Involved, then choose "I am interested" to send an application. The team will review it and contact you.', link: { label: 'Explore volunteering', href: '#get-involved' } };
  }
  if (/partner|partnership|organization|organisation/.test(text)) {
    return { text: 'See the organizations listed in Partners, or choose "Partner With Us" to send an enquiry. Enquiries are saved for staff review; sending one does not automatically approve a partnership.', link: { label: 'View partner information', href: '#partners' } };
  }
  if (/cause|homeless|street child|children|refugee|war|family|families|help people|support people/.test(text)) {
    return { text: 'Our causes section explains areas WORLD LOVE hopes to support, including homelessness, children, conflict-affected communities, refugees, and vulnerable families. It does not claim every area has an active program.', link: { label: 'Explore our causes', href: '#causes' } };
  }
  if (/founder|founders|leadership|director/.test(text)) {
    return { text: 'Meet WORLD LOVE co-founders and learn about the leadership behind the organization in the Our Team section.', link: { label: 'Meet the team', href: '#team' } };
  }
  if (/contact|email|phone|message|reach you/.test(text)) {
    return { text: 'Email WORLD LOVE at ngugimichael187@gmail.com, call or WhatsApp +254 792 662 203, or send a message using the contact form.', link: { label: 'Go to Contact', href: '#contact' } };
  }
  if (/privacy|policy|policies|terms|data/.test(text)) {
    return { text: 'The Policies page explains the site privacy, terms, and current limitations. It is still a draft and should be read with that in mind.', link: { label: 'Read our policies', href: 'policies/' } };
  }
  if (/story|stories|news|photo|gallery|success/.test(text)) {
    return { text: 'The stories and gallery sections share the organization’s approach. Images are illustrative and are not presented as evidence of a specific WORLD LOVE program.', link: { label: 'Browse stories and gallery', href: '#stories' } };
  }
  if (/campaign|fundrais|raised|impact|result/.test(text)) {
    return { text: 'The Campaigns section shares campaign information and verified updates when available. You can also find the impact overview near the top of the homepage.', link: [{ label: 'View campaigns', href: '#campaigns' }, { label: 'See our impact', href: '#impact' }] };
  }
  if (/mission|vision|values|belief|what is world love|who are you|about world love|about us/.test(text)) {
    return { text: 'WORLD LOVE is a humanitarian initiative built around compassion, dignity, and helping people find a way forward. The About section shares our story, mission, and vision.', link: [{ label: 'Our story', href: '#about' }, { label: 'Our mission', href: '#mission' }, { label: 'Our vision', href: '#vision' }] };
  }
  if (/where|navigate|menu|find|website|page|section|start/.test(text)) {
    return { text: 'Here are quick ways to explore: learn about our story and mission, browse causes and campaigns, find ways to get involved, or contact the team. What would you like to see?', link: [{ label: 'Our story', href: '#about' }, { label: 'Causes', href: '#causes' }, { label: 'Campaigns', href: '#campaigns' }, { label: 'Contact', href: '#contact' }] };
  }
  if (/hello|hi\b|hey\b|help|good morning|good afternoon|good evening/.test(text)) {
    return { text: 'Hi, welcome to WORLD LOVE! I can help you learn about our humanitarian work and find your way around the site. Choose a section below or ask me a question.', link: [{ label: 'About us', href: '#about' }, { label: 'Causes', href: '#causes' }, { label: 'Get involved', href: '#get-involved' }, { label: 'Contact', href: '#contact' }] };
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

async function parseJsonResponse(response) {
  if (!response.headers.get('content-type')?.includes('application/json')) {
    if (response.status === 403) throw new Error('The security check expired. Refresh the page and try again.');
    if (response.status >= 500) throw new Error('The server could not save your message right now. Please try again later.');
    throw new Error(`The server returned an unexpected response (${response.status}). Please refresh and try again.`);
  }
  try {
    return await response.json();
  } catch {
    throw new Error('The server sent an unreadable response. Please try again.');
  }
}

async function postJsonForm(form) {
  let csrfToken = form.querySelector('[name="csrfmiddlewaretoken"]')?.value;
  if (!csrfToken) {
    const csrfResponse = await fetch('/contact/csrf/', { credentials: 'same-origin' });
    if (!csrfResponse.ok) throw new Error('The contact service could not be reached. Open the site through its Django server, then try again.');
    const csrfData = await parseJsonResponse(csrfResponse);
    csrfToken = csrfData.csrfToken;
  }
  const response = await fetch(form.dataset.endpoint, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrfToken || '' },
    credentials: 'same-origin',
    body: JSON.stringify(Object.fromEntries(new FormData(form)))
  });
  const result = await parseJsonResponse(response);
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
      if (result.status_url) {
        window.location.assign(result.status_url);
        return;
      }
      status.textContent = result.message;
      if (form === contactForm) announce(result.message);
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
bindAsyncForm(document.querySelector('#donor-application-form'), document.querySelector('#donor-application-status'), 'Submitting your donor application...');
bindAsyncForm(document.querySelector('#donation-form'), document.querySelector('#donation-form-status'), 'Submitting your donation...');
const donationForm = document.querySelector('#donation-form');
if (donationForm) {
  const paymentChoice = donationForm.querySelectorAll('[name="payment_choice"]');
  const paymentMethod = donationForm.querySelector('#payment-method-value');
  const manualPaymentType = donationForm.querySelector('#manual-payment-type');
  const manualChannelChoice = donationForm.querySelector('#manual-channel-choice');
  const referenceField = document.querySelector('#transaction-reference-field');
  const referenceInput = referenceField?.querySelector('input');
  const paybillInstructions = document.querySelector('#paybill-instructions');
  const tillInstructions = document.querySelector('#till-instructions');
  const amountInput = document.querySelector('#donation-amount');
  const submitButton = donationForm.querySelector('[type="submit"]');
  const updatePaymentMethod = () => {
    const selectedChoice = donationForm.querySelector('[name="payment_choice"]:checked');
    const method = selectedChoice?.value === 'manual'
      ? (manualPaymentType?.value || donationForm.dataset.manualMethod || paymentMethod.value)
      : (selectedChoice?.value || paymentMethod.value);
    paymentMethod.value = method;
    const manual = method !== 'stk_push';
    if (manualChannelChoice) manualChannelChoice.hidden = !manual;
    referenceField.hidden = !manual;
    referenceInput.required = manual;
    if (paybillInstructions) paybillInstructions.hidden = method !== 'manual_paybill';
    if (tillInstructions) tillInstructions.hidden = method !== 'manual_till';
    const submitLabel = submitButton.querySelector('span');
    if (submitLabel) {
      submitLabel.textContent = method === 'stk_push' ? 'Continue with M-Pesa' : 'Submit payment reference';
    } else {
      submitButton.textContent = method === 'stk_push' ? 'Pay with M-Pesa' : 'Submit payment reference';
    }
    donationForm.querySelectorAll('[data-amount]').forEach((button) => {
      button.setAttribute('aria-pressed', String(amountInput.value === button.dataset.amount));
    });
    document.querySelectorAll('[data-manual-amount]').forEach((label) => {
      label.textContent = amountInput.value ? Number(amountInput.value).toLocaleString('en-KE') : 'your selected amount';
    });
  };
  paymentChoice.forEach((choice) => choice.addEventListener('change', updatePaymentMethod));
  manualPaymentType?.addEventListener('change', updatePaymentMethod);
  amountInput.addEventListener('input', updatePaymentMethod);
  donationForm.querySelectorAll('[data-amount]').forEach((button) => {
    button.addEventListener('click', () => {
      amountInput.value = button.dataset.amount;
      updatePaymentMethod();
    });
  });
  updatePaymentMethod();
}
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
