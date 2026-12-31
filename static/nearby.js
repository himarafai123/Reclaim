(() => {
  const read = id => JSON.parse(document.getElementById(id).textContent);
  const towns = read("towns"), totals = read("totals");
  const centre = $("#centre"), radius = $("#radius"), status = $("#mapStatus");
  const map = L.map("map",{scrollWheelZoom:false,zoomSnap:.25,minZoom:5,maxZoom:16});
  const island=L.geoJSON(read("outline"));
  baseMap(map,towns);
  const list=$("#nearList");
  function reportList(city){
    list.replaceChildren();
    for(const card of document.querySelectorAll("#grid .card:not([hidden])")){
      if(city && city!==card.dataset.town)continue;
      if(!visible.some(t=>t.name===card.dataset.town))continue;
      const a=document.createElement("a");
      a.href=card.href;
      a.className="localResult";
      a.dataset.report=card.getAttribute("href");
      const photo=card.querySelector("img");
      if(photo)a.append(photo.cloneNode());
      const text=document.createElement("span");
      text.textContent=card.querySelector("h3").textContent;
      const sub=document.createElement("small");
      sub.textContent=card.dataset.kind+" · "+card.dataset.town;
      text.append(sub);a.append(text);list.append(a);
    }
    if(!list.children.length)list.textContent="No reports from this page in this area.";
    list.scrollTop=0;
  }
  const pins = L.layerGroup().addTo(map);
  const markers = L.layerGroup().addTo(map);
  let visible = [];
  function cluster(){
    markers.clearLayers();
    const groups=[];
    for(const item of visible){
      const pixel=map.latLngToLayerPoint(item.point);
      let group=groups.find(g=>g.pixel.distanceTo(pixel)<38);
      if(!group){
        group={pixel,point:item.point,links:document.createElement("div"),names:[],count:0};
        groups.push(group);
      }
      group.count+=item.n;
      group.names.push(item.name);
      const a=item.link.cloneNode(true);
      a.className="line";
      group.links.append(a);
    }
    for(const group of groups){
      const title=group.names.join(", ");
      L.marker(group.point,{title,icon:L.divIcon({className:"marker",html:String(group.count),iconSize:[34,34]})})
        .addTo(markers).bindTooltip(title).bindPopup(group.links).on("click",()=>reportList(group.names.length===1?title:null));
    }
  }
  map.on("zoomend",cluster);
  let origin, ticket=0;
  function remember(name){
    try {localStorage.setItem("reclaim.town",name)} catch {}
  }
  function draw(message=""){
    pins.clearLayers();
    visible=[];
    $("#places").replaceChildren();
    radius.disabled=!origin;
    const km=Number(radius.value);
    if(!origin) map.fitBounds(island.getBounds(),{padding:[24,24],animate:false});
    else if(km) map.fitBounds(L.circle(origin,{radius:km*1000,color:"#21644c",weight:2,fillOpacity:.08}).addTo(pins).getBounds(),{animate:false});
    else map.setView(origin,13,{animate:false});
    if(origin) L.circleMarker(origin,{radius:6,color:"white",fillColor:"#b44924",fillOpacity:1}).addTo(pins);
    let count=0;
    for(const [name,n] of Object.entries(totals)){
      const point=towns[name];
      if(!point || (origin && km && map.distance(origin,point)>km*1000)) continue;
      count+=n;
      const link=document.createElement("a");
      const params = new URLSearchParams(location.search);
      params.delete("page");
      params.set("town",name);
      link.href="?"+params+"#reports";
      link.textContent=name+" · "+n;
      link.dataset.city=name;
      $("#places").append(link);
      visible.push({name,n,link,point});
    }
    cluster();
    reportList(km || centre.value==="here"?null:centre.value);
    status.textContent=message+(count ? count+" mapped report"+(count===1?"":"s")+(km?" within "+km+" km.":". Select a town to view its reports."):"No reports mapped here. Try a wider area or clear your search.");
  }
  document.addEventListener("previewsearch",event=>{
    for(const key of Object.keys(totals))delete totals[key];
    for(const card of document.querySelectorAll("#grid .card:not([hidden])")){
      const city=card.dataset.town;
      totals[city]=(totals[city]||0)+1;
    }
    choose(event.detail);
  });
  function choose(name,msg=""){
    ticket++;
    centre.value=name;
    origin=towns[name] || null;
    radius.value="0";
    draw(msg);
  }
  radius.onchange=()=>draw();
  function locate(){
    const id=++ticket;
    const fallback=()=>{if(id===ticket) choose("","Location unavailable. Showing Sri Lanka. ")};
    if(!navigator.geolocation) return fallback();
    status.textContent="Finding your location…";
    navigator.geolocation.getCurrentPosition(({coords})=>{
      if(id!==ticket)return;
      const point=[coords.latitude,coords.longitude];
      if(!island.getBounds().pad(.03).contains(point)) return fallback();
      if(!centre.querySelector('[value="here"]')) centre.add(new Option("My location","here"));
      centre.value="here";
      origin=point;
      radius.value="15";
      draw();
    },fallback,{timeout:8000,maximumAge:60000});
  }
  centre.onchange=()=>{
    if(centre.value==="here") return locate();
    remember(centre.value);choose(centre.value);
  };
  $("#locate").onclick=locate;
  let saved;
  try{saved=localStorage.getItem("reclaim.town")}catch{}
  const town=new URLSearchParams(location.search).get("town");
  if(town!==null) remember(towns[town]?town:"");
  choose(town??saved??"");
  if(town===null && saved==null && navigator.permissions && location.protocol!=="file:"){
    const id=ticket;
    navigator.permissions.query({name:"geolocation"}).then(p=>{
      if(p.state==="granted" && id===ticket)locate();
    }).catch(()=>{});
  }
})();
