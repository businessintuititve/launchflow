#!/bin/sh
cat >> /usr/local/apache2/htdocs/bahmni/clinical/index.html << 'BOTEOF'

<!-- CareOS Instruction Bot -->
<style>
#careos-bot-modal { position: fixed; top: 0; left: 0; width: 100%; height: 100%; background: rgba(0,0,0,0.8); display: none; z-index: 9999; align-items: center; justify-content: center; }
#careos-bot-modal.show { display: flex; }
#careos-bot-content { background: #14170f; border: 3px solid #c4ff4d; border-radius: 12px; padding: 40px; max-width: 600px; color: #f3f5ee; font-family: "Space Grotesk", sans-serif; }
#careos-bot-content h2 { margin: 0 0 20px; color: #c4ff4d; font-size: 24px; }
#careos-bot-content .step { margin: 15px 0; padding: 15px; background: #1b1f16; border-left: 4px solid #c4ff4d; }
#careos-bot-close { float: right; cursor: pointer; font-size: 28px; color: #c4ff4d; }
</style>
<div id="careos-bot-modal">
  <div id="careos-bot-content">
    <span id="careos-bot-close">&times;</span>
    <h2>Welcome to CareOS</h2>
    <div class="step"><strong>1.</strong> Click any patient to open their chart</div>
    <div class="step"><strong>2.</strong> Click the "CareOS Relational" tab</div>
    <div class="step"><strong>3.</strong> View comprehensive FHIR patient data</div>
  </div>
</div>
<script>
(function() {
  var modal = document.getElementById("careos-bot-modal");
  var closeBtn = document.getElementById("careos-bot-close");
  var shown = sessionStorage.getItem("careos-bot-shown");
  if (!shown && location.hash.includes("/patient/search")) {
    setTimeout(function() { modal.classList.add("show"); }, 800);
    sessionStorage.setItem("careos-bot-shown", "true");
  }
  closeBtn.onclick = function() { modal.classList.remove("show"); };
  modal.onclick = function(e) { if (e.target === modal) modal.classList.remove("show"); };
})();
</script>
BOTEOF
echo "Bot added"
