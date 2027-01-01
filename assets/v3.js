/* DTBrief v3 "Signal Room" — theme toggle + homepage episode player +
   pipeline animation (Dec 4, 2026, fidelity pass).
   The initial theme is set before paint by the inline script in <head>
   (localStorage "dtb-theme", default dark). This file wires the Dark/Light
   pill toggle (present in the homepage masthead markup; injected into the
   shared header on inner pages), the homepage hero player with chapters,
   and the "Agents in action" pipeline animation. Everything is defensive:
   pages without those elements simply skip those parts. */
(function () {
  "use strict";

  /* ---------------- theme toggle ---------------- */
  var MOON = '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M20.6 14.2A8.5 8.5 0 0 1 9.8 3.4a.6.6 0 0 0-.8-.8 10.5 10.5 0 1 0 12.4 12.4.6.6 0 0 0-.8-.8Z" fill="currentColor"/></svg>';
  var SUN = '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" aria-hidden="true"><circle cx="12" cy="12" r="4.2" fill="currentColor"/><path d="M12 2.5v2.4M12 19.1v2.4M2.5 12h2.4M19.1 12h2.4M4.9 4.9l1.7 1.7M17.4 17.4l1.7 1.7M19.1 4.9l-1.7 1.7M6.6 17.4l-1.7 1.7" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>';

  function currentTheme() {
    return document.documentElement.getAttribute("data-theme") === "light" ? "light" : "dark";
  }

  function syncToggles() {
    var isLight = currentTheme() === "light";
    var groups = document.querySelectorAll(".sr-theme-toggle");
    for (var i = 0; i < groups.length; i++) {
      var dark = groups[i].querySelector('[data-theme-btn="dark"]');
      var light = groups[i].querySelector('[data-theme-btn="light"]');
      if (dark) dark.setAttribute("aria-pressed", String(!isLight));
      if (light) light.setAttribute("aria-pressed", String(isLight));
    }
  }

  function setTheme(t) {
    document.documentElement.setAttribute("data-theme", t);
    try { localStorage.setItem("dtb-theme", t); } catch (e) {}
    syncToggles();
  }

  function buildToggle() {
    var g = document.createElement("div");
    g.className = "sr-theme-toggle";
    g.setAttribute("role", "group");
    g.setAttribute("aria-label", "Color theme");
    g.innerHTML =
      '<button type="button" data-theme-btn="dark" aria-pressed="true">' + MOON + "Dark</button>" +
      '<button type="button" data-theme-btn="light" aria-pressed="false">' + SUN + "Light</button>";
    return g;
  }

  function wireToggleGroup(g) {
    var dark = g.querySelector('[data-theme-btn="dark"]');
    var light = g.querySelector('[data-theme-btn="light"]');
    if (dark) dark.addEventListener("click", function () { setTheme("dark"); });
    if (light) light.addEventListener("click", function () { setTheme("light"); });
  }

  function initTheme() {
    var groups = document.querySelectorAll(".sr-theme-toggle");
    for (var i = 0; i < groups.length; i++) wireToggleGroup(groups[i]);
    if (!groups.length) {
      var actions = document.querySelector(".sitehdr-actions");
      if (actions) {
        var g = buildToggle();
        var searchBtn = actions.querySelector(".sitehdr-searchbtn");
        if (searchBtn) actions.insertBefore(g, searchBtn);
        else actions.appendChild(g);
        wireToggleGroup(g);
      }
    }
    syncToggles();
  }

  /* ---------------- homepage hero player + chapters ---------------- */
  function fmt(s) {
    if (!isFinite(s) || s < 0) s = 0;
    s = Math.floor(s);
    return Math.floor(s / 60) + ":" + ("0" + (s % 60)).slice(-2);
  }

  function initPlayer() {
    var audio = document.getElementById("hp-audio");
    var playBtn = document.getElementById("hp-play");
    var wave = document.getElementById("hp-wave");
    var list = document.getElementById("chapterList");
    var dataEl = document.getElementById("hp-chapters");
    if (!audio || !playBtn || !wave || !list || !dataEl) return;

    var chapters = [];
    try { chapters = JSON.parse(dataEl.textContent) || []; } catch (e) {}
    if (!chapters.length) return;

    var playIcon = document.getElementById("hp-play-icon");
    var pauseIcon = document.getElementById("hp-pause-icon");
    var timeCur = document.getElementById("hp-time-cur");
    var timeDur = document.getElementById("hp-time-dur");
    var nowLabel = document.getElementById("hp-now-label");
    var nowTitle = document.getElementById("hp-now-title");
    var epNo = playBtn.getAttribute("data-ep") || "";
    var episodeMode = true; /* until the audio proves otherwise */

    /* waveform bars (deterministic, same shape as the mock-up) */
    var BARS = 72, bars = [];
    for (var i = 0; i < BARS; i++) {
      var h = 22 + Math.round(38 * Math.abs(Math.sin(i * 0.55) * 0.6 + Math.sin(i * 0.17) * 0.4));
      var bar = document.createElement("span");
      bar.className = "sr-bar";
      bar.style.height = h + "px";
      wave.appendChild(bar);
      bars.push(bar);
    }

    /* chapter rows */
    var rows = [];
    chapters.forEach(function (ch, i) {
      var b = document.createElement("button");
      b.type = "button";
      b.className = "sr-chapter" + (i === 0 ? " sr-active" : "");
      b.innerHTML =
        '<span class="sr-num">' + ("0" + (i + 1)).slice(-2) + "</span>" +
        '<span class="sr-ts">' + fmt(ch.t) + "</span>" +
        '<span class="sr-ttl"></span>' +
        '<span class="sr-eq" aria-hidden="true"><i></i><i></i><i></i></span>' +
        '<span class="sr-jump">Jump \u25B8</span>';
      b.querySelector(".sr-ttl").textContent = ch.title;
      b.addEventListener("click", function () {
        if (episodeMode) {
          audio.currentTime = ch.t;
          render();
          if (audio.paused) audio.play();
        } else if (ch.href) {
          window.location.href = ch.href;
        }
      });
      list.appendChild(b);
      rows.push(b);
    });

    function chapterFor(t) {
      var idx = 0;
      for (var i = 0; i < chapters.length; i++) { if (t >= chapters[i].t) idx = i; }
      return idx;
    }

    function render() {
      var d = audio.duration || 0;
      var t = audio.currentTime || 0;
      if (timeCur) timeCur.textContent = fmt(t);
      if (timeDur && d) timeDur.textContent = "of " + fmt(d);
      var played = d > 0 ? Math.floor((t / d) * BARS) : 0;
      for (var i = 0; i < BARS; i++) bars[i].classList.toggle("sr-played", i < played);
      if (episodeMode) {
        var idx = chapterFor(t);
        for (var j = 0; j < rows.length; j++) rows[j].classList.toggle("sr-active", j === idx);
        if (nowLabel) nowLabel.textContent = (audio.paused ? "Now cued" : "Now playing") + " \u00B7 Chapter " + (idx + 1) + " of " + chapters.length;
        if (nowTitle) nowTitle.textContent = chapters[idx].title;
      }
    }

    function setPlayingUI() {
      var playing = !audio.paused && !audio.ended;
      if (playIcon) playIcon.style.display = playing ? "none" : "block";
      if (pauseIcon) pauseIcon.style.display = playing ? "block" : "none";
      playBtn.setAttribute("aria-label", playing ? "Pause episode " + epNo : "Play episode " + epNo);
      render();
    }

    playBtn.addEventListener("click", function () {
      if (audio.paused || audio.ended) audio.play();
      else audio.pause();
    });
    audio.addEventListener("play", setPlayingUI);
    audio.addEventListener("pause", setPlayingUI);
    audio.addEventListener("timeupdate", render);
    audio.addEventListener("loadedmetadata", function () {
      /* Which source actually loaded? The episode file carries
         "-episode" in its name; anything else is the top-story
         read-aloud fallback, where chapter seeks do not apply. */
      episodeMode = /-episode\.mp3($|\?)/.test(audio.currentSrc || "");
      if (!episodeMode) {
        if (nowLabel) nowLabel.textContent = "Listen \u00B7 Today's top story, read aloud";
        if (nowTitle) nowTitle.textContent = chapters[0].title;
        for (var j = 0; j < rows.length; j++) rows[j].classList.remove("sr-active");
      }
      render();
    });
    audio.addEventListener("ended", setPlayingUI);
    wave.addEventListener("click", function (e) {
      if (!episodeMode) return;
      var r = wave.getBoundingClientRect();
      if (r.width > 0 && audio.duration > 0) {
        audio.currentTime = Math.min(1, Math.max(0, (e.clientX - r.left) / r.width)) * audio.duration;
        render();
      }
    });
    render();
  }

  /* ---------------- pipeline animation (slow loop, Pepe Dec 28) ---------------- */
  function initPipeline() {
    var track = document.getElementById("pipeTrack");
    if (!track) return;
    var fill = document.getElementById("pipeFill");
    var steps = track.querySelectorAll(".sr-step");
    var timers = [], visible = false, running = false;
    var reduced = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    function clearTimers(){ timers.forEach(clearTimeout); timers=[]; }
    function showAll(){ steps.forEach(function(el){el.classList.add("sr-on")}); if(fill) fill.style.width="88%"; }
    function run(){
      if(reduced){ showAll(); return; }
      if(!visible || document.hidden){ running=false; return; }
      running=true; clearTimers();
      steps.forEach(function(el){el.classList.remove("sr-on")});
      if(fill) fill.style.width="0%";
      steps.forEach(function(el,i){
        timers.push(setTimeout(function(){
          el.classList.add("sr-on");
          if(fill && steps.length>1) fill.style.width=(i/(steps.length-1))*88+"%";
        }, 500 + i*900));
      });
      timers.push(setTimeout(run, 500 + steps.length*900 + 3500));
    }
    function pause(){ visible=false; running=false; clearTimers(); }
    if("IntersectionObserver" in window){
      new IntersectionObserver(function(es){
        es.forEach(function(e){
          if(e.isIntersecting){ visible=true; if(!running) run(); }
          else pause();
        });
      },{threshold:0.15}).observe(track);
    } else { visible=true; run(); }
    document.addEventListener("visibilitychange",function(){
      if(document.hidden){ clearTimers(); running=false; }
      else if(visible && !running) run();
    });
    var replay=document.getElementById("pipeReplay");
    if(replay) replay.addEventListener("click",function(){ visible=true; run(); });
    if(reduced) showAll();
  }

  function initLessonVideos() {
    var blocks = document.querySelectorAll(".lesson-video[data-video-id]");
    var now = Date.now();
    blocks.forEach(function (block) {
      var pub = Date.parse(block.getAttribute("data-public") || "");
      if (!isNaN(pub) && now < pub) return; // scheduled: stay hidden
      block.classList.add("lv-live");
      var facade = block.querySelector(".lesson-video-facade");
      if (!facade) return;
      facade.addEventListener("click", function () {
        var id = block.getAttribute("data-video-id");
        var iframe = document.createElement("iframe");
        iframe.src = "https://www.youtube-nocookie.com/embed/" + id + "?autoplay=1&rel=0";
        iframe.title = "Lesson video";
        iframe.allow = "accelerometer; autoplay; encrypted-media; picture-in-picture";
        iframe.allowFullscreen = true;
        block.replaceChildren(iframe);
      });
    });
  }


  // Packt workshop promo strip removed Dec 19, 2026 at Pepe's order.


  function initNewsletterForms() {
    document.querySelectorAll("form[data-nl-form]").forEach(function (form) {
      form.addEventListener("submit", function (e) {
        e.preventDefault();
        var input = form.querySelector('input[type="email"]');
        var msg = form.querySelector(".nl-msg");
        var btn = form.querySelector('button[type="submit"]');
        var email = (input.value || "").trim();
        if (!email) return;
        btn.disabled = true;
        if (msg) msg.textContent = "Subscribing\u2026";
        fetch("https://dtbrief-newsletter.dtbrief.workers.dev/subscribe", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ email: email, source: (function () {
            var explicit = form.getAttribute("data-source");
            if (explicit && /^[a-z0-9-]{1,40}$/.test(explicit)) return explicit;
            var src = new URLSearchParams(location.search).get("src");
            return (src && /^[a-z0-9-]{1,40}$/.test(src)) ? src : location.pathname;
          })() })
        }).then(function (r) { return r.json(); }).then(function (d) {
          if (d.status === "already_subscribed") {
            if (msg) msg.textContent = "You are already subscribed. See you weekday mornings.";
          } else if (d.ok) {
            if (msg) msg.textContent = "Check your inbox and click the confirmation link. If it's not there in a minute, check spam or promotions.";
            input.value = "";
          } else {
            if (msg) msg.textContent = "That email did not look right. Try again.";
          }
        }).catch(function () {
          if (msg) msg.textContent = "Something went wrong. Try again in a minute.";
        }).finally(function () { btn.disabled = false; });
      });
    });
  }


  function init() {
    initTheme();
    initPlayer();
    initPipeline();
    initLessonVideos();
    initNewsletterForms();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();

/* Approved nav (Dec 21, 2026): dropdowns + hamburger.
   Hover-open on fine pointers (Pepe, Dec 21 evening); click/keyboard kept. */
(function () {
  var hoverMQ = window.matchMedia("(hover: hover) and (pointer: fine) and (min-width: 768px)");
  function setDrop(btn, open) {
    btn.setAttribute("aria-expanded", String(open));
    var d = btn.parentElement.querySelector(".dtb-drop");
    if (d) d.hidden = !open;
  }
  function closeDrops(except) {
    document.querySelectorAll(".dtb-dd-btn").forEach(function (b) {
      if (b === except) return;
      if (b._dtbCloseTimer) { clearTimeout(b._dtbCloseTimer); b._dtbCloseTimer = null; }
      setDrop(b, false);
    });
  }
  document.querySelectorAll(".dtb-dd-btn").forEach(function (btn) {
    var wrap = btn.parentElement;
    btn.addEventListener("click", function () {
      var open = btn.getAttribute("aria-expanded") === "true";
      closeDrops(btn);
      setDrop(btn, !open);
    });
    btn.addEventListener("keydown", function (e) {
      if (e.key === "ArrowDown") {
        e.preventDefault();
        closeDrops(btn);
        setDrop(btn, true);
        var drop = wrap.querySelector(".dtb-drop");
        if (drop) { var f = drop.querySelector("a"); if (f) f.focus(); }
      }
    });
    wrap.addEventListener("mouseenter", function () {
      if (!hoverMQ.matches) return;
      if (btn._dtbCloseTimer) { clearTimeout(btn._dtbCloseTimer); btn._dtbCloseTimer = null; }
      closeDrops(btn);
      setDrop(btn, true);
    });
    wrap.addEventListener("mouseleave", function () {
      if (!hoverMQ.matches) return;
      if (btn._dtbCloseTimer) clearTimeout(btn._dtbCloseTimer);
      btn._dtbCloseTimer = setTimeout(function () {
        btn._dtbCloseTimer = null;
        if (!wrap.contains(document.activeElement)) setDrop(btn, false);
      }, 300);
    });
  });
  document.addEventListener("click", function (e) {
    if (!e.target.closest(".dtb-dd")) closeDrops(null);
  });
  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape") {
      closeDrops(null);
      var menu = document.getElementById("dtb-menu");
      var burger = document.querySelector(".dtb-burger");
      if (menu && !menu.hidden) { menu.hidden = true; if (burger) burger.setAttribute("aria-expanded", "false"); }
    }
  });
  var burger = document.querySelector(".dtb-burger");
  var menu = document.getElementById("dtb-menu");
  if (burger && menu) burger.addEventListener("click", function () {
    var open = burger.getAttribute("aria-expanded") === "true";
    burger.setAttribute("aria-expanded", String(!open));
    menu.hidden = open;
  });
})();

/* Breaking strip 12h expiry (Pepe, Dec 31, 2026): page-side hide so a
   stale "Breaking" band never sits until the next rebuild/run. */
(function () {
  document.querySelectorAll("[data-breaking-expires]").forEach(function (s) {
    var x = Date.parse(s.getAttribute("data-breaking-expires") || "");
    if (!x) { s.remove(); return; }
    (function check() {
      if (Date.now() >= x) s.remove();
      else setTimeout(check, Math.min(x - Date.now(), 2147483647));
    })();
    document.addEventListener("visibilitychange", function () {
      if (!document.hidden && Date.now() >= x) s.remove();
    });
  });
})();
