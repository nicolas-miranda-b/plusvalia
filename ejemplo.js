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
  // Precio de B que deja el mismo rendimiento que A. Con los topes de los controles, netoA siempre es positivo.
  const igualaB = netoB*73000/netoA - 4000;
  return {compraB, netoA, netoB, igualaB, tasaA:100*netoA/73000, tasaB:100*netoB/(compraB+4000)};
}
function actualizar(){
  const [m,g,d] = ["vacio","gastos","ajuste"].map(id=>porId(id).valueAsNumber);
  const {compraB,netoA,netoB,igualaB,tasaA,tasaB} = calcular(m,g,d);
  const diferencia = Math.round(tasaA*100)-Math.round(tasaB*100);
  const brecha = 100*(1-igualaB/86000);
  const valores = {meses:cantidad(m,m%1?1:0)+(m===1?" mes":" meses"),extra:"USD "+g,rebaja:d+" %",
    precio:cantidad(compraB),netoA:cantidad(netoA),netoB:cantidad(netoB),
    tasaA:cantidad(tasaA,2)+" %",tasaB:cantidad(tasaB,2)+" %",
    lectura:diferencia===0?"Los dos rendimientos coinciden al redondear a dos decimales.":
      "En este ejemplo, "+(diferencia>0?"A":"B")+" rinde "+cantidad(Math.abs(diferencia)/100,2)+" puntos porcentuales más al año. "+(diferencia>0?"En dólares, B deja ":"B también deja ")+"USD "+cantidad(netoB-netoA)+" más de renta anual.",
    limite:"Para rendir lo mismo que A, B tendría que costar USD "+cantidad(igualaB)+": "+cantidad(Math.abs(brecha),1)+" % "+(brecha>0?"menos":"más")+" de lo que se pide."};
  for (const [id,valor] of Object.entries(valores)) porId(id).textContent=valor;
  for (const [id,salida] of [["vacio","meses"],["gastos","extra"],["ajuste","rebaja"]]) porId(id).setAttribute("aria-valuetext",porId(salida).textContent);
}
porId("supuestos").addEventListener("input",actualizar);
porId("supuestos").addEventListener("reset",()=>requestAnimationFrame(actualizar));
actualizar();
