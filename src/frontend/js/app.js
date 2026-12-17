import {renderAnswer, sourceURL} from "./markdown.js";

const icons = {
  bank:"M2 9 12 3 22 9H2ZM3 21H21M5 18H19M6 12V16M10 12V16M14 12V16M18 12V16",
  plus:"M12 5V19M5 12H19", x:"M6 6 18 18M6 18 18 6",
  clock:"M3 11A9 9 0 1 1 5 18M3 5V11H9M12 7V12L15 14",
  panel:"M5 4H19Q21 4 21 6V18Q21 20 19 20H5Q3 20 3 18V6Q3 4 5 4M9 4V20",
  help:"M21 12A9 9 0 1 1 3 12A9 9 0 1 1 21 12M9.6 9A2.5 2.5 0 1 1 13 11.6Q12 12 12 13.5M12 16.8V17",
  chart:"M3 4V20H21M7 16V13M12 16V10M17 16V7M6 9 11 5 14 6 20 2",
  layers:"M2 7 12 2 22 7 12 12ZM2 12 12 17 22 12M2 17 12 22 22 17",
  arrow:"M6 18 18 6M7 6H18V17", up:"M12 20V4M5 11 12 4 19 11",
  bubble:"M6 4H18Q21 4 21 7V15Q21 18 18 18H10L4 21V17Q3 16 3 15V7Q3 4 6 4",
  trash:"M4 6H20M9 6V3H15V6M6 6 7 21H17L18 6M10 10V17M14 10V17",
  copy:"M9 9H21V21H9ZM15 6V3H3V15H6"
};
function icon(name) {
  const svg=document.createElementNS("http://www.w3.org/2000/svg","svg");
  const path=document.createElementNS(svg.namespaceURI,"path");
  path.setAttribute("d",icons[name]);
  for(const [key,value] of Object.entries({viewBox:"0 0 24 24", fill:"none", stroke:"currentColor",
      "stroke-width":"1.75","stroke-linecap":"round","stroke-linejoin":"round","aria-hidden":"true"}))
    svg.setAttribute(key,value);
  svg.append(path);
  return svg;
}
function add(parent,tag,cls="",value="") {
  const el=document.createElement(tag);
  el.className=cls;
  el.textContent=value;
  parent.append(el);
  return el;
}
const activeCharts=new Set();
const chartColors=["#8ce2cb","#9dbcf9","#f1c57d","#df9fbd","#9ccf85"];
const fmt=value=>new Intl.NumberFormat("es-ES",{maximumFractionDigits:2}).format(value);
function renderVisualization(box,initialData) {
  if(!window.Chart)return;
  const card=add(box,"section","chart-card");
  const header=add(card,"div","chart-heading");
  const heading=add(header,"div");
  add(heading,"h4","",initialData.title||"Serie económica");
  add(heading,"p","chart-summary",initialData.summary||"");
  const actions=add(header,"div","chart-actions");
  const typeLabel=add(actions,"label","chart-select-label","Tipo");
  const type=add(typeLabel,"select","chart-type");
  for(const [value,label] of [["line","Línea"],["bar","Barras"]]) {
    const option=document.createElement("option");option.value=value;option.textContent=label;type.append(option);
  }
  type.value=initialData.chart_type||"line";
  const csv=add(actions,"button","chart-action","CSV");csv.type="button";
  const png=add(actions,"button","chart-action","PNG");png.type="button";
  const plot=add(card,"div","chart-plot");
  const canvas=add(plot,"canvas");
  canvas.setAttribute("role","img");
  canvas.setAttribute("aria-label",initialData.title||"Gráfico de serie temporal");
  const provenance=add(card,"details","chart-provenance");
  add(provenance,"summary","","Fuente, unidad y notas");
  add(provenance,"p","chart-source",[
    initialData.datasets.map(item=>item.source).filter(Boolean).join(" · ")||initialData.source,
    initialData.unit||"Unidad no especificada por el proveedor",
    initialData.base?"Base: "+initialData.base:"",
    `${initialData.start_year}–${initialData.end_year}`
  ].filter(Boolean).join(" · "));
  for(const warning of [...(initialData.warnings||[]),...(initialData.notes||[])])
    add(provenance,"p","chart-note",warning);
  for(const item of initialData.datasets||[])if(item.provenance)add(provenance,"p","chart-note",item.provenance);

  let chartData={...initialData};
  const buildSets=()=>chartData.datasets.map((item,index)=>({
    label:item.label,
    data:item.data,
    statuses:item.statuses,
    borderColor:chartColors[index%chartColors.length],
    backgroundColor:type.value==="bar"?chartColors[index%chartColors.length]+"88":chartColors[index%chartColors.length],
    borderWidth:2,
    pointRadius:chartData.years.length>80?0:2,
    pointHoverRadius:5,
    tension:.18,
    spanGaps:false,
    fill:false
  }));
  const chart=new window.Chart(canvas,{type:type.value,data:{labels:chartData.years,datasets:buildSets()},options:{
    responsive:true,maintainAspectRatio:false,
    interaction:{mode:"index",intersect:false},
    plugins:{legend:{display:chartData.datasets.length>1,position:"bottom",labels:{color:"#c8d1dc",usePointStyle:true}},
      tooltip:{callbacks:{
        label:context=>`${context.dataset.label}: ${context.parsed.y===null?"sin dato":fmt(context.parsed.y)+(chartData.unit?" "+chartData.unit:"")}`,
        afterLabel:context=>{const state=context.dataset.statuses?.[context.dataIndex];return state&&state!=="estimate"?`Estado: ${state}`:state==="estimate"?"Estado: estimación":""}
      }}},
    scales:{x:{title:{display:true,text:"Año",color:"#9eacbd"},ticks:{color:"#aab6c6",maxTicksLimit:12},grid:{color:"#ffffff0d"}},
      y:{title:{display:!!chartData.unit,text:chartData.unit||"Valor",color:"#9eacbd"},ticks:{color:"#aab6c6",callback:value=>fmt(value)},grid:{color:"#ffffff12"}}}
  }});
  activeCharts.add(chart);
  type.onchange=()=>{chart.config.type=type.value;chart.data.datasets=buildSets();chart.update();};
  csv.onclick=()=>{
    const safe=value=>{const text=String(value??"");return `"${(/^[=+@]/.test(text)?"'":"")}${text.replaceAll('"','""')}"`;};
    const rows=[["year",...chartData.datasets.map(item=>item.label)]];
    chartData.years.forEach((year,index)=>rows.push([year,...chartData.datasets.map(item=>item.data[index]??"")]));
    const file=new Blob(["\ufeff"+rows.map(row=>row.map(safe).join(",")).join("\r\n")],{type:"text/csv;charset=utf-8"});
    const url=URL.createObjectURL(file),link=document.createElement("a");
    link.href=url;link.download=`economic-history-${chartData.start_year}-${chartData.end_year}.csv`;link.click();
    setTimeout(()=>URL.revokeObjectURL(url),1000);
  };
  png.onclick=()=>{const link=document.createElement("a");link.href=chart.toBase64Image();link.download=`economic-history-${chartData.start_year}-${chartData.end_year}.png`;link.click();};

  const form=add(card,"form","chart-controls");
  const metricLabel=add(form,"label","","Indicador");
  const metric=document.createElement("select");metric.className="chart-metric";metricLabel.append(metric);
  for(const optionData of initialData.indicator_options||[]){
    const option=document.createElement("option");option.value=`${optionData.code}\u001f${optionData.unit??""}`;
    option.dataset.code=optionData.code;option.dataset.unit=optionData.unit??"";
    option.textContent=`${optionData.name} · ${optionData.unit||"unidad no especificada"}`;
    metric.append(option);
  }
  const initialOption=[...metric.options].find(option=>option.dataset.code===initialData.indicator&&(option.dataset.unit||null)===(initialData.unit||null));
  if(initialOption)metric.value=initialOption.value;
  for(const [key,label,value] of [["start_year","Desde",initialData.start_year],["end_year","Hasta",initialData.end_year]]){
    const field=add(form,"label","",label);const input=document.createElement("input");input.type="number";input.name=key;input.min="1";input.max="2101";input.value=value;input.required=true;field.append(input);
  }
  const apply=add(form,"button","chart-action chart-update","Actualizar");apply.type="submit";
  const feedback=add(card,"p","chart-feedback");
  form.onsubmit=async event=>{
    event.preventDefault();
    const start=Number(form.elements.start_year.value),end=Number(form.elements.end_year.value);
    if(!Number.isInteger(start)||!Number.isInteger(end)||start>end||end-start>300){feedback.textContent="Elige un rango válido de hasta 300 años.";return;}
    apply.disabled=true;feedback.textContent="Consultando la serie…";
    try{
      const selectedMetric=metric.selectedOptions[0];
      const request={source:chartData.source,indicator:selectedMetric?.dataset.code||chartData.indicator,start_year:start,end_year:end,variant:chartData.variant};
      if(selectedMetric?.dataset.unit)request.unit=selectedMetric.dataset.unit;
      if(chartData.entities.length===1)request.entity=chartData.entities[0];else request.entities=chartData.entities;
      const response=await fetch("/api/series",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(request),signal:AbortSignal.timeout(30000)});
      const body=await response.json();if(!response.ok)throw new Error(body.error||"No se pudo actualizar el gráfico.");
      const series=body.series||[body],years=Array.from({length:end-start+1},(_,i)=>start+i);
      const datasets=series.map(item=>{const values=new Map(item.observations.map(row=>[Number(row.year),row]));return {
        label:item.entity_name||item.entity,data:years.map(year=>values.get(year)?.value??null),
        statuses:years.map(year=>values.get(year)?.data_status??null),
        source:item.observations.find(row=>row.source)?.source,
        provenance:item.observations.find(row=>row.provenance)?.provenance,
        missing_years:item.missing_years||[],warnings:item.warnings||[]};});
      chartData={...chartData,indicator:request.indicator,start_year:start,end_year:end,years,datasets,unit:body.unit,base:body.base,warnings:series.flatMap(item=>item.warnings||[])};
      chart.data.labels=years;chart.data.datasets=buildSets();chart.options.scales.y.title.text=chartData.unit||"Valor";chart.options.scales.y.title.display=!!chartData.unit;chart.update();
      const optionName=metric.selectedOptions[0]?.textContent||request.indicator;
      heading.querySelector("h4").textContent=optionName;
      const newSummary=datasets.map(item=>{const points=item.data.map((value,index)=>({value,year:years[index]})).filter(point=>point.value!==null);return points.length?`${item.label}: ${fmt(points[0].value)} (${points[0].year}) → ${fmt(points.at(-1).value)} (${points.at(-1).year})${chartData.unit?" "+chartData.unit:""}.`:`${item.label}: sin observaciones.`;});
      heading.querySelector(".chart-summary").textContent=newSummary.join(" ");
      provenance.querySelector(".chart-source").textContent=[datasets.map(item=>item.source).filter(Boolean).join(" · ")||chartData.source,chartData.unit||"Unidad no especificada por el proveedor",chartData.base?"Base: "+chartData.base:"",`${start}–${end}`].filter(Boolean).join(" · ");
      feedback.textContent="Gráfico actualizado. Los años sin observación se mantienen vacíos.";
    }catch(error){feedback.textContent=error.message||"No se pudo actualizar el gráfico.";}
    finally{apply.disabled=false;}
  };
}
function showResponse(box,message) {
  const full=[message.text];
  const answer=add(box,"div","answer");
  const references=new Map();
  const passages=Array.isArray(message.passages)?message.passages:[];
  if(passages.length) {
    const heading=passages[0].id?"Fuentes":"Fragmentos en el idioma original";
    add(box,"h4","",heading);
    full.push(heading);
  }
  for(const p of passages) {
    const card=add(box,"article");
    for(const s of p.sources) {
      const link=sourceURL(s.url);
      const label=(p.id?"["+p.id+"] ":"")+s.title;
      const title=add(card,link?"a":"strong","",label+(link?" ↗":""));
      if(link) {
        title.href=link;
        title.target="_blank";
        title.rel="noopener noreferrer";
      }
      const structureWarning=["review_required","heuristic_review_required","unavailable","partial_bookmarks"].includes(s.structure_status)?"Estructura pendiente de revisión":"";
      const meta=[p.kind==="duckdb"?"DuckDB":"",s.source.replaceAll("_"," "),s.page?"Página PDF "+s.page:"",s.section,structureWarning].filter(Boolean).join(" · ");
      add(card,"small","",meta);
      full.push([label,meta,link].filter(Boolean).join("\n"));
    }
    const details=add(card,"details");
    add(details,"summary","",p.kind==="duckdb"?"Datos originales":"Fragmento original");
    add(details,"p","",p.text);
    if(p.id) references.set(p.id,{card,details,title:p.sources[0].title});
    else full.push(p.text);
  }
  renderAnswer(answer,message.text,references);
  if(message.visualization)renderVisualization(box,message.visualization);
  const copy=add(box,"button","copy","Copiar respuesta");
  copy.prepend(icon("copy"));
  copy.onclick=async()=>{
    try {
      await navigator.clipboard.writeText(full.filter(Boolean).join("\n\n"));
      copy.textContent="Copiada";
    } catch {copy.textContent="Permite el acceso al portapapeles";}
    setTimeout(()=>{copy.textContent="Copiar respuesta";copy.prepend(icon("copy"));},2200);
  };
}
const STORAGE_KEY="economic-history.conversations.v1";
const $=s=>document.querySelector(s);
function newChat() {
  return {id:crypto.randomUUID(),title:"Nuevo chat",messages:[]};
}
function restore() {
  try {
    const saved=JSON.parse(localStorage.getItem(STORAGE_KEY));
    if(Array.isArray(saved?.chats)&&saved.chats.some(c=>c.id===saved.active)
      &&saved.chats.every(c=>Array.isArray(c.messages)&&typeof c.title==="string"))
      return saved;
  } catch { $("#storage").textContent="Historial local no disponible"; }
  const chat=newChat();
  return {chats:[chat],active:chat.id};
}
const historyState=restore();
const pending=new Set();
function save() {
  try {
    localStorage.setItem(STORAGE_KEY,JSON.stringify(historyState));
    $("#storage").textContent="En este navegador";
  } catch { $("#storage").textContent="No se pudo guardar el historial"; }
}
function select(id) {
  historyState.active=id;
  save();
  render();
}
function create() {
  const chat=newChat();
  historyState.chats.unshift(chat);
  select(chat.id);
}
function remove(chat) {
  historyState.chats=historyState.chats.filter(c=>c!==chat);
  if(!historyState.chats.length) create();
  else select(chat.id===historyState.active?historyState.chats[0].id:historyState.active);
}
async function ask(chat,question) {
  if(!question||pending.has(chat.id))return;
  if(!chat.messages.length){
    const title=question.replace(/\s+/g," ").replace(/^[¿¡]|[?!]$/g,"");
    chat.title=title.length>45?title.slice(0,45)+"…":title||"Consulta";
  }
  chat.messages.push({role:"user",text:question});
  pending.add(chat.id);
  save();
  render();
  let answer;
  try {
    const normalized=question.normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase();
    const asksChart=/\b(graficar?|grafico|muestrame|visualizar?|representar?|dibujar?|trazar?|evolucion|serie historica|compara)\b/.test(normalized);
    let visualization=null,chartError=null;
    if(asksChart){
      const chartResponse=await fetch("/api/visualize",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({question}),signal:AbortSignal.timeout(30000)});
      const chartBody=await chartResponse.json();
      if(chartResponse.ok)visualization=chartBody;
      else if(chartResponse.status!==422)chartError=chartBody.error||"No se pudo obtener la serie temporal.";
    }
    if(visualization){
      const mixed=/\b(por que|causas?|impacto|efectos?|consecuencias?|explica|explicacion|debido a)\b/.test(normalized);
      if(mixed){
        const response=await fetch("/api/question",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({question}),signal:AbortSignal.timeout(420000)});
        const body=await response.json();
        answer=response.ok?{...body,visualization}:{text:body.error||visualization.summary,passages:[],visualization};
      }else answer={text:visualization.summary,passages:[],visualization};
    }else if(chartError)answer={text:chartError,passages:[]};
    else {
      const response=await fetch("/api/question",{
        method:"POST",headers:{"Content-Type":"application/json"},
        body:JSON.stringify({question}),signal:AbortSignal.timeout(420000)
      });
      const body=await response.json();
      answer=response.ok?body:{text:body.error||"No se pudo completar la consulta.",passages:[]};
    }
  } catch {
    answer={text:"No se pudo conectar con el servidor local o la consulta tardó demasiado. Vuelve a intentarlo.",passages:[]};
  }
  pending.delete(chat.id);
  chat.messages.push({role:"assistant",...answer});
  save();
  if(historyState.active===chat.id) render();
}
function render() {
  const current=historyState.chats.find(c=>c.id===historyState.active);
  const data={...historyState,messages:current.messages,busy:pending.has(current.id)};
  const app=$("#app"), field=$("textarea"), dialog=$("dialog"), log=$("#messages");
  for(const chart of activeCharts)chart.destroy();
  activeCharts.clear();
  for(const el of document.querySelectorAll("[data-icon]"))
    el.replaceChildren(icon(el.dataset.icon));
  const mobile=()=>window.matchMedia("(max-width:940px)").matches;
  const close=()=>app.classList.remove("open");
  $("#toggle").onclick=()=>app.classList.toggle(mobile()?"open":"collapsed");
  $(".close").onclick=$(".scrim").onclick=close;
  function modal(title,body,ok,action) {
    $("dialog h3").textContent=title;
    $("dialog p").textContent=body;
    $("#cancel").hidden=!action;
    $("#cancel").onclick=()=>dialog.close();
    $("#confirm").textContent=ok;
    $("#confirm").onclick=()=>{dialog.close();if(action)action();};
    dialog.showModal();
  }
  $("#help").onclick=()=>modal("Acerca de Economic History AI",
    "La búsqueda en DuckDB, PDF y Wikipedia se realiza en este equipo. Claude recibe la pregunta y las fuentes seleccionadas para redactar y verificar la respuesta. El historial se guarda en este navegador y no se envía. Incluye el contexto necesario en cada pregunta.","Entendido");
  $("#new").onclick=()=>{close();create();};
  const nav=$("nav");
  nav.replaceChildren();
  for(const chat of data.chats) {
    const row=add(nav,"div",chat.id===data.active?"current":"");
    const btn=add(row,"button");
    btn.append(icon("bubble"));
    add(btn,"span","",chat.title);
    btn.title=chat.title;
    btn.onclick=()=>{close();select(chat.id);};
    const del=add(row,"button","icon");
    del.setAttribute("aria-label","Borrar conversación "+chat.title);
    del.title="Borrar conversación";
    del.append(icon("trash"));
    del.onclick=()=>modal("¿Borrar conversación?",chat.title,"Borrar",()=>remove(chat));
  }
  if(app.dataset.active!==data.active) field.value="";
  app.dataset.active=data.active;
  $("#welcome").hidden=!!data.messages.length;
  log.hidden=!data.messages.length;
  log.replaceChildren();
  const byline=()=>{
    const label=add(log,"div","byline","Economic History AI");
    const mark=document.createElement("span");
    mark.append(icon("bank"));
    label.prepend(mark);
  };
  let last;
  for(const msg of data.messages) {
    if(msg.role==="user") last=add(log,"div","user",msg.text);
    else {byline();showResponse(log,msg);}
  }
  if(data.busy) {
    byline();
    const waiting=add(log,"div","wait","Consultando fuentes y verificando la respuesta…");
    waiting.prepend(document.createElement("i"));
  }
  const scroll=$("#scroll");
  requestAnimationFrame(()=>{
    if(last) scroll.scrollTop+=last.getBoundingClientRect().top-scroll.getBoundingClientRect().top-10;
    else scroll.scrollTop=0;
  });
  field.maxLength=1500;
  field.disabled=data.busy;
  field.oninput=()=>{
    field.style.height="auto";
    field.style.height=field.scrollHeight+"px";
    $("#send").disabled=data.busy||!field.value.trim();
  };
  field.oninput();
  field.onkeydown=e=>{
    if(e.key==="Enter"&&!e.shiftKey&&!e.isComposing) {
      e.preventDefault();
      $(".composer form").requestSubmit();
    }
  };
  $(".composer form").onsubmit=e=>{
    e.preventDefault();
    if(field.value.trim()&&!data.busy) {
      const question=field.value.trim();
      field.value="";
      ask(current,question);
    }
  };
  for(const suggestion of document.querySelectorAll(".suggestions button"))
    suggestion.onclick=()=>ask(current,suggestion.lastElementChild.textContent);
}
render();
