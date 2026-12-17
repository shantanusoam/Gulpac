/*
 * Sayonyx build signature.
 *
 * A hidden, keyboard-triggered overlay that shows this site was built by
 * Sayonyx. It makes NO network requests: no analytics, no beacons, no
 * remote fonts or images. Everything is inlined here.
 *
 * Triggers:
 *   Shift + Alt + S   (Option + Shift + S on macOS)
 *   typing "sayonyx" anywhere outside a text field
 *
 * Close with Escape, a click on the backdrop, or the close button.
 *
 * Config comes from the embedding tag, e.g.
 *   <script defer src="/static/sayonyx-sign.js"
 *           data-token="SX-ABCD-EFGH-IJKL-MNOP"
 *           data-date="2026-12-17"
 *           data-site="example.com"></script>
 */
(function () {
  "use strict";

  var script = document.currentScript || document.querySelector("script[data-token]");
  if (!script) return;

  var token = script.getAttribute("data-token") || "";
  var date = script.getAttribute("data-date") || "";
  var site = script.getAttribute("data-site") || location.hostname;
  var link = script.getAttribute("data-link") || "https://sayonyx.com";

  var WORD = "SAYONYX";
  var TYPE_BUFFER = 7;
  var open = false;
  var root = null;
  var lastFocus = null;

  var reduceMotion =
    window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  function isTypingTarget(el) {
    if (!el || !el.tagName) return false;
    var tag = el.tagName.toLowerCase();
    return tag === "input" || tag === "textarea" || tag === "select" || el.isContentEditable;
  }

  function style() {
    var css = [
      ".sx-sign{position:fixed;inset:0;z-index:2147483647;display:flex;align-items:center;justify-content:center;",
      "background:rgba(8,8,10,.82);backdrop-filter:blur(6px);-webkit-backdrop-filter:blur(6px);",
      "opacity:0;transition:opacity .35s ease;font-family:ui-sans-serif,system-ui,-apple-system,'Segoe UI',Roboto,Helvetica,Arial,sans-serif;",
      "color:#f5f5f4;padding:24px;box-sizing:border-box}",
      ".sx-sign[data-open='1']{opacity:1}",
      ".sx-sign *{box-sizing:border-box}",
      ".sx-sign__card{position:relative;max-width:520px;width:100%;text-align:center}",
      ".sx-sign__word{display:flex;justify-content:center;gap:.06em;font-size:clamp(32px,9vw,68px);",
      "font-weight:700;letter-spacing:.08em;line-height:1}",
      ".sx-sign__ch{display:inline-block;opacity:0;transform:translateY(.45em);",
      "transition:opacity .5s ease,transform .6s cubic-bezier(.2,.8,.2,1)}",
      ".sx-sign[data-open='1'] .sx-sign__ch{opacity:1;transform:none}",
      ".sx-sign__rule{height:1px;margin:22px auto 20px;width:0;background:linear-gradient(90deg,transparent,#f5f5f4,transparent);",
      "transition:width .7s cubic-bezier(.2,.8,.2,1) .25s}",
      ".sx-sign[data-open='1'] .sx-sign__rule{width:100%}",
      ".sx-sign__line{font-size:13px;letter-spacing:.22em;text-transform:uppercase;opacity:0;",
      "transition:opacity .5s ease .45s}",
      ".sx-sign[data-open='1'] .sx-sign__line{opacity:.72}",
      ".sx-sign__meta{margin-top:18px;font-size:12px;line-height:1.7;opacity:0;transition:opacity .5s ease .65s;",
      "font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;color:#c9c9c4}",
      ".sx-sign[data-open='1'] .sx-sign__meta{opacity:.85}",
      ".sx-sign__meta b{color:#f5f5f4;font-weight:600}",
      ".sx-sign__link{display:inline-block;margin-top:20px;padding:10px 20px;border:1px solid rgba(245,245,244,.4);",
      "border-radius:999px;color:#f5f5f4;text-decoration:none;font-size:13px;letter-spacing:.06em;",
      "opacity:0;transition:opacity .5s ease .8s,background .2s ease,border-color .2s ease}",
      ".sx-sign[data-open='1'] .sx-sign__link{opacity:1}",
      ".sx-sign__link:hover,.sx-sign__link:focus-visible{background:rgba(245,245,244,.12);border-color:#f5f5f4;outline:none}",
      ".sx-sign__close{position:absolute;top:-8px;right:-4px;width:32px;height:32px;border:0;border-radius:50%;",
      "background:transparent;color:#f5f5f4;font-size:20px;line-height:1;cursor:pointer;opacity:.55;",
      "transition:opacity .2s ease}",
      ".sx-sign__close:hover,.sx-sign__close:focus-visible{opacity:1;outline:none}",
      "@media (prefers-reduced-motion:reduce){",
      ".sx-sign,.sx-sign__ch,.sx-sign__rule,.sx-sign__line,.sx-sign__meta,.sx-sign__link{transition:none!important}",
      ".sx-sign__ch{transform:none!important}}"
    ].join("");
    var el = document.createElement("style");
    el.setAttribute("data-sx-sign", "");
    el.textContent = css;
    return el;
  }

  function build() {
    root = document.createElement("div");
    root.className = "sx-sign";
    root.setAttribute("role", "dialog");
    root.setAttribute("aria-modal", "true");
    root.setAttribute("aria-label", "Sayonyx build signature");
    root.setAttribute("data-open", "0");

    var card = document.createElement("div");
    card.className = "sx-sign__card";

    var close = document.createElement("button");
    close.type = "button";
    close.className = "sx-sign__close";
    close.setAttribute("aria-label", "Close");
    close.textContent = "×";
    close.addEventListener("click", hide);

    var word = document.createElement("div");
    word.className = "sx-sign__word";
    word.setAttribute("aria-hidden", "true");
    for (var i = 0; i < WORD.length; i++) {
      var ch = document.createElement("span");
      ch.className = "sx-sign__ch";
      ch.textContent = WORD[i];
      ch.style.transitionDelay = reduceMotion ? "0ms" : 90 * i + "ms";
      word.appendChild(ch);
    }

    var rule = document.createElement("div");
    rule.className = "sx-sign__rule";

    var line = document.createElement("p");
    line.className = "sx-sign__line";
    line.textContent = "Made by Sayonyx";

    var meta = document.createElement("div");
    meta.className = "sx-sign__meta";
    var rows = [];
    if (site) rows.push(["site", site]);
    if (token) rows.push(["build", token]);
    if (date) rows.push(["date", date]);
    for (var r = 0; r < rows.length; r++) {
      var row = document.createElement("div");
      var label = document.createElement("b");
      label.textContent = rows[r][0] + " ";
      row.appendChild(label);
      row.appendChild(document.createTextNode(rows[r][1]));
      meta.appendChild(row);
    }

    var a = document.createElement("a");
    a.className = "sx-sign__link";
    a.href = link;
    a.rel = "noopener noreferrer";
    a.target = "_blank";
    a.textContent = "sayonyx.com";

    card.appendChild(close);
    card.appendChild(word);
    card.appendChild(rule);
    card.appendChild(line);
    card.appendChild(meta);
    card.appendChild(a);
    root.appendChild(card);

    root.addEventListener("click", function (e) {
      if (e.target === root) hide();
    });

    document.head.appendChild(style());
    document.body.appendChild(root);
  }

  function show() {
    if (open) return;
    if (!root) build();
    open = true;
    lastFocus = document.activeElement;
    root.setAttribute("data-open", "1");
    var closeBtn = root.querySelector(".sx-sign__close");
    if (closeBtn) closeBtn.focus();
  }

  function hide() {
    if (!open) return;
    open = false;
    root.setAttribute("data-open", "0");
    if (lastFocus && lastFocus.focus) lastFocus.focus();
    window.setTimeout(function () {
      if (!open && root && root.parentNode) {
        root.parentNode.removeChild(root);
        root = null;
      }
    }, reduceMotion ? 0 : 400);
  }

  var buffer = "";
  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape" && open) {
      hide();
      return;
    }
    if (e.shiftKey && e.altKey && (e.key === "s" || e.key === "S")) {
      e.preventDefault();
      show();
      return;
    }
    if (isTypingTarget(e.target) || e.metaKey || e.ctrlKey || e.altKey) return;
    if (!e.key || e.key.length !== 1) return;
    buffer = (buffer + e.key.toLowerCase()).slice(-TYPE_BUFFER);
    if (buffer === "sayonyx") {
      buffer = "";
      show();
    }
  });
})();
