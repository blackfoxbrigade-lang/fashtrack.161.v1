// Stand-ins for the CDN libraries so the app's own logic, layout and routing can be tested headlessly.
// The real 3D globe is NOT exercised here (needs WebGL + the real library); see README "Testing".
exports.D3 = `window.d3={version:"stub"};`;
exports.DATAMAPS = `
function Datamap(){}
(function(){
  const box=(x,y,w,h)=>[[x,y],[w,0],[0,h],[-w,0],[0,-h]];
  const C=[["PAK","Pakistan",60,24,17,13],["TUR","Turkey",26,36,19,6],["HUN","Hungary",16,45,6,3],["ZWE","Zimbabwe",25,-22,8,5],["KEN","Kenya",34,-4,7,9],["ATA","Antarctica",-60,-85,120,5]];
  Datamap.prototype.worldTopo={type:"Topology",transform:{scale:[1,1],translate:[0,0]},arcs:C.map(c=>box(c[2],c[3],c[4],c[5])),
    objects:{world:{type:"GeometryCollection",geometries:C.map((c,i)=>({type:"Polygon",id:c[0],properties:{name:c[1]},arcs:[[i]]}))}}};
})();`;
exports.GLOBE = `
window.__globe={calls:{}};
(function(){
  const rec=(k,v)=>{(window.__globe.calls[k]=window.__globe.calls[k]||[]).push(v)};
  const mat={color:{set(){}}}, ctl={autoRotate:false,autoRotateSpeed:0};
  window.Globe=function(){ return function(el){
    el.innerHTML = ""; const c = document.createElement("canvas"); el.appendChild(c); el.setAttribute("data-globe-stub","1");
    const g=new Proxy(function(){},{get(_,k){
      if(k==="globeMaterial")return()=>mat; if(k==="controls")return()=>ctl;
      if(k==="pointOfView")return function(a){ if(a){ window.__globe.pov=Object.assign({},window.__globe.pov||{},a); rec(k,a); return g } return Object.assign({lat:0,lng:0,altitude:2.5},window.__globe.pov) };
      return function(...a){ if(a.length)rec(k,a[0]); return a.length?g:(()=>{}) } }});
    return g; } };
})();`;
