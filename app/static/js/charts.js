// fetches report data from the json endpoints and draws with chart.js

async function load(url) {
  const res = await fetch(url);
  return res.json();
}

async function drawCharts() {
  const green = "#004225";

  const trend = await load("/reports/data/registrations-by-day");
  new Chart(document.getElementById("trendChart"), {
    type: "line",
    data: { labels: trend.labels, datasets: [{ label: "Registrations", data: trend.values, borderColor: green, tension: 0.3 }] },
    options: { responsive: true, plugins: { legend: { display: false } } }
  });

  const tickets = await load("/reports/data/ticket-distribution");
  new Chart(document.getElementById("ticketChart"), {
    type: "doughnut",
    data: { labels: tickets.labels, datasets: [{ data: tickets.values, backgroundColor: ["#004225", "#4c956c", "#a3c9a8"] }] }
  });

  const revenue = await load("/reports/data/revenue-by-ticket");
  new Chart(document.getElementById("revenueChart"), {
    type: "bar",
    data: { labels: revenue.labels, datasets: [{ label: "Revenue (GBP)", data: revenue.values, backgroundColor: green }] },
    options: { responsive: true, plugins: { legend: { display: false } } }
  });
}

// run on load
document.addEventListener("DOMContentLoaded", drawCharts);
