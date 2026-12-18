(function () {
  "use strict";

  // ---------- Утилиты ----------
  function escapeHtml(s) {
    return String(s).replace(/[&<>"']/g, function (c) {
      return {
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;",
      }[c];
    });
  }

  function getTotalFromGrid(gridSelector) {
    var paginationEl = document.querySelector(
      gridSelector + " .pagination-container",
    );
    if (paginationEl && paginationEl.dataset.total) {
      var n = parseInt(paginationEl.dataset.total, 10);
      if (!isNaN(n)) return n;
    }
    // Fallback 1: карточки (author/publisher/genre/interpreter/cover)
    var cards = document.querySelectorAll(gridSelector + " .card.h-100").length;
    if (cards > 0) return cards;
    // Fallback 2: строки таблицы (format/aggregator/source/book)
    return document.querySelectorAll(gridSelector + " tbody tr:not(.empty-row)")
      .length;
  }

  function updateResultCount(gridSelector) {
    var el = document.getElementById("resultCount");
    if (!el) return;
    el.textContent = "Найдено: " + getTotalFromGrid(gridSelector);
  }

  // ---------- Сброс поиска ----------
  window.resetSearch = function () {
    // Очищаем все поля поиска внутри .search-fields-container
    document
      .querySelectorAll(".search-fields-container input[name]")
      .forEach(function (input) {
        if (input.type !== "hidden") input.value = "";
      });
    var grid = document.querySelector(
      '[id$="GridContainer"], [id$="TableContainer"]',
    );
    if (!grid) return;
    var listUrl = grid.dataset.listUrl;
    if (!listUrl) return;
    htmx.ajax("GET", listUrl, {
      target: "#" + grid.id,
      values: { page: 1 },
    });
  };

  // ---------- Восстановление search из URL ----------
  document.addEventListener("DOMContentLoaded", function () {
    var params = new URLSearchParams(window.location.search);
    var input = document.getElementById("searchInput");
    if (input) {
      var search = params.get("search");
      if (search) input.value = search;
    }
    // Для книг — 4 поля
    var fields = [
      { id: "searchInput", key: "search" },
      { id: "authorSearchInput", key: "author_search" },
      { id: "interpreterSearchInput", key: "interpreter_search" },
      { id: "genreSearchInput", key: "genre_search" },
    ];
    fields.forEach(function (f) {
      var el = document.getElementById(f.id);
      if (el) {
        var v = params.get(f.key);
        if (v) el.value = v;
      }
    });
  });

  // ---------- Обновление счётчика после HTMX-свопа ----------
  document.body.addEventListener("htmx:afterSwap", function (evt) {
    var target = evt.detail.target;
    if (!target) return;
    var grid = target.closest('[id$="GridContainer"], [id$="TableContainer"]');
    if (!grid) return;
    updateResultCount("#" + grid.id);
    updateFilterLabels();
  });

  // ---------- Метки активных фильтров ----------
  function updateFilterLabels() {
    var params = new URLSearchParams(window.location.search);
    var container = document.getElementById("resultCount")?.parentElement;
    if (!container) return;

    // Удаляем старые метки
    container.querySelectorAll(".filter-label").forEach(function (el) {
      el.remove();
    });

    var fields = [
      {
        key: "search",
        icon: "bi-book",
        label: "По названию",
        elId: "searchInput",
      },
      {
        key: "author_search",
        icon: "bi-person",
        label: "По автору",
        elId: "authorSearchInput",
      },
      {
        key: "interpreter_search",
        icon: "bi-translate",
        label: "По переводчику",
        elId: "interpreterSearchInput",
      },
      {
        key: "genre_search",
        icon: "bi-tag",
        label: "По жанру",
        elId: "genreSearchInput",
      },
    ];

    fields.forEach(function (f) {
      var el = document.getElementById(f.elId);
      if (!el) return; // поле не на этой странице
      var value = params.get(f.key) || el.value || "";
      if (!value) return;
      var span = document.createElement("span");
      span.className = "text-white-50 small ms-3 filter-label";
      span.innerHTML =
        '<i class="bi ' +
        f.icon +
        '"></i> ' +
        f.label +
        ': "' +
        escapeHtml(value) +
        '"';
      container.appendChild(span);
    });
  }

  // ---------- Enter в полях поиска ----------
  document.addEventListener("keydown", function (e) {
    if (e.key !== "Enter") return;
    var el = document.activeElement;
    if (!el || el.tagName !== "INPUT") return;
    if (!el.closest(".search-fields-container")) return;
    e.preventDefault();
    htmx.trigger(el, "keyup");
  });

  // ---------- Делегирование удаления (общая модалка) ----------
  document.addEventListener("DOMContentLoaded", function () {
    var modalEl = document.getElementById("deleteEntityModal");
    if (!modalEl) return;

    var modal = new bootstrap.Modal(modalEl);
    var form = document.getElementById("deleteEntityForm");
    var submitBtn = document.getElementById("deleteEntitySubmit");
    var blockedBtn = document.getElementById("deleteEntityBlocked");
    var messageEl = document.getElementById("deleteEntityModalMessage");
    var warningBlock = document.getElementById("deleteEntityWarning");
    var warningText = document.getElementById("deleteEntityWarningText");
    var pageInput = document.getElementById("deleteEntityPage");

    document.body.addEventListener("click", function (e) {
      var btn = e.target.closest(".btn-delete-entity");
      if (!btn) return;
      e.preventDefault();

      var entityName = btn.dataset.entityName || "";
      var entityType = btn.dataset.entityType || "запись";
      var relatedCount = parseInt(btn.dataset.relatedCount, 10) || 0;
      var deleteUrl = btn.dataset.deleteUrl || "";
      var deletable = btn.dataset.deletable !== "false";

      if (!deleteUrl && deletable) return;

      // Добавляем текущие query-параметры к URL (page, search, author_search, ...)
      // чтобы delete_* (читающий request.args) вернул на ту же страницу с фильтрами
      var actionUrl = deleteUrl;
      if (deleteUrl && window.location.search) {
        actionUrl = deleteUrl + window.location.search;
      }
      form.action = actionUrl;

      messageEl.innerHTML =
        "Вы уверены, что хотите удалить " +
        escapeHtml(entityType) +
        ' <strong>"' +
        escapeHtml(entityName) +
        '"</strong>?';

      if (relatedCount > 0) {
        warningText.textContent =
          entityType.charAt(0).toUpperCase() +
          entityType.slice(1) +
          " привязан к " +
          relatedCount +
          " книг(е/ам)." +
          (deletable
            ? " Удаление может нарушить связи!"
            : " Удаление невозможно!");
        warningBlock.style.display = "block";
      } else {
        warningBlock.style.display = "none";
      }

      if (deletable) {
        submitBtn.style.display = "";
        blockedBtn.style.display = "none";
      } else {
        submitBtn.style.display = "none";
        blockedBtn.style.display = "";
      }

      // page из пагинации (если есть)
      var paginationEl = document.querySelector(
        '[id$="GridContainer"] .pagination-container, [id$="TableContainer"] .pagination-container',
      );
      var page =
        paginationEl && paginationEl.dataset.page
          ? paginationEl.dataset.page
          : "1";
      if (pageInput) pageInput.value = page;

      modal.show();
    });
  });
})();
