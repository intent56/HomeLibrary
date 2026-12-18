(function () {
  "use strict";

  document.addEventListener("DOMContentLoaded", function () {
    // Сохранение/восстановление активной вкладки.
    // На <ul class="nav nav-tabs" id="xxxTabs" data-tabs-id="xxxTabs">
    document
      .querySelectorAll("ul.nav-tabs[data-tabs-id]")
      .forEach(function (ul) {
        var tabsId = ul.dataset.tabsId;
        var storageKey = "activeTab_" + tabsId;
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
  });
})();
