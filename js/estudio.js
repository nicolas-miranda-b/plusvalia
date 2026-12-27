"use strict";
// Estudio ficticio. Margen antes de impuestos y financiamiento; ver la sección «Cómo se calculó».
const UNIDADES = {mono:{m2:32,precio:1650,compite:210,ventas:9}, d1:{m2:46,precio:1500,compite:120,ventas:8},
  d2:{m2:72,precio:1350,compite:60,ventas:4}, d3:{m2:105,precio:1250,compite:40,ventas:1.5}};
const MEZCLAS = {A:{nombre:"la de monoambientes",obra:640,mono:50,d1:30,d2:7}, B:{nombre:"la de 1 y 2 dormitorios",obra:610,d1:44,d2:22},
  C:{nombre:"la familiar",obra:590,d1:12,d2:28,d3:11}};
const FIJO = {construidos:5000, terreno:600000, rebaja:.06, blandos:.08, venta:.04, meta:.15};
function mezcla(m, precio, sobrecosto, ritmo){
  const tipos = Object.keys(UNIDADES).filter(t=>m[t]);
  const ingreso = tipos.reduce((s,t)=>s+m[t]*UNIDADES[t].m2*UNIDADES[t].precio,0)*(1-FIJO.rebaja)*(1+precio/100);
  const costo = FIJO.construidos*m.obra*(1+sobrecosto/100)*(1+FIJO.blandos);
  const antesTerreno = ingreso*(1-FIJO.venta)-costo;
  return {ingreso, costo, margen:antesTerreno-FIJO.terreno, terreno:antesTerreno-FIJO.meta*ingreso,
    meses:Math.max(...tipos.map(t=>(m[t]+UNIDADES[t].compite)/(UNIDADES[t].ventas*(1+ritmo/100))))};
}
const porId = id => document.getElementById(id);
const miles = n => Math.round(n/1000).toLocaleString("es-BO",{useGrouping:"always"}).replace("-","−");
const signo = n => (n>0?"+":n<0?"−":"")+Math.abs(n)+" %";
function actualizar(){
  const v = ["precio","costo","ritmo"].map(id=>porId(id).valueAsNumber);
  const r = Object.fromEntries(Object.entries(MEZCLAS).map(([k,m])=>[k,mezcla(m,...v)]));
  ["precio","costo","ritmo"].forEach((id,i)=>{ porId("v-"+id).textContent=signo(v[i]); porId(id).setAttribute("aria-valuetext",signo(v[i])); });
  for (const [k,x] of Object.entries(r)){
    porId("margen"+k).textContent=miles(x.margen); porId("pct"+k).textContent=(100*x.margen/x.ingreso).toLocaleString("es-BO",{minimumFractionDigits:1,maximumFractionDigits:1}).replace("-","−")+" %";
    porId("meses"+k).textContent=Math.ceil(x.meses-1e-9); porId("terreno"+k).textContent=x.terreno>0?miles(x.terreno):"ninguno";
  }
  const orden = c => Object.keys(r).sort(c)[0];
  const gana = orden((a,b)=>r[b].margen-r[a].margen), rapida = orden((a,b)=>r[a].meses-r[b].meses);
  let t = r[gana].margen<=0 ? "Con estos supuestos ninguna mezcla deja margen: no conviene construir a este costo de terreno." :
    "La mezcla "+gana+" deja el mayor margen, USD "+miles(r[gana].margen)+" mil. ";
  if (r[gana].margen>0) t += gana===rapida ? "También es la que se vende antes." :
    "La "+rapida+" se vende "+(Math.ceil(r[gana].meses-1e-9)-Math.ceil(r[rapida].meses-1e-9))+" meses antes y deja USD "+miles(r[gana].margen-r[rapida].margen)+" mil menos.";
  porId("resultado").textContent=t;
}
porId("supuestos").addEventListener("input",actualizar);
porId("supuestos").addEventListener("reset",()=>requestAnimationFrame(actualizar));
actualizar();
