/* Pixel titles: the same hand-drawn 5x7 font as the GitHub profile.
   Any element with [data-pixel] keeps its text for screen readers and search,
   and shows it as crisp pixel art. Without JavaScript the plain text shows. */
(function () {
  var RAW = {"A":".###.|#...#|#...#|#####|#...#|#...#|#...#","B":"####.|#...#|#...#|####.|#...#|#...#|####.","C":".###.|#...#|#....|#....|#....|#...#|.###.","D":"####.|#...#|#...#|#...#|#...#|#...#|####.","E":"#####|#....|#....|####.|#....|#....|#####","F":"#####|#....|#....|####.|#....|#....|#....","G":".###.|#...#|#....|#.###|#...#|#...#|.####","H":"#...#|#...#|#...#|#####|#...#|#...#|#...#","I":".###.|..#..|..#..|..#..|..#..|..#..|.###.","J":"..###|...#.|...#.|...#.|...#.|#..#.|.##..","K":"#...#|#..#.|#.#..|##...|#.#..|#..#.|#...#","L":"#....|#....|#....|#....|#....|#....|#####","M":"#...#|##.##|#.#.#|#.#.#|#...#|#...#|#...#","N":"#...#|#...#|##..#|#.#.#|#..##|#...#|#...#","O":".###.|#...#|#...#|#...#|#...#|#...#|.###.","P":"####.|#...#|#...#|####.|#....|#....|#....","Q":".###.|#...#|#...#|#...#|#.#.#|#..#.|.##.#","R":"####.|#...#|#...#|####.|#.#..|#..#.|#...#","S":".####|#....|#....|.###.|....#|....#|####.","T":"#####|..#..|..#..|..#..|..#..|..#..|..#..","U":"#...#|#...#|#...#|#...#|#...#|#...#|.###.","V":"#...#|#...#|#...#|#...#|#...#|.#.#.|..#..","W":"#...#|#...#|#...#|#.#.#|#.#.#|#.#.#|.#.#.","X":"#...#|#...#|.#.#.|..#..|.#.#.|#...#|#...#","Y":"#...#|#...#|.#.#.|..#..|..#..|..#..|..#..","Z":"#####|....#|...#.|..#..|.#...|#....|#####","0":".###.|#...#|#..##|#.#.#|##..#|#...#|.###.","1":"..#..|.##..|..#..|..#..|..#..|..#..|.###.","2":".###.|#...#|....#|...#.|..#..|.#...|#####","3":"####.|....#|....#|.###.|....#|....#|####.","4":"...#.|..##.|.#.#.|#..#.|#####|...#.|...#.","5":"#####|#....|####.|....#|....#|#...#|.###.","6":"..##.|.#...|#....|####.|#...#|#...#|.###.","7":"#####|....#|...#.|..#..|.#...|.#...|.#...","8":".###.|#...#|#...#|.###.|#...#|#...#|.###.","9":".###.|#...#|#...#|.####|....#|...#.|.##..","!":"#|#|#|#|#|.|#","'":"#|#|.|.|.|.|.",",":"..|..|..|..|..|.#|#.",".":"#|","-":"....|....|....|####|....|....|....",":":".|#|.|.|.|#|.","/":"....#|....#|...#.|..#..|.#...|#....|#....",">":"#...|.#..|..#.|...#|..#.|.#..|#...","<":"...#|..#.|.#..|#...|.#..|..#.|...#","?":".###.|#...#|....#|...#.|..#..|.....|..#..","+":".....|..#..|..#..|#####|..#..|..#..|.....","*":".....|.#.#.|#####|#####|.###.|..#..|.....","#":".#.#.|.#.#.|#####|.#.#.|#####|.#.#.|.#.#.","&":".##..|#..#.|#.#..|.#...|#.#.#|#..#.|.##.#","(":".#|#.|#.|#.|#.|#.|.#",")":"#.|.#|.#|.#|.#|.#|#."};
  var SPACE = 3, GAP = 1;

  function parse(raw) {
    var rows = raw === "#|" ? [".", ".", ".", ".", ".", ".", "#"] : raw.split("|");
    var w = 0;
    rows.forEach(function (r) { w = Math.max(w, r.length); });
    while (rows.length < 7) rows.push("");
    return { w: w, rows: rows.map(function (r) { while (r.length < w) r += "."; return r; }) };
  }
  var G = {};
  Object.keys(RAW).forEach(function (k) { G[k] = parse(RAW[k]); });

  function path(text, ox, oy) {
    var d = "", x = ox;
    text.toUpperCase().split("").forEach(function (ch) {
      if (ch === " ") { x += SPACE + GAP; return; }
      var g = G[ch] || G["?"];
      g.rows.forEach(function (row, ry) {
        var run = -1;
        (row + ".").split("").forEach(function (c, rx) {
          if (c === "#" && run < 0) run = rx;
          else if (c !== "#" && run >= 0) {
            d += "M" + (x + run) + " " + (oy + ry) + "h" + (rx - run) + "v1h-" + (rx - run) + "z";
            run = -1;
          }
        });
      });
      x += g.w + GAP;
    });
    return { d: d, w: x - ox - GAP };
  }

  function draw(el) {
    var text = el.textContent.replace(/\s+/g, " ").trim();
    if (!text) return;
    var p = path(text, 0, 0), s = path(text, 1, 1);
    var ns = "http://www.w3.org/2000/svg";
    var svg = document.createElementNS(ns, "svg");
    svg.setAttribute("viewBox", "0 0 " + (p.w + 1) + " 8");
    svg.setAttribute("aria-hidden", "true");
    svg.setAttribute("focusable", "false");
    svg.setAttribute("class", "pixel-svg");
    svg.style.width = ((p.w + 1) / 8) + "em";
    if (el.hasAttribute("data-shadow")) {
      var sh = document.createElementNS(ns, "path");
      sh.setAttribute("d", s.d);
      sh.setAttribute("class", "pixel-shadow");
      svg.appendChild(sh);
    }
    var fg = document.createElementNS(ns, "path");
    fg.setAttribute("d", p.d);
    fg.setAttribute("fill", "currentColor");
    svg.appendChild(fg);
    var label = document.createElement("span");
    label.className = "sr-only";
    label.textContent = text;
    el.textContent = "";
    el.appendChild(label);
    el.appendChild(svg);
    el.classList.add("is-pixel");
  }

  document.querySelectorAll("[data-pixel]").forEach(draw);
})();
