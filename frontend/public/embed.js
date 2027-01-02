(function () {
  var current = document.currentScript;
  if (!current) {
    var scripts = document.querySelectorAll('script[src*="embed.js"]');
    current = scripts[scripts.length - 1];
  }
  if (!current) return;

  var tenant = current.getAttribute("data-tenant");
  if (!tenant) {
    console.warn("voicerag: add data-tenant to the embed script tag.");
    return;
  }
  var origin = new URL(current.src, window.location.href).origin;
  var open = false;
  var iframe = null;
  var displayName = "the company";

  var style = document.createElement("style");
  style.textContent =
    ".voicerag-launcher{position:fixed;right:calc(24px + env(safe-area-inset-right,0px));bottom:calc(24px + env(safe-area-inset-bottom,0px));z-index:2147483000;width:56px;height:56px;border:0;border-radius:999px;background:#1B2430;color:#F4EFE6;display:inline-flex;align-items:center;justify-content:center;cursor:pointer;touch-action:manipulation;box-shadow:none}" +
    ".voicerag-launcher:hover{background:#243140}" +
    ".voicerag-launcher:focus-visible{outline:2px solid #E8B86D;outline-offset:3px}" +
    ".voicerag-frame{position:fixed;right:calc(24px + env(safe-area-inset-right,0px));bottom:calc(92px + env(safe-area-inset-bottom,0px));z-index:2147483000;width:340px;height:520px;border:0;border-radius:20px;background:#1B2430;color-scheme:dark;overflow:hidden}" +
    ".voicerag-frame[hidden]{visibility:hidden;pointer-events:none}" +
    "@media (max-width:479px){.voicerag-frame{right:0;left:0;bottom:0;width:100%;height:min(78vh,560px)}}" +
    "@media (prefers-reduced-motion:reduce){.voicerag-frame{transition:none}}";
  document.head.appendChild(style);

  var launcher = document.createElement("button");
  launcher.type = "button";
  launcher.className = "voicerag-launcher";
  launcher.setAttribute("aria-label", "Talk to " + displayName);
  launcher.setAttribute("aria-expanded", "false");
  launcher.innerHTML =
    '<svg aria-hidden="true" viewBox="0 0 24 24" width="24" height="24"><path d="M4 12c1.2-3 2.2-3 3.4 0s2.2 3 3.4 0 2.2-3 3.4 0 2.2 3 3.4 0" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>';
  document.body.appendChild(launcher);

  function ensureFrame() {
    if (iframe) return iframe;
    iframe = document.createElement("iframe");
    iframe.className = "voicerag-frame";
    iframe.title = "Talk to " + displayName;
    iframe.allow = "microphone; autoplay";
    iframe.src = origin + "/widget?tenant=" + encodeURIComponent(tenant) + "&embedded=1";
    iframe.hidden = true;
    document.body.appendChild(iframe);
    return iframe;
  }

  function setOpen(next) {
    open = next;
    var frame = ensureFrame();
    frame.hidden = !open;
    launcher.setAttribute("aria-expanded", open ? "true" : "false");
    if (open) {
      frame.focus();
    } else {
      launcher.focus();
    }
  }

  launcher.addEventListener("click", function () {
    setOpen(!open);
  });

  window.addEventListener("message", function (event) {
    if (event.origin !== origin) return;
    if (event.data && event.data.type === "voicerag:minimize") {
      setOpen(false);
    }
  });

  window.addEventListener("keydown", function (event) {
    if (event.key === "Escape" && open) setOpen(false);
  });

  fetch(origin + "/api/widget-config?tenant=" + encodeURIComponent(tenant))
    .then(function (response) {
      return response.ok ? response.json() : null;
    })
    .then(function (config) {
      if (!config || !config.display_name) return;
      displayName = config.display_name;
      launcher.setAttribute("aria-label", "Talk to " + displayName);
      if (iframe) iframe.title = "Talk to " + displayName;
    })
    .catch(function () {});
})();
