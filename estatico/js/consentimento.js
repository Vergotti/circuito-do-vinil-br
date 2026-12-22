/* Circuito do Vinil BR 2027 · consentimento prévio e medição (operação 7.2)
   Especificação aprovada pelo editor em 21/12/2026:
   - nada do Google é carregado antes do aceite: sem tag, sem cookie, sem envio;
   - aceitar e recusar com o mesmo destaque; a escolha fica neste navegador e vale por 12 meses;
   - revogação na página de Privacidade, com exclusão dos cookies _ga e interrupção do envio;
   - cookies analíticos de outras versões do site são apagados sempre que não houver aceite válido;
   - GA4 sem Google Signals e sem personalização de anúncios; cookies de 12 meses, sem renovação a cada visita.
   Modos (atributo data-medicao do <html>, definido pelo gerador):
   - "ativo": produção. A tag só é carregada nos domínios oficiais abaixo; em qualquer outro endereço, simulação.
   - "simulado": endereço de testes. Aviso e preferências funcionam, nada é enviado ao Google.
   - "desligado": contingência sem GA4. Sem aviso; só apaga cookies analíticos antigos. */
(function () {
  "use strict";
  var raiz = document.documentElement;
  // Endereço de entrada, lido antes que as páginas com filtros (Explore, Conheça, Mapa, Acervo) reescrevam a barra de
  // endereço: a visualização de página leva a UTM, o fbclid e o gclid da chegada. Este script roda antes dos demais.
  var ENTRADA = location.href.split("#")[0];
  var MODO = raiz.getAttribute("data-medicao") || "desligado";
  var GA = raiz.getAttribute("data-ga") || "";
  var DOMINIOS = ["www.circuitodovinil.com.br", "circuitodovinil.com.br"];  // igual a config.GA4_DOMINIOS
  var CHAVE = "circuito-consentimento";
  var VERSAO = 1;                                  // mudar o número faz o aviso voltar para todos
  var VALIDADE = 365 * 24 * 60 * 60 * 1000;        // nova pergunta depois de 12 meses
  var COOKIE_SEGUNDOS = 365 * 24 * 60 * 60;        // validade dos cookies do GA4: 12 meses
  var memoria = null;                              // quando o navegador não permite guardar a escolha
  var carregado = false;
  var registro = [];                               // o que seria enviado, no modo simulado (para conferência)

  // Operação 7.3: origem externa guardada por uma página de redirecionamento do site anterior, entregue ao GA4 como
  // page_referrer só nesta página de destino, e só se houver aceite. Apagada sempre, com ou sem aceite.
  var origem = "";
  try {
    var o = JSON.parse(sessionStorage.getItem("circuito-origem") || "null");
    sessionStorage.removeItem("circuito-origem");
    if (o && typeof o.ref === "string" && o.para === location.pathname) origem = o.ref;
  } catch (e) {}

  function ler() {
    var r = memoria;
    try { var bruto = localStorage.getItem(CHAVE); if (bruto) r = JSON.parse(bruto); } catch (e) { r = memoria; }
    if (!r || r.v !== VERSAO || (r.escolha !== "aceito" && r.escolha !== "recusado")) return null;
    if (typeof r.em !== "number" || !(Date.now() - r.em < VALIDADE)) return null;
    return r;
  }
  function gravar(escolha) {
    var r = { v: VERSAO, escolha: escolha, em: Date.now() };
    memoria = r;
    try { localStorage.setItem(CHAVE, JSON.stringify(r)); } catch (e) {}
    return r;
  }

  // Apaga _ga, _ga_<ID>, _gid e _gat* no domínio atual e nos domínios-pai (os cookies do GA4 ficam no domínio principal).
  function apagarCookies() {
    var nomes = document.cookie.split(";").map(function (c) { return c.split("=")[0].trim(); })
      .filter(function (n) { return /^_ga(_|$)/.test(n) || n === "_gid" || /^_gat/.test(n); });
    if (!nomes.length) return 0;
    var partes = location.hostname.split("."), dominios = [""];
    for (var i = 0; i < partes.length - 1; i++) {
      var d = partes.slice(i).join(".");
      dominios.push(d, "." + d);
    }
    nomes.forEach(function (n) {
      dominios.forEach(function (d) {
        document.cookie = n + "=; Max-Age=0; Expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/" + (d ? "; domain=" + d : "");
      });
    });
    return nomes.length;
  }

  function real() { return MODO === "ativo" && !!GA && DOMINIOS.indexOf(location.hostname) >= 0; }

  function carregar() {
    if (carregado) return;
    carregado = true;
    if (!real()) { registro.push(origem ? ["carregar", GA, origem] : ["carregar", GA]); return; }  // simulação: nada sai do navegador
    window["ga-disable-" + GA] = false;
    window.dataLayer = window.dataLayer || [];
    window.gtag = function () { window.dataLayer.push(arguments); };
    window.gtag("consent", "default", { ad_storage: "denied", ad_user_data: "denied", ad_personalization: "denied", analytics_storage: "granted" });
    window.gtag("set", "allow_google_signals", false);
    window.gtag("set", "allow_ad_personalization_signals", false);
    window.gtag("js", new Date());
    var ajustes = { allow_google_signals: false, allow_ad_personalization_signals: false,
                    cookie_expires: COOKIE_SEGUNDOS, cookie_update: false };
    ajustes.page_location = ENTRADA;
    if (origem) ajustes.page_referrer = origem;
    window.gtag("config", GA, ajustes);
    var s = document.createElement("script");
    s.async = true;
    s.src = "https://www.googletagmanager.com/gtag/js?id=" + encodeURIComponent(GA);
    document.head.appendChild(s);
  }

  function parar() {
    if (GA) window["ga-disable-" + GA] = true;
    apagarCookies();
    setTimeout(apagarCookies, 1500);  // caso a tag termine de gravar algo depois do primeiro apagamento
  }

  // ---------- aviso ----------
  var aviso = document.getElementById("aviso-privacidade");
  function altura() {
    raiz.style.setProperty("--aviso-altura", aviso && !aviso.hidden ? aviso.offsetHeight + "px" : "0px");
  }
  function mostrarAviso() {
    if (!aviso) return;
    aviso.hidden = false;
    raiz.classList.add("com-aviso");
    altura();
    window.addEventListener("resize", altura);
  }
  function esconderAviso() {
    if (!aviso) return;
    aviso.hidden = true;
    raiz.classList.remove("com-aviso");
    altura();
    window.removeEventListener("resize", altura);
  }

  // ---------- escolhas ----------
  function aceitar() {
    gravar("aceito"); esconderAviso();
    if (carregado && GA) window["ga-disable-" + GA] = false;  // aceite de novo depois de uma recusa na mesma página
    carregar(); atualizarPreferencias();
  }
  function recusar() { gravar("recusado"); esconderAviso(); parar(); atualizarPreferencias(); }

  // ---------- preferências (página de Privacidade) ----------
  var prefs = document.querySelector("[data-preferencias]");
  function dataBR(ms) {
    var d = new Date(ms), z = function (n) { return (n < 10 ? "0" : "") + n; };
    return z(d.getDate()) + "/" + z(d.getMonth() + 1) + "/" + d.getFullYear();
  }
  function atualizarPreferencias() {
    if (!prefs) return;
    var r = ler(), alvo = prefs.querySelector("[data-preferencias-estado]");
    if (alvo) alvo.textContent = !r ? "Nenhuma escolha registrada neste navegador."
      : (r.escolha === "aceito" ? "Medição aceita neste navegador em " : "Medição recusada neste navegador em ") + dataBR(r.em) + ".";
    prefs.querySelectorAll("[data-consentimento]").forEach(function (b) {
      var marcado = !!r && ((b.getAttribute("data-consentimento") === "aceitar") === (r.escolha === "aceito"));
      b.setAttribute("aria-pressed", String(marcado));
    });
  }

  document.addEventListener("click", function (ev) {
    var b = ev.target.closest ? ev.target.closest("[data-consentimento]") : null;
    if (!b || MODO === "desligado") return;
    if (b.getAttribute("data-consentimento") === "aceitar") aceitar(); else recusar();
  });

  // ---------- início ----------
  var r = ler();
  if (MODO !== "desligado" && r && r.escolha === "aceito") carregar();
  else apagarCookies();  // sem aceite válido (recusa, escolha vencida, sem escolha ou contingência): nenhum cookie analítico
  if (MODO !== "desligado" && !r) mostrarAviso();
  atualizarPreferencias();

  // Interface para os outros scripts do site (evento de contribuição do Participe) e para a conferência nos testes.
  window.circuitoMedicao = {
    modo: MODO,
    entrada: ENTRADA,
    real: real,
    escolha: function () { var x = ler(); return x ? x.escolha : null; },
    evento: function (nome, parametros) {
      var x = ler();
      if (MODO === "desligado" || !x || x.escolha !== "aceito") return false;
      if (real() && window.gtag) { window.gtag("event", nome, parametros || {}); return true; }
      registro.push(["evento", nome, parametros || {}]);
      return true;
    },
    registro: registro
  };
})();
