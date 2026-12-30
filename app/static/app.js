(function () {
  var root = document.documentElement;
  var toggle = document.getElementById("theme-toggle");
  if (toggle) {
    toggle.addEventListener("click", function () {
      var next = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
      root.setAttribute("data-theme", next);
      try {
        localStorage.setItem("dsaq-theme", next);
      } catch (e) {}
      toggle.setAttribute("aria-pressed", next === "dark" ? "true" : "false");
    });
    toggle.setAttribute("aria-pressed", root.getAttribute("data-theme") === "dark" ? "true" : "false");
  }

  // Smooth progress meter fill on load
  var fills = document.querySelectorAll(".progress-fill[data-target]");
  if (fills.length > 0) {
    requestAnimationFrame(function () {
      fills.forEach(function (el) {
        el.style.width = el.getAttribute("data-target") + "%";
      });
    });
  }

  // Interactive activity heatmap live readout
  var readout = document.getElementById("heatmap-readout");
  var cells = document.querySelectorAll(".heatmap-grid .hm-cell");
  if (readout && cells.length > 0) {
    var defaultText = readout.getAttribute("data-default") || readout.textContent;
    cells.forEach(function (cell) {
      var show = function () {
        readout.textContent = cell.getAttribute("data-summary") || defaultText;
      };
      var reset = function () {
        readout.textContent = defaultText;
      };
      cell.addEventListener("mouseenter", show);
      cell.addEventListener("focus", show);
      cell.addEventListener("mouseleave", reset);
      cell.addEventListener("blur", reset);
    });
  }

  // Interactive Skill Tree node inspector
  var inspector = document.getElementById("topic-inspector");
  var topicCards = document.querySelectorAll(".topic-card[data-topic]");
  if (inspector && topicCards.length > 0) {
    var inspTitle = document.getElementById("inspector-title");
    var inspNext = document.getElementById("inspector-next");
    var inspMeta = document.getElementById("inspector-meta");
    var selectCard = function (card) {
      topicCards.forEach(function (c) { c.classList.remove("is-selected"); });
      card.classList.add("is-selected");
      inspector.hidden = false;
      inspTitle.textContent = card.getAttribute("data-topic") + " · " + card.getAttribute("data-state");
      inspNext.textContent = card.getAttribute("data-next") || "";
      inspMeta.textContent = card.getAttribute("data-meta") || "";
    };
    topicCards.forEach(function (card) {
      card.addEventListener("click", function () { selectCard(card); });
      card.addEventListener("keydown", function (e) {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          selectCard(card);
        }
      });
    });
  }
})();
