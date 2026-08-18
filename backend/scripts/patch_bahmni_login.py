#!/usr/bin/env python3
"""Inject a test-account note + credential pre-fill into the Bahmni login page.

Adds a small vanilla-JS snippet to bahmni/home/index.html (container image
layer, NOT the read-only bahmni_config volume) that, on the #/login and
#/loginLocation AngularJS views:

  1. Pre-fills the username/password with the demo clinician account
     (doctor / Admin123), dispatching input/change events so AngularJS's
     ng-model picks the values up.
  2. Shows a note telling the user this is a test account and to just click
     Login.
  3. Auto-selects a login location so the user only has to click Continue.

Idempotent via a marker comment. Reverts only if the bahmni-web container is
recreated (re-run this then).

Usage: python3 backend/scripts/patch_bahmni_login.py
"""
from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

CONTAINER = "bahmni-standard-bahmni-web-1"
REMOTE = "/usr/local/apache2/htdocs/bahmni/home/index.html"
MARKER = "CAREOS-LOGIN-PREFILL"

BLOCK = """
<!-- CAREOS-LOGIN-PREFILL -->
<style>
#careos-login-note{background:#14170f;border:2px solid #c4ff4d;border-radius:10px;padding:14px 16px;margin:0 0 18px;color:#f3f5ee;font-family:'Space Grotesk',system-ui,sans-serif;font-size:14px;line-height:1.55;}
#careos-login-note b{color:#c4ff4d;}
#careos-login-note .sub{color:#9aa08c;font-size:12px;margin-top:8px;}
</style>
<script>
(function(){
  var USER='doctor', PASS='Admin123';
  function fire(el,t){ el.dispatchEvent(new Event(t,{bubbles:true})); }
  function setVal(el,v){ el.value=v; fire(el,'input'); fire(el,'change'); }
  function note(host,html){ if(host.querySelector('#careos-login-note'))return; var n=document.createElement('div'); n.id='careos-login-note'; n.innerHTML=html; host.insertBefore(n,host.firstChild); }
  function onLogin(){
    var u=document.getElementById('username'), p=document.getElementById('password');
    if(!u||!p) return;
    if(!u.value) setVal(u,USER);
    if(!p.value) setVal(p,PASS);
    var body=(u.closest('form')||document).querySelector('.login-body');
    if(body) note(body,"<b>Test account &mdash; ready to go.</b> The username and password are already filled in for you. Just click <b>Login</b> below, then pick any location to continue.<div class='sub'>Demo environment &middot; CareOS relational EHR</div>");
  }
  function onLocation(){
    var sel=document.getElementById('location');
    if(!sel) return;
    if(sel.selectedIndex<=0){ for(var i=0;i<sel.options.length;i++){ if(sel.options[i].value){ sel.selectedIndex=i; fire(sel,'change'); break; } } }
    var body=(sel.closest('form')||document).querySelector('.login-body');
    if(body) note(body,"<b>Almost there.</b> A login location has been selected for you &mdash; just click <b>Continue</b>.<div class='sub'>Demo environment &middot; CareOS relational EHR</div>");
  }
  function tick(){ try{ onLogin(); onLocation(); }catch(e){} }
  var n=0, iv=setInterval(function(){ n++; tick(); if(n>80) clearInterval(iv); },250);
  window.addEventListener('hashchange', function(){ setTimeout(tick,200); });
})();
</script>
"""


def main() -> int:
    tmp = Path(tempfile.gettempdir()) / "careos-home-index.html"
    subprocess.run(["docker", "cp", f"{CONTAINER}:{REMOTE}", str(tmp)], check=True)
    text = tmp.read_text()

    if MARKER in text:
        print("Login page already patched — no changes needed.")
    else:
        if "</body>" not in text:
            raise SystemExit("PATCH FAIL: </body> not found in home/index.html")
        text = text.replace("</body>", BLOCK + "\n    </body>", 1)
        tmp.write_text(text)
        subprocess.run(["docker", "cp", str(tmp), f"{CONTAINER}:{REMOTE}"], check=True)
        print("Login page patched: test-account note + credential pre-fill injected.")

    chk = subprocess.run(
        ["docker", "exec", CONTAINER, "sh", "-lc", f"grep -c {MARKER} {REMOTE}"],
        capture_output=True, text=True,
    )
    print("marker count in container:", chk.stdout.strip())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
