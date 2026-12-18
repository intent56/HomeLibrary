(function () {
  "use strict";

  document.addEventListener("DOMContentLoaded", function () {
    // ---------- beforeunload: подтверждение выхода без сохранения ----------
    var form = document.querySelector("form");
    if (form) {
      var formChanged = false;

      form.querySelectorAll("input, textarea, select").forEach(function (el) {
        el.addEventListener("change", function () {
          formChanged = true;
        });
      });

      window.addEventListener("beforeunload", function (e) {
        if (formChanged) {
          e.preventDefault();
          e.returnValue =
            "Вы не сохранили изменения. Вы уверены, что хотите покинуть страницу?";
        }
      });

      form.addEventListener("submit", function () {
        formChanged = false;
      });
    }

    // ---------- Сохранение/восстановление активной вкладки ----------
    // На <ul class="nav nav-tabs" id="xxxTabs" data-tabs-id="xxxTabs">
    document
      .querySelectorAll("ul.nav-tabs[data-tabs-id]")
      .forEach(function (ul) {
        var tabsId = ul.dataset.tabsId;
        var storageKey = "editTab_" + tabsId;
        var tabs = ul.querySelectorAll('button[data-bs-toggle="tab"]');

        tabs.forEach(function (tab) {
          tab.addEventListener("shown.bs.tab", function (e) {
            localStorage.setItem(storageKey, e.target.id);
          });
        });

        var activeTab = localStorage.getItem(storageKey);
        if (activeTab) {
          var el = document.getElementById(activeTab);
          if (el) {
            new bootstrap.Tab(el).show();
          }
        }
      });

    // ---------- Умная кнопка "Назад" (только для data-smart-back="true") ----------
    var backButton = document.querySelector('[data-smart-back="true"]');
    if (backButton) {
      if (
        document.referrer &&
        document.referrer.includes(window.location.hostname)
      ) {
        backButton.href = document.referrer;
      }
      var urlParams = new URLSearchParams(window.location.search);
      var next = urlParams.get("next");
      if (next) {
        backButton.href = next;
      }
    }
  });
})();
