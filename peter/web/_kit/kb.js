'use strict';
// ranch-kit kb.js — keep buttons above the iPad keyboard and its floating shortcut bar.
// Peter, 30 Oct 2026: "On iPad, a lot of the buttons are right where this pop-up is."
// Sets CSS variable --kb on <html>: how much of the bottom to keep clear. Only counted while a text field
// has focus, and 0 while pinch-zoomed (visualViewport.scale > 1), so zooming isn't mistaken for a keyboard
// (MS's Codex review, 5 Nov 2026). Load it in <head>: <script src="/static/_kit/kb.js"></script>
(function () {
  const vv = window.visualViewport, touch = navigator.maxTouchPoints > 1;
  const typing = () => {
    const e = document.activeElement;
    return !!e && (e.tagName === 'TEXTAREA' || e.isContentEditable ||
      (e.tagName === 'INPUT' && !/^(checkbox|radio|button|submit|range|color|file)$/.test(e.type)));
  };
  const fit = () => {
    let kb = 0;
    if (typing() && !(vv && vv.scale > 1.01)) {
      const cover = vv ? Math.max(0, Math.round(innerHeight - vv.height - vv.offsetTop)) : 0;
      kb = touch ? Math.max(cover, 76) : cover;
    }
    document.documentElement.style.setProperty('--kb', kb + 'px');
  };
  if (vv) { vv.addEventListener('resize', fit); vv.addEventListener('scroll', fit); }
  addEventListener('focusin', fit);
  addEventListener('focusout', () => setTimeout(fit, 0));
  addEventListener('resize', fit);
  fit();
})();
