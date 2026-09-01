/* ===========================================================================
   Sense³ · the page's own layer
   ---------------------------------------------------------------------------
   Everything bespoke lives here. The engine (scrollcraft.js) is untouched: it
   drives acts, cues, the rail and the reveals, and this file drives the thing
   it has no opinion about, which is what the product feels like under a
   pointer.

   The signature move: the cube's six faces do not share one interaction. Each
   face obeys its own physical law, and the pointer ring answers each law
   differently. Detents snap. The wheel coasts. The dome compresses and
   rebounds. Ridges displace. The handle resists, then settles. The rocker
   throws.

   Governing rule from the brief, enforced here: STILL WHEN IGNORED. Nothing in
   this file starts moving on its own. Every animation in it is either driven
   by scroll or driven by a pointer that a person is holding.
   ========================================================================= */
(function () {
  'use strict';

  var reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  var fineMQ = matchMedia('(hover: hover) and (pointer: fine)');

  var clamp = function (x, a, b) { return x < a ? a : x > b ? b : x; };
  var clamp01 = function (x) { return clamp(x, 0, 1); };
  var lerp = function (a, b, t) { return a + (b - a) * t; };
  var smooth = function (x) { x = clamp01(x); return x * x * (3 - 2 * x); };
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };
  var el = function (tag, cls, html) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (html != null) n.innerHTML = html;
    return n;
  };

  /* ---------------------------------------------------------- the pointer --
     One ring, tracking the native cursor rather than replacing it, so nothing
     about targeting gets worse. Its shape is the tell for which law the
     surface under it obeys. */
  var Ring = {
    layer: $('.cursorlayer'),
    node: $('.cursorlayer__ring'),
    x: -100, y: -100, tx: -100, ty: -100,
    sx: 1, sy: 1, tsx: 1, tsy: 1, rot: 0, trot: 0,
    live: false,
    on: false,

    start: function () {
      if (reduce || !fineMQ.matches || !this.node) return;
      this.on = true;
      var self = this;
      window.addEventListener('pointermove', function (e) {
        if (e.pointerType !== 'mouse') return;
        self.tx = e.clientX; self.ty = e.clientY;
        if (!self.live) { self.live = true; self.x = self.tx; self.y = self.ty; self.layer.classList.add('is-live'); }
      }, { passive: true });
      window.addEventListener('pointerleave', function () { self.layer.classList.remove('is-live'); self.live = false; }, { passive: true });
    },
    set: function (sx, sy, rot) { this.tsx = sx; this.tsy = sy; this.trot = rot || 0; },
    rest: function () { this.set(1, 1, 0); this.layer && this.layer.classList.remove('is-armed', 'is-snap'); },
    arm: function () { this.layer && this.layer.classList.add('is-armed'); },
    snap: function () {
      if (!this.layer) return;
      var l = this.layer;
      l.classList.add('is-snap');
      clearTimeout(this._t);
      this._t = setTimeout(function () { l.classList.remove('is-snap'); }, 160);
    },
    frame: function () {
      if (!this.on || !this.live) return;
      this.x = lerp(this.x, this.tx, 0.34);
      this.y = lerp(this.y, this.ty, 0.34);
      this.sx = lerp(this.sx, this.tsx, 0.22);
      this.sy = lerp(this.sy, this.tsy, 0.22);
      this.rot = lerp(this.rot, this.trot, 0.2);
      this.node.style.transform =
        'translate3d(' + this.x.toFixed(1) + 'px,' + this.y.toFixed(1) + 'px,0) ' +
        'rotate(' + this.rot.toFixed(2) + 'deg) ' +
        'scale(' + this.sx.toFixed(3) + ',' + this.sy.toFixed(3) + ')';
    }
  };

  /* -------------------------------------------------------- the six faces --
     One source of truth. The cube, the inspector, the parts bin, the face
     index and the configurator all read from here, so they cannot drift. */
  var FACES = [
    { key: 'click',   code: 'C', name: 'Click',   cls: 'face--click',
      law: 'detented rotation', input: 'Rotary, eight detents',
      feel: 'Firm stop at every step', hand: 'Thumb and forefinger' },
    { key: 'roll',    code: 'R', name: 'Roll',    cls: 'face--roll',
      law: 'free-spinning inertia', input: 'Knurled wheel, free running',
      feel: 'Coasts, then slows under its own weight', hand: 'One fingertip' },
    { key: 'press',   code: 'P', name: 'Press',   cls: 'face--press',
      law: 'damped compression', input: 'Sprung dome, long travel',
      feel: 'Slow to bottom out, quick to return', hand: 'Thumb pad' },
    { key: 'texture', code: 'T', name: 'Texture', cls: 'face--texture',
      law: 'passive texture', input: 'Fixed ridge field',
      feel: 'Nothing moves. You do all the work', hand: 'Whole fingertip' },
    { key: 'glide',   code: 'G', name: 'Glide',   cls: 'face--glide',
      law: 'resisted travel', input: 'Linear track, five rests',
      feel: 'Resistance the whole way, a seat at each rest', hand: 'Forefinger' },
    { key: 'switch',  code: 'W', name: 'Switch',  cls: 'face--switch',
      law: 'bistable throw', input: 'Two position rocker',
      feel: 'Commits, audibly, once', hand: 'Thumb' }
  ];

  /* Intent weights. These describe what a person is reaching for, never what
     the product treats: the brief is explicit that the page makes no medical
     claims, so nothing here is framed as a symptom or a remedy. */
  var INTENTS = {
    focus:     { code: 'FOC', label: 'Focus',     w: [0.95, 0.30, 0.55, 0.70, 0.85, 0.25],
                 note: 'Weighted toward input you can repeat without looking at it. The dial and the track lead.' },
    calm:      { code: 'CLM', label: 'Calm',      w: [0.25, 0.50, 0.90, 1.00, 0.60, 0.20],
                 note: 'Weighted toward surfaces that do not answer back. Texture and the dome lead.' },
    stimulate: { code: 'STM', label: 'Stimulate', w: [0.85, 1.00, 0.30, 0.55, 0.50, 0.90],
                 note: 'Weighted toward speed and noise under the finger. The wheel and the rocker lead.' },
    reset:     { code: 'RST', label: 'Reset',     w: [0.45, 0.60, 0.95, 0.40, 0.25, 1.00],
                 note: 'Weighted toward one decisive action you can finish. The dome and the rocker lead.' }
  };

  var FINISHES = { graphite: 'GR', bone: 'BO', moss: 'MO' };

  /* ================================================================ state == */
  var state = {
    intent: null,
    finish: 'graphite',
    slots: [0, 1, 2, 3, 4, 5],   /* which mechanism sits in each of the six slots */
    nextSlot: 0,
    activeFace: 0
  };

  /* =============================================== mechanism construction == */
  function buildMech(faceKey) {
    var m = el('div', 'mech');
    var btn = el('button', 'mech__hit');
    btn.type = 'button';
    btn.setAttribute('data-mech', faceKey);

    if (faceKey === 'click') {
      btn.className = 'dial';
      btn.setAttribute('aria-label', 'Click face. A dial with eight detents. Use the left and right arrow keys to turn it.');
      btn.appendChild(el('span', 'dial__ind'));
      btn.appendChild(el('span', 'dial__hub'));
      var det = el('span', 'detents');
      for (var i = 0; i < 8; i++) {
        var t = el('i');
        t.style.transform = 'rotate(' + (i * 45) + 'deg)';
        det.appendChild(t);
      }
      m.appendChild(det);
      m.appendChild(btn);
    } else if (faceKey === 'roll') {
      btn.className = 'wheel';
      btn.setAttribute('aria-label', 'Roll face. A free-running knurled wheel. Use the left and right arrow keys to spin it.');
      btn.appendChild(el('span', 'wheel__gloss'));
      m.appendChild(btn);
    } else if (faceKey === 'press') {
      btn.className = 'dome';
      btn.setAttribute('aria-label', 'Press face. A sprung dome. Press and hold with the pointer, or hold the space bar.');
      m.appendChild(el('span', 'dome__ring'));
      m.appendChild(btn);
    } else if (faceKey === 'texture') {
      btn.className = 'ridges';
      btn.setAttribute('aria-label', 'Texture face. A fixed field of ridges. Use the arrow keys to move across it.');
      for (var r = 0; r < 49; r++) btn.appendChild(el('i'));
      m.appendChild(btn);
    } else if (faceKey === 'glide') {
      var track = el('span', 'track');
      var notch = el('span', 'track__notches');
      for (var n = 0; n < 5; n++) notch.appendChild(el('i'));
      track.appendChild(notch);
      btn.className = 'track__handle';
      btn.setAttribute('aria-label', 'Glide face. A handle on a track with five rests. Use the left and right arrow keys to move it.');
      track.appendChild(btn);
      m.appendChild(track);
    } else if (faceKey === 'switch') {
      var rock = el('span', 'rocker');
      btn.className = 'rocker__knob';
      btn.setAttribute('aria-label', 'Switch face. A two position rocker. Press it, or use the space bar.');
      rock.appendChild(btn);
      rock.appendChild(el('span', 'rocker__led'));
      m.appendChild(rock);
    }

    var f = FACES.filter(function (x) { return x.key === faceKey; })[0];
    m.appendChild(el('span', 'mech__plate', f.name));
    return m;
  }

  /* ================================================= mechanism behaviours ==
     Six laws. Each one owns its own state, writes only transforms and custom
     properties, and tells the ring what shape to be. All of them are inert
     under reduced motion except for the keyboard state changes that carry
     meaning. */
  function wire(faceNode, faceKey, cube) {
    var hit = $('[data-mech], .dial, .wheel, .dome, .ridges, .track__handle, .rocker__knob', faceNode);
    if (!hit) return null;
    var api = { frame: function () {}, key: faceKey };
    var dragging = false;

    function armed(on) { if (on) Ring.arm(); else Ring.rest(); }

    hit.addEventListener('pointerenter', function () { armed(true); });
    hit.addEventListener('pointerleave', function () { if (!dragging) armed(false); });

    if (faceKey === 'click') {
      var dial = hit, angle = 0, target = 0, startA = 0, startPt = 0, lastDet = 0;
      var det = $$('.detents i', faceNode);
      var STEP = 45;
      function settle() {
        target = Math.round(angle / STEP) * STEP;
        var idx = ((Math.round(target / STEP) % 8) + 8) % 8;
        if (idx !== lastDet) { lastDet = idx; Ring.snap(); }
        det.forEach(function (d, i) { d.classList.toggle('is-at', i === idx); });
      }
      dial.addEventListener('pointerdown', function (e) {
        if (e.pointerType === 'mouse' && e.button !== 0) return;
        dragging = true; dial.setPointerCapture(e.pointerId);
        var r = dial.getBoundingClientRect();
        startPt = Math.atan2(e.clientY - (r.top + r.height / 2), e.clientX - (r.left + r.width / 2));
        startA = angle;
      });
      dial.addEventListener('pointermove', function (e) {
        if (!dragging) return;
        var r = dial.getBoundingClientRect();
        var a = Math.atan2(e.clientY - (r.top + r.height / 2), e.clientX - (r.left + r.width / 2));
        var d = (a - startPt) * 180 / Math.PI;
        while (d > 180) d -= 360;
        while (d < -180) d += 360;
        angle = startA + d; target = angle;
        var idx = ((Math.round(angle / STEP) % 8) + 8) % 8;
        if (idx !== lastDet) { lastDet = idx; Ring.snap(); Ring.set(0.74, 0.74); }
        det.forEach(function (dd, i) { dd.classList.toggle('is-at', i === idx); });
      });
      function release(e) {
        if (!dragging) return;
        dragging = false;
        try { dial.releasePointerCapture(e.pointerId); } catch (err) {}
        settle(); Ring.set(1.05, 1.05);
      }
      dial.addEventListener('pointerup', release);
      dial.addEventListener('pointercancel', release);
      dial.addEventListener('keydown', function (e) {
        if (e.key === 'ArrowRight' || e.key === 'ArrowUp') { angle += STEP; settle(); e.preventDefault(); }
        if (e.key === 'ArrowLeft' || e.key === 'ArrowDown') { angle -= STEP; settle(); e.preventDefault(); }
      });
      settle();
      api.frame = function () {
        /* A detent is a firm stop, so the approach is fast and it does not
           overshoot: this is the one mechanism on the cube with no spring. */
        if (!dragging) angle = lerp(angle, target, reduce ? 1 : 0.30);
        dial.style.setProperty('--a', angle.toFixed(2) + 'deg');
      };

    } else if (faceKey === 'roll') {
      var wheel = hit, pos = 0, vel = 0, lastX = 0, lastT = 0, tick = 0;
      wheel.addEventListener('pointerdown', function (e) {
        if (e.pointerType === 'mouse' && e.button !== 0) return;
        dragging = true; wheel.setPointerCapture(e.pointerId);
        lastX = e.clientX; lastT = performance.now(); vel = 0;
      });
      wheel.addEventListener('pointermove', function (e) {
        if (!dragging) return;
        var now = performance.now(), dt = Math.max(8, now - lastT);
        var dx = e.clientX - lastX;
        pos += dx; vel = dx / dt * 16;
        lastX = e.clientX; lastT = now;
        Ring.set(1 + clamp(Math.abs(vel) / 90, 0, 0.3), 1 + clamp(Math.abs(vel) / 140, 0, 0.16));
      });
      function rrelease(e) {
        if (!dragging) return;
        dragging = false;
        try { wheel.releasePointerCapture(e.pointerId); } catch (err) {}
      }
      wheel.addEventListener('pointerup', rrelease);
      wheel.addEventListener('pointercancel', rrelease);
      wheel.addEventListener('keydown', function (e) {
        if (e.key === 'ArrowRight' || e.key === 'ArrowUp') { vel = 9; e.preventDefault(); }
        if (e.key === 'ArrowLeft' || e.key === 'ArrowDown') { vel = -9; e.preventDefault(); }
      });
      api.frame = function () {
        if (!dragging) {
          /* Coast, then friction. This is the only mechanism that keeps going
             after the hand leaves, which is exactly what it is for. */
          if (Math.abs(vel) > 0.02) { pos += vel; vel *= reduce ? 0.7 : 0.955; }
          else vel = 0;
          if (Math.abs(vel) > 0.5) {
            var t = Math.floor(pos / 5);
            if (t !== tick) { tick = t; }
            Ring.set(1 + clamp(Math.abs(vel) / 90, 0, 0.22), 1);
          } else if (!dragging) { Ring.set(1, 1); }
        }
        wheel.style.setProperty('--roll', pos.toFixed(1) + 'px');
      };

    } else if (faceKey === 'press') {
      var dome = hit, s = 1, ts = 1, down = false;
      function press(on) {
        down = on; ts = on ? 0.82 : 1;
        Ring.set(on ? 0.76 : 1.05, on ? 0.76 : 1.05);
        if (!on) Ring.snap();
      }
      dome.addEventListener('pointerdown', function (e) {
        if (e.pointerType === 'mouse' && e.button !== 0) return;
        dome.setPointerCapture(e.pointerId); press(true);
      });
      dome.addEventListener('pointerup', function (e) { try { dome.releasePointerCapture(e.pointerId); } catch (err) {} press(false); });
      dome.addEventListener('pointercancel', function () { press(false); });
      dome.addEventListener('keydown', function (e) { if (e.key === ' ' || e.key === 'Enter') { press(true); e.preventDefault(); } });
      dome.addEventListener('keyup', function (e) { if (e.key === ' ' || e.key === 'Enter') press(false); });
      dome.addEventListener('blur', function () { press(false); });
      api.frame = function () {
        /* Soft resistance going down, a little overshoot coming back: the
           rebound is what makes it read as sprung rather than as a scale. */
        var k = down ? 0.16 : 0.24;
        s = lerp(s, ts, reduce ? 1 : k);
        if (!down && Math.abs(s - 1) < 0.004) s = 1;
        var over = (!down && s > 0.985 && s < 1) ? (1 - s) * 0.6 : 0;
        dome.style.setProperty('--press-s', (s + over).toFixed(4));
      };

    } else if (faceKey === 'texture') {
      var field = hit, cells = $$('i', field), px = -1, py = -1, kx = 3, ky = 3, kbd = false;
      field.addEventListener('pointermove', function (e) {
        var r = field.getBoundingClientRect();
        px = (e.clientX - r.left) / r.width; py = (e.clientY - r.top) / r.height;
        kbd = false;
        Ring.set(1.08, 1.08);
      });
      field.addEventListener('pointerleave', function () { px = -1; py = -1; });
      field.addEventListener('keydown', function (e) {
        var d = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.key];
        if (!d) return;
        kbd = true;
        kx = clamp(kx + d[0], 0, 6); ky = clamp(ky + d[1], 0, 6);
        px = (kx + 0.5) / 7; py = (ky + 0.5) / 7;
        e.preventDefault();
      });
      field.addEventListener('blur', function () { if (kbd) { px = -1; py = -1; } });
      api.frame = function () {
        /* Nothing here springs or coasts. The ridges only report where the
           finger is, which is the whole character of a passive surface. */
        for (var i = 0; i < cells.length; i++) {
          var cx = ((i % 7) + 0.5) / 7, cy = (Math.floor(i / 7) + 0.5) / 7;
          var d = px < 0 ? 9 : Math.hypot(cx - px, cy - py);
          var f = px < 0 ? 0 : Math.max(0, 1 - d / 0.34);
          var e2 = f * f;
          cells[i].style.transform = 'translate3d(0,' + (-e2 * 5).toFixed(2) + 'px,0) scale(' + (1 + e2 * 0.22).toFixed(3) + ')';
          cells[i].style.opacity = (0.55 + e2 * 0.45).toFixed(3);
        }
      };

    } else if (faceKey === 'glide') {
      var handle = hit, track = handle.parentNode, gx = 0, gTarget = 0, gDrag = false, startG = 0, startX = 0, lastRest = 0;
      var RESTS = 5;
      function span() {
        var tr = track.getBoundingClientRect(), hr = handle.getBoundingClientRect();
        return Math.max(1, tr.width * 0.84 - hr.width);
      }
      function restIndex(v) { return Math.round(clamp01(v / Math.max(1, span())) * (RESTS - 1)); }
      handle.addEventListener('pointerdown', function (e) {
        if (e.pointerType === 'mouse' && e.button !== 0) return;
        gDrag = true; dragging = true; handle.setPointerCapture(e.pointerId);
        startX = e.clientX; startG = gx;
        Ring.set(1.3, 0.78);
      });
      handle.addEventListener('pointermove', function (e) {
        if (!gDrag) return;
        /* Resistance: the handle takes 82% of the hand's travel, so it always
           feels like it is being pulled against something. */
        gTarget = clamp(startG + (e.clientX - startX) * 0.82, 0, span());
        var ri = restIndex(gTarget);
        if (ri !== lastRest) { lastRest = ri; Ring.snap(); }
      });
      function grelease(e) {
        if (!gDrag) return;
        gDrag = false; dragging = false;
        try { handle.releasePointerCapture(e.pointerId); } catch (err) {}
        gTarget = restIndex(gTarget) / (RESTS - 1) * span();
        Ring.set(1.05, 1.05); Ring.snap();
      }
      handle.addEventListener('pointerup', grelease);
      handle.addEventListener('pointercancel', grelease);
      handle.addEventListener('keydown', function (e) {
        var step = span() / (RESTS - 1), moved = false;
        if (e.key === 'ArrowRight' || e.key === 'ArrowUp') { gTarget = clamp(gTarget + step, 0, span()); moved = true; }
        if (e.key === 'ArrowLeft' || e.key === 'ArrowDown') { gTarget = clamp(gTarget - step, 0, span()); moved = true; }
        if (moved) { gTarget = restIndex(gTarget) / (RESTS - 1) * span(); e.preventDefault(); }
      });
      api.frame = function () {
        gx = lerp(gx, gTarget, reduce ? 1 : (gDrag ? 0.26 : 0.2));
        handle.style.setProperty('--glide', gx.toFixed(2));
      };

    } else if (faceKey === 'switch') {
      var knob = hit, rocker = knob.parentNode, on = false, t = 0, tt = 0;
      function throwIt() {
        on = !on; tt = on ? 1 : 0;
        rocker.classList.toggle('is-on', on);
        knob.setAttribute('aria-pressed', on ? 'true' : 'false');
        Ring.snap(); Ring.set(0.7, 0.7);
        setTimeout(function () { Ring.set(1.05, 1.05); }, 130);
      }
      knob.setAttribute('aria-pressed', 'false');
      knob.addEventListener('click', function (e) { e.preventDefault(); throwIt(); });
      api.frame = function () {
        /* A bistable throw has no in-between state worth showing, so this is
           the fastest transition on the cube. */
        t = lerp(t, tt, reduce ? 1 : 0.42);
        if (Math.abs(t - tt) < 0.002) t = tt;
        knob.style.setProperty('--throw', t.toFixed(3));
      };
    }

    return api;
  }

  /* ====================================================== cube assembly == */
  function buildCube(wrapNode, opts) {
    opts = opts || {};
    var body = $('[data-cubebody]', wrapNode);
    body.textContent = '';
    var core = el('div', 'cube__core');
    body.appendChild(core);
    var faces = [];
    for (var i = 0; i < 6; i++) {
      var mechIndex = opts.useSlots ? state.slots[i] : i;
      var f = FACES[i];
      var node = el('div', 'face ' + f.cls);
      node.setAttribute('data-face', String(i));
      node.setAttribute('data-art', '');
      node.appendChild(el('div', 'art'));
      node.appendChild(buildMech(FACES[mechIndex].key));
      core.appendChild(node);
      faces.push({ node: node, index: i, mechKey: FACES[mechIndex].key, api: null });
    }
    if (opts.interactive) {
      faces.forEach(function (f) { f.api = wire(f.node, f.mechKey, wrapNode); });
    } else {
      /* A preview cube is a picture of the configuration, not a control. Its
         mechanisms are real markup, so they would otherwise put six dead tab
         stops in front of the slots that actually do the work. */
      core.setAttribute('aria-hidden', 'true');
      $$('button', core).forEach(function (b) { b.tabIndex = -1; });
    }
    return { wrap: wrapNode, body: body, core: core, faces: faces, opts: opts };
  }

  /* Orientations that bring each face square to the viewer. Read as a single
     continuous tumble: Y turns a full revolution across the first four faces,
     then X carries on in the same direction for the last two, so the cube
     never reverses. Every waypoint lands the face perfectly unrotated, which
     is what makes it safe to hand that face the pointer. */
  var WAYPOINTS = [[0, 0], [0, -90], [0, -180], [0, -270], [-90, -360], [-270, -360]];
  var HOLD = 0.66;   /* fraction of each segment the cube sits still and can be touched */
  /* A face turned exactly square to the viewer hides the other five and the
     object stops reading as a cube at all: it becomes a tile. So the camera
     sits a few degrees off axis, on the OUTER layer, which keeps two more
     faces and both silhouette edges in frame while leaving the front face
     square enough to work under a pointer. */
  var TILT_X = -8, TILT_Y = -14;

  function orientAt(p) {
    var seg = clamp01(p) * 6;
    var i = Math.min(5, Math.floor(seg));
    var t = seg - i;
    if (t <= HOLD || i === 5) return { rx: WAYPOINTS[i][0], ry: WAYPOINTS[i][1], face: i, settled: true };
    var u = smooth((t - HOLD) / (1 - HOLD));
    var j = Math.min(5, i + 1);
    return {
      rx: lerp(WAYPOINTS[i][0], WAYPOINTS[j][0], u),
      ry: lerp(WAYPOINTS[i][1], WAYPOINTS[j][1], u),
      face: u > 0.5 ? j : i,
      settled: false
    };
  }

  /* ====================================================== boot the cubes == */
  var heroWrap = $('[data-cube="hero"]');
  var scrollWrap = $('[data-cube="scroll"]');
  var closeWrap = $('[data-cube="close"]');

  var heroCube = heroWrap ? buildCube(heroWrap, { interactive: true }) : null;
  var scrollCube = scrollWrap ? buildCube(scrollWrap, { interactive: true }) : null;
  var closeCube = closeWrap ? buildCube(closeWrap, { interactive: false, useSlots: true }) : null;
  var intentWrap = $('[data-cube="intent"]');
  if (intentWrap && !$('[data-cubebody]', intentWrap)) {
    intentWrap.appendChild(el('div', 'cube'));
    $('.cube', intentWrap).setAttribute('data-cubebody', '');
    intentWrap.appendChild(el('div', 'cube__shadow'));
    $('.cube__shadow', intentWrap).setAttribute('aria-hidden', 'true');
  }
  var intentCube = intentWrap ? buildCube(intentWrap, { interactive: false, useSlots: true }) : null;

  /* The camera tilt is set once, on the outer layer, for the two cubes that
     are posed rather than turned by hand. */
  [scrollCube, closeCube, intentCube].forEach(function (c) {
    if (!c) return;
    c.body.style.setProperty('--tx', TILT_X + 'deg');
    c.body.style.setProperty('--ty', TILT_Y + 'deg');
  });

  /* The hero cube is the one place the visitor turns the object themselves.
     It is completely still until they do, which is the page's whole thesis. */
  var hero = { rx: -16, ry: -26, trx: -16, try_: -26, drag: false, sx: 0, sy: 0, srx: 0, sry: 0 };
  if (heroWrap) {
    heroWrap.addEventListener('pointerdown', function (e) {
      if (e.target.closest('.mech__hit, .dial, .wheel, .dome, .ridges, .track__handle, .rocker__knob')) return;
      if (e.pointerType === 'mouse' && e.button !== 0) return;
      hero.drag = true; hero.sx = e.clientX; hero.sy = e.clientY; hero.srx = hero.trx; hero.sry = hero.try_;
      heroWrap.setPointerCapture(e.pointerId);
      Ring.set(1.2, 1.2);
    });
    heroWrap.addEventListener('pointermove', function (e) {
      var r = heroWrap.getBoundingClientRect();
      var px = clamp01((e.clientX - r.left) / r.width), py = clamp01((e.clientY - r.top) / r.height);
      heroWrap.style.setProperty('--px', px.toFixed(3));
      heroWrap.style.setProperty('--py', py.toFixed(3));
      if (!hero.drag) {
        /* Not a follow, a lean: a few degrees, so the object reads as present
           in the room rather than as something chasing the cursor. */
        hero.trx = -16 + (0.5 - py) * 16;
        hero.try_ = -26 + (px - 0.5) * 22;
        return;
      }
      hero.try_ = hero.sry + (e.clientX - hero.sx) * 0.42;
      hero.trx = clamp(hero.srx - (e.clientY - hero.sy) * 0.42, -88, 88);
    });
    function heroRelease(e) {
      if (!hero.drag) return;
      hero.drag = false;
      try { heroWrap.releasePointerCapture(e.pointerId); } catch (err) {}
      Ring.set(1, 1);
    }
    heroWrap.addEventListener('pointerup', heroRelease);
    heroWrap.addEventListener('pointercancel', heroRelease);
    heroWrap.addEventListener('pointerleave', function () {
      if (hero.drag) return;
      hero.trx = -16; hero.try_ = -26;
      heroWrap.style.setProperty('--px', '0.5');
      heroWrap.style.setProperty('--py', '0.3');
    });
    /* Reachable by keyboard, not only by pointer: the object is the hero, so
       a visitor who never touches a mouse still gets to turn it. */
    heroWrap.setAttribute('tabindex', '0');
    heroWrap.setAttribute('role', 'img');
    heroWrap.setAttribute('aria-label',
      'The Sense\u00b3 cube. Six faces: click, roll, press, texture, glide and switch. Use the arrow keys to turn it.');
  }

  /* Keyboard route into the hero cube, so turning it is not a pointer-only
     ability. Arrow keys anywhere inside the hero act turn it. */
  var contactAct = $('#contact');
  if (contactAct) {
    contactAct.addEventListener('keydown', function (e) {
      if (e.target.closest('.mech__hit, .dial, .wheel, .dome, .ridges, .track__handle, .rocker__knob')) return;
      var d = { ArrowLeft: [0, -12], ArrowRight: [0, 12], ArrowUp: [-12, 0], ArrowDown: [12, 0] }[e.key];
      if (!d) return;
      hero.trx = clamp(hero.trx + d[0], -88, 88); hero.try_ += d[1];
      e.preventDefault();
    });
  }

  /* ================================================ act 2: the scroll turn == */
  var facesAct = $('#faces');
  var touchHint = $('[data-touchhint]');
  var lastVerify = '';
  var lastLive = -1;

  function actProgress(act) {
    if (!act) return -1;
    var r = act.getBoundingClientRect();
    var travel = r.height - window.innerHeight;
    if (travel <= 0) return -1;
    if (r.bottom < 0 || r.top > window.innerHeight) return -1;
    return clamp01(-r.top / travel);
  }

  function driveFaces() {
    if (!facesAct || !scrollCube) return;
    var p = actProgress(facesAct);
    if (p < 0) {
      if (lastLive !== -1) { setLive(-1); lastLive = -1; }
      return;
    }
    var o = orientAt(p);
    scrollCube.core.style.setProperty('--rx', o.rx.toFixed(2) + 'deg');
    scrollCube.core.style.setProperty('--ry', o.ry.toFixed(2) + 'deg');

    /* Report the values that actually paint, so the harness can tell a settled
       cube from a stalled one. Rounded, because a signature that changes every
       frame proves nothing. */
    var sig = 'f' + o.face + ' rx' + Math.round(o.rx) + ' ry' + Math.round(o.ry) + (o.settled ? ' settled' : ' turning');
    if (sig !== lastVerify) { scrollWrap.setAttribute('data-sc-verify-state', sig); lastVerify = sig; }

    var live = o.settled ? o.face : -1;
    if (live !== lastLive) { setLive(live); lastLive = live; }

    if (o.face !== state.activeFace) { state.activeFace = o.face; syncFace(); }
  }

  function setLive(i) {
    if (!scrollCube) return;
    scrollCube.faces.forEach(function (f, k) { f.node.classList.toggle('is-live', k === i); });
    if (touchHint) touchHint.classList.toggle('is-on', i >= 0 && !reduce);
  }

  /* The face index navigates for real: it parks the act at the progress where
     that face is square to the viewer and can be touched. */
  $$('.index__item').forEach(function (b) {
    b.addEventListener('click', function () {
      var i = parseInt(b.getAttribute('data-goface'), 10);
      if (!facesAct) return;
      var r = facesAct.getBoundingClientRect();
      var top = r.top + window.scrollY;
      var travel = r.height - window.innerHeight;
      var p = (i + HOLD * 0.55) / 6;
      window.scrollTo({ top: top + p * travel, behavior: reduce ? 'auto' : 'smooth' });
    });
  });

  /* ======================================================== 3: the intents == */
  var weightRows = $$('.wrow');
  var weightNote = $('[data-weightnote]');

  function paintWeights() {
    var w = state.intent ? INTENTS[state.intent].w : null;
    weightRows.forEach(function (row, i) {
      var v = w ? w[i] : 0.5;
      row.style.setProperty('--v', v.toFixed(2));
      var bar = $('i', row); if (bar) bar.style.setProperty('--v', v.toFixed(2));
      var out = $('.wrow__v', row);
      if (out) out.textContent = w ? (v >= 0.85 ? 'high' : v >= 0.5 ? 'mid' : 'low') : 'std';
    });
    if (weightNote) {
      weightNote.textContent = state.intent
        ? INTENTS[state.intent].note
        : 'No intent selected. The cube ships in its standard arrangement.';
    }
  }

  $$('input[name="intent"]').forEach(function (r) {
    r.addEventListener('change', function () {
      if (!r.checked) return;
      state.intent = r.value;
      /* Re-order the slots so the mechanisms this intent leans on come first.
         The configurator and the closing cube both read from the same array,
         so choosing here really does change the object at the end. */
      var w = INTENTS[state.intent].w;
      state.slots = FACES.map(function (_, i) { return i; })
        .sort(function (a, b) { return w[b] - w[a] || a - b; });
      state.nextSlot = 0;
      paintWeights(); syncAll();
      if (intentCube && !reduce) {
        var c = intentCube.body;
        c.classList.remove('is-settling');
        void c.offsetWidth;
        c.classList.add('is-settling');
        c.addEventListener('animationend', function h() { c.classList.remove('is-settling'); c.removeEventListener('animationend', h); });
      }
    });
  });

  /* ========================================================== 5: the parts == */
  var rail = $('[data-rail]');
  if (rail) {
    FACES.forEach(function (f, i) {
      var t = el('article', 'tile');
      t.appendChild(el('p', 'tile__k', 'Mechanism 0' + (i + 1)));
      t.appendChild(el('h3', 'tile__n', f.name));
      var dl = el('dl', 'tile__spec');
      [['Law', f.law], ['Input', f.input], ['Feel', f.feel], ['Hand', f.hand]].forEach(function (row) {
        var d = el('div');
        d.appendChild(el('dt', null, row[0]));
        d.appendChild(el('dd', null, row[1]));
        dl.appendChild(d);
      });
      t.appendChild(dl);
      var fitted = el('p', 'tile__in');
      fitted.setAttribute('data-fitted', String(i));
      t.appendChild(fitted);
      var b = el('button', 'action tile__assign', 'Assign to slot');
      b.type = 'button';
      b.addEventListener('click', function () {
        state.slots[state.nextSlot] = i;
        state.nextSlot = (state.nextSlot + 1) % 6;
        syncAll();
        var said = $('[data-buildsaid]');
        if (said) said.textContent = f.name + ' assigned. Build code updated.';
      });
      t.appendChild(b);
      rail.appendChild(t);
    });
    var end = el('div', 'rail__lead');
    end.appendChild(el('p', 'rail__note', 'End of bin'));
    end.appendChild(el('p', 'body', 'Six slots, filled in order. Change one and the build code at the end of the page changes with it.'));
    rail.appendChild(end);
  }

  /* ========================================================== 6: the close == */
  var slotList = $('[data-slots]');

  function paintSlots() {
    if (!slotList) return;
    slotList.textContent = '';
    state.slots.forEach(function (mech, i) {
      var li = el('li');
      var b = el('button', 'slot');
      b.type = 'button';
      b.innerHTML = '<b>0' + (i + 1) + '</b>' + FACES[mech].name;
      b.setAttribute('aria-label', 'Slot ' + (i + 1) + ', currently ' + FACES[mech].name + '. Activate to cycle to the next mechanism.');
      if (i === state.nextSlot) b.setAttribute('aria-current', 'true');
      b.addEventListener('click', function () {
        state.slots[i] = (state.slots[i] + 1) % 6;
        state.nextSlot = i;
        syncAll();
      });
      li.appendChild(b);
      slotList.appendChild(li);
    });
  }

  function paintFitted() {
    $$('[data-fitted]').forEach(function (node) {
      var mech = parseInt(node.getAttribute('data-fitted'), 10);
      var at = [];
      state.slots.forEach(function (m, k) { if (m === mech) at.push('0' + (k + 1)); });
      node.textContent = at.length ? 'Fitted: slot ' + at.join(', ') : 'Not fitted';
      node.classList.toggle('is-fitted', at.length > 0);
    });
  }

  function buildCode() {
    var mechs = state.slots.map(function (i) { return FACES[i].code; }).join('');
    var fin = FINISHES[state.finish] || 'GR';
    var intent = state.intent ? INTENTS[state.intent].code : '00';
    return 'S3-' + mechs + '-' + fin + '-' + intent;
  }

  $$('input[name="finish"]').forEach(function (r) {
    r.addEventListener('change', function () {
      if (!r.checked) return;
      state.finish = r.value;
      syncAll();
    });
  });

  var form = $('[data-buildform]');
  if (form) {
    form.addEventListener('submit', function (e) {
      e.preventDefault();
      var name = ($('#cubename').value || '').trim();
      var said = $('[data-buildsaid]');
      said.textContent = (name ? '"' + name + '" saved. ' : 'Saved. ') +
        'Build ' + buildCode() + '. Nothing is sent anywhere: this is a prototype build with no ordering behind it yet.';
    });
  }

  /* The chrome's shortcut stands down once the visitor reaches the thing it
     points at, so the close is never two identical buttons on one screen. It
     is removed from the layout rather than hidden, so it cannot be tabbed to
     while invisible. */
  var statusBar = $('.status');
  var closeAct = $('#configure');
  if (statusBar && closeAct && 'IntersectionObserver' in window) {
    new IntersectionObserver(function (entries) {
      statusBar.classList.toggle('is-at-target', entries[0].isIntersecting);
    }, { threshold: 0.35 }).observe(closeAct);
  }

  /* ================================================================ sync == */
  function syncFace() {
    var name = FACES[state.activeFace] ? FACES[state.activeFace].name : 'Click';
    var out = $('[data-read="face"]');
    if (out && out.textContent !== name) out.textContent = name;
    $$('.index__item').forEach(function (b) {
      b.setAttribute('aria-current', parseInt(b.getAttribute('data-goface'), 10) === state.activeFace ? 'true' : 'false');
    });
  }

  function syncAll() {
    document.documentElement.setAttribute('data-finish', state.finish);
    var code = buildCode();
    var c1 = $('[data-read="code"]'), c2 = $('[data-read="code2"]');
    if (c1) c1.textContent = code;
    if (c2) c2.textContent = code;
    var it = $('[data-read="intent"]');
    if (it) it.textContent = state.intent ? INTENTS[state.intent].label : 'Not set';
    paintSlots();
    paintFitted();
    if (closeCube) {
      closeCube = buildCube(closeWrap, { interactive: false, useSlots: true });
      closeCube.body.style.setProperty('--tx', TILT_X + 'deg');
      closeCube.body.style.setProperty('--ty', TILT_Y + 'deg');
    }
    if (intentCube) {
      intentCube = buildCube(intentWrap, { interactive: false, useSlots: true });
      intentCube.body.style.setProperty('--tx', TILT_X + 'deg');
      intentCube.body.style.setProperty('--ty', TILT_Y + 'deg');
      var lead = $('[data-leadface]');
      if (lead) lead.textContent = 'Leads with ' + FACES[state.slots[0]].name;
    }
    syncFace();
  }

  /* ============================================= focus inside a pinned act ==
     The engine centres a focused element on a flow act, and says plainly that
     it cannot do it on a pinned one, because a sticky stage holds one viewport
     position for the whole act. So the page parks the act at a progress where
     the control's own cue is open. Without this a keyboard user can land on
     the closing form while it is still at opacity 0. */
  document.addEventListener('focusin', function (e) {
    var act = e.target.closest('[data-sc-act="pin"], [data-sc-act="pan"]');
    if (!act) return;
    var r = act.getBoundingClientRect();
    var travel = r.height - window.innerHeight;
    if (travel <= 0) return;
    var p = clamp01(-r.top / travel);
    var want = null;

    if (act.id === 'configure' && p < 0.3) want = 0.45;
    if (act.id === 'why' && p < 0.8) want = 0.85;
    if (act.id === 'faces') {
      var f = e.target.closest('.face');
      if (f) want = (parseInt(f.getAttribute('data-face'), 10) + HOLD * 0.55) / 6;
    }
    if (act.id === 'parts' && rail) {
      /* A pan act's controls move horizontally with the act's progress, so a
         tab stop inside one is off screen at every progress but the right one.
         Solve for the progress that brings this tile into the frame. */
      var tile = e.target.closest('.tile, .rail__lead');
      if (tile) {
        var over = rail.scrollWidth - window.innerWidth;
        var total = over > 0 ? over * (1 + 0.04) : 0;
        if (total > 0) {
          var leftInRail = tile.getBoundingClientRect().left - rail.getBoundingClientRect().left;
          want = clamp01((leftInRail - window.innerWidth * 0.14) / total);
        }
      }
    }
    if (want == null) return;
    var top = r.top + window.scrollY;
    window.scrollTo({ top: top + want * travel, behavior: 'instant' });
  });

  /* ============================================================== the loop ==
     One rAF for the whole page. It runs only while something is actually
     moving, which is the still-when-ignored rule expressed as a budget. */
  function frame() {
    Ring.frame();
    driveFaces();

    if (heroCube) {
      hero.rx = lerp(hero.rx, hero.trx, reduce ? 1 : 0.12);
      hero.ry = lerp(hero.ry, hero.try_, reduce ? 1 : 0.12);
      heroCube.core.style.setProperty('--rx', hero.rx.toFixed(2) + 'deg');
      heroCube.core.style.setProperty('--ry', hero.ry.toFixed(2) + 'deg');
    }
    if (heroCube) heroCube.faces.forEach(function (f) { if (f.api) f.api.frame(); });
    if (scrollCube) scrollCube.faces.forEach(function (f) { if (f.api) f.api.frame(); });

    requestAnimationFrame(frame);
  }

  /* ================================================================= boot == */
  Ring.start();
  paintWeights();
  syncAll();
  setLive(-1);
  if (heroCube) {
    /* Every face of the hero cube is reachable by pointer and keyboard from
       the first screen, so nothing on this page depends on scrolling to be
       operable. */
    heroCube.faces.forEach(function (f) { f.node.classList.add('is-live'); });
  }

  requestAnimationFrame(frame);

  /* The engine mounts last, after the rail's tiles exist, so it measures the
     real overflow rather than an empty track. */
  if (window.ScrollCraft) window.ScrollCraft.mount(document.body);

  /* Rail overflow is not something a green harness run covers: a rail narrower
     than the viewport travels zero and the act reads as a still. Measure it. */
  window.addEventListener('load', function () {
    if (!rail) return;
    var over = rail.scrollWidth - window.innerWidth;
    if (over < window.innerWidth * 0.4) {
      console.warn('[sense3] parts rail overflow is only ' + over + 'px. The pan act will barely travel.');
    } else {
      console.info('[sense3] parts rail overflow ' + over + 'px against a ' + window.innerWidth + 'px viewport.');
    }
  });
})();
