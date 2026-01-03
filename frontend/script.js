async function verifyText() {
  const text = document.getElementById("inputText").value;
  const resultsDiv = document.getElementById("results");
  const button = document.querySelector("button");

  // Prevent empty input
  if (!text.trim()) {
    resultsDiv.innerHTML = "⚠️ Please paste some text with citations.";
    return;
  }

  // Disable button to avoid multiple rapid clicks
  button.disabled = true;
  button.innerText = "Verifying...";

  // Reset results area cleanly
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

    // Clear previous results
    resultsDiv.innerHTML = "";

    // Safety check
    if (!data.results || data.results.length === 0) {
      resultsDiv.innerHTML = "⚠️ No citations detected.";
      return;
    }

    // Render each citation result
    data.results.forEach(item => {
      const div = document.createElement("div");
      div.classList.add("result");

      if (item.status === "Verified") div.classList.add("verified");
      else if (item.status === "Suspicious") div.classList.add("suspicious");
      else div.classList.add("fake");

      div.innerHTML = `
        <strong>${item.citation}</strong><br/>
        Status: <b>${item.status}</b><br/>
        Trust Score: ${item.score}
      `;

      resultsDiv.appendChild(div);
    });

  } catch (err) {
    resultsDiv.innerHTML = "❌ Error connecting to backend";
    console.error(err);
  } finally {
    // Re-enable button after request completes
    button.disabled = false;
    button.innerText = "Verify";
  }
}

document
  .getElementById("verifyButton")
  .addEventListener("click", verifyText);
