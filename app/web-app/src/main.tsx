import { createRoot } from "react-dom/client";
import App from "./App.tsx";
import "./index.css";
import { hydrateStoredAuth, useAuthStore } from "./store/authStore";

// Initialize theme from localStorage
const stored = localStorage.getItem("bubblebytez-theme");
if (stored) {
  try {
    const { state } = JSON.parse(stored);
    if (state?.theme === "dark") {
      document.documentElement.classList.add("dark");
    }
  } catch {
    localStorage.removeItem("bubblebytez-theme");
  }
}

const { setUser, setLoading } = useAuthStore.getState();

setLoading(true);
hydrateStoredAuth().then((user) => {
  setUser(user);
  setLoading(false);
});

createRoot(document.getElementById("root")!).render(<App />);
