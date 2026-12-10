const toggle = document.getElementById("theme-toggle");

// Load saved theme
let theme = localStorage.getItem("theme") || "light";

document.documentElement.setAttribute("data-theme", theme);

const icon = document.getElementById("theme-icon");

if (icon) {
    icon.src = theme === "dark"
        ? "/static/images/moon.png"
        : "/static/images/sun.png";
}

// Toggle theme
toggle?.addEventListener("click", function() {

    if (theme === "dark") {
        theme = "light";
    } else {
        theme = "dark";
    }

    // Apply theme
    document.documentElement.setAttribute("data-theme", theme);

    if (icon) {
        icon.style.opacity = "0";
    }

    setTimeout(() => {
        if (icon) {
            icon.src = theme === "dark"
                ? "/static/images/moon.png"
                : "/static/images/sun.png";
            icon.style.opacity = "1";
        }
    }, 200);

    // Save theme
    localStorage.setItem("theme", theme);

});