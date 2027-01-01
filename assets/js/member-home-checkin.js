(() => {
  "use strict";
  const now = new Date();
  const local_date = [now.getFullYear(), String(now.getMonth() + 1).padStart(2, "0"), String(now.getDate()).padStart(2, "0")].join("-");
  const timezone = Intl.DateTimeFormat().resolvedOptions().timeZone;
  const query = new URLSearchParams({local_date, timezone});
  fetch("/api/private-dashboard/daily-affirmation-context?" + query, {credentials: "include", cache: "no-store"})
    .then(response => {
      if (!response.ok) throw new Error("Saved check-in context unavailable");
      return response.json();
    })
    .then(result => {
      const streak = document.getElementById("day-streak");
      const affirmation = document.getElementById("daily-affirmation");
      if (streak) streak.textContent = result.checkin_streak ?? "";
      if (affirmation) affirmation.textContent = result.today_exists ? result.affirmation_text ?? "" : "";
    })
    .catch(() => {
      const affirmation = document.getElementById("daily-affirmation");
      if (affirmation) affirmation.textContent = "";
    });
})();
