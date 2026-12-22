/* Circuito do Vinil BR 2027 · quadro da pré-visualização (operação 5.3)
   Documento separado, em sandbox: não alcança a página de prévia, os outros arquivos nem a sessão do navegador.
   A política de conteúdo deste documento continua valendo depois que a matéria é escrita nele. */
(function () {
  "use strict";
  if (window.parent === window) return;
  function avisar(tipo, texto) { parent.postMessage({ tipo: tipo, texto: String(texto || "").slice(0, 300) }, "*"); }
  /* Conexão direta entre navegadores não é coberta pela política de conteúdo: o recurso é retirado antes da matéria. */
  ["RTCPeerConnection", "webkitRTCPeerConnection", "RTCDataChannel", "WebTransport"].forEach(function (n) {
    try { Object.defineProperty(window, n, { value: undefined, writable: false, configurable: false }); } catch (e) {}
  });
  var feito = false;
  window.addEventListener("message", function receber(e) {
    if (feito || e.source !== window.parent || !e.data || e.data.tipo !== "materia") return;
    feito = true;
    document.open();
    window.addEventListener("error", function (x) { if (x.message) avisar("erro", x.message); });
    document.addEventListener("securitypolicyviolation", function (x) { avisar("bloqueio", x.blockedURI || x.violatedDirective); });
    document.write(e.data.html);
    document.close();
    /* Links não saem da prévia: o endereço aparece abaixo do quadro. Âncoras da própria matéria funcionam. */
    document.addEventListener("click", function (x) {
      var a = x.target.closest && x.target.closest("a[href], area[href]");
      if (!a) return;
      var h = a.getAttribute("href");
      if (h.charAt(0) === "#") return;
      x.preventDefault();
      avisar("link", h);
    }, true);
    avisar("pronta");
  });
  avisar("quadro");
})();
