function mountItem(root){
 const node=root.querySelector(".localMap");
 if(!node)return;
 const towns=JSON.parse(document.getElementById("towns").textContent);
 const centre=towns[node.dataset.town];
 const map=L.map(node,{scrollWheelZoom:false,minZoom:7,maxZoom:16,zoomControl:true}).setView(centre,13);
 baseMap(map,towns);
 L.circle(centre,{radius:500,color:"#125f49",fillOpacity:.09,weight:1.5}).addTo(map);
 L.marker(centre,{icon:L.divIcon({className:"spot",iconSize:[20,20]}),title:node.dataset.town}).addTo(map);
 return map;
}
mountItem(document);

// Keep normal detail links usable in a new tab and without JavaScript.
const sheet = document.getElementById("sheet");
if (sheet && sheet.showModal) {
  const body = sheet.querySelector("#itemBody");
  let activeMap, request;
  function disposeItem(){
    request?.abort();
    activeMap?.remove();
    activeMap = null;
    body.replaceChildren();
  }
  sheet.addEventListener("close", () => { if (!sheet.open) disposeItem(); });
  document.addEventListener("click", async event => {
    const link = event.target.closest("a.card, a.localResult");
    if (!link || event.defaultPrevented || event.button || event.metaKey ||
        event.ctrlKey || event.shiftKey || event.altKey || link.origin !== location.origin) return;
    event.preventDefault();
    disposeItem();
    request = new AbortController();
    const {signal} = request;
    body.textContent = "Loading report…";
    sheet.showModal();
    try {
      const response = await fetch(link.href, {signal});
      if (!response.ok || response.redirected) throw Error();
      const doc = new DOMParser().parseFromString(await response.text(), "text/html");
      if (signal.aborted || !sheet.open) return;
      const detail = doc.querySelector(".detail");
      const trail = doc.querySelector(".trail");
      if (!detail || !trail) throw Error();
      body.replaceChildren(trail, detail);
      trail.querySelector("a").onclick = e => {e.preventDefault();sheet.close()};
      detail.querySelectorAll(".thumbs img").forEach(img => {
        img.parentNode.onclick = () => detail.querySelector(".big img").src = img.src;
      });
      const fit = detail.querySelector(".fit-photo");
      if (fit) {
        fit.hidden = false;
        fit.onclick = () => {
          const full = fit.closest(".big").classList.toggle("full");
          fit.textContent = full ? "Fill frame" : "Show full photo";
        };
      }
      detail.querySelectorAll("[data-open]").forEach(btn => {
        btn.onclick = () => document.getElementById(btn.dataset.open).showModal();
      });
      activeMap=mountItem(detail);
    } catch {
      if (!signal.aborted) location.assign(link.href);
    }
  });
}
