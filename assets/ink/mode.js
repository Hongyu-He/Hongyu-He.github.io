// Keep the chosen paper color across pages in this tab.
const night = document.querySelector("#night");

function restoreMode() {
    night.checked = sessionStorage.getItem("ink-night") === "on";
}

try {
    restoreMode();
    window.addEventListener("pageshow", restoreMode);
    night.addEventListener("change", () => {
        sessionStorage.setItem("ink-night", night.checked ? "on" : "off");
    });
} catch (error) {
    // Some browsers deny storage to local pages. The CSS switch still works.
    if (error.name !== "SecurityError") throw error;
}
