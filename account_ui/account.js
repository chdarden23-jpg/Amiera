'use strict';
(() => {
  const base = '/api/member-account/';
  const $ = (id) => document.getElementById(id);
  const text = (tag, content) => {
    const element = document.createElement(tag);
    element.textContent = content;
    return element;
  };
  function setStatus(container, message = '', error = false) {
    let status = container.querySelector('.status');
    if (!status) {
      status = text('p', '');
      status.className = 'status';
      status.setAttribute('aria-live', 'polite');
      container.append(status);
    }
    status.textContent = message;
    status.dataset.error = String(error);
  }
  function safeUrl(value, external = false) {
    if (typeof value !== 'string' || !value.length) return '';
    try {
      const url = new URL(value, location.origin);
      return url.origin === location.origin || (external && url.protocol === 'https:') ? url.href : '';
    } catch (_) { return ''; }
  }
  function link(label, url, external = false) {
    const href = safeUrl(url, external);
    if (!href) return text('span', label);
    const anchor = text('a', label);
    anchor.href = href;
    return anchor;
  }
  function action(label, fn) {
    const button = text('button', label);
    button.type = 'button';
    button.addEventListener('click', () => fn(button));
    return button;
  }
  async function api(path, method = 'GET', data) {
    const response = await fetch(path.startsWith('/') ? path : base + path, {
      method, credentials: 'same-origin', cache: 'no-store',
      headers: {'Accept':'application/json', 'X-Requested-With':'XMLHttpRequest',
        ...(data === undefined ? {} : {'Content-Type':'application/json'})},
      ...(data === undefined ? {} : {body:JSON.stringify(data)})
    });
    if (response.status === 401) {
      location.assign('/login');
      throw new Error('Please sign in again.');
    }
    const payload = await response.json().catch(() => null);
    if (!response.ok || (payload === null && response.status !== 204)) {
      const detail = payload?.detail;
      const msg = response.status < 500 && typeof detail === 'string' ? detail : 'This action could not be completed. Please try again.';
      throw new Error(msg);
    }
    return payload || {};
  }
  async function run(container, button, fn) {
    if (button?.disabled) return;
    if (button) button.disabled = true;
    setStatus(container);
    try { await fn(); }
    catch (error) { setStatus(container, error.message || 'Please try again.', true); }
    finally { if (button) button.disabled = false; }
  }
  function settleOnOpen(id, container, fn) {
    const details = $(id);
    let loaded = false;
    let loading = false;
    const go = async () => {
      if (!details.open || loaded || loading) return;
      loading = true;
      setStatus(container, 'Loading…');
      try {
        await fn();
        loaded = true;
        setStatus(container);
      } catch (err) {
        setStatus(container, err.message || 'Could not load this section.', true);
      } finally {
        loading = false;
      }
    };
    details.addEventListener('toggle', go);
    if (details.open) go();
  }
  function appendList(parent, items, render) {
    const list = document.createElement('ul');
    for (const item of items || []) {
      const li = document.createElement('li');
      render(li, item);
      list.append(li);
    }
    if (list.childElementCount) parent.append(list);
    return list;
  }
  function metrics(parent, pairs) {
    const dl = document.createElement('dl');
    for (const [name, value] of pairs) {
      if (value == null || value === '') continue;
      const row = document.createElement('div');
      row.append(text('dt', name), text('dd', String(value)));
      dl.append(row);
    }
    if (dl.childElementCount) parent.append(dl);
  }
  function date(value) {
    if (!value) return '';
    const obj = typeof value === 'number' ? new Date(value * 1000) : new Date(value);
    if (Number.isNaN(obj.getTime())) return '';
    return new Intl.DateTimeFormat(undefined, {dateStyle:'medium', ...(/^\d{4}-\d{2}-\d{2}$/.test(String(value)) ? {timeZone:'UTC'} : {})}).format(obj);
  }
  function money(cents, currency) {
    if (cents == null || !currency) return '';
    try {
      const fmt = new Intl.NumberFormat(undefined, {style:'currency',currency});
      return fmt.format(cents / 10 ** fmt.resolvedOptions().maximumFractionDigits);
    } catch (_) { return ''; }
  }
  const display = (value) => typeof value === 'string' ? value.replace(/_/g, ' ').replace(/^./, c => c.toUpperCase()) : value;

  const directory = $('directory-form');
  directory.addEventListener('submit', (event) => {
    event.preventDefault();
    run(directory, event.submitter, async () => {
      const results = $('directory-results');
      results.replaceChildren();
      setStatus(directory, 'Finding tools…');
      const value = await api('directory', 'POST', {query:directory.elements.query.value.trim()});
      setStatus(directory, value.message || '');
      if (!value.urgent) appendList(results, value.recommendations, (li, item) => {
        li.append(link(item.title, item.url), text('small', item.description || ''));
      });
    });
  });

  const profile = $('profile-form');
  function fillProfile(value) {
    for (const key of ['email','full_name','preferred_name']) profile.elements[key].value = value[key] || '';
  }
  profile.querySelector('button').disabled = true;
  settleOnOpen('personal-profile', profile, async () => {
    const value = await api('profile'); fillProfile(value); setupEmail(value);
    profile.querySelector('button').disabled = false;
  });
  profile.addEventListener('submit', (event) => {
    event.preventDefault();
    run(profile, event.submitter, async () => {
      fillProfile(await api('profile', 'PATCH', {
        full_name:profile.elements.full_name.value, preferred_name:profile.elements.preferred_name.value
      }));
      setStatus(profile, 'Profile saved.');
    });
  });
  const password = $('password-form');
  password.addEventListener('submit', (event) => {
    event.preventDefault();
    run(password, event.submitter, async () => {
      await api('password', 'POST', {
        current_password:password.elements.current_password.value, new_password:password.elements.new_password.value
      });
      password.reset(); setStatus(password, 'Password changed.');
    });
  });

  let billingPromise;
  function billing() {
    billingPromise ??= api('billing').catch(err => { billingPromise = undefined; throw err; });
    return billingPromise;
  }
  const billingPanel = $('billing-panel');
  function invoices(value) {
    appendList(billingPanel, value.invoices, (li, invoice) => {
      const label = [invoice.number ? 'Invoice ' + invoice.number : 'Invoice',
        date(invoice.created_at), money(invoice.paid_cents, invoice.currency), display(invoice.status)].filter(Boolean).join(' · ');
      li.append(link(label, invoice.invoice_url, true));
      if (invoice.invoice_pdf) {
        const pdf = link('Download Invoice', invoice.invoice_pdf, true);
        li.append(text('br', ''), pdf);
      }
    });
    if (value.next_invoice_cursor) billingPanel.append(action('Load More Invoices', async button => {
      await run(billingPanel, button, async () => {
        const next = await api('billing?after=' + encodeURIComponent(value.next_invoice_cursor));
        button.remove(); invoices(next);
      });
    }));
  }
  settleOnOpen('membership-information', billingPanel, async () => {
    const value = await billing();
    billingPanel.replaceChildren();
    const sub = value.subscription || {}, card = value.payment_method || {};
    const interval = sub.billing_interval_count > 1 ? ' · every ' + sub.billing_interval_count + ' intervals' : '';
    metrics(billingPanel, [
      ['Membership', value.membership?.label], ['Access', value.membership?.active === true ? 'Active' : value.membership?.active === false ? 'Inactive' : ''],
      ['Plan', sub.plan], ['Subscription Status', display(sub.status)], ['Billing Cycle', sub.billing_cycle ? display(sub.billing_cycle) + interval : ''],
      ['Subscription Price', money(sub.price_cents, sub.currency)], ['Next Renewal', date(sub.renews_at)], ['Access Ends', date(sub.ends_at)],
      ['Payment Method', [display(card.brand || card.type), card.last4 ? 'ending in ' + card.last4 : ''].filter(Boolean).join(' ')]
    ]);
    if (value.can_manage_billing) {
      billingPanel.append(action('Manage Subscription', button => run(billingPanel, button, async () => {
        const result = await api('/api/membership/portal', 'POST', {});
        const url = safeUrl(result.url, true);
        if (!url) throw new Error('The billing portal is unavailable.');
        location.assign(url);
      })));
      billingPanel.append(text('small', 'Manage or cancel your subscription, or update your payment method.'));
    }
    if (value.invoices?.length) billingPanel.append(text('h2', 'Billing History'));
    invoices(value);
    if (value.billing_data_status && !['available','ok','not_applicable','no_subscription'].includes(value.billing_data_status)) {
      billingPanel.append(text('small','Some billing details are currently unavailable.'));
    }
  });
  const benefits = $('benefits-panel');
  settleOnOpen('member-benefits', benefits, async () => {
    const value = await billing(); benefits.replaceChildren();
    if (!value.benefits?.length) benefits.append(text('p', 'No additional membership benefits are listed for your account.'));
    appendList(benefits, value.benefits, (li,item) => {
      li.append(text('strong', item.label || 'Member Benefit'));
      const info = [display(item.source), item.percent_off != null ? item.percent_off + '% off' : money(item.discount_cents, item.currency),
        item.expires_at ? 'Ends ' + date(item.expires_at) : ''].filter(Boolean);
      if (info.length) li.append(text('small', info.join(' · ')));
    });
  });

  const progress = $('progress-panel');
  settleOnOpen('my-progress', progress, async () => {
    const now = new Date();
    const localDate = [now.getFullYear(), String(now.getMonth() + 1).padStart(2,'0'), String(now.getDate()).padStart(2,'0')].join('-');
    const value = await api('progress?local_date=' + localDate); progress.replaceChildren();
    metrics(progress, [
      ['Current Check-In Streak', value.check_in_streak], ['Longest Check-In Streak', value.longest_check_in_streak],
      ['Completed Journaling Sessions', value.completed_journals], ['Active Routines', value.routines?.active],
      ['Routine Steps Completed Today', value.routines?.completed_steps_today], ['Routine Steps Scheduled Today', value.routines?.total_steps_today],
      ['Routine Completion Days (Last 28 Days)', value.routines?.completed_days], ['Active Goals', value.goals?.active], ['Completed Goals', value.goals?.completed]
    ]);
    for (const [header, key] of [['Achievements','achievements'], ['Personal Milestones','milestones'], ['Progress Reports','reports']]) {
      if (!value[key]?.length) continue;
      progress.append(text('h2', header));
      appendList(progress, value[key], (li,item) => {
        li.append(link(item.title,item.url));
        if (item.date) li.append(text('small',date(item.date)));
      });
    }
  });
  const library = $('library-panel');
  function showLibrary(value) {
    library.replaceChildren();
    library.append(text('h2','Saved Journals'));
    if (!value.journals?.length) library.append(text('p','No saved journals.'));
    appendList(library, value.journals, (li,item) => {
      li.append(link(item.title,item.url));
      li.append(text('small',[display(item.mode), date(item.updated_at || item.created_at)].filter(Boolean).join(' · ')));
    });
    library.append(text('h2','Saved Affirmations'));
    if (!value.affirmations?.length) library.append(text('p','No saved affirmations.'));
    appendList(library, value.affirmations, (li,item) => {
      li.append(link(item.title,item.url));
      if (item.text && item.text !== item.title) li.append(text('small',item.text));
    });
    library.append(text('h2','Favorites'));
    if (!value.favorites?.length) library.append(text('p','No favorites yet.'));
    appendList(library, value.favorites, (li,item) => {
      const remove = action('Remove Favorite', button => run(library, button, async () => {
        await api('favorites/' + encodeURIComponent(item.id), 'DELETE');
        showLibrary(await api('library')); setStatus(library, 'Favorite removed.');
      }));
      remove.setAttribute('aria-label','Remove favorite: ' + item.title);
      li.append(link(item.title,item.url), text('br',''), remove);
    });
    const savedIds = new Set((value.favorites || []).map(item => item.id));
    const options = (value.favorite_options || []).filter(item => !savedIds.has(item.id));
    if (options.length) {
      const form = document.createElement('form'), label = text('label','Choose a favorite'), select = document.createElement('select');
      for (const item of options) {
        const option = text('option',[item.title, display(item.category)].filter(Boolean).join(' · '));
        option.value = item.id; select.append(option);
      }
      label.append(select);
      const save = text('button','Save Favorite'); save.type = 'submit';
      form.append(label, save); library.append(form);
      form.addEventListener('submit', event => {
        event.preventDefault();
        run(library,event.submitter,async () => {
          await api('favorites/' + encodeURIComponent(select.value), 'POST', {});
          showLibrary(await api('library')); setStatus(library, 'Favorite saved.');
        });
      });
    }
  }
  settleOnOpen('my-library', library, async () => showLibrary(await api('library')));

  function makeForm(parent, fields, buttonText, submit) {
    const form = document.createElement('form');
    form.method = 'post';
    for (const [title, name, type, autocomplete] of fields) {
      const label = text('label', title), input = document.createElement('input');
      input.name = name; input.type = type; input.required = true;
      if (autocomplete) input.autocomplete = autocomplete;
      label.append(input); form.append(label);
    }
    const button = text('button', buttonText); button.type = 'submit';
    form.append(button); parent.append(form);
    form.addEventListener('submit', (event) => {
      event.preventDefault();
      run(form, event.submitter, () => submit(Object.fromEntries(new FormData(form)), form));
    });
    return form;
  }
  let emailInstalled = false;
  function setupEmail(value) {
    if (emailInstalled) return;
    if (!value.email_change_available) {
      if (!$('email-unavailable')) {
        const state=text('p','To change your registered email, use Help & Support.');
        state.id='email-unavailable';
        $('password-form').insertAdjacentElement('beforebegin',state);
      }
      return;
    }
    $('email-unavailable')?.remove();
    emailInstalled = true;
    const section = document.createElement('section'); section.className = 'subsection';
    section.append(text('h2','Change Email Address'));
    $('password-form').insertAdjacentElement('beforebegin',section);
    let confirmForm;
    makeForm(section, [['New email address','new_email','email','email'],
      ['Current password','current_password','password','current-password']], 'Send Verification Codes', async (data, form) => {
      await api('email/request','POST',data);
      form.reset(); confirmForm.hidden = false;
      setStatus(form,'Check both your current and new email addresses for verification codes.');
    });
    confirmForm = makeForm(section, [['Code from your current email','old_code','text','off'],['Code from your new email','new_code','text','off'],
      ['Current password','current_password','password','current-password']], 'Confirm Email Change', async (data, form) => {
      await api('email/confirm','POST',data);
      const value = await api('profile'); fillProfile(value); setupEmail(value);
      form.reset(); setStatus(form,'Email address changed.');
    });
    confirmForm.hidden = true;
  }

  const preferences = $('preferences-form');
  preferences.querySelector('button').disabled = true;
  const appearance = $('appearance');
  const themeButtons = [...appearance.querySelectorAll('[data-choice]')];
  const root = document.documentElement;
  let selectedTheme = ['amethyst','charcoal','botanical'].includes(root.dataset.aneiraTheme) ? root.dataset.aneiraTheme : 'botanical';
  let savingTheme = false;
  let preferenceData;
  function paintGlobalTheme(theme) {
    selectedTheme = ['amethyst','charcoal','botanical'].includes(theme) ? theme : 'botanical';
    if (['amethyst','charcoal'].includes(selectedTheme)) document.cookie='aneira_visual_theme='+selectedTheme+'; Path=/; Max-Age=31536000; SameSite=Lax'+(location.protocol==='https:'?'; Secure':'');
    root.dataset.aneiraTheme = selectedTheme;
    for (const button of themeButtons) {
      button.setAttribute('aria-pressed', String(button.dataset.choice === selectedTheme));
    }
    const chrome = document.querySelector('meta[name="theme-color"]');
    const edge = getComputedStyle(root).getPropertyValue('--an-depth-color').trim();
    if (chrome && /^#[0-9a-f]{6}$/i.test(edge)) chrome.content = edge;
  }
  function fillPreferences(value) {
    preferenceData = value;
    preferences.elements.theme.value = value.theme === 'contrast' ? 'contrast' : 'classic';
    $('account').dataset.theme = preferences.elements.theme.value;
    if (value.voice_preferences_supported === true) {
      $('voice-preferences').hidden = false;
      preferences.elements.voice_enabled.checked = value.voice_enabled === true;
      preferences.elements.playback_rate.value = value.playback_rate;
    }
    if (Array.isArray(value.styles) && Array.isArray(value.details) && value.conversation_preferences_supported === true) {
      for (const [key, opts] of [['style',value.styles],['detail',value.details]]) {
        preferences.elements[key].replaceChildren();
        for (const optionValue of opts) {
          const option = text('option',display(optionValue)); option.value = optionValue;
          preferences.elements[key].append(option);
        }
        preferences.elements[key].value = value[key];
      }
      preferences.elements.memory_enabled.checked = value.memory_enabled === true;
      $('conversation-preferences').hidden = false;
    }
  }
  paintGlobalTheme(selectedTheme);
  const prefsLoad = api('preferences').then(value => {
    if (!savingTheme) paintGlobalTheme(value.global_theme);
    fillPreferences(value); return value;
  }).catch(() => undefined).finally(() => {
    for (const button of themeButtons) button.disabled = false;
  });
  for (const button of themeButtons) {
    button.addEventListener('click', async () => {
      const theme = button.dataset.choice;
      if (savingTheme || theme === selectedTheme) return;
      savingTheme = true;
      for (const control of themeButtons) control.setAttribute('aria-disabled', 'true');
      setStatus(appearance, 'Saving…');
      try {
        const value = await api('preferences', 'PATCH', {global_theme: theme});
        paintGlobalTheme(value.global_theme);
        setStatus(appearance, 'Color scheme saved.');
      } catch (error) {
        setStatus(appearance, error.message || 'Could not save your color scheme. Please try again.', true);
      } finally {
        savingTheme = false;
        for (const control of themeButtons) control.removeAttribute('aria-disabled');
      }
    });
  }
  settleOnOpen('personalization', preferences, async () => {
    if (!preferenceData && !await prefsLoad) fillPreferences(await api('preferences'));
    preferences.querySelector('button').disabled = false;
  });
  preferences.addEventListener('submit', event => {
    event.preventDefault();
    run(preferences,event.submitter,async () => {
      const payload = {theme:preferences.elements.theme.value};
      if (!$('voice-preferences').hidden) {
        payload.voice_enabled = preferences.elements.voice_enabled.checked;
        payload.playback_rate = Number(preferences.elements.playback_rate.value);
      }
      if (!$('conversation-preferences').hidden) {
        payload.style = preferences.elements.style.value;
        payload.detail = preferences.elements.detail.value;
        payload.memory_enabled = preferences.elements.memory_enabled.checked;
      }
      fillPreferences(await api('preferences','PATCH',payload));
      setStatus(preferences,'Preferences saved.');
    });
  });

  const reminders = $('reminders-panel');
  settleOnOpen('notifications', reminders, async () => {
    const value = await api('reminders');
    reminders.replaceChildren();
    if (!value.delivery_available) reminders.append(text('p', 'Automatic reminder delivery is not currently available. You can still save times and frequencies.'));

    const fields = [
      ['daily_check_in', 'Daily Check-In'],
      ['daily_routine', 'Daily Routine'],
      ['goal_follow_up', 'Goal Follow-Up']
    ];
    const form = document.createElement('form');
    const zone = document.createElement('input');
    zone.name = 'timezone'; zone.required = true;
    zone.value = value.timezone || Intl.DateTimeFormat().resolvedOptions().timeZone;
    const zoneLabel = text('label', 'Time Zone'); zoneLabel.append(zone); form.append(zoneLabel);
    for (const [key,label] of fields) {
      const fieldset = document.createElement('fieldset'); fieldset.className = 'reminder';
      fieldset.append(text('legend', label));
      const enabled = document.createElement('input');
      enabled.type = 'checkbox'; enabled.name = key + '_enabled'; enabled.checked = value[key]?.enabled === true;
      enabled.disabled = !value.delivery_available && !enabled.checked;
      const check = text('label','Enable'); check.className = 'check'; check.prepend(enabled); fieldset.append(check);
      const time = document.createElement('input'); time.type = 'time'; time.name = key + '_time';
      time.required = true; time.value = value[key]?.time || '09:00';
      const timeLabel = text('label','Reminder Time'); timeLabel.append(time); fieldset.append(timeLabel);
      const frequency = document.createElement('select'); frequency.name = key + '_frequency';
      for (const mode of value.frequencies || ['daily','weekdays','weekly']) {
        const option = text('option',display(mode)); option.value = mode; frequency.append(option);
      }
      frequency.value = value[key]?.frequency || 'daily';
      const frequencyLabel = text('label','Frequency'); frequencyLabel.append(frequency); fieldset.append(frequencyLabel);
      form.append(fieldset);
    }
    const submit = text('button','Save Reminders'); submit.type = 'submit'; form.append(submit); reminders.append(form);
    form.addEventListener('submit', event => {
      event.preventDefault();
      run(form,event.submitter,async () => {
        const payload = {timezone:zone.value};
        for (const [key] of fields) payload[key] = {
          enabled:form.elements[key + '_enabled'].checked,
          time:form.elements[key + '_time'].value,
          frequency:form.elements[key + '_frequency'].value
        };
        const saved = await api('reminders','PATCH',payload);
        if (!saved.delivery_available) {
          for (const [key] of fields) form.elements[key + '_enabled'].disabled = !form.elements[key + '_enabled'].checked;
        }
        setStatus(form,'Reminder preferences saved.');
      });
    });
  });
  const support = $('support-panel');
  const topics = document.createElement('div'); topics.className='subsection';
  topics.append(text('h2','Frequently Asked Questions'));
  for (const [question, answer] of [
    ['Where can I see my invoices?', 'Open Membership Information. Invoices appear when your account has Stripe billing records.'],
    ['Where are my saved journals?', 'Open My Library & Favorites, then select the type of journal you want to revisit.'],
    ['How do I sign out a different device?', 'Open Privacy & Security and use Sign Out Other Sessions.']
  ]) {
    const row=document.createElement('details'); row.append(text('summary',question),text('p',answer));
    topics.append(row);
  }
  support.append(topics,text('h2','Contact ANEIRA Support'),
    text('small','Please don’t include passwords, card numbers or private journal entries.'));
  const supportForm=document.createElement('form');
  const category = document.createElement('select'); category.name='category';
  for (const option of ['Account & Billing','Technical Support','Report a Problem','Feedback']) category.append(text('option',option));
  const categoryLabel=text('label','Topic'); categoryLabel.append(category); supportForm.append(categoryLabel);
  const message=document.createElement('textarea'); message.name='message'; message.minLength=5; message.maxLength=2000; message.rows=4; message.required=true;
  const messageLabel=text('label','Message'); messageLabel.append(message); supportForm.append(messageLabel);
  const supportButton=text('button','Send to Support'); supportButton.type='submit'; supportForm.append(supportButton);
  supportForm.addEventListener('submit',event=>{
    event.preventDefault();
    run(supportForm,event.submitter,async()=>{
      const sent=await api('support','POST',{category:category.value,message:message.value.trim()});
      supportForm.reset();
      setStatus(supportForm, 'Sent to ANEIRA Support. Reference #' + sent.reference + '.');
    });
  });
  support.append(supportForm);
  appendList($('legal-panel'), [
    ['Terms of Service, Subscriptions, Cancellation & Refunds','/static/terms-of-service.html'],
    ['Privacy Policy','/static/privacy-policy.html']
  ], (li,item) => li.append(link(...item)));

  const sessions = $('sessions-panel'), deletePanel = $('delete-panel');
  function showSessions(value) {
    sessions.replaceChildren();
    sessions.className = 'subsection';
    sessions.append(text('h2','Active Sessions'));
    metrics(sessions, [['Current Session', value.current ? 'Active' : ''], ['Other Sessions',value.other_sessions]]);
    if (value.other_sessions > 0) makeForm(sessions,[['Current password','password','password','current-password']],
      'Sign Out Other Sessions',async (data, form) => {
        showSessions(await api('sessions/revoke-others','POST',data));
        form.reset(); setStatus(sessions,'Other sessions signed out.');
      });
  }
  settleOnOpen('privacy-security', sessions, async () => {
    showSessions(await api('sessions'));
  });
  settleOnOpen('privacy-security', deletePanel, async () => {
    const value = await api('profile'); deletePanel.replaceChildren();
    if (!value.account_deletion_available) return;
    deletePanel.className = 'subsection';
    deletePanel.append(text('h2','Delete My Account'),
      text('p','This is permanent. Cancel any Stripe subscription in Membership Information before deleting your account.'));
    makeForm(deletePanel,[['Type DELETE MY ACCOUNT','confirmation','text','off'],
      ['Current password','current_password','password','current-password']], 'Delete My Account', async (data,form) => {
      if (data.confirmation !== 'DELETE MY ACCOUNT') throw new Error('Type DELETE MY ACCOUNT to confirm.');
      await api('account','DELETE',data);
      form.reset(); location.assign('/login');
    });
  });
  const logout = $('logout-form');
  logout.addEventListener('submit',event => {
    event.preventDefault();
    run(logout,event.submitter,async () => {
      await api('/api/logout','POST',{});
      location.assign('/login');
    });
  });

  const accountSections = [...document.querySelectorAll('#account .sections > details')];
  const compactAccount = matchMedia('(max-width: 767px), (max-width: 950px) and (max-height: 500px)');
  for (const section of accountSections) {
    section.addEventListener('toggle', () => {
      if (!compactAccount.matches || !section.open) return;
      for (const other of accountSections) if (other !== section) other.open = false;
      const pane = document.querySelector('.account-scroll');
      const viewport = pane.getBoundingClientRect();
      const top = section.querySelector('summary').getBoundingClientRect();
      if (top.top < viewport.top || top.bottom > viewport.bottom) {
        pane.scrollTop += top.top - viewport.top - 5;
      }
    });
  }
  function goToSection() {
    const section = document.getElementById(location.hash.slice(1));
    if (section?.localName === 'details') section.open = true;
  }
  addEventListener('hashchange',goToSection);
  goToSection();
})();
