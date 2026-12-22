/* Circuito do Vinil BR 2027 · comportamento comum do cabeçalho (operação 2.2)
   Painéis de busca e de cidade. A cidade escolhida fica só neste aparelho e não é obrigatória.
   O uso da cidade nos filtros entra nas etapas 3 e 4. */
(function () {
  "use strict";
  var raiz = document.documentElement.getAttribute("data-base") || "/";
  var CHAVE = "circuito-cidade";

  function lerCidade() {
    try { var v = JSON.parse(localStorage.getItem(CHAVE) || "null"); return v && v.nome ? v : null; } catch (e) { return null; }
  }
  function gravarCidade(c) {
    try { if (c) localStorage.setItem(CHAVE, JSON.stringify(c)); else localStorage.removeItem(CHAVE); } catch (e) {}
  }
  function rotulo() {
    var c = lerCidade(), el = document.getElementById("cidade-rotulo");
    if (el) el.textContent = c ? c.nome + ", " + c.uf : "Brasil todo";
  }

  var botoes = { busca: document.getElementById("ferramenta-busca"), cidade: document.getElementById("ferramenta-cidade") };
  var paineis = { busca: document.getElementById("painel-busca"), cidade: document.getElementById("painel-cidade") };

  function abrir(qual) {
    Object.keys(paineis).forEach(function (k) {
      var aberto = k === qual && paineis[k].hidden;
      paineis[k].hidden = !aberto;
      botoes[k].setAttribute("aria-expanded", String(aberto));
      if (aberto) { var campo = paineis[k].querySelector("input"); if (campo) campo.focus(); }
    });
    if (qual === "cidade") carregarCidades();
  }
  Object.keys(botoes).forEach(function (k) {
    if (botoes[k]) botoes[k].addEventListener("click", function () { abrir(k); });
  });
  document.querySelectorAll("[data-fechar-painel]").forEach(function (b) {
    b.addEventListener("click", function () { abrir(null); });
  });
  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape" && (!paineis.busca.hidden || !paineis.cidade.hidden)) abrir(null);
  });

  var cidades = null;
  function carregarCidades() {
    if (cidades) return;
    fetch(raiz + "dados/cidades.json").then(function (r) { return r.json(); }).then(function (lista) {
      cidades = lista;
      var dl = document.getElementById("lista-cidades");
      dl.innerHTML = lista.map(function (c) { return '<option value="' + c.nome.replace(/"/g, "&quot;") + ", " + c.uf + '"></option>'; }).join("");
    }).catch(function () { cidades = []; });
  }

  var formCidade = document.getElementById("form-cidade");
  if (formCidade) formCidade.addEventListener("submit", function (e) {
    e.preventDefault();
    var valor = document.getElementById("campo-cidade").value.trim().toLowerCase();
    var achada = (cidades || []).filter(function (c) { return (c.nome + ", " + c.uf).toLowerCase() === valor; })[0];
    var aviso = document.getElementById("cidade-aviso");
    if (!achada) { aviso.textContent = "Escolha uma cidade da lista. Só aparecem municípios com registro no Circuito."; return; }
    aviso.textContent = "";
    gravarCidade({ nome: achada.nome, uf: achada.uf, ibge: achada.ibge });
    rotulo(); abrir(null);
  });
  var todo = document.getElementById("cidade-brasil");
  if (todo) todo.addEventListener("click", function () { gravarCidade(null); rotulo(); abrir(null); });

  rotulo();
})();

/* Componentes (operação 2.3): VER MAIS / VER MENOS e Compartilhar */
(function () {
  "use strict";
  /* Também para listas montadas depois do carregamento (busca global): window.CircuitoVerMais(contêiner) */
  function ligar(raiz) { raiz.querySelectorAll(".ver-mais:not([data-ligado])").forEach(function (botao) { botao.setAttribute("data-ligado", ""); ligarUm(botao); }); }
  window.CircuitoVerMais = ligar;
  function ligarUm(botao) {
    var bloco = document.getElementById(botao.getAttribute("aria-controls"));
    if (!bloco) return;
    var linhas = Array.prototype.slice.call(bloco.querySelectorAll(botao.getAttribute("data-itens") || ".barrow"));
    var semMenos = botao.getAttribute("data-menos") === "nao";  /* listas que só crescem: o botão some no fim */
    var inicial = parseInt(botao.getAttribute("data-inicial"), 10) || 10;
    var passo = parseInt(botao.getAttribute("data-passo"), 10) || 0;
    var visiveis = inicial;
    function aplicar() {
      linhas.forEach(function (l, i) { l.hidden = i >= visiveis; });
      var tudo = visiveis >= linhas.length;
      if (semMenos) { botao.parentNode.hidden = tudo; botao.setAttribute("aria-expanded", String(visiveis > inicial)); return; }
      botao.textContent = tudo ? "Ver menos" : "Ver mais";
      botao.setAttribute("aria-expanded", String(visiveis > inicial));
    }
    botao.addEventListener("click", function () {
      if (visiveis >= linhas.length) {
        visiveis = inicial;
        aplicar();
        bloco.scrollIntoView({ block: "nearest" });
      } else {
        var anterior = visiveis;
        visiveis = passo ? Math.min(linhas.length, visiveis + passo) : linhas.length;
        aplicar();
        var primeira = linhas[anterior];  /* leva o foco à primeira linha nova, para quem usa teclado ou leitor de tela */
        if (primeira) { primeira.setAttribute("tabindex", "-1"); primeira.focus({ preventScroll: true }); }
      }
    });
    aplicar();
  }
  ligar(document);
  document.querySelectorAll("[data-compartilhar]").forEach(function (b) {
    b.addEventListener("click", function () {
      var dados = { title: document.title, url: location.href };
      if (navigator.share) { navigator.share(dados).catch(function () {}); return; }
      if (navigator.clipboard) navigator.clipboard.writeText(location.href).then(function () { b.textContent = "Link copiado"; });
    });
  });
})();

/* Lojas em destaque com cidade escolhida (revisão 10 da 4.4): rotina única da homepage e da capa do Conheça.
   Lojas físicas da cidade em ordem alfabética; a cada dia o grupo de quatro avança quatro posições (mesmo rodízio da
   operação 3.4), com a data de referência da geração do site. */
window.CircuitoDestaquesCidade = function (registros, ibge, hojeISO) {
  "use strict";
  var N = 4;
  var l = registros.filter(function (r) { return String(r.m) === String(ibge); })
    .sort(function (a, b) { return a.n.localeCompare(b.n, "pt-BR"); });
  if (!l.length) return [];
  var dia = Math.round((new Date(hojeISO + "T12:00:00") - new Date("2026-01-01T12:00:00")) / 864e5);
  var ini = (dia * N) % l.length, sel = [];
  for (var i = 0; i < Math.min(N, l.length); i++) sel.push(l[(ini + i) % l.length]);
  return sel;
};

