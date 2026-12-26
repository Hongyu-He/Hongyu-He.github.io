const search = document.querySelector("#paper-search");
const years = document.querySelector(".years");
const statusLine = document.querySelector(".archive-tools output");
const sections = document.querySelectorAll(".year");

function filterPapers() {
    const query = search.value.trim().toLowerCase();
    const words = query.split(/\s+/);
    let count = 0;
    for (const year of sections) {
        const yearText = year.querySelector("h2").textContent;
        for (const paper of year.querySelectorAll(".pub")) {
            const text = yearText + " " + paper.textContent.toLowerCase();
            paper.hidden = !words.every(word => text.includes(word));
            if (!paper.hidden) count++;
        }
        year.hidden = !year.querySelector(".pub:not([hidden])");
    }

    years.hidden = Boolean(query);
    if (!query) statusLine.value = "";
    else if (!count) statusLine.value = "No matches. Try another title, author or venue.";
    else statusLine.value = count === 1 ? "1 match" : count + " matches";
}

search.addEventListener("input", filterPapers);
window.addEventListener("pageshow", filterPapers);
search.closest("label").hidden = false;
