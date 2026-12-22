/* Circuito do Vinil BR 2027 · pré-visualização editorial (operação 5.3)
   Repete no navegador a conferência e a montagem de gerador/leia_materia.py. Mensagens, expressões, medidas e estilos
   vêm do gerador, em #pv-dados. Nenhum arquivo é enviado; nada é guardado no aparelho. */
(function () {
  "use strict";
  var no = function (id) { return document.getElementById(id); };
  if (!no("pv-dados")) return;
  var D = JSON.parse(no("pv-dados").textContent);
  var PROIBIDO = new RegExp(D.codigoProibido), MONTA = new RegExp(D.montaPorCodigo), EMAIL = new RegExp(D.email);

  /* ---------- estilos ---------- */
  function trecho(css, i) { /* fim do comentário, texto entre aspas ou url() sem aspas que começa em i; 0 se nenhum */
    var c = css[i], f;
    if (c === "/" && css[i + 1] === "*") { f = css.indexOf("*/", i + 2); return f < 0 ? css.length : f + 2; }
    if (c === '"' || c === "'") {
      for (f = i + 1; f < css.length && css[f] !== c; f++) if (css[f] === "\\") f++;
      return Math.min(f + 1, css.length);
    }
    if (c === "\\") return i + 2;
    if ((c === "u" || c === "U") && /^url\(\s*[^"'\s]/i.test(css.slice(i, i + 12))) { f = css.indexOf(")", i); return f < 0 ? css.length : f + 1; }
    return 0;
  }
  function semComentarios(css) {
    var r = [], i = 0, f, ini = 0;
    while (i < css.length) {
      f = trecho(css, i);
      if (f && css[i] === "/") { r.push(css.slice(ini, i)); ini = i = f; } else i = f || i + 1;
    }
    return r.join("") + css.slice(ini);
  }
  function partes(css, sep) { /* separa no primeiro nível de parênteses, colchetes e chaves */
    var r = [], i = 0, ini = 0, n = 0, f, c;
    while (i < css.length) {
      f = trecho(css, i); if (f) { i = f; continue; }
      c = css[i];
      if ("([{".indexOf(c) >= 0) n++; else if (")]}".indexOf(c) >= 0) n--;
      else if (c === sep && n === 0) { r.push(css.slice(ini, i)); ini = i + 1; }
      i++;
    }
    r.push(css.slice(ini));
    return r.map(function (x) { return x.trim(); }).filter(Boolean);
  }
  function regras(css) { /* [{nome (só nas @), pre, corpo (nulo sem bloco)}] */
    var r = [], i = 0, ini = 0, n = 0, f, c, pre;
    while (i < css.length) {
      f = trecho(css, i); if (f) { i = f; continue; }
      c = css[i];
      if (c === "(" || c === "[") n++; else if (c === ")" || c === "]") n = Math.max(0, n - 1);
      else if (c === ";" && n === 0 && css.slice(ini, i).trim()[0] === "@") { nova(css.slice(ini, i).trim(), null); ini = i + 1; }
      else if (c === "{" && n === 0) {
        pre = css.slice(ini, i).trim();
        var a = i + 1, k = 1; i++;
        while (i < css.length && k) { f = trecho(css, i); if (f) { i = f; continue; } if (css[i] === "{") k++; else if (css[i] === "}") k--; i++; }
        nova(pre, css.slice(a, k ? i : i - 1)); ini = i; continue;
      }
      i++;
    }
    function nova(p, corpo) {
      var m = /^@([\w-]+)/.exec(p);
      r.push(m ? { nome: m[1].toLowerCase(), pre: p.slice(m[0].length), corpo: corpo } : { pre: p, corpo: corpo });
    }
    return r;
  }
  function naMateria(s) {
    if (/^(?:article)?\.materia(?![\w-])/.test(s)) return [s.replace(/^article/, "")];
    if (s === "*") return [".materia", ".materia *"];
    var resto = s, raiz = false, m, t;
    for (;;) {
      t = raiz ? resto.replace(/^\s+/, "") : resto;
      m = /^(?::root|html|body)(?![\w-])/.exec(t);
      if (!m) break;
      resto = t.slice(m[0].length); raiz = true;
    }
    return raiz ? [".materia" + resto] : [".materia " + s];
  }
  function isolar(css) {
    return regras(css).map(function (r) {
      if (!r.nome) return [].concat.apply([], partes(r.pre, ",").map(naMateria)).join(",") + "{" + r.corpo.trim() + "}";
      if (["media", "supports", "container", "layer"].indexOf(r.nome) >= 0 && r.corpo !== null) return "@" + r.nome + r.pre + "{" + isolar(r.corpo) + "}";
      if (["font-face", "charset", "import", "namespace"].indexOf(r.nome) >= 0) return "";
      return "@" + r.nome + r.pre + (r.corpo === null ? ";" : "{" + r.corpo + "}");
    }).filter(Boolean).join("\n");
  }

  /* ---------- margem do título (aviso A10) ---------- */
  function conta(t, re) { return (t.match(re) || []).length; }
  function regrasNaLargura(css, largura) {
    var r = [];
    (function ler(lista) {
      lista.forEach(function (x) {
        if (x.nome === "media" && x.corpo !== null) {
          var c = x.pre.toLowerCase(), l = c.match(/\(\s*(?:min|max)-width\s*:\s*[\d.]+px\s*\)/g);
          if (l && c.indexOf("print") < 0 && l.every(function (q) { var v = parseFloat(/([\d.]+)px/.exec(q)[1]); return q.indexOf("min-") > 0 ? largura >= v : largura <= v; })) ler(regras(x.corpo));
        } else if (!x.nome) {
          var d = {};
          partes(x.corpo, ";").forEach(function (q) {
            var p = q.indexOf(":"); if (p < 1) return;
            var nome = q.slice(0, p).trim(), v = q.slice(p + 1).trim(), imp = /!\s*important$/i.test(v);
            v = v.replace(/\s*!\s*important$/i, ""); if (nome.slice(0, 2) !== "--") nome = nome.toLowerCase();
            var lados = v.match(/(?:[^\s()]|\([^()]*(?:\([^()]*\)[^()]*)*\))+/g);
            if ((nome === "padding" || nome === "margin") && lados) { v = lados[{ 1: 0, 2: 1, 3: 1 }[lados.length]] || lados[lados.length - 1]; nome += "-left"; }
            else if (/^(padding|margin)-inline(-start)?$/.test(nome) && lados) { nome = nome.split("-")[0] + "-left"; v = lados[0]; }
            d[nome] = [v, imp];
          });
          partes(x.pre, ",").forEach(function (s) {
            var l = s.replace(/:where\([^)]*\)/g, "");
            r.push([s, conta(l, /#/g) * 1e4 + (conta(l, /\.[\w-]|\[/g) + conta(l.replace(/::/g, ""), /:/g)) * 100 + conta(l, /(?:^|[\s>+~])[a-zA-Z]/g), d]);
          });
        }
      });
    })(regras(css));
    return r;
  }
  function tituloNaBorda(art, css) {
    var h1 = art.querySelector("h1"); if (!h1) return false;
    var fina = art.querySelector('[class*="linha-fina"]'), alvos = fina ? [h1, fina] : [h1];
    return [1280, 390].some(function (largura) {
      var rs = regrasNaLargura(css, largura);
      function valor(el, prop, padrao) {
        var melhor = padrao === undefined ? "0" : padrao, imp = false, peso = -1, i, m;
        rs.forEach(function (x) {
          var d = x[2][prop]; if (!d) return;
          try { if (!el.matches(x[0])) return; } catch (e) { return; }
          if (d[1] > imp || (d[1] === imp && x[1] >= peso)) { melhor = d[0]; imp = d[1]; peso = x[1]; }
        });
        for (i = 0; i < 4 && (m = /var\(\s*(--[\w-]+)\s*(?:,[^()]*)?\)/.exec(melhor)); i++) melhor = melhor.split(m[0]).join(valor(art, m[1], "?"));
        return melhor.toLowerCase();
      }
      return alvos.some(function (alvo) {
        var soma = 0, certo = false;
        for (var el = alvo; el; el = el === art ? null : el.parentElement) {
          if (/padding|margin/.test(el.getAttribute("style") || "")) certo = true;
          ["padding-left", "margin-left"].forEach(function (prop) {
            var v = valor(el, prop);
            if (v === "auto") {
              var w = valor(el, "width", "auto"), mw = valor(el, "max-width", "none");
              if (/[(%]/.test(w) || mw.indexOf("(") >= 0 || [w, mw].some(function (x) { return /^[\d.]+px$/.test(x) && parseFloat(x) <= largura - 2 * D.margemMinima; })) certo = true;
            } else if (/^-?[\d.]+(px)?$/.test(v)) soma += parseFloat(v); else certo = true;
          });
        }
        return !certo && soma < D.margemMinima;
      });
    });
  }

  /* ---------- arquivos e imagens ---------- */
  function ler(arquivo, como) {
    return new Promise(function (ok, erro) {
      var l = new FileReader();
      l.onload = function () { ok(l.result); }; l.onerror = function () { erro(new Error("leitura")); };
      if (como === "dados") l.readAsDataURL(arquivo); else l.readAsText(arquivo, "utf-8");
    });
  }
  var TIPOS = { jpg: "jpeg", jpeg: "jpeg", png: "png", webp: "webp", gif: "gif", svg: "svg+xml", avif: "avif" };
  function tipo(nome) { return "image/" + (TIPOS[nome.split(".").pop().toLowerCase()] || "octet-stream"); }
  function comoImagem(arquivo) { return ler(arquivo.slice(0, arquivo.size, tipo(arquivo.name)), "dados"); }
  function medir(src) {
    return new Promise(function (ok, erro) {
      var i = new Image();
      i.onload = function () { if (i.naturalWidth) ok([i.naturalWidth, i.naturalHeight]); else erro(new Error("imagem")); };
      i.onerror = function () { erro(new Error("imagem")); };
      i.src = src;
    });
  }
  function Imagens(locais) { this.locais = locais; this.feitas = {}; this.lista = []; this.usadas = {}; }
  /* Devolve {marca, w, h} ou {erro}. A marca é trocada pela imagem só no fim, para a conferência não ler o arquivo. */
  Imagens.prototype.de = async function (endereco) {
    var e = endereco.trim(), dados = e, nome;
    if (this.feitas[e]) return this.feitas[e];
    if (/^data:/.test(e)) { if (!/^data:image\//.test(e)) return { erro: "M09" }; }
    else if (/^(?:[a-z][a-z0-9+.-]*:|\/\/)/i.test(e)) return { erro: "M03" };
    else {
      nome = e.split("?")[0].replace(/^(?:\.\/)?imagens\//, "");
      if (!Object.prototype.hasOwnProperty.call(this.locais, nome)) return { erro: "M10" };
      this.usadas[nome] = true;
      try { dados = await comoImagem(this.locais[nome]); } catch (x) { return { erro: "M09" }; }
    }
    var r = { marca: "img/previa-" + this.lista.length + "." }, svg = /^data:image\/svg/.test(dados);
    if (!svg) {
      try {
        var m = await medir(dados), w = /^data:image\/gif/.test(dados) ? m[0] : Math.min(m[0], D.larguraMaxima);
        r.w = w; r.h = Math.max(1, Math.round(m[1] * w / m[0]));
      } catch (x) { return { erro: "M09" }; }
    }
    this.lista.push([r.marca, dados]);
    return (this.feitas[e] = r);
  };
  Imagens.prototype.trocar = function (t) {
    var l = this.lista;
    return t.replace(/img\/previa-(\d+)\./g, function (m, n) { return l[n] ? l[n][1].replace(/"/g, "&quot;") : m; });
  };
  Imagens.prototype.trocarNoCss = function (t) {
    var l = this.lista;
    return t.replace(/img\/previa-(\d+)\./g, function (m, n) { return l[n] ? l[n][1].replace(/"/g, "%22").replace(/<\//g, "%3C/") : m; });
  };

  /* ---------- matéria: mesma ordem de preparar(), em leia_materia.py ---------- */
  async function preparar(texto, peso, locais) {
    var R = { erros: {}, avisos: {}, conteudo: "", css: "", js: "" };
    function erro(c, d) { (R.erros[c] = R.erros[c] || []).push(d || ""); }
    function aviso(c, d) { (R.avisos[c] = R.avisos[c] || []).push(d || ""); }
    if (peso > D.pesoMaximo) { erro("M13", (peso / 1048576).toFixed(1).replace(".", ",") + " MB"); return R; }
    var doc = new DOMParser().parseFromString(texto, "text/html"), x, i;
    var desc = doc.querySelector('meta[name="description" i]'); R.descricao = desc ? (desc.getAttribute("content") || "").trim() : "";
    var w = doc.createTreeWalker(doc, NodeFilter.SHOW_COMMENT), comentarios = [];
    while (w.nextNode()) comentarios.push(w.currentNode);
    comentarios.forEach(function (c) { c.remove(); });
    var estilos = [], codigos = [];
    doc.querySelectorAll("style").forEach(function (s) { var m = s.getAttribute("media"); estilos.push(m ? "@media " + m + "{" + s.textContent + "}" : s.textContent); s.remove(); });
    doc.querySelectorAll("script").forEach(function (s) {
      var t = (s.getAttribute("type") || "text/javascript").trim().toLowerCase();
      if (s.getAttribute("src")) erro("M03", s.getAttribute("src"));
      else if (["text/javascript", "application/javascript", "module"].indexOf(t) >= 0) codigos.push(s.textContent);
      else aviso("A01", "código do tipo " + t);
      s.remove();
    });
    doc.querySelectorAll("link").forEach(function (s) {
      var h = s.getAttribute("href") || "";
      if ((s.getAttribute("rel") || "").toLowerCase().indexOf("stylesheet") >= 0) { if (h.indexOf("fonts.googleapis.com") >= 0) aviso("A03", "Google Fonts"); else erro("M03", h); }
      s.remove();
    });
    var ruins = [].slice.call(doc.querySelectorAll(D.proibidos.join(","))), refresh = [].filter.call(doc.querySelectorAll("meta[http-equiv]"), function (m) { return /refresh/i.test(m.getAttribute("http-equiv")); });
    if (ruins.length || refresh.length) ruins.concat(refresh).forEach(function (n) { erro("M04", "<" + n.localName + ">"); n.remove(); });

    var artigos = doc.querySelectorAll("article.materia");
    if (artigos.length !== 1) { erro("M01", "encontrados: " + artigos.length); return R; }
    var art = artigos[0]; art.remove();
    if (doc.body && (doc.body.textContent.trim() || doc.body.querySelector("img,svg,button"))) aviso("A01", doc.body.textContent.trim().slice(0, 60));
    if (art.querySelectorAll("h1").length !== 1) erro("M02", "encontrados: " + art.querySelectorAll("h1").length);
    var todos = [art].concat([].slice.call(art.querySelectorAll("*"))), vistos = {};
    todos.forEach(function (n) { var id = n.getAttribute("id"); if (!id) return; if (vistos["#" + id] || D.idsSite.indexOf(id) >= 0) erro("M08", id); vistos["#" + id] = 1; });

    var imagens = new Imagens(locais), total = 0;
    async function cssComImagens(css) {
      var re = /url\(\s*(?:"([^"]*)"|'([^']*)'|([^)"'\s]*))\s*\)/gi, r = "", ult = 0, m, alvo, q;
      while ((m = re.exec(css))) {
        alvo = m[1] !== undefined ? m[1] : m[2] !== undefined ? m[2] : m[3] || "";
        r += css.slice(ult, m.index); ult = re.lastIndex;
        if (!alvo || alvo[0] === "#") { r += m[0]; continue; }
        q = await imagens.de(alvo);
        if (q.erro) { erro(q.erro, alvo.slice(0, 80)); r += "none"; } else r += 'url("' + q.marca + '")';
      }
      return r + css.slice(ult);
    }
    for (i = 0; i < todos.length; i++) {
      x = todos[i];
      [].slice.call(x.attributes).forEach(function (a) { if (/^on/i.test(a.name)) { erro("M06", a.name); x.removeAttribute(a.name); } });
      if (x.getAttribute("style")) x.setAttribute("style", await cssComImagens(x.getAttribute("style")));
      var nome = x.localName, q, h, p;
      if (["video", "audio", "source", "track"].indexOf(nome) >= 0) { erro("M04", "<" + nome + ">"); x.remove(); }
      if (nome === "img") {
        total++;
        if (x.getAttribute("alt") === null) { aviso("A02", total + "ª imagem"); x.setAttribute("alt", ""); }
        h = x.getAttribute("src") || "";
        q = await imagens.de(h);
        ["srcset", "sizes", "loading", "fetchpriority"].forEach(function (a) { x.removeAttribute(a); });
        if (q.erro) { erro(q.erro, h.slice(0, 80) || total + "ª imagem"); x.removeAttribute("src"); continue; }
        x.setAttribute("src", q.marca);
        if (q.w) { x.setAttribute("width", q.w); x.setAttribute("height", q.h); }
        x.setAttribute("decoding", "async");
      } else if (["image", "use", "feImage"].indexOf(nome) >= 0) {
        for (var k = 0; k < 2; k++) {
          var at = ["href", "xlink:href"][k], v = x.getAttribute(at);
          if (v && v[0] !== "#") { q = await imagens.de(v); if (q.erro) { erro(q.erro, v.slice(0, 80)); x.removeAttribute(at); } else x.setAttribute(at, q.marca); }
        }
      } else if ((nome === "a" || nome === "area") && (x.getAttribute("href") !== null || x.getAttribute("xlink:href"))) {
        h = (x.getAttribute("href") || x.getAttribute("xlink:href") || "").trim();
        if (h[0] === "#") continue;
        p = /^([a-z][a-z0-9+.-]*):(?:\/\/([^\/?#]*))?([^?#]*)(\?[^#]*)?(#.*)?$/i.exec(h);
        var esquema = p ? p[1].toLowerCase() : "", casa = p && p[2] ? p[2].split("@").pop().split(":")[0].toLowerCase() : "";
        if (esquema === "mailto") erro("M07", h.slice(7));
        else if ((esquema === "http" || esquema === "https") && D.dominios.indexOf(casa) >= 0) {
          if (p[3].indexOf("/infografico-") === 0) aviso("A08", p[3]);
          x.setAttribute("href", D.base + p[3].replace(/^\/+/, "") + (p[4] || "") + (p[5] || "")); x.removeAttribute("target"); x.removeAttribute("rel");
        } else if (esquema === "http" || esquema === "https") { x.setAttribute("target", "_blank"); x.setAttribute("rel", "noopener noreferrer"); x.setAttribute("aria-describedby", "lm-nova-aba"); }
        else if (esquema !== "tel") { erro("M11", h); x.removeAttribute("href"); }
      }
    }

    var css = estilos.join("\n");
    if (/@import/i.test(css)) erro("M03", "@import nos estilos");
    if (/@font-face/i.test(css)) { aviso("A03", "@font-face"); css = css.replace(/@font-face\s*\{[^}]*\}/gi, ""); }
    css = D.cssBase + isolar(semComentarios(await cssComImagens(css)));
    if (tituloNaBorda(art, css)) aviso("A10");
    var js = codigos.filter(function (c) { return c.trim(); }).join("\n"), m = PROIBIDO.exec(js);
    if (m || js.toLowerCase().indexOf("</script") >= 0) erro("M05", m ? m[0] : "</script");
    if (MONTA.test(js)) aviso("A07", MONTA.exec(js)[0]);
    var conteudo = art.outerHTML;
    m = EMAIL.exec(conteudo + css + js); if (m) erro("M07", m[0]);
    var h1 = art.querySelector("h1"), fina = art.querySelector('[class*="linha-fina"]');
    R.titulo = h1 ? limpo(h1) : ""; R.fina = R.descricao || (fina ? limpo(fina) : "");
    R.imagens = total; R.externos = art.querySelectorAll('a[target="_blank"]').length; R.naoUsadas = Object.keys(locais).filter(function (n) { return !imagens.usadas[n]; });
    R.conteudo = imagens.trocar(conteudo); R.css = imagens.trocarNoCss(css);
    R.semCodigo = !!(js && R.erros.M05); R.js = js && !R.semCodigo ? "(function () {\n" + js + "\n})();" : "";
    return R;
  }
  function limpo(el) { var c = el.cloneNode(true); c.querySelectorAll("br").forEach(function (b) { b.replaceWith(" "); }); return c.textContent.replace(/\s+/g, " ").trim(); }

  function montar(R, secao, titulo, fina) {
    var agora = new Date(), iso = agora.getFullYear() + "-" + ("0" + (agora.getMonth() + 1)).slice(-2) + "-" + ("0" + agora.getDate()).slice(-2);
    var extenso = (agora.getDate() === 1 ? "1º" : agora.getDate()) + " de " + agora.toLocaleDateString("pt-BR", { month: "long" }) + " de " + agora.getFullYear();
    var esc = function (t) { return t.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;"); };
    var v = { TITULO: esc(titulo), FINA: esc(fina), DATA: iso, DATA_EXTENSO: extenso, CONTEUDO: R.conteudo, ESTILO: "<style>" + R.css + "</style>", CODIGO: R.js ? "<script>" + R.js + "<\/script>" : "" };
    return D.molduras[secao].replace(/@@([A-Z_]+)@@/g, function (m, k) { return k in v ? v[k] : m; });
  }
  window.CircuitoPrevia = { preparar: preparar, montar: montar };

  /* ---------- página ---------- */
  var estado = no("pv-estado"), atual = null, vez = 0, largura = window.innerWidth < 700 ? "livre" : "1440x900", quadro = null, endCapa = "";
  function el(tag, classe, texto) { var n = document.createElement(tag); if (classe) n.className = classe; if (texto !== undefined) n.textContent = texto; return n; }
  function mb(n) { return n < 1048576 ? Math.max(1, Math.round(n / 1024)) + " KB" : (n / 1048576).toFixed(1).replace(".", ",") + " MB"; }

  async function receber(lista) {
    var id = ++vez, base = function (a) { return a.nome.split("/").pop(); };
    lista = lista.filter(function (a) { return base(a)[0] !== "."; });
    if (!lista.length) return;
    estado.textContent = "Abrindo os arquivos…";
    var naPasta = function (a) { return a.nome.split("/").slice(-2, -1)[0] === D.pastaImagens; };
    var htmls = lista.filter(function (a) { return /\.html?$/i.test(a.nome); });
    var certos = htmls.filter(function (a) { return base(a).toLowerCase() === D.materia; });
    var capas = lista.filter(function (a) { return !naPasta(a) && D.capas.indexOf(base(a).toLowerCase()) >= 0; });
    var figuras = lista.filter(function (a) { return capas.indexOf(a) < 0 && /\.(jpe?g|png|webp|gif|svg|avif)$/i.test(a.nome); });
    var html = (certos.length ? certos : htmls)[0];
    if (!html) {
      if (atual && capas.length === 1) { atual.capas = capas; await conferirCapa(atual); if (id === vez) mostrar(atual); return; }
      estado.textContent = "Falta o arquivo " + D.materia + ". Escolha os arquivos da matéria juntos."; return;
    }
    var locais = {}; figuras.forEach(function (a) { locais[base(a)] = a.arquivo; });
    var R;
    try { R = await preparar(await ler(html.arquivo), html.arquivo.size, locais); }
    catch (e) { if (id === vez) estado.textContent = "Não foi possível abrir o arquivo. Se ele mudou desde a escolha, escolha de novo."; return; }
    if (id !== vez) return;
    var N = { R: R, html: html, capas: capas, erros: [], avisos: [] };
    if (htmls.length > 1) N.erros.push(["L09", "há mais de um arquivo HTML; aberto: " + base(html), []]);
    else if (!certos.length) N.erros.push(["L09", "o arquivo precisa se chamar " + D.materia, [base(html)]]);
    if (figuras.length && figuras.some(function (a) { return !naPasta(a) && R.naoUsadas && R.naoUsadas.indexOf(base(a)) < 0; })) N.avisos.push(["", "no Drive, as imagens separadas precisam ficar numa pasta chamada " + D.pastaImagens, []]);
    if (R.naoUsadas && R.naoUsadas.length) N.avisos.push(["", "arquivo de imagem que a matéria não usa", R.naoUsadas]);
    await conferirCapa(N);
    if (id !== vez) return;
    atual = N;
    no("pv-titulo").value = R.titulo || ""; no("pv-fina").value = R.fina || "";
    mostrar(N);
  }
  async function conferirCapa(N) {
    N.capaErros = []; N.capaAvisos = []; N.capa = null;
    if (endCapa) { URL.revokeObjectURL(endCapa); endCapa = ""; }
    if (N.capas.length !== 1) { N.capaErros.push(["L10", (N.capas.length ? "há mais de uma capinha" : "falta a capinha, capa.jpg em 1.920 × 1.080") + (D.prova && !N.capas.length ? " (no endereço de testes ainda é aceita sem)" : ""), []]); return; }
    var a = N.capas[0].arquivo, u = URL.createObjectURL(a.slice(0, a.size, tipo(a.name)));
    try {
      var m = await medir(u);
      endCapa = u; N.capa = { w: m[0], h: m[1], peso: a.size };
      if (m[0] < 1200) N.capaErros.push(["M14", D.erros.M14, [m[0] + " × " + m[1]]]);
      else if (Math.abs(m[0] / m[1] - 16 / 9) > 0.02) N.capaAvisos.push(["A04", D.avisos.A04, [m[0] + " × " + m[1]]]);
    } catch (e) { URL.revokeObjectURL(u); N.capaErros.push(["M14", D.erros.M14, []]); }
  }
  function bloco(titulo, classe, itens) {
    var s = el("div", "pv-lista " + classe); s.appendChild(el("h3", "", titulo));
    var u = el("ul"); itens.forEach(function (i) {
      var l = el("li"); if (i[0]) { l.appendChild(el("code", "", i[0])); l.appendChild(document.createTextNode(" ")); } l.appendChild(document.createTextNode(i[1]));
      var d = (i[2] || []).filter(function (x, n, t) { return x && t.indexOf(x) === n; });
      if (d.length) l.appendChild(el("small", "", d.slice(0, 4).join(" · ") + (d.length > 4 ? " · e mais " + (d.length - 4) : "")));
      u.appendChild(l);
    });
    s.appendChild(u); return s;
  }
  function mostrar(N) {
    var R = N.R, de = function (o, t) { return Object.keys(o).sort().map(function (c) { return [c, t[c], o[c]]; }); };
    var erros = N.erros.concat(de(R.erros, D.erros), N.capaErros), avisos = de(R.avisos, D.avisos).concat(N.capaAvisos, N.avisos), v = no("pv-veredito");
    v.className = "pv-veredito " + (erros.length ? "nao" : "sim");
    v.textContent = erros.length ? (erros.length === 1 ? "1 item impede a publicação" : erros.length + " itens impedem a publicação")
      : avisos.length ? "Pode ser publicada, com " + (avisos.length === 1 ? "1 aviso" : avisos.length + " avisos") : "Pode ser publicada";
    var l = no("pv-listas"); l.textContent = "";
    if (erros.length) l.appendChild(bloco("Impedem a publicação", "erro", erros));
    if (avisos.length) l.appendChild(bloco("Avisos", "aviso", avisos));
    var fatos = [["", "matéria: " + mb(N.html.arquivo.size) + " (limite de " + mb(D.pesoMaximo) + ")"]];
    if (R.conteudo) fatos.push(["", "imagens na matéria: " + R.imagens], ["", "links para fora do Circuito: " + R.externos]);
    if (N.capa) fatos.push(["", "capinha: " + N.capa.w + " × " + N.capa.h + ", " + mb(N.capa.peso)]);
    if (R.semCodigo) fatos.push(["", "o código da matéria não foi executado nesta prévia, por causa do item M05"]);
    l.appendChild(bloco("Arquivos", "", fatos));
    N.fatos = l.lastChild.lastChild;
    no("pv-resultado").hidden = false;
    no("pv-pagina").hidden = !R.conteudo;
    estado.textContent = "Conferência pronta. " + v.textContent + ".";
    chamada(); if (R.conteudo) pagina();
  }
  function chamada() {
    var c = no("pv-chamadas"), N = atual; c.textContent = "";
    function imagem() { if (!N.capa) return el("span", "pv-sem", "Sem capinha"); var i = el("img"); i.src = endCapa; i.alt = ""; return i; }
    var f = el("figure"), a = el("div", "lm-cartao"); f.appendChild(el("figcaption", "", "Nas páginas do Circuito"));
    a.appendChild(imagem()); a.appendChild(el("span", "lm-secao", no("pv-secao").value)); a.appendChild(el("b", "", no("pv-titulo").value)); a.appendChild(el("span", "lm-fina", no("pv-fina").value));
    f.appendChild(a); c.appendChild(f);
    f = el("figure"); f.appendChild(el("figcaption", "", "Ao compartilhar o link")); a = el("div", "pv-social"); a.appendChild(imagem());
    a.appendChild(el("b", "", no("pv-titulo").value)); a.appendChild(el("span", "", no("pv-fina").value)); f.appendChild(a); c.appendChild(f);
  }
  function pagina() {
    var p = no("pv-palco"); p.textContent = ""; no("pv-link").textContent = "";
    quadro = el("iframe"); quadro.setAttribute("sandbox", "allow-scripts"); quadro.setAttribute("referrerpolicy", "no-referrer"); quadro.title = "Prévia da página da matéria"; quadro.src = D.quadro;
    p.appendChild(quadro); ajustar();
  }
  window.addEventListener("message", function (e) {
    if (!quadro || e.source !== quadro.contentWindow || !e.data || !atual) return;
    var t = String(e.data.texto || "");
    if (e.data.tipo === "quadro" && !quadro.enviado) {
      quadro.enviado = true;
      quadro.contentWindow.postMessage({ tipo: "materia", html: montar(atual.R, no("pv-secao").value, no("pv-titulo").value, no("pv-fina").value) }, "*");
    } else if (e.data.tipo === "pronta") quadro.setAttribute("data-pronta", "");
    else if (e.data.tipo === "link") no("pv-link").textContent = "Link: " + t;
    else if ((e.data.tipo === "erro" || e.data.tipo === "bloqueio") && atual.fatos && atual.fatos.children.length < 12) {
      t = (e.data.tipo === "erro" ? "erro no código da matéria: " : "conexão bloqueada: ") + t;
      if (![].some.call(atual.fatos.children, function (l) { return l.textContent === t; })) atual.fatos.appendChild(el("li", "pv-alerta", t));
    }
  });
  function ajustar() {
    if (!quadro) return;
    var cheia = no("pv-cheia").classList.contains("aberta"), p = no("pv-palco"), W = p.clientWidth, H = cheia ? p.clientHeight : Math.round(window.innerHeight * .82);
    var m = largura === "livre" ? [W, 1e5] : largura.split("x").map(Number), s = Math.min(1, W / m[0]), h = Math.min(m[1], Math.round(H / s));
    quadro.style.width = m[0] + "px"; quadro.style.height = h + "px"; quadro.style.transform = s < 1 ? "scale(" + s + ")" : "";
    quadro.style.marginLeft = Math.max(0, (W - m[0] * s) / 2) + "px"; if (!cheia) p.style.height = Math.round(h * s) + "px"; else p.style.height = "";
    no("pv-medida").textContent = m[0] + " px" + (s < 1 ? ", reduzida a " + Math.round(s * 100) + "%" : "");
    document.querySelectorAll("[data-largura]").forEach(function (b) { b.setAttribute("aria-pressed", String(b.getAttribute("data-largura") === largura)); });
  }
  document.querySelectorAll("[data-largura]").forEach(function (b) { b.addEventListener("click", function () { largura = b.getAttribute("data-largura"); ajustar(); }); });
  function expandir(sim) {
    no("pv-cheia").classList.toggle("aberta", sim); document.documentElement.classList.toggle("pv-travada", sim);
    no("pv-expandir").setAttribute("aria-pressed", String(sim)); no("pv-expandir").textContent = sim ? "Fechar tela cheia" : "Tela cheia"; ajustar();
  }
  no("pv-expandir").addEventListener("click", function () { expandir(!no("pv-cheia").classList.contains("aberta")); });
  document.addEventListener("keydown", function (e) { if (e.key === "Escape" && no("pv-cheia").classList.contains("aberta")) expandir(false); });
  window.addEventListener("resize", ajustar);
  ["pv-secao", "pv-titulo", "pv-fina"].forEach(function (i) {
    no(i).addEventListener("input", function () { if (atual) chamada(); });
    no(i).addEventListener("change", function () { if (atual && atual.R.conteudo) pagina(); });
  });

  no("pv-arquivos").addEventListener("change", function (e) {
    receber([].map.call(e.target.files, function (a) { return { nome: a.webkitRelativePath || a.name, arquivo: a }; })); e.target.value = "";
  });
  function percorrer(item, caminho) {
    return new Promise(function (ok) {
      if (item.isFile) return item.file(function (a) { ok([{ nome: caminho + a.name, arquivo: a }]); }, function () { ok([]); });
      var leitor = item.createReader(), tudo = [];
      (function mais() {
        leitor.readEntries(function (l) {
          if (!l.length) return Promise.all(tudo.map(function (x) { return percorrer(x, caminho + item.name + "/"); })).then(function (r) { ok([].concat.apply([], r)); });
          tudo = tudo.concat([].slice.call(l)); mais();
        }, function () { ok([]); });
      })();
    });
  }
  var area = no("pv-entrada");
  /* A página inteira aceita o arquivo solto; sem isso, o navegador sairia da prévia para abrir o arquivo. */
  document.addEventListener("dragover", function (e) { e.preventDefault(); area.classList.add("sobre"); });
  document.addEventListener("dragleave", function (e) { if (!e.relatedTarget) area.classList.remove("sobre"); });
  document.addEventListener("drop", function (e) {
    e.preventDefault(); area.classList.remove("sobre");
    var itens = [].map.call(e.dataTransfer.items || [], function (i) { return i.webkitGetAsEntry && i.webkitGetAsEntry(); }).filter(Boolean);
    if (!itens.length) return receber([].map.call(e.dataTransfer.files, function (a) { return { nome: a.name, arquivo: a }; }));
    Promise.all(itens.map(function (i) { return percorrer(i, ""); })).then(function (r) { receber([].concat.apply([], r)); });
  });
})();
