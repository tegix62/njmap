// Classic (non-module) script: if the app doesn't start on an old browser, say why on screen instead of leaving it blank.
(function () {
  var errs = [];
  window.addEventListener('error', function (e) { errs.push((e.message || 'error') + (e.filename ? ' @' + e.filename.split('/').pop() + ':' + e.lineno : '')); });
  window.addEventListener('unhandledrejection', function (e) { errs.push('promise: ' + (e.reason && e.reason.message || e.reason)); });
  function gl(v) { try { return !!document.createElement('canvas').getContext(v); } catch (x) { return false; } }
  // A browser too old for the full app (no module scripts or no WebGL2) goes to the flat-map wall page instead.
  var tooOld = !('noModule' in HTMLScriptElement.prototype) || !gl('webgl2');
  if (tooOld && location.pathname.indexOf('tablet.html') < 0) { setTimeout(function () { if (!document.body.classList.contains('ready')) location.replace('tablet.html'); }, 2500); return; }
  setTimeout(function check() {
    if (document.body.classList.contains('ready')) return;
    if (document.body.classList.contains('welcoming')) { setTimeout(check, 12000); return; }   // it did start: the home page is waiting for a choice
    var m = /Chrom(?:e|ium)\/(\d+)/.exec(navigator.userAgent);
    var d = document.createElement('div');
    d.style.cssText = 'position:fixed;left:8px;right:8px;top:8px;z-index:99999;background:#fff;color:#111;font:14px/1.4 sans-serif;padding:12px;border:3px solid #c00;border-radius:8px;white-space:pre-wrap;word-break:break-word';
    d.textContent = "Townfinder didn't start.\nChromium " + (m ? m[1] : '?') + ' · modules ' + ('noModule' in HTMLScriptElement.prototype) + ' · WebGL1 ' + gl('webgl') + ' · WebGL2 ' + gl('webgl2') +
      '\n' + (errs.join('\n') || 'no script errors (still loading, or the browser rejected the app code)') + '\n\n' + navigator.userAgent;
    document.body.appendChild(d);
  }, 12000);
})();
