/* Circuito do Vinil BR 2027 · Busca global (operação 4.1)
   /busca/?q=termo. Sem diferença de acentos nem de maiúsculas; cada palavra buscada precisa ser o começo de uma
   palavra do nome ou do município (nomes parciais), ou parte do perfil do Instagram, com ou sem @.
   Resultados agrupados por categoria, 10 de início e "Ver mais" de 10 em 10. */
(function () {
  "use strict";
  var sec = document.querySelector("[data-busca]");
  if (!sec) return;
  var RAIZ = document.documentElement.getAttribute("data-base") || "/";
  var MESES = "jan fev mar abr mai jun jul ago set out nov dez".split(" ");
  var SEMANA = "dom seg ter qua qui sex sáb".split(" ");
  var STATUS = { proxima: ["●", "Próxima"], recorrente: ["↻", "Recorrente"], prevista: ["◷", "Prevista"], realizada: ["✓", "Realizada"] };
  var TAG_BAR = { "Listening Bar": "LISTENING BAR", "Hi-Fi Bar/Café": "HI-FI BAR/CAFÉ", "Vinyl Spot": "VINYL SPOT" };
  var ORDEM_SIT = { proxima: 0, recorrente: 1, prevista: 2, realizada: 3 };
  function esc(s) { return String(s == null ? "" : s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;"); }
  function norm(s) { return String(s || "").toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, ""); }
  function palavras(s) { return norm(s).split(/[^a-z0-9]+/).filter(Boolean); }

  var q = (new URLSearchParams(location.search).get("q") || "").trim();
  var campo = document.getElementById("campo-busca");
  if (campo) campo.value = q;
  var desc = sec.querySelector("[data-busca-desc]"), total = sec.querySelector("[data-busca-total]"),
    grupos = sec.querySelector("[data-busca-grupos]"), vazio = sec.querySelector("[data-vazio]");
  if (!q) return;
  desc.innerHTML = "Busca por <b>" + esc(q) + "</b> em todo o Circuito: feiras, lojas físicas, lojas online, bares de escuta, organizadores, leilões, fabricantes e publicações do Leia.";
  document.title = q + " · Busca · Circuito do Vinil BR";

  /* Termos: sem acentos e minúsculas; @ do Instagram ignorado */
  var termos = palavras(q.replace(/@/g, " "));
  var termoPerfil = norm(q.replace(/^@/, "").replace(/\s+/g, ""));

  /* Leia: cada palavra buscada precisa ser o começo de uma palavra do título, da linha fina, da seção ou das palavras-chave */
  function pontosLeia(r) {
    if (!termos.length) return 0;
    var titulo = palavras(r.n), tudo = titulo.concat(palavras(r.f), palavras(r.sc), palavras(r.p));
    var em = function (l) { return termos.every(function (t) { return l.some(function (p) { return p.indexOf(t) === 0; }); }); };
    if (!em(tudo)) return 0;
    return norm(r.n) === norm(q) ? 6 : em(titulo) ? (norm(r.n).indexOf(termos[0]) === 0 ? 4 : 2) : 1;
  }
  function pontos(r) {
    if (r.k === "leia") return pontosLeia(r);
    var nome = palavras(r.n), cid = palavras(r.c), perfil = norm(r.h || "");
    if (perfil && termoPerfil.length >= 3 && perfil.indexOf(termoPerfil) >= 0) return perfil === termoPerfil ? 5 : 3;
    var ok = termos.every(function (t) {
      return nome.some(function (p) { return p.indexOf(t) === 0; }) || cid.some(function (p) { return p.indexOf(t) === 0; }) ||
        (t.length >= 3 && perfil.indexOf(t) >= 0);
    });
    if (!ok || !termos.length) return 0;
    var nomeTodo = norm(r.n);
    if (nomeTodo === norm(q)) return 6;
    if (termos.every(function (t) { return nome.some(function (p) { return p.indexOf(t) === 0; }); })) return nomeTodo.indexOf(termos[0]) === 0 ? 4 : 2;
    return 1;
  }

  function linhaFeira(f) {
    var selo;
    if (f.d && f.s !== "recorrente") {
      var d = new Date(f.d + "T12:00:00");
      selo = '<span class="date-badge"><b>' + ("0" + d.getDate()).slice(-2) + "</b><span>" + MESES[d.getMonth()] + "</span><span>" + SEMANA[d.getDay()] + "</span></span>";
    } else selo = '<span class="date-badge"><b aria-hidden="true">◷</b><span>recorrente</span></span>';
    var quando = f.d ? f.d.slice(8, 10) + "/" + f.d.slice(5, 7) + "/" + f.d.slice(0, 4) : "Recorrente";
    var st = STATUS[f.s] || STATUS.realizada, meta = ['<span class="mono">' + esc(f.c) + " · " + esc(f.uf) + "</span> · " + quando];
    if (f.l) meta.push(esc(f.l));
    if (f.o) meta.push("Organização: " + esc(f.o));
    return '<a class="row" href="' + RAIZ + f.u + '">' + selo + '<span class="main"><span class="tags"><span class="tag st-' + f.s + '">' + st[0] + " " + st[1] + "</span></span>" +
      '<span class="name">' + esc(f.n) + '</span><span class="meta">' + meta.join("<br>") + '</span></span><span class="go" aria-hidden="true">→</span></a>';
  }
  function porExtenso(iso) {
    var m = "janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro".split(" "), p = iso.split("-").map(Number);
    return p[2] + (p[2] === 1 ? "º" : "") + " de " + m[p[1] - 1] + " de " + p[0];
  }
  function linhaLeia(r) {
    var raiz = RAIZ + r.u, quando = r.at ? "Atualizado em " + porExtenso(r.at) : r.sc !== "Guias" && r.d ? porExtenso(r.d) : "";
    return '<a class="row row-leia" href="' + raiz + '">' + (r.im ? '<img src="' + raiz + 'capa-480.webp" width="480" height="270" alt="" loading="lazy">' : "") +
      '<span class="main"><span class="tags"><span class="tag soft">' + esc(r.sc) + '</span></span><span class="name">' + esc(r.n) + '</span><span class="meta fina">' + esc(r.f) + "</span>" +
      (quando ? '<span class="meta"><span class="mono">' + quando + "</span></span>" : "") + '</span><span class="go" aria-hidden="true">→</span></a>';
  }
  function linhaRegistro(r) {
    var tag = r.k === "bares" && TAG_BAR[r.t] ? '<span class="bar-tag">' + TAG_BAR[r.t] + "</span>" : "";
    var seg = (r.k === "lojas" || r.k === "bares") && r.e ? '<span class="meta">' + esc(r.e) + "</span>" : '<span class="meta"><span class="mono">' + esc(r.c) + " · " + esc(r.uf) + "</span></span>";
    var lk = (r.i ? '<a class="row-link" href="' + esc(r.i) + '" target="_blank" rel="noopener noreferrer" aria-label="Instagram de ' + esc(r.n) + ' (abre em nova aba)">INSTAGRAM</a>' : "") +
      (r.si ? '<a class="row-link" href="' + esc(r.si) + '" target="_blank" rel="noopener noreferrer" aria-label="Site de ' + esc(r.n) + ' (abre em nova aba)">SITE</a>' : "");
    return '<div class="row"><div class="row-body' + (lk ? " has-links" : "") + '"><a class="row-main" href="' + RAIZ + r.u + '">' + tag +
      '<span class="name">' + esc(r.n) + "</span>" + seg + "</a>" + (lk ? '<span class="row-links">' + lk + "</span>" : "") + "</div></div>";
  }

  total.textContent = "Buscando…";
  fetch(RAIZ + "dados/busca.json").then(function (r) { if (!r.ok) throw new Error(); return r.json(); }).then(function (j) {
    var achados = [];
    j.registros.forEach(function (r) { var p = pontos(r); if (p) { r._p = p; achados.push(r); } });
    var blocos = j.categorias.map(function (cat) {
      var l = achados.filter(function (r) { return r.k === cat[0]; });
      l.sort(function (a, b) {
        return b._p - a._p || (cat[0] === "feiras" ? (ORDEM_SIT[a.s] - ORDEM_SIT[b.s]) || (a.s === "realizada" ? (b.d || "").localeCompare(a.d || "") : (a.d || "9").localeCompare(b.d || "9")) : 0) ||
          (cat[0] === "leia" ? (b.d || "").localeCompare(a.d || "") : 0) || a.n.localeCompare(b.n, "pt-BR");
      });
      return { cat: cat, l: l };
    }).filter(function (g) { return g.l.length; });
    total.innerHTML = "<b>" + achados.length + (achados.length === 1 ? " registro encontrado" : " registros encontrados") + "</b> em " + blocos.length + (blocos.length === 1 ? " categoria" : " categorias") + ".";
    vazio.hidden = !!achados.length;
    grupos.innerHTML = blocos.map(function (g, i) {
      var id = "busca-" + g.cat[0], linhas = g.l.map(function (r, n) {
        var h = r.k === "feiras" ? linhaFeira(r) : r.k === "leia" ? linhaLeia(r) : linhaRegistro(r);
        return n >= 10 ? h.replace(/^<(a|div) class="(row[^"]*)"/, '<$1 class="$2" hidden') : h;
      }).join("");
      var mais = g.l.length > 10 ? '<div class="ver-mais-row"><button class="ver-mais" type="button" aria-expanded="false" aria-controls="' + id + '" data-inicial="10" data-passo="10" data-itens=".row" data-menos="nao">Ver mais</button></div>' : "";
      return '<section class="related"><div class="subhead"><h2>' + esc(g.cat[1]) + '</h2><span class="scope">' + g.l.length + (g.cat[0] === "leia" ? (g.l.length === 1 ? " publicação" : " publicações") : g.l.length === 1 ? " registro" : " registros") +
        '</span><a class="linkbtn" href="' + RAIZ + g.cat[2] + "?q=" + encodeURIComponent(q) + '">Abrir categoria →</a></div><div class="rows" id="' + id + '">' + linhas + "</div>" + mais + "</section>";
    }).join("");
    if (window.CircuitoVerMais) window.CircuitoVerMais(grupos);
  }).catch(function () { total.textContent = "Não foi possível carregar a busca agora. Tente recarregar a página."; });
})();
