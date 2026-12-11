const THEME_STORAGE_KEY = "less-theme";

export function getTheme() {
    return document.documentElement.dataset.theme
        === "dark" ? "dark" : "light";
}

export function setTheme(theme) {
    if (!["light", "dark"].includes(theme)) {
        return;
    }

    document.documentElement.dataset.theme = theme;

    localStorage.setItem(THEME_STORAGE_KEY, theme);

    document.documentElement.style.colorScheme = theme;

    window.dispatchEvent(
        new CustomEvent("less:themechange", {
            detail: { theme }
        })
    );
}

export function initializeTheme() {
    setTheme("light");
}

export function toggleTheme() {
    const nextTheme = getTheme() === "light"
        ? "dark"
        : "light";

    setTheme(nextTheme);

    return nextTheme;
}
