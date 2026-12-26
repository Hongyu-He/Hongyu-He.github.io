// A synthetic landscape. Smoothing a Gaussian adds variance and preserves its mass.
const surface = document.querySelector(".surface");
const slider = surface.querySelector("input");
const annotation = surface.querySelector("output");
const context = surface.querySelector("canvas").getContext("2d");
const scheme = matchMedia("(prefers-color-scheme: dark)");
const compact = matchMedia("(max-width: 60rem)");

function elevation(x, y, variance) {
    function peak(cx, cy, width, height) {
        const distance = (x - cx) ** 2 + (y - cy) ** 2;
        const spread = width ** 2 + variance;
        return height * width ** 2 / spread * Math.exp(-distance / (2 * spread));
    }

    return peak(-0.27, -0.14, 0.265, 158)
        + peak(-0.57, 0.36, 0.195, 66)
        + peak(0.48, 0.04, 0.14, 101);
}

function project(x, y, z) {
    return [280 + x * 182 - y * 86, 202 + x * 35 + y * 68 - z];
}

function drawMesh(variance, colors) {
    const ink = colors.getPropertyValue("--surface-ink");
    const wash = context.createLinearGradient(0, 34, 0, 268);
    wash.addColorStop(0, colors.getPropertyValue("--summit"));
    wash.addColorStop(1, colors.getPropertyValue("--paper"));

    // Draw strips from back to front so nearer slopes hide the lines behind them.
    const rows = compact.matches ? 30 : 48;
    const spacing = compact.matches ? 4 : 3;
    let previous;
    for (let row = 0; row <= rows; row++) {
        const y = 2 * row / rows - 1;
        const points = Array.from({ length: 145 }, (_, i) => {
            const x = i / 72 - 1;
            return project(x, y, elevation(x, y, variance));
        });
        if (previous) {
            context.beginPath();
            context.moveTo(...previous[0]);
            for (const point of points) context.lineTo(...point);
            for (let i = previous.length - 1; i >= 0; i--) context.lineTo(...previous[i]);
            context.fillStyle = wash;
            context.fill();

            context.beginPath();
            for (let i = 0; i < points.length; i += spacing) {
                context.moveTo(...previous[i]);
                context.lineTo(...points[i]);
            }
            context.strokeStyle = ink;
            context.lineWidth = compact.matches ? 1.2 : 0.9;
            context.globalAlpha = 0.4;
            context.stroke();
        }
        context.beginPath();
        context.moveTo(...points[0]);
        for (const point of points) context.lineTo(...point);
        context.strokeStyle = ink;
        context.lineWidth = compact.matches ? 1.45 : 1;
        context.globalAlpha = row % 6 ? 0.68 : 0.96;
        context.stroke();
        context.globalAlpha = 1;
        previous = points;
    }
}

function drawMarker(variance, colors) {
    // Keep one location fixed in the plane as its local height changes.
    const accent = colors.getPropertyValue("--point");
    const height = elevation(0.48, 0.04, variance);
    const [x, y] = project(0.48, 0.04, height);
    context.beginPath();
    context.moveTo(x, y);
    context.lineTo(x, 75);
    context.lineTo(x + 14, 61);
    context.lineTo(x + 30, 61);
    context.lineWidth = 1.25;
    context.strokeStyle = accent;
    context.stroke();
    const label = height > elevation(0.24, 0.04, variance) ? "Small peak" : "Blends in";
    if (annotation.value !== label) annotation.value = label;

    context.beginPath();
    context.arc(x, y, 5.3, 0, 2 * Math.PI);
    context.lineWidth = 2.6;
    context.strokeStyle = colors.getPropertyValue("--paper");
    context.stroke();
    context.fillStyle = accent;
    context.fill();
}

function drawSurface() {
    const value = slider.valueAsNumber;
    const variance = (0.36 * value / 100) ** 2;
    const colors = getComputedStyle(surface);
    surface.style.setProperty("--position", value + "%");
    // Use a 560 by 320 coordinate space at double resolution.
    context.setTransform(2, 0, 0, 2, 0, 0);
    context.clearRect(0, 0, 560, 320);
    drawMesh(variance, colors);
    drawMarker(variance, colors);
}

if (context) {
    slider.addEventListener("input", drawSurface);
    surface.querySelector("button").addEventListener("click", () => {
        slider.value = slider.defaultValue;
        drawSurface();
    });
    scheme.addEventListener("change", drawSurface);
    compact.addEventListener("change", drawSurface);
    drawSurface();
    surface.hidden = false;
}
