const toggle = document.getElementById("theme-toggle");

let theme = document.documentElement.getAttribute("data-theme") || "light";

toggle?.addEventListener("click", function() {

    theme = theme === "dark" ? "light" : "dark";

    document.documentElement.setAttribute("data-theme", theme);

    localStorage.setItem("theme", theme);

});