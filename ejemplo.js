"use strict";
// Caso ficticio. El rendimiento es anual, simple y anterior a impuestos y crédito.
const porId = id => document.getElementById(id);
const cantidad = (n, decimales = 0) => n.toLocaleString("es-BO", {
  minimumFractionDigits:decimales, maximumFractionDigits:decimales
});
function calcular(meses, gastos, descuento) {
  const compraB = 86000 * (1-descuento/100);
  const netoA = 510 * (12-meses) - 12*(70+gastos);
  const netoB = 620 * (12-meses) - 12*(110+gastos);
  return {compraB, netoA, netoB, tasaA:100*netoA/73000, tasaB:100*netoB/(compraB+4000)};
}
function actualizar(){
  const [m,g,d] = ["vacio","gastos","ajuste"].map(id=>porId(id).valueAsNumber);
  const {compraB,netoA,netoB,tasaA,tasaB} = calcular(m,g,d);
  const diferencia = Math.round(tasaA*100)-Math.round(tasaB*100);
  const valores = {meses:cantidad(m,m%1?1:0)+(m===1?" mes":" meses"),extra:"USD "+g,rebaja:d+" %",
    precio:cantidad(compraB),netoA:cantidad(netoA),netoB:cantidad(netoB),
    tasaA:cantidad(tasaA,2)+" %",tasaB:cantidad(tasaB,2)+" %",
    lectura:diferencia===0?"Los dos rendimientos coinciden al redondear a dos decimales.":
      "En este ejemplo, "+(diferencia>0?"A":"B")+" rinde "+cantidad(Math.abs(diferencia)/100,2)+" puntos porcentuales más al año. "+(diferencia>0?"En dólares, B deja ":"B también deja ")+"USD "+cantidad(netoB-netoA)+" más de renta anual."};
  for (const [id,valor] of Object.entries(valores)) porId(id).textContent=valor;
}
porId("supuestos").addEventListener("input",actualizar);
porId("supuestos").addEventListener("reset",()=>requestAnimationFrame(actualizar));
for (const enlace of document.querySelectorAll("[data-topic]")){
  enlace.addEventListener("click",()=>{ porId("correo").search = "?subject="+encodeURIComponent("Plusvalía SCZ · "+enlace.dataset.topic); });
}
actualizar();
