/* Circuito do Vinil BR 2027 · página /mapa/ (operação 4.3)
   Contagem da vista (registros representados e marcadores visíveis), etiqueta da cidade da vista e
   compartilhamento com os filtros. O mapa em si é o módulo único da operação 2.4 (mapa.js). */
(function () {
  "use strict";
  var el = document.querySelector('[data-mapa="completo"][data-endereco]');
  if (!el) return;
  var contagem = document.querySelector("[data-contagem]"), chips = document.querySelector("[data-cidade-vista]");
  var botao = document.querySelector("[data-compartilhar]"), avisoShare = document.querySelector("[data-compartilhar-aviso]");
  function esc(s) { return String(s == null ? "" : s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;"); }
  function fmt(n) { return String(n).replace(/\B(?=(\d{3})+(?!\d))/g, "."); }
  function pl(n, um, varios) { return fmt(n) + " " + (n === 1 ? um : varios); }

  /* Cidade do cabeçalho sem registros no mapa: a vista mostra o Brasil todo e avisa */
  var cabecalho = null, primeira = true;
  try { cabecalho = JSON.parse(localStorage.getItem("circuito-cidade") || "null"); } catch (x) {}
  var semFiltroNoEndereco = !/[?&](camadas|cidade|id)=/.test(location.search);
  var semCidadeSessao = false;
  try { semCidadeSessao = sessionStorage.getItem("circuito-mapa-sem-cidade") === "1"; } catch (x) {}

  el.addEventListener("circuito-mapa", function (ev) {
    var d = ev.detail;
    /* Texto público simplificado (revisão 1 da 4.3); o detalhe de pontos e círculos fica nas conferências técnicas */
    var l1, partes = [];
    if (!d.registros) {
      l1 = "Nenhum registro nesta vista";
      partes.push(d.camadas.length ? "Veja o Brasil todo ou ative outra categoria" : "Ative ao menos uma categoria nos filtros do mapa");
    } else {
      l1 = pl(d.registros, "registro", "registros") + (d.cidade ? " em " + esc(d.cidade.nome) + ", " + esc(d.cidade.uf) : " em " + pl(d.municipios, "município", "municípios"));
      if (d.emPontos) partes.push(fmt(d.emPontos) + " com endereço exato");
      if (d.emCirculos) partes.push(fmt(d.emCirculos) + " " + (d.emCirculos === 1 ? "localizado" : "localizados") + " por município");
    }
    contagem.innerHTML = '<b class="mc-total">' + l1 + '</b><span class="mc-detalhe">' + partes.join(" · ") + "</span>";
    if (d.cidade) {
      chips.innerHTML = '<button type="button" class="chip" data-limpar-cidade aria-label="Remover o filtro de ' + esc(d.cidade.nome) +
        ' e ver o Brasil todo">Nesta vista: ' + esc(d.cidade.nome) + ", " + esc(d.cidade.uf) + '<span class="x" aria-hidden="true">✕</span></button>';
      chips.querySelector("[data-limpar-cidade]").addEventListener("click", function () { el._definirCidade(null); });
    } else if (primeira && cabecalho && cabecalho.ibge && semFiltroNoEndereco && !semCidadeSessao) {
      chips.innerHTML = '<p class="mapa-share-aviso">Ainda não há registros no mapa em ' + esc(cabecalho.nome) + ", " + esc(cabecalho.uf) + ". A vista mostra o Brasil todo.</p>";
    } else chips.innerHTML = "";
    primeira = false;
  });

  botao.addEventListener("click", function () {
    /* Vista nacional: o link leva cidade=brasil, para que a cidade salva de quem recebe não filtre a vista */
    var u = new URL(location.href.split("#")[0]);
    if (!u.searchParams.has("cidade")) u.searchParams.set("cidade", "brasil");
    u.searchParams.delete("id");
    var url = u.toString();
    function mostrar(t) { avisoShare.textContent = t; avisoShare.hidden = false; clearTimeout(avisoShare._t); avisoShare._t = setTimeout(function () { avisoShare.hidden = true; }, 6000); }
    if (navigator.share) { navigator.share({ title: "Mapa do Circuito · Circuito do Vinil BR", url: url }).catch(function () {}); return; }
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(url).then(function () { mostrar("Link com os filtros copiado."); }, function () { mostrar("Link desta vista: " + url); });
    } else mostrar("Link desta vista: " + url);
  });
})();
