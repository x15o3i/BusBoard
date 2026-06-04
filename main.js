if (window.location.hash) {
  history.replaceState(null, "", window.location.pathname + window.location.search);
}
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
