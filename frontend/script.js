console.log("script.js loaded");
function debounce(fn, delay = 400) {
  let timer;
  return (...args) => {
    clearTimeout(timer);
    timer = setTimeout(() => fn.apply(this, args), delay);
  };
}

document.addEventListener("DOMContentLoaded", () => {
  // ---------- ELEMENTS ----------
  const verifyBtn = document.getElementById("verifyBtn");
  const inputText = document.getElementById("inputText");
  const resultsDiv = document.getElementById("results");
  const toggleBtn = document.getElementById("themeToggle");

  if (!verifyBtn || !inputText || !resultsDiv || !toggleBtn) {
    console.error("One or more required elements not found");
    return;
  }

  // ---------- VERIFY FUNCTION ----------
  async function verifyText() {
    const text = inputText.value;

    if (!text.trim()) {
      resultsDiv.innerHTML = "⚠️ Please paste some text with citations.";
      return;
    }

    verifyBtn.classList.add("loading");
    verifyBtn.disabled = true;

    resultsDiv.innerHTML = "<em>Checking citations…</em>";

    try {
      const response = await fetch("http://127.0.0.1:8000/verify", {
        method: "POST",
        headers: {
          "Content-Type": "application/json"
        },
        body: JSON.stringify({ text })
      });

      const data = await response.json();
      resultsDiv.innerHTML = "";

      if (!data.results || data.results.length === 0) {
        resultsDiv.innerHTML = "⚠️ No citations detected.";
        return;
      }

      data.results.forEach(item => {
        const div = document.createElement("div");
        div.classList.add("result");

        if (item.status === "Verified") div.classList.add("verified");
        else if (item.status === "Suspicious") div.classList.add("suspicious");
        else div.classList.add("fake");

        div.innerHTML = `
  <div>
    <strong>${item.citation}</strong><br/>
    Status: <b>${item.status}</b><br/>
    <span class="reason">${item.reason}</span>
  </div>
  <div class="score">${item.score}</div>
`;


        resultsDiv.appendChild(div);
      });

    } catch (err) {
      console.error(err);
      resultsDiv.innerHTML = "❌ Error connecting to backend.";
    } finally {
        verifyBtn.classList.remove("loading");
        verifyBtn.disabled = false;

    }
  }

    const debouncedVerify = debounce(verifyText, 500);
    verifyBtn.addEventListener("click", debouncedVerify);

    inputText.addEventListener("keydown", (e) => {
        const isCtrlOrCmd = e.ctrlKey || e.metaKey;

        if (isCtrlOrCmd && e.key === "Enter") {
            e.preventDefault();

            if (!verifyBtn.disabled) {
                debouncedVerify();
            }
  }
});

  // ---------- THEME TOGGLE ----------
    const prefersDark = window.matchMedia("(prefers-color-scheme: dark)").matches;
    const savedTheme = localStorage.getItem("theme");

    if (savedTheme === "dark" || (!savedTheme && prefersDark)) {
        document.body.classList.add("dark");
        toggleBtn.textContent = "☀️";
    }

    toggleBtn.addEventListener("click", () => {
        document.body.classList.toggle("dark");
        const isDark = document.body.classList.contains("dark");
        toggleBtn.textContent = isDark ? "☀️" : "🌙";
        localStorage.setItem("theme", isDark ? "dark" : "light");
    });
});
