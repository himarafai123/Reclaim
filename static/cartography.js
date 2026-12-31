// Draw the bundled Sri Lanka extract directly. No third-party tile requests.
let mapSource;
async function readAtlas(){
 const bytes=Uint8Array.from(atob(atlasData),c=>c.charCodeAt(0));
 const stream=new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip"));
 const [ways,labels]=await new Response(stream).json();
 const layers=Array.from({length:9},()=>[]);
 for(const points of ways){
   let left=Infinity,bottom=Infinity,right=-Infinity,top=-Infinity;
   for(let i=1;i<points.length;i+=2){
     left=Math.min(left,points[i]);right=Math.max(right,points[i]);
     bottom=Math.min(bottom,points[i+1]);top=Math.max(top,points[i+1]);
   }
   layers[points[0]].push({left,bottom,right,top,points});
 }
 return {layers,labels};
}
function baseMap(map,towns){
 const pane=map.createPane("localAtlas");
 pane.style.zIndex=150;
 const canvas=L.DomUtil.create("canvas","leaflet-zoom-hide",pane);
 const container=map.getContainer();
 container.style.background="#c3e0ea";
 map.attributionControl.setPrefix(false);
 map.attributionControl.addAttribution('<a href="https://www.openstreetmap.org/copyright">© OpenStreetMap contributors</a>');
 const names=Object.entries(towns).filter(t=>t[1]).map(([n,[y,x]])=>[(x-80)*1e5,(y-7)*1e5,n,5]);
 mapSource ||=readAtlas();
 mapSource.then(({layers,labels})=>{
  function render(){
   if(!map._loaded || !map.getContainer()?.isConnected || !map.getZoom())return;
   const size=map.getSize(),w=size.x+180,h=size.y+180;
   L.DomUtil.setPosition(canvas,map.containerPointToLayerPoint([-90,-90]));
   canvas.width=2*w;canvas.height=2*h;canvas.style.width=w+"px";canvas.style.height=h+"px";
   const g=canvas.getContext('2d');g.scale(2,2);
   const z=map.getZoom(), sw=map.containerPointToLatLng([-90,h-90]),ne=map.containerPointToLatLng([w-90,-90]);
   const xmin=(sw.lng-80)*1e5,xmax=(ne.lng-80)*1e5,ymin=(sw.lat-7)*1e5,ymax=(ne.lat-7)*1e5;
   const py=y=>Math.log(Math.tan(Math.PI/4+(7+y/1e5)*Math.PI/360));
   const y0=py(ymax),dy=h/(y0-py(ymin));
   const X=x=>(x-xmin)*w/(xmax-xmin),Y=y=>(y0-py(y))*dy;
   g.lineJoin="round";g.lineCap="round";
   function layer(k,color,width,fill=false){
     g.beginPath();
     for(const {left,right,top,bottom,points:p} of layers[k]){
       if(k!==8 && (left>xmax||right<xmin||top<ymin||bottom>ymax)) continue;
       g.moveTo(X(p[1]),Y(p[2]));
       for(let i=3;i<p.length;i+=2)g.lineTo(X(p[i]),Y(p[i+1]));
     }
     if(fill){g.fillStyle=color;g.fill("evenodd")}
     else{g.strokeStyle=color;g.lineWidth=width;g.stroke()}
   }
   layer(8,"#f1efe5",0,true);
   layer(0,"#c5dfb9",0,true);layer(5,"#abd5e5",0,true);layer(6,"#96cce4",z>11?3:1);
   if(z>11)layer(1,"#fff",z>13?2.8:1.4);
   if(z>9)layer(2,"#fff",z>12?4:1.5);
   if(z>8){layer(3,"#c7b282",z>11?4:1.3);layer(3,"#fff9ce",z>11?3:.8)}
   layer(4,"#db9f61",z>11?5:z>9?2.8:1);
   layer(4,"#ffe2a4",z>11?3.6:z>9?1.8:.55);
   if(z>10){g.setLineDash([5,3]);layer(7,"#88857c",1.4);g.setLineDash([])}
   const used=[];
   for(const [lon,lat,text,min] of [...names,...labels]){
    if(z<min||lon<xmin||lon>xmax||lat<ymin||lat>ymax)continue;
    const x=X(lon),y=Y(lat);
    g.font=min===5?"bold 13px Arial":"11px Arial";
    const width=g.measureText(text).width+7;
    const a=x+(min===5?19:4),b=y+(min===5?5:0);
    if(used.some(([l,t,r])=>a<r&&a+width>l&&Math.abs(b-t)<17))continue;
    used.push([a,b,a+width]);g.lineWidth=3;g.strokeStyle="#ffffffef";g.strokeText(text,a,b);
    g.fillStyle=min===5?"#253f45":"#465455";g.fillText(text,a,b)
   }
   container.dataset.drawn='yes';
  }
  map.on('moveend resize',render);render();
 }).catch(() => {
   if(!container.isConnected)return;
   const note=L.control({position:"topright"});
   note.onAdd=()=>{
     const label=L.DomUtil.create("div","leaflet-bar mapWarning");
     label.textContent="Street map unavailable. Use the town names to browse reports.";
     return label;
   };
   note.addTo(map);
 });
}
