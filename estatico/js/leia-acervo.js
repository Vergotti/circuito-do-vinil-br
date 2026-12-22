/* Circuito do Vinil BR 2027 · Acervo do Leia (operação 5.5)
   Busca, filtros e ordem sobre as chamadas que já estão na página; 12 de início e "Ver mais" de 12 em 12. Sem diferença de
   acentos nem de maiúsculas: cada palavra buscada precisa ser o começo de uma palavra do título, da linha fina ou das
   palavras-chave. O endereço guarda a seleção, para compartilhar e para voltar. */
(function () {
  "use strict";
  var sec = document.querySelector("[data-acervo-leia]");
  if (!sec) return;
  var LOTE = 12, mostrados = LOTE;
  var um = function (s) { return sec.querySelector(s); };
  var campos = { q: um("#aq"), secao: um("#asecao"), ano: um("#aano"), ordem: um("#aordem") };
  var grade = um("[data-grade]"), contagem = um("[data-contagem]"), chips = um("[data-chips]"), mais = um("[data-mais]"), vazio = um("[data-vazio]");
  function palavras(s) { return String(s || "").toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "").split(/[^a-z0-9]+/).filter(Boolean); }
  var itens = [].map.call(grade.children, function (n, i) {
    return { n: n, i: i, secao: n.getAttribute("data-secao"), data: n.getAttribute("data-data"), titulo: n.getAttribute("data-titulo"), p: palavras(n.getAttribute("data-busca")) };
  });

  var p = new URLSearchParams(location.search);
  Object.keys(campos).forEach(function (k) {
    var v = p.get(k) || "", c = campos[k];
    if (c.tagName !== "SELECT" || [].some.call(c.options, function (o) { return o.value === v; })) c.value = v;
  });

  /* Colunas de cada linha, na base de quatro; o mesmo cálculo de linhas_acervo(), em gerador/leia_secoes.py */
  function colunas(n) {
    var l, r = [], tres;
    if (n < 4) l = n ? [n] : []; else if (n === 5) l = [2, 3];
    else { tres = [0, 3, 2, 1][n % 4]; l = []; while (l.length < tres) l.push(3); for (n -= 3 * tres; n > 0; n -= 4) l.push(4); }
    l.forEach(function (c) { for (var i = 0; i < c; i++) r.push(c); });
    return r;
  }
  function rotulo(k) { return k === "q" ? "Busca: " + campos.q.value.trim() : k === "secao" ? campos.secao.selectedOptions[0].textContent : "Ano: " + campos.ano.value; }

  function mostrar(foco) {
    var t = palavras(campos.q.value), o = campos.ordem.value;
    var l = itens.filter(function (x) {
      return (!campos.secao.value || x.secao === campos.secao.value) && (!campos.ano.value || x.data.slice(0, 4) === campos.ano.value) &&
        t.every(function (a) { return x.p.some(function (b) { return b.indexOf(a) === 0; }); });
    }).sort(function (a, b) {
      if (o === "titulo") return a.titulo.localeCompare(b.titulo, "pt-BR") || a.i - b.i;
      return o === "antigas" ? b.i - a.i : a.i - b.i;
    });
    var visiveis = l.slice(0, mostrados), classes = [];
    for (var i = 0; i < visiveis.length; i += LOTE) classes = classes.concat(colunas(Math.min(LOTE, visiveis.length - i)));
    itens.forEach(function (x) { x.n.hidden = true; });
    visiveis.forEach(function (x, i) { x.n.className = x.n.className.replace(/\bc[1-4]\b/, "c" + classes[i]); x.n.hidden = false; grade.appendChild(x.n); });
    contagem.innerHTML = "<b>" + l.length + "</b> " + (l.length === 1 ? "publicação" : "publicações");
    vazio.hidden = !!l.length;
    mais.hidden = l.length <= LOTE;
    mais.firstElementChild.hidden = visiveis.length >= l.length;
    um("[data-mostrando]").textContent = "Mostrando " + visiveis.length + " de " + l.length;
    var ativos = ["q", "secao", "ano"].filter(function (k) { return campos[k].value.trim(); });
    chips.textContent = "";
    ativos.forEach(function (k) {
      var b = document.createElement("button"), x = document.createElement("span");
      b.type = "button"; b.className = "chip"; b.textContent = rotulo(k); b.setAttribute("aria-label", "Remover filtro " + rotulo(k));
      x.className = "x"; x.setAttribute("aria-hidden", "true"); x.textContent = "×"; b.appendChild(x);
      b.addEventListener("click", function () { campos[k].value = ""; mudou(); campos[k].focus(); });
      chips.appendChild(b);
    });
    if (ativos.length) {
      var lp = document.createElement("button"); lp.type = "button"; lp.className = "clear-all"; lp.textContent = "Limpar todos os filtros";
      lp.addEventListener("click", function () { limpar(); campos.q.focus(); }); chips.appendChild(lp);
    }
    if (foco !== undefined && visiveis[foco]) visiveis[foco].n.focus({ preventScroll: true });
  }
  function mudou() {
    mostrados = LOTE;
    var n = new URLSearchParams();
    Object.keys(campos).forEach(function (k) { var v = campos[k].value.trim(); if (v) n.set(k, v); });
    history.replaceState(null, "", location.pathname + (n.toString() ? "?" + n : ""));
    mostrar();
  }
  function limpar() { ["q", "secao", "ano"].forEach(function (k) { campos[k].value = ""; }); mudou(); }
  campos.q.addEventListener("input", mudou);
  ["secao", "ano", "ordem"].forEach(function (k) { campos[k].addEventListener("change", mudou); });
  mais.firstElementChild.addEventListener("click", function () { var antes = mostrados; mostrados += LOTE; mostrar(antes); });
  vazio.addEventListener("click", function (ev) { if (ev.target.closest("a")) { ev.preventDefault(); limpar(); campos.q.focus(); } });
  mostrar();
})();
