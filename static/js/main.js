if (window.location.hash) {
  history.replaceState(null, "", window.location.pathname + window.location.search);
}

// ── Smooth scroll for all internal anchor links ─────────────
document.querySelectorAll('a[href^="#"]').forEach((link) => {
  link.addEventListener("click", (e) => {
    const id = link.getAttribute("href").slice(1);
    const target = document.getElementById(id);
    if (target) {
      e.preventDefault();
      target.scrollIntoView({ behavior: "smooth", block: "start" });
      history.pushState(null, "", "#" + id);
    }
  });
});
document.documentElement.classList.add("js");
const revealItems = document.querySelectorAll(".reveal");
const observer = new IntersectionObserver((entries) => {
  entries.forEach((entry) => {
    if (entry.isIntersecting) {
      entry.target.classList.add("is-visible");
    }
  });
}, { threshold: 0.2 });

revealItems.forEach((item) => {
  const delay = item.getAttribute("data-delay");
  if (delay) {
    item.style.transitionDelay = delay;
  }
  observer.observe(item);
});

// ── FAQ accordion ──────────────────────────────────────────
document.querySelectorAll(".faq-trigger").forEach((trigger) => {
  trigger.addEventListener("click", () => {
    const item = trigger.closest(".faq-item");
    const isOpen = item.classList.contains("is-open");

    // Close all items
    document.querySelectorAll(".faq-item").forEach((el) => {
      el.classList.remove("is-open");
      el.querySelector(".faq-trigger").setAttribute("aria-expanded", "false");
    });

    // If it wasn't open, open it
    if (!isOpen) {
      item.classList.add("is-open");
      trigger.setAttribute("aria-expanded", "true");
    }
  });
});

const waitlistForm = document.getElementById("waitlist-form");
const waitlistStatus = document.getElementById("waitlist-status");
if (waitlistForm && waitlistStatus) {
  waitlistForm.addEventListener("submit", async (event) => {
    event.preventDefault();

    const submitButton = waitlistForm.querySelector("button[type='submit']");
    if (submitButton) {
      submitButton.disabled = true;
      submitButton.textContent = "Submitting...";
    }

    waitlistStatus.classList.remove("is-success", "is-error");
    waitlistStatus.textContent = "Submitting your request...";

    try {
      const response = await fetch(waitlistForm.action, {
        method: "POST",
        body: new FormData(waitlistForm),
        headers: { "Accept": "application/json" }
      });

      const data = await response.json().catch(() => ({}));
      if (response.ok && data.ok) {
        waitlistStatus.textContent = "Thanks! We will text you when BusBoard opens.";
        waitlistStatus.classList.add("is-success");
        waitlistForm.reset();
      } else {
        waitlistStatus.textContent = data.error || "Unable to submit. Please try again.";
        waitlistStatus.classList.add("is-error");
      }
    } catch (error) {
      waitlistStatus.textContent = "Network error. Please try again in a moment.";
      waitlistStatus.classList.add("is-error");
    } finally {
      if (submitButton) {
        submitButton.disabled = false;
        submitButton.textContent = "Join waitlist";
      }
    }
  });
}
