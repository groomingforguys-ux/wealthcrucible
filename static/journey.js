(function () {
  const root = document.getElementById("journey");
  if (!root) return;

  const chapters = Array.from(root.querySelectorAll(".journey-chapter"));
  const dots = Array.from(root.querySelectorAll("[data-chapter]"));
  const fills = Array.from(root.querySelectorAll(".journey-rail-fill"));
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  let active = -1;

  function setActive(index) {
    if (index === active) return;
    active = index;
    chapters.forEach(function (ch, i) {
      ch.classList.toggle("is-active", i === index);
    });
    dots.forEach(function (dot) {
      if (!dot.classList.contains("journey-rail-dot") && dot.tagName !== "I") return;
      dot.classList.toggle("on", Number(dot.getAttribute("data-chapter")) === index);
    });
    fills.forEach(function (el, i) {
      el.style.transform = "scaleY(" + (i < index ? "1" : "0") + ")";
    });
  }

  if (reduce) {
    setActive(0);
    fills.forEach(function (el) { el.style.transform = "scaleY(1)"; });
    return;
  }

  const io = new IntersectionObserver(
    function (entries) {
      let best = null;
      entries.forEach(function (entry) {
        if (!entry.isIntersecting) return;
        if (!best || entry.intersectionRatio > best.intersectionRatio) best = entry;
      });
      if (!best) return;
      const idx = Number(best.target.getAttribute("data-chapter"));
      if (!Number.isNaN(idx)) setActive(idx);
    },
    { threshold: [0.28, 0.45, 0.62], rootMargin: "-12% 0px -28% 0px" }
  );

  chapters.forEach(function (ch) {
    io.observe(ch);
  });
  setActive(0);
})();
