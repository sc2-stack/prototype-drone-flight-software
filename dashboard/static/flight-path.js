// Render the latest full mission from its recorded telemetry, without joining runs.
function renderFlightPath(rows, message = "Run a full mission to record a flight path.") {
    const chart = document.getElementById("flight-chart");
    const empty = document.getElementById("flight-empty");
    const status = document.getElementById("flight-status");
    chart.replaceChildren();
    chart.setAttribute("hidden", "");
    empty.hidden = false;
    empty.textContent = message;
    for (const field of ["flight-position", "flight-distance", "flight-destination"]) {
        document.getElementById(field).textContent = "—";
    }
    status.textContent = "No recorded mission";
    status.className = "status running";
    if (!rows.length) return;

    let start = rows.length - 1;
    while (start > 0 && rows[start].state !== "Idle") start--;
    const mission = rows.slice(start);
    if (mission.some(row => !Number.isFinite(row.x) || !Number.isFinite(row.y))) {
        empty.textContent = "This mission contains invalid coordinate data.";
        return;
    }
    const points = mission.filter((row, index) => index === 0
        || row.x !== mission[index - 1].x || row.y !== mission[index - 1].y);
    const first = points[0];
    const last = mission[mission.length - 1];
    const reached = mission.some(row => row.state === "DestinationReached" || row.state === "PayloadReleased");
    const format = value => new Intl.NumberFormat(undefined, {maximumFractionDigits: 3}).format(value);
    const coordinates = point => `(${format(point.x)}, ${format(point.y)}) m`;
    let distance = 0;
    for (let i = 1; i < points.length; i++) {
        distance += Math.hypot(points[i].x - points[i - 1].x, points[i].y - points[i - 1].y);
    }
    document.getElementById("flight-position").textContent = coordinates(last);
    document.getElementById("flight-distance").textContent = `${format(distance)} m`;
    document.getElementById("flight-destination").textContent = reached ? coordinates(last) : "Not reached";
    status.textContent = last.state;
    status.className = "status " + (last.state === "Failed" ? "fail" : reached ? "pass" : "running");

    // The same scale on both axes preserves route angles and distances.
    let minX = 0, maxX = 0, minY = 0, maxY = 0;
    for (const point of points) {
        minX = Math.min(minX, point.x); maxX = Math.max(maxX, point.x);
        minY = Math.min(minY, point.y); maxY = Math.max(maxY, point.y);
    }
    const span = Math.max(maxX - minX, maxY - minY, 2) * 1.3;
    const centerX = (minX + maxX) / 2, centerY = (minY + maxY) / 2;
    const lowX = centerX - span / 2, lowY = centerY - span / 2;
    const size = 300, left = 160, top = 30;
    const x = value => left + (value - lowX) / span * size;
    const y = value => top + size - (value - lowY) / span * size;
    const svg = (tag, attributes, text) => {
        const element = document.createElementNS("http://www.w3.org/2000/svg", tag);
        for (const [key, value] of Object.entries(attributes)) element.setAttribute(key, value);
        if (text !== undefined) element.textContent = text;
        chart.appendChild(element);
        return element;
    };
    svg("title", {}, `Latest full mission: ${last.state}, position ${coordinates(last)}`);
    for (let i = 0; i <= 4; i++) {
        const offset = i / 4 * size;
        svg("line", {x1: left + offset, y1: top, x2: left + offset, y2: top + size, class: "plot-grid"});
        svg("line", {x1: left, y1: top + offset, x2: left + size, y2: top + offset, class: "plot-grid"});
        svg("text", {x: left + offset, y: top + size + 22, "text-anchor": "middle", class: "plot-label"}, format(lowX + i / 4 * span));
        svg("text", {x: left - 12, y: top + size - offset + 4, "text-anchor": "end", class: "plot-label"}, format(lowY + i / 4 * span));
    }
    svg("line", {x1: x(0), y1: top, x2: x(0), y2: top + size, class: "plot-axis"});
    svg("line", {x1: left, y1: y(0), x2: left + size, y2: y(0), class: "plot-axis"});
    svg("text", {x: left + size / 2, y: 385, "text-anchor": "middle", class: "plot-label"}, "X · meters");
    svg("text", {x: 50, y: 180, "text-anchor": "middle", transform: "rotate(-90 50 180)", class: "plot-label"}, "Y · meters");
    svg("polyline", {id: "flight-route", points: points.map(point => `${x(point.x)},${y(point.y)}`).join(" "), fill: "none", stroke: "var(--accent)", "stroke-width": 3, "stroke-linejoin": "round"});
    if (reached) svg("circle", {cx: x(last.x), cy: y(last.y), r: 11, fill: "none", stroke: "var(--pass)", "stroke-width": 2});
    svg("circle", {cx: x(first.x), cy: y(first.y), r: 6, fill: "var(--accent)", stroke: "white", "stroke-width": 2});
    svg("circle", {id: "flight-marker", cx: x(last.x), cy: y(last.y), r: 5, fill: last.state === "Failed" ? "var(--fail)" : "var(--pass)", "data-x": last.x, "data-y": last.y});
    chart.removeAttribute("hidden");
    empty.hidden = true;
}
