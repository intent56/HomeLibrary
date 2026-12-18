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
    // Fallback 2: строки таблицы (format_table и подобные)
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
    var input = document.getElementById("searchInput");
    if (input) input.value = "";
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
    var input = document.getElementById("searchInput");
    if (!input) return;
    var params = new URLSearchParams(window.location.search);
    var search = params.get("search");
    if (search) input.value = search;
  });

  // ---------- Обновление счётчика после HTMX-свопа ----------
  document.body.addEventListener("htmx:afterSwap", function (evt) {
    var target = evt.detail.target;
    if (!target) return;
    var grid = target.closest('[id$="GridContainer"], [id$="TableContainer"]');
    if (!grid) return;
    updateResultCount("#" + grid.id);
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

    // Делегирование клика по кнопкам удаления
    document.body.addEventListener("click", function (e) {
      var btn = e.target.closest(".btn-delete-entity");
      if (!btn) return;
      e.preventDefault();

      var entityId = btn.dataset.entityId;
      var entityName = btn.dataset.entityName || "";
      var entityType = btn.dataset.entityType || "запись";
      var relatedCount = parseInt(btn.dataset.relatedCount, 10) || 0;
      var deleteUrl = btn.dataset.deleteUrl || "";
      // data-deletable="false" — блокировать удаление (например, используется в книгах)
      var deletable = btn.dataset.deletable !== "false";

      if (!deleteUrl && deletable) return;

      form.action = deleteUrl;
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

      // Показываем либо кнопку "Удалить", либо "Используется в книгах"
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
