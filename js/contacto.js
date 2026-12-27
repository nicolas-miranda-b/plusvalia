"use strict";
// Copia el correo para quien no tiene un programa de correo configurado. No envía nada.
for (const boton of document.querySelectorAll("[data-copiar]")){
  if (!navigator.clipboard) continue;
  const texto = boton.textContent;
  boton.hidden = false;
  boton.addEventListener("click",async()=>{
    try { await navigator.clipboard.writeText(boton.dataset.copiar); boton.textContent = "Correo copiado"; }
    catch { boton.textContent = "No se pudo copiar"; }
    setTimeout(()=>{ boton.textContent = texto; },2500);
  });
}
