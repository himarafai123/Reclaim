const $ = (selector) => document.querySelector(selector);
document
  .querySelectorAll("[data-open]")
  .forEach((el) => (el.onclick = () => $("#" + el.dataset.open).showModal()));
document
  .querySelectorAll(".close")
  .forEach((el) => (el.onclick = () => el.closest("dialog").close()));
document
  .querySelectorAll(".thumbs img")
  .forEach(
    (img) => (img.parentNode.onclick = () => ($(".big img").src = img.src)),
  );
if ($("#search")) {
  $("#search").onsubmit = (event) => {
    if (event.submitter?.name === "kind") $("#kind").disabled = true;
  };
  const toggle = (map) => {
    $("#grid").hidden = map;
    $("#mapView").hidden = !map;
    $("#gridButton").classList.toggle("active", !map);
    $("#mapButton").classList.toggle("active", map);
  };
  $("#gridButton").onclick = () => toggle(false);
  let map;
  $("#mapButton").onclick = async () => {
    toggle(true);
    if (map) {
      map.invalidateSize();
      return;
    }
    const L = window.L;
    const geometry = await fetch($("#map").dataset.url).then((r) => r.json());
    map = L.map("map", {
      minZoom: 6,
      maxZoom: 12,
      zoomSnap: 0.25,
      maxBounds: [
        [4, 77],
        [12, 84],
      ],
    });
    const country = L.geoJSON(geometry, {
      style: {
        fillColor: "#f4f1de",
        fillOpacity: 1,
        color: "#719c86",
        weight: 1.5,
      },
      attribution: "Natural Earth",
    }).addTo(map);
    map.fitBounds(country.getBounds(), { padding: [28, 28] });
    const towns = JSON.parse($("#towns").textContent);
    const groups = new Map();
    for (const card of document.querySelectorAll(".card")) {
      const town = card.dataset.town;
      if (!towns[town]) continue;
      if (!groups.has(town)) groups.set(town, document.createElement("div"));
      const link = document.createElement("a");
      link.href = card.href;
      link.className = "line";
      link.textContent =
        card.dataset.kind + " · " + card.querySelector("h3").textContent;
      groups.get(town).append(link);
    }

    for (const [name, content] of groups) {
      const label = document.createElement("b");
      label.textContent = name;
      content.prepend(label);
      L.marker(towns[name], {
        title: name,
        icon: L.divIcon({
          className: "marker",
          html: String(content.children.length),
          iconSize: [34, 34],
        }),
      })
        .addTo(map)
        .bindTooltip(name, { direction: "right" })
        .bindPopup(content);
    }
  };
}
if ($("#chatForm")) {
  const chat = $("#chat"),
    form = $("#chatForm");
  const bottom = () => (chat.scrollTop = chat.scrollHeight);
  bottom();
  async function refresh() {
    const res = await fetch("?fragment=1");
    if (res.redirected || !res.ok) {
      location.reload();
      return;
    }
    const html = await res.text();
    if (chat.innerHTML !== html) {
      chat.innerHTML = html;
      bottom();
    }
  }
  const socket = new WebSocket(
    (location.protocol === "https:" ? "wss://" : "ws://") +
      location.host +
      "/ws/claims/" +
      location.pathname.split("/")[2] +
      "/",
  );
  socket.onmessage = () => refresh().catch(() => {});
  setInterval(() => {
    if (!document.hidden) refresh().catch(() => {});
  }, 12000);
  form.onsubmit = async (event) => {
    event.preventDefault();
    const button = form.querySelector("button");
    button.disabled = true;
    try {
      const res = await fetch(form.action, {
        method: "POST",
        body: new FormData(form),
      });
      if (!res.ok || new URL(res.url).pathname !== location.pathname)
        throw Error();
      form.reset();
      $("#failure").textContent = "";
      await refresh();
    } catch {
      $("#failure").textContent = "Check the conversation before trying again.";
    } finally {
      button.disabled = false;
    }
  };
}
