document.addEventListener("click", function (event) {
  var btn = event.target.closest(".city-loc-thumb");
  if (!btn) return;
  var gallery = btn.closest("[data-loc-gallery]");
  if (!gallery) return;
  var mainImg = gallery.querySelector("[data-loc-main]");
  var caption = gallery.querySelector("[data-loc-caption]");
  if (mainImg && btn.dataset.src) {
    mainImg.src = btn.dataset.src;
    mainImg.alt = btn.dataset.caption || "";
  }
  if (caption && btn.dataset.caption) {
    caption.textContent = btn.dataset.caption;
  }
  gallery.querySelectorAll(".city-loc-thumb.is-active").forEach(function (el) {
    el.classList.remove("is-active");
  });
  btn.classList.add("is-active");
});
