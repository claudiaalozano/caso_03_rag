import {renderAnswer,sourceURL} from "/js/markdown.js";

const box=document.querySelector("main");
const card=document.querySelector("article");
const details=card.querySelector("details");
const refs=new Map([["F2",{title:"Informe",card,details}]]);
renderAnswer(box,[
  "### Consecuencias",
  "**Alto apalancamiento en el sistema financiero** [F2].",
  "Otro párrafo [F9].",
  "- Un efecto\n- Otro efecto",
  "1. Primero\n2. Segundo",
  "<img src=x onerror=alert(1)> <svg onload='alert(2)'></svg>",
  "[enlace](javascript:alert(1)) [texto](https://example.invalid/)",
  "<script>alert(3)</script> <a href='data:text/html,test'>X</a>"
].join("\n\n"),refs);

const checks={
  heading:box.querySelector("h3")?.textContent==="Consecuencias",
  strong:box.querySelector("strong")?.textContent==="Alto apalancamiento en el sistema financiero",
  paragraphs:box.querySelectorAll("p").length>=2,
  lists:box.querySelectorAll("ul li").length===2 && box.querySelectorAll("ol li").length===2,
  safe:!box.querySelector("img,svg,script,a,iframe,style,form,[href],[src],[onload],[onerror]"),
  urls:!["javascript:alert(1)","data:text/html,x","https://u:p@example.org","//example.org"].some(sourceURL)
    && sourceURL("https://es.wikipedia.org/wiki/Test")==="https://es.wikipedia.org/wiki/Test",
  cites:box.querySelectorAll(".cite").length===1 && box.querySelector(".cite").textContent==="[F2]"
};
box.querySelector(".cite")?.click();
checks.expand=details.open;
document.body.dataset.result=Object.values(checks).every(Boolean)?"ok":"failed";
document.querySelector("output").textContent=JSON.stringify(checks);
