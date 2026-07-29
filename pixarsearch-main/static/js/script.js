// PixarSearch does not rely on JavaScript for any of its core features --
// search, filtering, and analytics all work through plain HTML forms and
// full-page requests handled by Flask. This file is loaded by base.html
// but is kept minimal on purpose rather than adding JS for its own sake,
// so every page still works correctly with scripting disabled.

document.addEventListener("DOMContentLoaded", function () {
    console.log("PixarSearch loaded.");
});
