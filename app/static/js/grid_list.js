(function () {
  "use strict";

  // ---------- Утилиты ----------
  function getTotalFromGrid(gridSelector) {
    var paginationEl = document.querySelector(
      gridSelector + " .pagination-container",
    );
    if (paginationEl && paginationEl.dataset.total) {
      var n = parseInt(paginationEl.dataset.total, 10);
      if (!isNaN(n)) return n;
    }
    // Fallback: считаем карточки в сетке
    return document.querySelectorAll(gridSelector + " .card.h-100").length;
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
    var grid = document.querySelector('[id$="GridContainer"]');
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
    var grid = target.closest('[id$="GridContainer"]');
    if (!grid) return;
    updateResultCount("#" + grid.id);
  });

  // ---------- Делегирование удаления (общая модалка) ----------
  document.addEventListener("DOMContentLoaded", function () {
    var modalEl = document.getElementById("deleteEntityModal");
    if (!modalEl) return;

    var modal = new bootstrap.Modal(modalEl);
    var form = document.getElementById("deleteEntityForm");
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

      if (!deleteUrl) return;

      form.action = deleteUrl;
      messageEl.innerHTML =
        "Вы уверены, что хотите удалить " +
        entityType +
        ' <strong>"' +
        entityName +
        '"</strong>?';

      if (relatedCount > 0) {
        warningText.textContent =
          entityType.charAt(0).toUpperCase() +
          entityType.slice(1) +
          " привязан к " +
          relatedCount +
          " книг(е/ам). Удаление может нарушить связи!";
        warningBlock.style.display = "block";
      } else {
        warningBlock.style.display = "none";
      }

      // page из пагинации (если есть)
      var paginationEl = document.querySelector(
        '[id$="GridContainer"] .pagination-container',
      );
      var page =
        paginationEl && paginationEl.dataset.page
          ? paginationEl.dataset.page
          : paginationEl
            ? "1"
            : "1";
      if (pageInput) pageInput.value = page;

      modal.show();
    });
  });
})();
