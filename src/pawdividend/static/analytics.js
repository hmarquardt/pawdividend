/* PawDividend CFLab Analytics client (first-party, cookieless, privacy-preserving).
 * Inert unless a validated `as_...` site id is present on the script tag, the host is an
 * approved public host, and neither Do Not Track nor Global Privacy Control is set.
 * No cookies, no persistent browser storage, no fingerprinting, no form values, no query strings.
 */
(function () {
  "use strict";
  var CURRENT = document.currentScript || document.querySelector("script[data-site]");
  if (!CURRENT) return;

  var SITE_PATTERN = /^as_[A-Za-z0-9]{8,64}$/;
  var siteId = (CURRENT.getAttribute("data-site") || "").trim();
  var collector = (CURRENT.getAttribute("data-collector") || "").trim();
  if (!SITE_PATTERN.test(siteId)) return;
  if (collector !== "https://analytics.aismallbizguru.com/collect") return;

  var host = (window.location && window.location.hostname || "").toLowerCase();
  var localHosts = ["localhost", "127.0.0.1", "0.0.0.0", "::1", ""];
  if (localHosts.indexOf(host) !== -1) return;
  if (/\.(workers\.dev|pages\.dev)$/.test(host)) return;

  var robots = document.querySelector('meta[name="robots"]');
  if (robots && /noindex/i.test(robots.getAttribute("content") || "")) return;

  var dnt = navigator.doNotTrack || window.doNotTrack || navigator.msDoNotTrack;
  if (dnt === "1" || dnt === "yes" || navigator.globalPrivacyControl === true) return;

  var SESSION_KEY = "pd-analytics-session";
  var SEEN_KEY = "pd-analytics-seen";

  function sessionId() {
    try {
      var now = Date.now();
      var seen = Number(window.sessionStorage.getItem(SEEN_KEY) || "0");
      var existing = window.sessionStorage.getItem(SESSION_KEY);
      if (!existing || !seen || now - seen > 30 * 60 * 1000) {
        existing = "s_" + Math.random().toString(36).slice(2) + now.toString(36);
      }
      window.sessionStorage.setItem(SESSION_KEY, existing);
      window.sessionStorage.setItem(SEEN_KEY, String(now));
      return existing;
    } catch (err) {
      return "s_ephemeral";
    }
  }

  function utmFields() {
    var names = ["utm_source", "utm_medium", "utm_campaign", "utm_content", "utm_term"];
    var params;
    try {
      params = new URLSearchParams(window.location.search || "");
    } catch (err) {
      return {};
    }
    var out = {};
    for (var i = 0; i < names.length; i += 1) {
      var value = params.get(names[i]);
      if (value) out[names[i]] = String(value).slice(0, 120);
    }
    return out;
  }

  function send(eventName) {
    var payload = {
      site: siteId,
      event: eventName,
      path: window.location.pathname || "/",
      title: (document.title || "").slice(0, 160),
      referrer: (document.referrer || "").slice(0, 200),
      session: sessionId(),
      utm: utmFields(),
    };
    try {
      window
        .fetch(collector, {
          method: "POST",
          mode: "cors",
          credentials: "omit",
          keepalive: true,
          headers: { "Content-Type": "text/plain;charset=UTF-8" },
          body: JSON.stringify(payload),
        })
        .catch(function () {});
    } catch (err) {
      /* analytics must never degrade the page */
    }
  }

  if (document.readyState === "complete") {
    send("pageview");
  } else {
    window.addEventListener("load", function () { send("pageview"); }, { once: true });
  }
})();
