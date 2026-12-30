(function () {
  "use strict";

  document.addEventListener("DOMContentLoaded", function () {
    var cfgEl = document.getElementById("selectEntityConfig");
    if (!cfgEl) return;

    var entity = cfgEl.dataset.entity; // 'author', 'interpreter', ...
    var addUrl = cfgEl.dataset.addUrl;
    var removeUrl = cfgEl.dataset.removeUrl; // с /0 в конце — заменим на реальный id
    var idParam = cfgEl.dataset.idParam; // 'author_id', ...
    var csrf = cfgEl.dataset.csrf;
    var bookDetailUrl = cfgEl.dataset.bookDetailUrl;

    var pendingChanges = {
      added: JSON.parse(cfgEl.dataset.pendingAdded || "[]"),
      removed: JSON.parse(cfgEl.dataset.pendingRemoved || "[]"),
    };
    var isSubmitting = false;

    var addClass = ".add-" + entity + "-btn";
    var removeClass = ".remove-" + entity + "-btn";

    function hasRealChanges() {
      return (
        pendingChanges.added.length > 0 || pendingChanges.removed.length > 0
      );
    }

    // ---------- Добавление ----------
    function addEntity(entityId) {
      var button = document.querySelector(
        addClass + "[data-" + entity + '-id="' + entityId + '"]',
      );
      if (button) {
        if (button.disabled) return;
        button.disabled = true;
        button.innerHTML =
          '<span class="spinner-border spinner-border-sm" role="status"></span>';
      }

      fetch(addUrl, {
        method: "POST",
        headers: {
          "Content-Type": "application/x-www-form-urlencoded",
          "X-Requested-With": "XMLHttpRequest",
        },
        body:
          idParam + "=" + entityId + "&csrf_token=" + encodeURIComponent(csrf),
      })
        .then(function (response) {
          return response.json();
        })
        .then(function (data) {
          if (data.success) {
            pendingChanges.removed = pendingChanges.removed.filter(
              function (id) {
                return id !== entityId;
              },
            );
            if (pendingChanges.added.indexOf(entityId) === -1) {
              pendingChanges.added.push(entityId);
            }
            updateUI();
            location.reload();
          } else if (data.warning) {
            alert(data.warning);
          } else {
            alert("Ошибка при добавлении");
          }
        })
        .catch(function (error) {
          console.error("Error:", error);
          alert("Ошибка при добавлении");
        })
        .finally(function () {
          if (button) {
            button.disabled = false;
            button.innerHTML = "Добавить";
          }
        });
    }

    // ---------- Удаление ----------
    function removeEntity(entityId) {
      // 1. Валидация id: должен быть числом (id из БД — целое).
      //    Защита от опечаток в data-*-id и от подстановки мусора в URL.
      if (!/^\d+$/.test(String(entityId))) {
        console.error("Некорректный entityId:", entityId);
        alert("Ошибка: некорректный идентификатор записи");
        return;
      }

      if (!confirm("Удалить эту запись из книги?")) return;

      // 2. Формируем URL: заменяем завершающий /0 на /<id>.
      //    Регулярка с якорем $ — не трогает /0 в середине пути
      //    (например, book_id=10 или 100).
      var url = removeUrl.replace(/\/0$/, "/" + entityId);
      if (url === removeUrl) {
        // Placeholder /0 в конце не найден — маршрут изменился
        // или data-remove-url сформирован неверно.
        console.error(
          "removeUrl не содержит placeholder /0 в конце:",
          removeUrl,
        );
        alert("Ошибка конфигурации: не удалось сформировать URL удаления");
        return;
      }

      var button = document.querySelector(
        removeClass + "[data-" + entity + '-id="' + entityId + '"]',
      );
      if (button) {
        button.disabled = true;
        button.innerHTML =
          '<span class="spinner-border spinner-border-sm" role="status"></span>';
      }

      fetch(url, {
        method: "POST",
        headers: {
          "Content-Type": "application/x-www-form-urlencoded",
          "X-Requested-With": "XMLHttpRequest",
        },
        body: "csrf_token=" + encodeURIComponent(csrf),
      })
        .then(function (response) {
          // 3. Проверяем HTTP-статус до парсинга JSON.
          //    Сервер может вернуть HTML (500, 404) — response.json()
          //    упадёт с SyntaxError, и сообщение пользователю будет
          //    неинформативным.
          if (!response.ok) {
            return response.text().then(function (text) {
              throw new Error(
                "HTTP " + response.status + ": " + text.slice(0, 200),
              );
            });
          }
          return response.json();
        })
        .then(function (data) {
          if (data && data.success) {
            pendingChanges.added = pendingChanges.added.filter(function (id) {
              return id !== entityId;
            });
            if (pendingChanges.removed.indexOf(entityId) === -1) {
              pendingChanges.removed.push(entityId);
            }
            updateUI();
            location.reload();
          } else {
            alert("Ошибка при удалении");
          }
        })
        .catch(function (error) {
          console.error("Error:", error);
          alert("Ошибка при удалении");
        })
        .finally(function () {
          if (button) {
            button.disabled = false;
            button.innerHTML = '<i class="bi bi-trash"></i> Удалить';
          }
        });
    }

    // ---------- Обновление UI ----------
    function updateUI() {
      var hasChanges = hasRealChanges();
      var saveBtn = document.getElementById("saveBtn");

      var indicator = document.querySelector(".badge.bg-warning");
      if (indicator) {
        if (hasChanges) {
          indicator.style.display = "inline";
          indicator.textContent = "🔔 Есть несохраненные изменения";
        } else {
          indicator.style.display = "none";
        }
      }

      if (saveBtn) {
        if (hasChanges) {
          saveBtn.innerHTML =
            '<i class="bi bi-check-circle me-2"></i> Сохранить';
        } else {
          saveBtn.innerHTML = '<i class="bi bi-check-circle me-2"></i> Готово';
        }
      }
    }

    // ---------- beforeunload ----------
    window.addEventListener("beforeunload", function (e) {
      if (isSubmitting) return;
      if (hasRealChanges()) {
        e.preventDefault();
        e.returnValue =
          "У вас есть несохраненные изменения. Вы уверены, что хотите покинуть страницу?";
        return e.returnValue;
      }
    });

    // ---------- isSubmitting при submit форм save/cancel ----------
    document
      .querySelectorAll(
        'form[action*="' +
          entity +
          '/save"], form[action*="' +
          entity +
          '/cancel"]',
      )
      .forEach(function (form) {
        form.addEventListener("submit", function () {
          isSubmitting = true;
        });
      });

    // ---------- Обработчики удаления (делегирование) ----------
    document.body.addEventListener("click", function (e) {
      var btn = e.target.closest(removeClass);
      if (!btn) return;
      e.preventDefault();
      var id =
        btn.dataset[entity + "Id"] ||
        btn.getAttribute("data-" + entity + "-id");
      if (id) removeEntity(id);
    });

    // ---------- Делегирование добавления (после HTMX-свопа и при загрузке) ----------
    document.body.addEventListener("click", function (e) {
      var btn = e.target.closest(addClass);
      if (!btn) return;
      e.preventDefault();
      var id =
        btn.dataset[entity + "Id"] ||
        btn.getAttribute("data-" + entity + "-id");
      if (id) addEntity(id);
    });

    // ---------- Подтверждение выхода по ссылкам/формам ----------
    document.addEventListener("click", function (e) {
      var link = e.target.closest("a");
      if (link && hasRealChanges()) {
        var href = link.getAttribute("href");
        if (
          href &&
          href.indexOf("book_detail") === -1 &&
          href.indexOf(entity + "/save") === -1 &&
          href.indexOf(entity + "/cancel") === -1
        ) {
          if (
            !confirm(
              "У вас есть несохраненные изменения. Вы уверены, что хотите покинуть страницу?",
            )
          ) {
            e.preventDefault();
          }
        }
      }
    });

    document.addEventListener("submit", function (e) {
      var form = e.target;
      if (form && hasRealChanges()) {
        var action = form.getAttribute("action");
        if (
          action &&
          action.indexOf(entity + "/save") === -1 &&
          action.indexOf(entity + "/cancel") === -1
        ) {
          if (
            !confirm(
              "У вас есть несохраненные изменения. Вы уверены, что хотите покинуть страницу?",
            )
          ) {
            e.preventDefault();
          }
        }
      }
    });

    var cancelBtn = document.getElementById("cancelBtn");
    if (cancelBtn) {
      cancelBtn.addEventListener("click", function (e) {
        if (hasRealChanges()) {
          if (
            !confirm(
              "У вас есть несохраненные изменения. Вы уверены, что хотите покинуть страницу?",
            )
          ) {
            e.preventDefault();
          }
        }
      });
    }

    updateUI();
  });
})();
