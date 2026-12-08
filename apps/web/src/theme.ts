import type { ThemeChoice } from "./types";

const KEY = "mijia-desktop-theme";

export function readTheme(): ThemeChoice {
  const stored = localStorage.getItem(KEY);
  if (stored === "light" || stored === "dark" || stored === "system") return stored;
  return "system";
}

export function applyTheme(choice: ThemeChoice) {
  const dark =
    choice === "dark" ||
    (choice === "system" && window.matchMedia("(prefers-color-scheme: dark)").matches);
  document.documentElement.dataset.theme = dark ? "dark" : "light";
  document.documentElement.dataset.themeChoice = choice;
  localStorage.setItem(KEY, choice);
}

export function watchSystemTheme(choice: ThemeChoice) {
  const media = window.matchMedia("(prefers-color-scheme: dark)");
  const onChange = () => {
    if (readTheme() === "system") applyTheme("system");
  };
  media.addEventListener("change", onChange);
  applyTheme(choice);
  return () => media.removeEventListener("change", onChange);
}
