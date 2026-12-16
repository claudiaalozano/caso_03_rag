import MarkdownIt from "../vendor/markdown-it.js";
import DOMPurify from "../vendor/dompurify.js";

// El modelo no puede crear enlaces, imágenes ni HTML. Las únicas URL
// navegables las proporciona la ficha de procedencia, fuera del Markdown.
const markdown = new MarkdownIt({html:false, linkify:false, typographer:false})
  .disable(["image", "link", "autolink", "reference"]);

export function sourceURL(value) {
  if(typeof value !== "string" || !/^https?:\/\/[^\s\\]+$/i.test(value)) return null;
  try {
    const url = new URL(value);
    return url.hostname && !url.username && !url.password ? url.href : null;
  } catch {
    return null;
  }
}

export function renderAnswer(container, text, references) {
  if(!DOMPurify.isSupported) {
    container.textContent = text;
    return;
  }
  const fragment = DOMPurify.sanitize(markdown.render(text), {
    ALLOWED_TAGS:["p","strong","em","ul","ol","li","h1","h2","h3","h4","h5","h6","br","code"],
    ALLOWED_ATTR:[], ALLOW_ARIA_ATTR:false, ALLOW_DATA_ATTR:false, RETURN_DOM_FRAGMENT:true
  });
  // El mapa pertenece a una sola respuesta. [F1] nunca apunta a otro turno.
  const walker = document.createTreeWalker(fragment, NodeFilter.SHOW_TEXT);
  const nodes = [];
  while(walker.nextNode()) nodes.push(walker.currentNode);
  for(const node of nodes) {
    const parts = node.data.split(/(\[F\d+\])/g);
    if(parts.length === 1) continue;
    node.replaceWith(...parts.map((part,index)=>{
      if(index%2 === 0) return part;
      const ref = references.get(part.slice(1,-1));
      if(!ref) return part;
      const button = document.createElement("button");
      button.type = "button";
      button.className = "cite";
      button.textContent = part;
      button.title = ref.title;
      button.setAttribute("aria-label","Ver fuente "+part+" "+ref.title);
      button.onclick = ()=>{
        ref.details.open = true;
        ref.details.querySelector("summary").focus({preventScroll:true});
        ref.card.scrollIntoView({block:"start"});
      };
      return button;
    }));
  }
  container.replaceChildren(fragment);
}
