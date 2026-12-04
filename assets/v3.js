/* DTBrief v3 — theme toggle + homepage hero player (Dec 4, 2026).
   The initial theme is set before paint by the inline script in <head>
   (localStorage "dtb-theme", default dark). This file adds the masthead
   toggle button and wires the homepage listen player. Everything is
   defensive: pages without the nav or the player simply skip those parts. */
(function () {
  "use strict";

  function currentTheme() {
    return document.documentElement.getAttribute("data-theme") === "light"
      ? "light"
      : "dark";
  }

  function setTheme(t) {
    document.documentElement.setAttribute("data-theme", t);
    try {
      localStorage.setItem("dtb-theme", t);
    } catch (e) {}
    var btn = document.getElementById("theme-toggle");
    if (btn) {
      btn.setAttribute("aria-pressed", t === "light" ? "true" : "false");
    }
  }

  function addToggle() {
    var inner = document.querySelector(".sitehdr-inner");
    if (!inner || document.getElementById("theme-toggle")) return;
    var btn = document.createElement("button");
    btn.type = "button";
    btn.id = "theme-toggle";
    btn.className = "theme-toggle";
    btn.setAttribute("aria-label", "Switch between dark and light theme");
    btn.setAttribute(
      "aria-pressed",
      currentTheme() === "light" ? "true" : "false"
    );
    btn.innerHTML =
      '<svg class="tt-moon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M21 12.8A9 9 0 1 1 11.2 3 7 7 0 0 0 21 12.8z"/></svg>' +
      '<svg class="tt-sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>' +
      '<span class="tt-label-dark">Light</span><span class="tt-label-light">Dark</span>';
    btn.addEventListener("click", function () {
      setTheme(currentTheme() === "light" ? "dark" : "light");
    });
    var searchBtn = inner.querySelector(".sitehdr-searchbtn");
    if (searchBtn) {
      inner.insertBefore(btn, searchBtn);
    } else {
      inner.appendChild(btn);
    }
  }

  /* Homepage hero listen player: play/pause + waveform progress. */
  function fmt(s) {
    if (!isFinite(s) || s < 0) return "0:00";
    s = Math.round(s);
    return Math.floor(s / 60) + ":" + ("0" + (s % 60)).slice(-2);
  }

  function wirePlayer() {
    var audio = document.getElementById("hp-audio");
    var btn = document.getElementById("hp-play");
    var wave = document.getElementById("hp-wave");
    var time = document.getElementById("hp-time");
    if (!audio || !btn || !wave) return;

    var bars = [];
    var N = 56;
    var seed = 7;
    for (var i = 0; i < N; i++) {
      seed = (seed * 16807) % 2147483647;
      var h = 22 + (seed % 68); /* 22–89% heights, deterministic */
      var b = document.createElement("i");
      b.style.height = h + "%";
      wave.appendChild(b);
      bars.push(b);
    }

    function paint() {
      var d = audio.duration || 0;
      var p = d > 0 ? audio.currentTime / d : 0;
      var lit = Math.floor(p * N);
      for (var i = 0; i < N; i++) {
        bars[i].classList.toggle("on", i < lit);
      }
      if (time) {
        time.textContent = fmt(audio.currentTime) + " / " + fmt(d);
      }
    }

    btn.addEventListener("click", function () {
      if (audio.paused) {
        audio.play();
      } else {
        audio.pause();
      }
    });
    audio.addEventListener("play", function () {
      btn.classList.add("playing");
      btn.setAttribute("aria-label", "Pause the briefing");
    });
    audio.addEventListener("pause", function () {
      btn.classList.remove("playing");
      btn.setAttribute("aria-label", "Play the briefing");
    });
    audio.addEventListener("timeupdate", paint);
    audio.addEventListener("loadedmetadata", paint);
    audio.addEventListener("ended", function () {
      btn.classList.remove("playing");
      paint();
    });
    wave.addEventListener("click", function (ev) {
      var r = wave.getBoundingClientRect();
      if (r.width > 0 && audio.duration > 0) {
        audio.currentTime = ((ev.clientX - r.left) / r.width) * audio.duration;
        paint();
      }
    });
    paint();
  }

  function init() {
    addToggle();
    wirePlayer();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
