/**
 * Login page behavior.
 *  - Submits credentials to POST /api/auth/login
 *  - Stores access_token in memory + sessionStorage (or localStorage if
 *    "keep me signed in" is checked), stores refresh_token likewise
 *  - Redirects to /dashboard on success (dashboard is built in Module 2)
 */

const form = document.getElementById("loginForm");
const alertBox = document.getElementById("alertBox");
const submitBtn = document.getElementById("submitBtn");
const pwInput = document.getElementById("password");
const pwToggle = document.getElementById("pwToggle");

pwToggle.addEventListener("click", () => {
  const isPw = pwInput.type === "password";
  pwInput.type = isPw ? "text" : "password";
  pwToggle.textContent = isPw ? "HIDE" : "SHOW";
  pwToggle.setAttribute("aria-label", isPw ? "Hide password" : "Show password");
});

function showAlert(message, isSuccess = false) {
  alertBox.textContent = message;
  alertBox.hidden = false;
  alertBox.classList.toggle("is-success", isSuccess);
}

function setLoading(loading) {
  submitBtn.disabled = loading;
  submitBtn.classList.toggle("is-loading", loading);
  submitBtn.querySelector(".btn__label").textContent = loading ? "Signing in..." : "Sign in";
}

form.addEventListener("submit", async (e) => {
  e.preventDefault();
  alertBox.hidden = true;

  const identifier = document.getElementById("identifier").value.trim();
  const password = pwInput.value;
  const remember = document.getElementById("remember").checked;

  if (!identifier || !password) {
    showAlert("Enter both your email/employee code and password.");
    return;
  }

  setLoading(true);
  try {
    const res = await fetch("/api/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email: identifier, employee_code: identifier, password }),
    });
    const data = await res.json();

    if (!res.ok || !data.success) {
      showAlert(data.error || "Sign in failed. Check your credentials and try again.");
      setLoading(false);
      return;
    }

    const store = remember ? localStorage : sessionStorage;
    store.setItem("access_token", data.access_token);
    store.setItem("refresh_token", data.refresh_token);
    store.setItem("user", JSON.stringify(data.user));

    showAlert(`Welcome back, ${data.user.full_name}. Redirecting...`, true);
    // Dashboard route is delivered in Module 2 (Dashboard & Analytics).
    setTimeout(() => { window.location.href = "/dashboard"; }, 700);
  } catch (err) {
    showAlert("Could not reach the server. Please try again.");
    setLoading(false);
  }
});
