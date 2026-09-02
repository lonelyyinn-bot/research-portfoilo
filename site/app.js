/* ===========================================================================
   Sense³ · page behaviour
   ---------------------------------------------------------------------------
   Everything commercial that you will want to change later lives in the
   PRODUCT and FACES blocks directly below. Nothing else in this file contains
   a price, a colour name, a spec or a claim.
   ========================================================================= */
(function () {
  'use strict';

  /* =========================================================================
     ⚠ PLACEHOLDER COMMERCIAL DATA — REPLACE THIS BLOCK
     -------------------------------------------------------------------------
     These stand in until the real Sense³ figures are ready. They are shaped
     after a comparable product so the page reads and behaves like a real shop.
     Change a value here and every place it appears on the page updates.
     ========================================================================= */
  var PRODUCT = {
    basePrice: 24.00,          // shell + six faces, in USD
    extraFacePrice: 0,         // set above 0 to charge per non-standard face
    currency: '$',
    shells: [                  // shell colours offered in the configurator
      { id: 'coral',   name: 'Coral',      hex: '#F0522A' },
      { id: 'marigold',name: 'Marigold',   hex: '#E8912B' },
      { id: 'moss',    name: 'Moss',       hex: '#59923F' },
      { id: 'teal',    name: 'Teal',       hex: '#0F9E99' },
      { id: 'sky',     name: 'Sky',        hex: '#2F72C4' },
      { id: 'violet',  name: 'Violet',     hex: '#7B52C9' },
      { id: 'rose',    name: 'Rose',       hex: '#D8437C' },
      { id: 'graphite',name: 'Graphite',   hex: '#3A3D44' },
      { id: 'bone',    name: 'Bone',       hex: '#E8E1D4' }
    ]
  };

  /* The six faces. Names, descriptions and sensory categories are placeholders
     shaped after a comparable product; swap them for the real mechanisms and
     the cube, the six-sides cards and the configurator all follow. */
  var FACES = [
    { id: 'click',   name: 'Click',   hue: 'var(--f1)', hueInk: 'var(--f1-ink)', hex: '#E8912B',
      kind: 'Repetitive input',
      does: 'A dial with eight detents. Turn it and it stops, firmly, eight times a revolution.',
      best: 'Counting, pacing, keeping a rhythm while you think.' },
    { id: 'roll',    name: 'Roll',    hue: 'var(--f2)', hueInk: 'var(--f2-ink)', hex: '#0F9E99',
      kind: 'Continuous motion',
      does: 'A knurled wheel that spins freely and keeps going after you let go.',
      best: 'Long calls and anything where you want something endless to do.' },
    { id: 'press',   name: 'Press',   hue: 'var(--f3)', hueInk: 'var(--f3-ink)', hex: '#D8437C',
      kind: 'Deep pressure',
      does: 'A sprung dome with real travel. Slow to bottom out, quick to come back.',
      best: 'Grounding yourself when a moment gets tight.' },
    { id: 'texture', name: 'Texture', hue: 'var(--f4)', hueInk: 'var(--f4-ink)', hex: '#59923F',
      kind: 'Passive touch',
      does: 'A fixed field of fine ridges. Nothing clicks, nothing springs.',
      best: 'Quiet stimulation when you do not want to make a sound.' },
    { id: 'glide',   name: 'Glide',   hue: 'var(--f5)', hueInk: 'var(--f5-ink)', hex: '#2F72C4',
      kind: 'Linear travel',
      does: 'A slider on a track with resistance in it and five places it rests.',
      best: 'Slow, repeatable movement that settles the hands.' },
    { id: 'switch',  name: 'Switch',  hue: 'var(--f6)', hueInk: 'var(--f6-ink)', hex: '#7B52C9',
      kind: 'Decisive action',
      does: 'A two position rocker that commits with a clean snap.',
      best: 'A hard full stop between one task and the next.' }
  ];
  /* -------------------------------------------------------------- the team --
     Add a person by adding an object. Nothing else needs touching: the cards,
     the initials fallback, the profile disclosure and the responsive grid are
     all generated from this.

       REQUIRED   name, role (the abbreviation), fullRole
       OPTIONAL   email, affiliation, department, photo, profileLink, bio

     Every optional field is independently optional. A member with none of them
     renders as a clean name-and-role card with no empty labels, no blank rows
     and no "View profile" button. Groups work the same way: add one, and it
     gets its own heading and grid.

     PLACEHOLDER PEOPLE. The names below are stand-ins and the addresses use
     example.com, which is reserved and can never receive mail. Replace them. */
  var TEAM = [
    {
      id: 'leadership',
      title: 'Leadership',
      blurb: 'Running the company day to day.',
      accent: 'var(--brand)', accentInk: 'var(--brand-deep)',
      members: [
        { name: 'Jane Doe', role: 'CEO', fullRole: 'Chief Executive Officer',
          email: 'jane@example.com',
          bio: 'Started Sense³ after two years of buying fidget tools that broke, embarrassed people, or both. Sets the product direction and answers most of the email.' },
        { name: 'Alex Moore', role: 'CFO', fullRole: 'Chief Financial Officer',
          email: 'alex@example.com' },
        { name: 'Priya Raman', role: 'COO', fullRole: 'Chief Operating Officer',
          email: 'priya@example.com',
          bio: 'Runs assembly, quality checks and everything between a placed order and a posted box.' },
        { name: 'Sam Okafor', role: 'CMO', fullRole: 'Chief Marketing Officer' },
        { name: 'Riley Chen', role: 'CTO', fullRole: 'Chief Technology Officer',
          email: 'riley@example.com',
          profileLink: 'https://example.com/',
          bio: 'Builds the configurator, the ordering pipeline and the tooling the workshop runs on.' },
        { name: 'Dr Maya Lindqvist', role: 'CRDO', fullRole: 'Chief Research & Development Officer',
          email: 'maya@example.com',
          affiliation: 'University of Toronto', department: 'Department of Psychology',
          profileLink: 'https://example.com/',
          bio: 'Leads the research programme and the design of every mechanism. Works with schools and clinics to test whether a face earns its place on the cube before it ships.' }
      ]
    },
    {
      id: 'research',
      title: 'Research & Development',
      blurb: 'Deciding what goes on the cube, and proving it belongs there.',
      accent: 'var(--f5)', accentInk: 'var(--f5-ink)',
      members: [
        { name: 'Dr Nadia Haddad', role: 'Research Lead', fullRole: 'Sensory Interaction Research Lead',
          email: 'nadia@example.com',
          affiliation: 'Toronto Rehabilitation Institute', department: 'Sensory Systems Group',
          bio: 'Designs the studies behind each mechanism and decides when a result is strong enough to act on.' },
        { name: 'Tom Whitfield', role: 'Research Associate', fullRole: 'Research Associate',
          affiliation: 'University of Toronto', department: 'Department of Psychology' },
        { name: 'Ines Duarte', role: 'Product Researcher', fullRole: 'Product Researcher',
          email: 'ines@example.com',
          bio: 'Runs the sessions where people use a cube for a fortnight and tell us what they actually reached for.' }
      ]
    }
  ];

  /* ===================== END PLACEHOLDER DATA BLOCK ====================== */

  var reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  var fine = matchMedia('(hover: hover) and (pointer: fine)');
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };
  var clamp = function (v, a, b) { return v < a ? a : v > b ? b : v; };
  var lerp = function (a, b, t) { return a + (b - a) * t; };
  var el = function (tag, cls, text) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text != null) n.textContent = text;
    return n;
  };

  /* Small line glyphs, one per face. An icon set, not emoji. */
  var GLYPH = {
    click:   '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="12" r="7.5"/><path d="M12 4.5v2M19.5 12h-2M12 19.5v-2M4.5 12h2M17.3 6.7l-1.4 1.4M17.3 17.3l-1.4-1.4M6.7 17.3l1.4-1.4M6.7 6.7l1.4 1.4"/><circle cx="12" cy="12" r="2.4" fill="currentColor" stroke="none"/></svg>',
    roll:    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><rect x="3" y="8" width="18" height="8" rx="4"/><path d="M8 9.5v5M12 9.5v5M16 9.5v5"/></svg>',
    press:   '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="13" r="6.5"/><path d="M12 3.5v3M8 4.6l1.2 2.4M16 4.6l-1.2 2.4"/></svg>',
    texture: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M5 8h14M5 12h14M5 16h14M8 6v4M12 6v4M16 6v4M8 14v4M12 14v4M16 14v4"/></svg>',
    glide:   '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M4 12h16"/><path d="M7 10v4M12 10v4M17 10v4"/><rect x="8.5" y="7.5" width="5" height="9" rx="2.5" fill="currentColor" stroke="none"/></svg>',
    switch:  '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><rect x="3" y="8" width="18" height="8" rx="4"/><circle cx="16" cy="12" r="2.6" fill="currentColor" stroke="none"/></svg>'
  };

  var state = {
    shell: PRODUCT.shells[0],
    slots: [0, 1, 2, 3, 4, 5],   // which face sits on each of the six sides
    active: 0
  };

  /* ------------------------------------------------------------ the cube --
     A CSS object standing in for product photography. Every instance is a
     drop-in slot: give a .cube a background-image and it becomes a photo.
     See assets/README.md. */
  var FACE_XFORM = [
    'translateZ(calc(var(--sz) / 2))',
    'rotateY(90deg) translateZ(calc(var(--sz) / 2))',
    'rotateY(180deg) translateZ(calc(var(--sz) / 2))',
    'rotateY(-90deg) translateZ(calc(var(--sz) / 2))',
    'rotateX(90deg) translateZ(calc(var(--sz) / 2))',
    'rotateX(-90deg) translateZ(calc(var(--sz) / 2))'
  ];

  function paintCube(node, opts) {
    opts = opts || {};
    node.textContent = '';
    var body = document.createElement('div');
    body.className = 'cube__body';
    for (var i = 0; i < 6; i++) {
      var face = FACES[opts.useSlots ? state.slots[i] : i];
      var el = document.createElement('div');
      el.className = 'cube__face';
      el.style.transform = FACE_XFORM[i];
      el.style.setProperty('--fc', opts.shell ? state.shell.hex : face.hex);
      el.innerHTML = GLYPH[face.id];
      if (opts.shell) el.style.color = 'rgba(255,255,255,.9)';
      body.appendChild(el);
    }
    node.appendChild(body);
    var sh = document.createElement('div');
    sh.className = 'cube__shadow';
    node.appendChild(sh);
    return body;
  }

  var cubes = {};
  $$('[data-cube]').forEach(function (node) {
    var key = node.getAttribute('data-cube');
    var useShell = key === 'build' || key === 'offer' || key === 'final';
    cubes[key] = { node: node, useShell: useShell, body: paintCube(node, { useSlots: true, shell: useShell }) };
  });

  function repaintCubes() {
    Object.keys(cubes).forEach(function (k) {
      var c = cubes[k];
      c.body = paintCube(c.node, { useSlots: true, shell: c.useShell });
    });
  }

  /* --------------------------------------------------------- the six sides */
  var sides = $('.sides');
  if (sides) {
    FACES.forEach(function (f, i) {
      var a = document.createElement('article');
      a.className = 'side';
      a.style.setProperty('--c', f.hue);
      a.style.setProperty('--ci', f.hueInk);
      a.innerHTML =
        '<div class="side__top">' +
          '<span class="side__tile" aria-hidden="true">' + GLYPH[f.id] + '</span>' +
          '<div><p class="side__k">Side 0' + (i + 1) + '</p><h3 class="side__n">' + f.name + '</h3></div>' +
        '</div>' +
        '<p class="side__d">' + f.does + '</p>' +
        '<p class="side__meta"><b>' + f.kind + '</b><br>' + f.best + '</p>';
      sides.appendChild(a);
    });
  }

  /* ------------------------------------------------------------ configurator */
  var swatches = $('[data-swatches]');
  var slotsWrap = $('[data-slots]');
  var picker = $('[data-picker]');
  var summary = $('[data-build-summary]');
  var priceOut = $('[data-build-price]');

  function money(n) {
    return PRODUCT.currency + n.toFixed(2);
  }

  function paintSwatches() {
    if (!swatches) return;
    swatches.textContent = '';
    PRODUCT.shells.forEach(function (s) {
      var b = document.createElement('button');
      b.type = 'button';
      b.className = 'sw';
      b.style.setProperty('--sc', s.hex);
      b.setAttribute('role', 'radio');
      b.setAttribute('aria-label', s.name);
      b.setAttribute('aria-checked', s.id === state.shell.id ? 'true' : 'false');
      b.addEventListener('click', function () { state.shell = s; render(); });
      swatches.appendChild(b);
    });
  }

  function paintSlots() {
    if (!slotsWrap) return;
    slotsWrap.textContent = '';
    state.slots.forEach(function (faceIndex, i) {
      var f = FACES[faceIndex];
      var b = document.createElement('button');
      b.type = 'button';
      b.className = 'slot';
      b.style.setProperty('--c', f.hue);
      b.style.setProperty('--ci', f.hueInk);
      b.setAttribute('aria-current', i === state.active ? 'true' : 'false');
      b.setAttribute('aria-label', 'Side ' + (i + 1) + ', currently ' + f.name + '. Select to change it.');
      b.innerHTML = '<span class="slot__dot" aria-hidden="true"></span>' +
        '<span class="slot__x"><span class="slot__k">Side 0' + (i + 1) + '</span>' +
        '<span class="slot__n">' + f.name + '</span></span>';
      b.addEventListener('click', function () { state.active = i; render(); });
      slotsWrap.appendChild(b);
    });
  }

  function paintPicker() {
    if (!picker) return;
    picker.textContent = '';
    FACES.forEach(function (f, idx) {
      var b = document.createElement('button');
      b.type = 'button';
      b.className = 'pick';
      b.style.setProperty('--c', f.hue);
      b.setAttribute('aria-label', 'Put ' + f.name + ' on side ' + (state.active + 1));
      b.innerHTML = '<span class="pick__dot" aria-hidden="true"></span>' + f.name;
      b.addEventListener('click', function () {
        state.slots[state.active] = idx;
        state.active = (state.active + 1) % 6;   // move on, so building feels like building
        render();
      });
      picker.appendChild(b);
    });
  }

  function render() {
    document.documentElement.style.setProperty('--shell', state.shell.hex);
    paintSwatches(); paintSlots(); paintPicker(); repaintCubes();

    var lbl = $('[data-picker-label]');
    if (lbl) lbl.innerHTML = 'Choose a face for <b>Side 0' + (state.active + 1) + '</b>';

    if (summary) {
      var names = state.slots.map(function (i) { return FACES[i].name; });
      var unique = names.filter(function (v, i, a) { return a.indexOf(v) === i; });
      summary.innerHTML = '<b>' + state.shell.name + '</b> shell · ' +
        (unique.length === 6 ? 'all six mechanisms' : unique.length + ' of the six mechanisms') +
        ': ' + names.join(', ') + '.';
    }
    if (priceOut) {
      priceOut.textContent = money(PRODUCT.basePrice + PRODUCT.extraFacePrice * 0);
    }
  }
  render();

  /* --------------------------------------------------------------- team -- */
  function initials(name) {
    var parts = name.replace(/^(Dr|Prof|Mr|Ms|Mx)\.?\s+/i, '').trim().split(/\s+/);
    var first = parts[0] || '', last = parts.length > 1 ? parts[parts.length - 1] : '';
    return (first.charAt(0) + last.charAt(0)).toUpperCase() || name.charAt(0).toUpperCase();
  }

  function teamCard(m, gi, mi) {
    var a = document.createElement('article');
    a.className = 'tm';

    var head = el('div', 'tm__head');
    if (m.photo) {
      var img = document.createElement('img');
      img.className = 'tm__avatar tm__avatar--photo';
      img.src = m.photo; img.alt = ''; img.width = 64; img.height = 64; img.loading = 'lazy';
      head.appendChild(img);
    } else {
      // No photo is a normal state, not a gap: initials in the group's colour.
      var mono = el('span', 'tm__avatar', initials(m.name));
      mono.setAttribute('aria-hidden', 'true');
      head.appendChild(mono);
    }

    var id = el('div', 'tm__id');
    id.appendChild(el('h4', 'tm__name', m.name));
    var role = el('p', 'tm__role');
    role.appendChild(el('span', 'tm__abbr', m.role));
    if (m.fullRole && m.fullRole !== m.role) role.appendChild(el('span', 'tm__full', m.fullRole));
    id.appendChild(role);
    head.appendChild(id);
    a.appendChild(head);

    // Affiliation sits under the role in understated text, and only exists if
    // there is one. A department without an affiliation still renders.
    if (m.affiliation || m.department) {
      var af = el('p', 'tm__affil');
      if (m.affiliation) af.appendChild(el('span', 'tm__org', m.affiliation));
      if (m.department) af.appendChild(el('span', 'tm__dept', m.department));
      a.appendChild(af);
    }

    if (m.email) {
      var mail = document.createElement('a');
      mail.className = 'tm__email';
      mail.href = 'mailto:' + m.email;
      mail.textContent = m.email;
      a.appendChild(mail);
    }

    // The disclosure exists only when there is something behind it.
    if (m.bio || m.profileLink) {
      var pid = 'tm-' + gi + '-' + mi;
      var btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'tm__more';
      btn.setAttribute('aria-expanded', 'false');
      btn.setAttribute('aria-controls', pid);
      btn.innerHTML = '<span class="tm__more-t">View profile</span>' +
        '<span class="tm__more-i" aria-hidden="true"></span>';
      btn.setAttribute('aria-label', 'View profile for ' + m.name);

      var panel = el('div', 'tm__panel');
      panel.id = pid;
      panel.hidden = true;
      if (m.bio) panel.appendChild(el('p', 'tm__bio', m.bio));
      if (m.profileLink) {
        var link = document.createElement('a');
        link.className = 'tm__link';
        link.href = m.profileLink;
        link.target = '_blank';
        link.rel = 'noopener noreferrer';
        link.textContent = 'Full profile';
        link.setAttribute('aria-label', 'Full profile for ' + m.name + ', opens in a new tab');
        panel.appendChild(link);
      }

      btn.addEventListener('click', function () {
        var open = btn.getAttribute('aria-expanded') === 'true';
        btn.setAttribute('aria-expanded', open ? 'false' : 'true');
        panel.hidden = open;
        $('.tm__more-t', btn).textContent = open ? 'View profile' : 'Hide profile';
        a.classList.toggle('is-open', !open);
      });

      a.appendChild(btn);
      a.appendChild(panel);
    }
    return a;
  }

  var teamMount = $('[data-team]');
  if (teamMount) {
    TEAM.forEach(function (group, gi) {
      var sec = el('div', 'tm-group');
      sec.style.setProperty('--c', group.accent);
      sec.style.setProperty('--ci', group.accentInk);
      sec.setAttribute('data-reveal', '');

      var head = el('div', 'tm-group__head');
      var h3 = el('h3', 'tm-group__t', group.title);
      h3.id = 'team-' + group.id;
      head.appendChild(h3);
      if (group.blurb) head.appendChild(el('p', 'tm-group__b', group.blurb));
      sec.appendChild(head);

      var grid = el('div', 'tm-grid');
      grid.setAttribute('role', 'list');
      grid.setAttribute('aria-labelledby', h3.id);
      group.members.forEach(function (m, mi) {
        var card = teamCard(m, gi, mi);
        card.setAttribute('role', 'listitem');
        grid.appendChild(card);
      });
      sec.appendChild(grid);
      teamMount.appendChild(sec);
    });
  }

  /* ------------------------------------------------------------- reveals -- */
  if ('IntersectionObserver' in window) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (!e.isIntersecting) return;
        e.target.classList.add('in');
        var kids = e.target.hasAttribute('data-stagger') ? $$(':scope > *', e.target) : [];
        kids.forEach(function (k, i) { k.style.animationDelay = (i * 60) + 'ms'; });
        io.unobserve(e.target);
      });
    }, { rootMargin: '0px 0px -12% 0px', threshold: 0.08 });
    $$('[data-reveal]').forEach(function (n) { io.observe(n); });
  } else {
    $$('[data-reveal]').forEach(function (n) { n.classList.add('in'); });
  }

  /* A reveal is a scroll effect, but Tab is not scrolling. Keyboard focus can
     land inside a section that has not been revealed yet, on a control sitting
     at near-zero opacity: on screen, focused, and invisible. Reveal on the way
     in. */
  document.addEventListener('focusin', function (e) {
    var hidden = e.target.closest('[data-reveal]:not(.in)');
    if (hidden) hidden.classList.add('in', 'in-now');
  });

  /* -------------------------------------------------------- sticky header  */
  var head = $('.head');
  var onScroll = function () { head.classList.toggle('stuck', window.scrollY > 8); };
  onScroll();
  window.addEventListener('scroll', onScroll, { passive: true });

  /* ------------------------------------------------------------ mobile nav */
  var burger = $('.burger'), nav = $('#nav');
  if (burger && nav) {
    burger.addEventListener('click', function () {
      var open = nav.classList.toggle('open');
      burger.setAttribute('aria-expanded', open ? 'true' : 'false');
      document.body.style.overflow = open ? 'hidden' : '';
    });
    nav.addEventListener('click', function (e) {
      if (e.target.tagName !== 'A') return;
      nav.classList.remove('open');
      burger.setAttribute('aria-expanded', 'false');
      document.body.style.overflow = '';
    });
  }

  /* -------------------------------------------------------------- hotspots */
  var card = $('[data-hotcard]');
  function closeCard() { if (card) card.hidden = true; }
  $$('.hot').forEach(function (h) {
    h.addEventListener('click', function (e) {
      e.stopPropagation();
      if (!card) return;
      $('[data-hotcard-t]', card).textContent = h.getAttribute('data-hot');
      $('[data-hotcard-b]', card).textContent = h.getAttribute('data-hot-body');
      card.hidden = false;
      var r = h.getBoundingClientRect();
      var w = card.offsetWidth, hgt = card.offsetHeight;
      card.style.left = clamp(r.left + r.width / 2 - w / 2, 12, innerWidth - w - 12) + 'px';
      card.style.top = (r.top - hgt - 12 > 12 ? r.top - hgt - 12 : r.bottom + 12) + 'px';
    });
  });
  if (card) {
    $('.hotcard__x', card).addEventListener('click', closeCard);
    document.addEventListener('click', closeCard);
    card.addEventListener('click', function (e) { e.stopPropagation(); });
    addEventListener('keydown', function (e) { if (e.key === 'Escape') closeCard(); });
    addEventListener('scroll', closeCard, { passive: true });
  }

  /* ----------------------------------------------- pointer: tilt + magnet --
     Calm until touched. Everything below is off on touch and under reduced
     motion, and none of it hides or carries content. */
  var ring = $('.cursor'), ringEl = $('.cursor__ring');
  var pointer = { x: -100, y: -100, tx: -100, ty: -100, live: false };
  var tilts = $$('[data-tilt]').map(function (n) {
    return { node: n, body: $('.cube__body', n), max: parseFloat(n.getAttribute('data-tilt')) || 6, rx: 0, ry: 0, trx: 0, try_: 0 };
  });
  var magnets = $$('[data-magnet]').map(function (n) { return { node: n, x: 0, y: 0, tx: 0, ty: 0 }; });

  if (fine.matches && !reduce) {
    addEventListener('pointermove', function (e) {
      if (e.pointerType !== 'mouse') return;
      pointer.tx = e.clientX; pointer.ty = e.clientY;
      if (!pointer.live) { pointer.live = true; pointer.x = e.clientX; pointer.y = e.clientY; ring.classList.add('on'); }

      tilts.forEach(function (t) {
        var r = t.node.getBoundingClientRect();
        if (r.bottom < -200 || r.top > innerHeight + 200) { t.trx = 0; t.try_ = 0; return; }
        var cx = (e.clientX - (r.left + r.width / 2)) / (r.width / 2);
        var cy = (e.clientY - (r.top + r.height / 2)) / (r.height / 2);
        var near = Math.abs(cx) < 2.2 && Math.abs(cy) < 2.2;
        t.try_ = near ? clamp(cx, -1, 1) * t.max : 0;
        t.trx = near ? clamp(-cy, -1, 1) * t.max * 0.7 : 0;
      });

      magnets.forEach(function (m) {
        var r = m.node.getBoundingClientRect();
        var dx = e.clientX - (r.left + r.width / 2);
        var dy = e.clientY - (r.top + r.height / 2);
        var inRange = Math.abs(dx) < r.width * 0.9 && Math.abs(dy) < r.height * 2;
        m.tx = inRange ? dx * 0.14 : 0;
        m.ty = inRange ? dy * 0.14 : 0;
      });

      var over = e.target.closest && e.target.closest('a, button, summary, .sw, .slot, .pick');
      ring.classList.toggle('hot', !!over);
    }, { passive: true });

    addEventListener('pointerleave', function () { ring.classList.remove('on'); pointer.live = false; });

    (function frame() {
      pointer.x = lerp(pointer.x, pointer.tx, 0.32);
      pointer.y = lerp(pointer.y, pointer.ty, 0.32);
      ringEl.style.transform = 'translate3d(' + pointer.x.toFixed(1) + 'px,' + pointer.y.toFixed(1) + 'px,0)';

      tilts.forEach(function (t) {
        if (!t.body) t.body = $('.cube__body', t.node);
        t.rx = lerp(t.rx, t.trx, 0.09);
        t.ry = lerp(t.ry, t.try_, 0.09);
        if (t.body) {
          // Only the angles. CSS composes the rest, so the depth pull-back that
          // keeps the cube inside its box cannot be overwritten from here.
          t.body.style.setProperty('--rx', (-18 + t.rx).toFixed(2) + 'deg');
          t.body.style.setProperty('--ry', (-28 + t.ry).toFixed(2) + 'deg');
        }
      });

      magnets.forEach(function (m) {
        m.x = lerp(m.x, m.tx, 0.16);
        m.y = lerp(m.y, m.ty, 0.16);
        m.node.style.transform = 'translate3d(' + m.x.toFixed(2) + 'px,' + m.y.toFixed(2) + 'px,0)';
      });

      requestAnimationFrame(frame);
    })();
  }

  /* ------------------------------------------------------------------ misc */
  var yr = $('[data-year]');
  if (yr) yr.textContent = new Date().getFullYear();
})();
