#!/bin/bash
cat >> /usr/local/apache2/htdocs/bahmni/clinical/index.html << 'EOF'

<!-- CareOS Instruction Bot Modal -->
<style>
#careos-bot-modal { position: fixed; top: 0; left: 0; width: 100%; height: 100%; background: rgba(0,0,0,0.7); display: none; z-index: 9999; align-items: center; justify-content: center; }
#careos-bot-modal.show { display: flex; }
#careos-bot-content { background: #14170f; border: 2px solid #c4ff4d; border-radius: 12px; padding: 30px; max-width: 500px; color: #f3f5ee; font-family: "Space Grotesk", sans-serif; }
#careos-bot-content h2 { margin: 0 0 15px; color: #c4ff4d; font-size: 20px; }
#careos-bot-content p { margin: 10px 0; font-size: 14px; line-height: 1.6; }
#careos-bot-content .step { margin: 15px 0; padding: 12px; background: #1b1f16; border-left: 3px solid #c4ff4d; }
#careos-bot-content .step-num { color: #c4ff4d; font-weight: bold; }
#careos-bot-close { float: right; cursor: pointer; font-size: 24px; color: #c4ff4d; }
</style>
<div id="careos-bot-modal">
  <div id="careos-bot-content">
    <span id="careos-bot-close">&times;</span>
    <h2>Welcome to CareOS</h2>
    <p>Here's how to access the relational EHR view:</p>
    <div class="step"><span class="step-num">1.</span> Click on any patient to open their chart</div>
    <div class="step"><span class="step-num">2.</span> Click the <strong>"CareOS Relational"</strong> tab</div>
    <div class="step"><span class="step-num">3.</span> View comprehensive patient data in relational format</div>
  </div>
</div>
<script>
(function() {
  var modal = document.getElementById("careos-bot-modal");
  var closeBtn = document.getElementById("careos-bot-close");
  var shown = sessionStorage.getItem("careos-bot-shown");
  
  if (!shown && location.hash.includes("/patient/search")) {
    setTimeout(function() { modal.classList.add("show"); }, 500);
    sessionStorage.setItem("careos-bot-shown", "true");
  }
  
  closeBtn.onclick = function() { modal.classList.remove("show"); };
  modal.onclick = function(e) { if (e.target === modal) modal.classList.remove("show"); };
})();
</script>
EOF
echo "Instruction bot injected"
