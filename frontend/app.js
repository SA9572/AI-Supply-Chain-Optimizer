// frontend/app.js
// Minimal fetch stubs. Replace BACKEND_URL with your deployed backend.
const BACKEND_URL = "https://your-backend.onrender.com"; // change me

document.getElementById("btn-forecast").onclick = async () => {
  const product_id = document.getElementById("product_id").value;
  const days = parseInt(document.getElementById("days").value || "30");
  const resp = await fetch(BACKEND_URL + "/api/forecast", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({ product_id, days })
  });
  const data = await resp.json();
  document.getElementById("forecast-output").textContent = JSON.stringify(data, null, 2);
};

document.getElementById("btn-route").onclick = async () => {
  const depotRaw = document.getElementById("depot").value;
  const stopsRaw = document.getElementById("stops").value;
  const parseCoord = s => {
    const [lat, lon] = s.split(",").map(x => parseFloat(x.trim()));
    return { lat, lon };
  };
  const depot = parseCoord(depotRaw);
  const stops = stopsRaw.split(";").map(s => parseCoord(s));
  const resp = await fetch(BACKEND_URL + "/api/route", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({ depot, stops, vehicle_count: 1 })
  });
  const data = await resp.json();
  document.getElementById("route-output").textContent = JSON.stringify(data, null, 2);
};

document.getElementById("btn-track").onclick = async () => {
  const shipment_id = document.getElementById("shipment_id").value || null;
  const resp = await fetch(BACKEND_URL + "/api/track", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({ shipment_id })
  });
  const data = await resp.json();
  document.getElementById("track-output").textContent = JSON.stringify(data, null, 2);
};

document.getElementById("btn-chat").onclick = async () => {
  const query = document.getElementById("chat-query").value || "";
  const resp = await fetch(BACKEND_URL + "/api/chat", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({ query })
  });
  const data = await resp.json();
  document.getElementById("chat-output").textContent = JSON.stringify(data, null, 2);
};
