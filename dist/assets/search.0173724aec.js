/* Site search: progressive enhancement only. Every page, table and link is
   plain HTML; this script just adds a search box that looks up students,
   schools and olympiads in a small JSON index. It never changes the URL. */
(function () {
  "use strict";

  var mount = document.getElementById("site-search");
  if (!mount || !window.fetch || !mount.getAttribute("data-index")) {
    return;
  }

  var MAX_RESULTS = 20;
  var TYPE_ORDER = { Olympiad: 0, Results: 1, Student: 2, School: 3, Leaderboard: 4 };
  var entries = null;
  var loading = null;
  var list = null;
  var active = -1;

  var label = document.createElement("label");
  label.appendChild(document.createTextNode("Search"));
  var input = document.createElement("input");
  input.type = "search";
  input.autocomplete = "off";
  input.spellcheck = false;
  input.placeholder = "Student, school or olympiad";
  input.setAttribute("aria-label", "Search students, schools and olympiads");
  label.appendChild(input);
  mount.appendChild(label);

  function fold(text) {
    var s = String(text).toLowerCase();
    if (s.normalize) {
      s = s.normalize("NFKD").replace(/[̀-ͯ]/g, "");
    }
    return s.replace(/[’'`]/g, "").replace(/[\s!-\/:-@\[-\^_{-~–—]+/g, " ").trim();
  }

  function load() {
    if (!loading) {
      loading = fetch(mount.getAttribute("data-index"))
        .then(function (response) { return response.json(); })
        .then(function (data) {
          entries = data.map(function (row) {
            return { name: row[0], url: row[1], type: row[2], detail: row[3],
                     key: fold(row[0] + " " + row[4]), nameKey: fold(row[0]) };
          });
        })
        .catch(function () { loading = null; });
    }
    return loading;
  }

  function closeList() {
    if (list) {
      list.parentNode.removeChild(list);
      list = null;
    }
    active = -1;
  }

  function render() {
    var query = fold(input.value);
    closeList();
    if (!query || !entries) {
      return;
    }
    var terms = query.split(" ");
    var hits = entries.filter(function (entry) {
      return terms.every(function (term) { return entry.key.indexOf(term) !== -1; });
    });
    hits.sort(function (a, b) {
      var pa = a.nameKey.indexOf(query) === 0 ? 0 : 1;
      var pb = b.nameKey.indexOf(query) === 0 ? 0 : 1;
      return pa - pb || TYPE_ORDER[a.type] - TYPE_ORDER[b.type] || (a.name < b.name ? -1 : a.name > b.name ? 1 : 0);
    });
    list = document.createElement("ul");
    list.className = "search-results";
    if (!hits.length) {
      var none = document.createElement("li");
      var text = document.createElement("span");
      text.className = "search-empty";
      text.textContent = "No matches";
      none.appendChild(text);
      list.appendChild(none);
    }
    hits.slice(0, MAX_RESULTS).forEach(function (entry) {
      var item = document.createElement("li");
      var link = document.createElement("a");
      link.href = entry.url;
      var type = document.createElement("span");
      type.className = "search-type";
      type.textContent = entry.type;
      link.appendChild(type);
      link.appendChild(document.createTextNode(entry.name));
      if (entry.detail) {
        var detail = document.createElement("span");
        detail.className = "search-detail";
        detail.textContent = entry.detail;
        link.appendChild(detail);
      }
      item.appendChild(link);
      list.appendChild(item);
    });
    mount.appendChild(list);
  }

  function move(step) {
    if (!list) {
      return;
    }
    var links = list.querySelectorAll("a");
    if (!links.length) {
      return;
    }
    if (active >= 0) {
      links[active].className = "";
    }
    active = (active + step + links.length) % links.length;
    links[active].className = "is-active";
    links[active].scrollIntoView({ block: "nearest" });
  }

  input.addEventListener("focus", load);
  input.addEventListener("input", function () {
    load().then(render);
  });
  input.addEventListener("keydown", function (event) {
    if (event.key === "ArrowDown") {
      event.preventDefault();
      move(1);
    } else if (event.key === "ArrowUp") {
      event.preventDefault();
      move(-1);
    } else if (event.key === "Enter" && list) {
      var links = list.querySelectorAll("a");
      if (links.length) {
        event.preventDefault();
        window.location.href = links[Math.max(active, 0)].href;
      }
    } else if (event.key === "Escape") {
      input.value = "";
      closeList();
    }
  });
  document.addEventListener("click", function (event) {
    if (!mount.contains(event.target)) {
      closeList();
    }
  });
}());
