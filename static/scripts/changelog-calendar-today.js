(function () {
  var stack = document.querySelector('.ww-hey-stack[data-live-calendar="true"]');
  if (!stack) return;

  var indiaToday = new Intl.DateTimeFormat("en-CA", {
    timeZone: "Asia/Kolkata",
    year: "numeric",
    month: "2-digit",
    day: "2-digit"
  }).format(new Date());

  var MONTHS_SHORT = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  var MONTHS_UPPER = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"];
  var DOWS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];

  function parseIso(iso) {
    var parts = iso.split("-");
    return new Date(Date.UTC(parseInt(parts[0], 10), parseInt(parts[1], 10) - 1, parseInt(parts[2], 10)));
  }

  function formatIso(d) {
    var y = d.getUTCFullYear();
    var m = String(d.getUTCMonth() + 1).padStart(2, "0");
    var day = String(d.getUTCDate()).padStart(2, "0");
    return y + "-" + m + "-" + day;
  }

  function mondayOf(d) {
    var copy = new Date(d.getTime());
    var dow = (copy.getUTCDay() + 6) % 7; // Mon=0..Sun=6
    copy.setUTCDate(copy.getUTCDate() - dow);
    return copy;
  }

  function addDays(d, n) {
    var copy = new Date(d.getTime());
    copy.setUTCDate(copy.getUTCDate() + n);
    return copy;
  }

  function isoWeekId(monday) {
    var d = new Date(monday.getTime());
    d.setUTCDate(d.getUTCDate() + 3); // Thursday determines ISO week-year
    var yearStart = new Date(Date.UTC(d.getUTCFullYear(), 0, 1));
    var weekNo = Math.ceil((((d - yearStart) / 86400000) + 1) / 7);
    return d.getUTCFullYear() + "-W" + String(weekNo).padStart(2, "0");
  }

  function buildWeekElement(monday) {
    var sunday = addDays(monday, 6);
    var weekId = isoWeekId(monday);
    var m1 = MONTHS_SHORT[monday.getUTCMonth()];
    var m2 = MONTHS_SHORT[sunday.getUTCMonth()];
    var label = m1 === m2
      ? m1 + " " + monday.getUTCDate() + " - " + sunday.getUTCDate() + ", " + sunday.getUTCFullYear()
      : m1 + " " + monday.getUTCDate() + " - " + m2 + " " + sunday.getUTCDate() + ", " + sunday.getUTCFullYear();
    var monthVert = MONTHS_UPPER[monday.getUTCMonth()];

    var wrap = document.createElement("div");
    wrap.className = "ww-hey-week-wrap";

    var colsHtml = "";
    for (var i = 0; i < 7; i++) {
      var day = addDays(monday, i);
      var iso = formatIso(day);
      colsHtml +=
        '<div class="ww-hey-day is-quiet">' +
          (i === 0 ? '<span class="ww-hey-month-vert" aria-hidden="true">' + monthVert + "</span>" : "") +
          '<div class="ww-hey-day-head">' +
            '<time class="ww-hey-day-badge" datetime="' + iso + '">' +
              '<span class="ww-hey-dow">' + DOWS[i] + "</span>" +
              '<span class="ww-hey-dom">' + day.getUTCDate() + "</span>" +
            "</time>" +
          "</div>" +
        "</div>";
    }

    wrap.innerHTML =
      '<article class="ww-hey-week" id="w-' + weekId + '" aria-label="Week ' + label + '">' +
        '<h2 class="sr-only">Week ' + weekId + " (" + label + "): 0 updates</h2>" +
        '<div class="ww-hey-mobile-bar" aria-hidden="true">' +
          '<span class="ww-hey-mobile-month">' + monthVert + "</span>" +
          '<span class="ww-hey-mobile-range">' + label + "</span>" +
        "</div>" +
        '<div class="ww-hey-grid">' + colsHtml + "</div>" +
        '<div class="ww-hey-tray"><span class="ww-hey-tray-label">SOMETHING THIS WEEK:</span></div>' +
      "</article>";

    return wrap;
  }

  // If today in India is in a newer week than the top rendered week, prepend empty weeks up to today's week.
  var targetTime = stack.querySelector('.ww-hey-day-badge[datetime="' + indiaToday + '"]');
  if (!targetTime) {
    var firstWeek = stack.querySelector(".ww-hey-week");
    if (firstWeek) {
      var badges = firstWeek.querySelectorAll(".ww-hey-day-badge[datetime]");
      if (badges.length > 0) {
        var topMonday = mondayOf(parseIso(badges[0].getAttribute("datetime")));
        var todayMonday = mondayOf(parseIso(indiaToday));
        if (todayMonday > topMonday) {
          var cursor = addDays(topMonday, 7);
          while (cursor <= todayMonday) {
            stack.insertBefore(buildWeekElement(cursor), stack.firstChild);
            cursor = addDays(cursor, 7);
          }
          targetTime = stack.querySelector('.ww-hey-day-badge[datetime="' + indiaToday + '"]');
        }
      }
    }
  }

  if (!targetTime) return;
  var targetDay = targetTime.closest(".ww-hey-day");
  if (!targetDay) return;

  if (!targetDay.classList.contains("is-latest-day")) {
    stack.querySelectorAll(".ww-hey-day.is-latest-day").forEach(function (el) {
      el.classList.remove("is-latest-day");
    });
    stack.querySelectorAll(".ww-hey-now-line").forEach(function (el) {
      el.remove();
    });

    targetDay.classList.add("is-latest-day");
    var head = targetDay.querySelector(".ww-hey-day-head");
    if (head) {
      var nowLine = document.createElement("div");
      nowLine.className = "ww-hey-now-line";
      nowLine.setAttribute("aria-hidden", "true");
      nowLine.innerHTML = '<span class="ww-hey-now-rule"></span>';
      head.insertAdjacentElement("afterend", nowLine);
    }
  }

  var targetWeek = targetDay.closest(".ww-hey-week");
  if (targetWeek && !targetWeek.classList.contains("is-current-week")) {
    stack.querySelectorAll(".ww-hey-week.is-current-week").forEach(function (el) {
      el.classList.remove("is-current-week");
    });
    targetWeek.classList.add("is-current-week");
  }
})();
