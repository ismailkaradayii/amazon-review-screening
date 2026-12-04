// These controls only explore values supplied by the running experiment.
// Review text, terms and category names are always inserted as text.
const fmt = new Intl.NumberFormat("en-US");
const number = x => fmt.format(x);
const signed = (x, digits=3) => (x < 0 ? "−" : "+") + Math.abs(x).toFixed(digits);
const $ = (node, selector) => node.querySelector(selector);

function el(tag, cls, text) {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  if (text !== undefined) node.textContent = text;
  return node;
}
function btn(name, cls, action) {
  const b = el("button", cls, name);
  b.type = "button";
  b.addEventListener("click", action);
  return b;
}
function choose(nodes, index) {
  nodes.forEach((n,i) => n.setAttribute("aria-pressed", String(i === index)));
}
function group(label) {
  const g = el("div", "choices"); g.setAttribute("role","group"); g.setAttribute("aria-label",label); return g;
}
function live(node) {
  node.setAttribute("aria-live","polite"); node.setAttribute("aria-atomic","true"); return node;
}
function panel(host, kind, kicker, title, intro) {
  const s = el("section","panel "+kind);
  s.setAttribute("aria-label",title);
  s.append(el("p","kicker",kicker), el("h3","title",title), el("p","intro",intro)); host.append(s); return s;
}

function terms(host,d) {
  const p = panel(host,"terms","01  /  Word evidence","Which words moved the score?",
    "Select a word or phrase. Its bar shows the direction and size of its contribution in this review.");
  const legend = el("div","direction");
  legend.append(el("span","original","← Toward original"),el("span","generated","Toward GPT-2 →")); p.append(legend);
  const list = group("Select a term to explain"); list.className="term-list"; p.append(list);
  const read = live(el("div","calculation")); p.append(read);
  read.innerHTML = `<b class="chosen"></b><div class="equation">
    <span><small>TF-IDF</small><strong class="x"></strong></span><i>×</i>
    <span><small>Coefficient</small><strong class="w"></strong></span><i>=</i>
    <span><small>Log-odds</small><strong class="effect"></strong></span></div>
    <p class="explanation"></p><p class="term-impact"></p>`;
  const max = Math.max(...d.terms.map(t=>Math.abs(t.effect)), 1e-12);
  const rows = d.terms.map((t,i)=>{
    const b=btn("", "term-row",()=>select(i));
    b.setAttribute("aria-label",t.term+", contribution "+signed(t.effect));
    const track=el("span","term-track"); track.setAttribute("aria-hidden","true");
    const mark=el("i", t.effect<0?"minus":"plus"); mark.style.width=(49*Math.abs(t.effect)/max)+"%";track.append(mark);
    b.append(el("span","word",t.term),track,el("span","term-value",signed(t.effect)));list.append(b);return b;
  });
  function select(i) {
    const t=d.terms[i];choose(rows,i);
    $(read,".chosen").textContent="“"+t.term+"”";
    $(read,".x").textContent=t.weight.toFixed(3);
    $(read,".w").textContent=signed(t.coefficient);
    $(read,".effect").textContent=signed(t.effect);
    $(read,".explanation").textContent=t.effect>=0?"This term raises the score for generated text.":"This term lowers the score for generated text.";
    const crossed=(t.without>=d.cutoff)!==(d.score>=d.cutoff);
    const delta=el("strong","", (100*t.without).toFixed(1)+"% → "+(100*d.score).toFixed(1)+"%");
    $(read,".term-impact").replaceChildren("Keeping the other term weights fixed, adding this contribution moves the score ",delta,
      crossed?", across the "+Math.round(100*d.cutoff)+"% decision cutoff.":".");
  }
  select(0);
}

function rating(host,d) {
  const p=panel(host,"rating","02  /  Change one input","What if the rating changed?",
    "Keep the words fixed. Pick a star rating and watch how the two rule methods vote.");
  const source=group("Text for the star experiment"), stars=group("Preview star rating");
  stars.classList.add("stars");
  const reference=el("p","rating-reference");
  const box=live(el("div","rating-results"));
  box.innerHTML=`<div class="r-line"><div><span>Text model</span><small>Score for generated text</small></div>
    <strong class="model-score"></strong><span class="fixed">Fixed</span></div>
    <div class="r-line"><div><span>Four simple rules</span><div class="vote-dots" aria-hidden="true"><i></i><i></i><i></i><i></i></div></div>
    <strong class="votes"></strong><span class="four-label tag"></span></div>
    <div class="r-line"><div><span>Six weighted rules</span><div class="rule-meter" aria-hidden="true"><i></i><b></b></div></div>
    <strong class="weight"></strong><span class="six-label tag"></span></div>`;
  const note=el("p","footnote"), result=live(el("p","rule-change"));
  p.append(source,reference,stars,box,result,note);
  let mode="current",value=d.current.rating;
  const modes=["Selected review","5-word example"].map((name,i)=>{
    const b=btn(name,"choice",()=>{mode=i?"demo":"current";value=d[mode].rating;draw();});
    source.append(b);return b;
  });
  const buttons=[1,2,3,4,5].map(n=>{
    const b=btn(n+" ★","star",()=>{value=n;draw();});
    b.setAttribute("aria-label","Set preview to "+n+(n===1?" star":" stars"));stars.append(b);return b;
  });
  function label(node,cg) {node.textContent=cg?"Generated":"Original";node.dataset.source=cg?"CG":"OR";}
  function draw() {
    const sample=d[mode], s=sample.states[value-1];
    choose(modes,mode==="demo"?1:0);choose(buttons,value-1);
    reference.textContent=(mode==="demo"?"“"+sample.name+"”":sample.name)+" · starting rating "+sample.rating+"/5";
    $(box,".model-score").textContent=sample.score===null?"No score":(100*sample.score).toFixed(1)+"%";
    $(box,".votes").textContent=s.votes+" / 4";
    $(box,".weight").textContent=s.weighted.toFixed(2);
    box.querySelectorAll(".vote-dots i").forEach((n,i)=>n.classList.toggle("lit",i<s.votes));
    $(box,".rule-meter i").style.width=(100*s.weighted)+"%";
    $(box,".rule-meter b").style.left=(100*d.weightCut)+"%";
    label($(box,".four-label"),s.four_cg);label($(box,".six-label"),s.six_cg);
    const extreme=value===1||value===5;
    const other=sample.states[extreme?2:4];
    const ratingText=extreme?"An extreme rating adds one simple vote.":"Only 1 or 5 stars add an extreme-rating vote.";
    const weightText=s.weighted===other.weighted?"The weighted score is the same at all five ratings for this text.":
      "For this text, the weighted score is "+sample.states[2].weighted.toFixed(2)+" at 2–4 stars and "+sample.states[4].weighted.toFixed(2)+" at 1 or 5.";
    result.textContent=ratingText+" "+weightText;
    note.textContent="The cutoffs are "+d.votesCut+" votes and "+d.weightCut.toFixed(2)+" weighted points. The recorded review stays unchanged.";
  }
  draw();
}

const svgNS="http://www.w3.org/2000/svg";
function svg(tag,attrs) {
  const n=document.createElementNS(svgNS,tag);
  for(const [key,v] of Object.entries(attrs)) n.setAttribute(key,String(v));
  return n;
}
function histogram(p,hist) {
  const chart=el("div","chart-shell");
  const key=el("div","hist-legend");
  key.append(el("span","dot or","Original · above"),el("span","dot cg","GPT-2 · below"),el("span","dot shaded","Shaded area · flagged as generated"));
  const S=svg("svg",{viewBox:"0 0 600 146",preserveAspectRatio:"none",role:"group","aria-label":"Reviews by model score in five-percentage-point intervals"});
  const shade=svg("rect",{y:4,height:138,fill:"#daf2ec"});
  S.append(shade);
  for(const x of [0,150,300,450,600]) S.append(svg("line",{x1:x,x2:x,y1:4,y2:142,stroke:"#c8d4ce","stroke-dasharray":"2 5"}));
  S.append(svg("line",{x1:0,x2:600,y1:73,y2:73,stroke:"#94a39d"}));
  const peak=Math.max(1,...hist.OR,...hist.CG), bins=[];
  const info=el("p","bin-info");
  function inspect(i) {
    bins.forEach((n,j)=>{n.classList.toggle("active",j===i);n.setAttribute("tabindex",j===i?"0":"-1");n.setAttribute("aria-pressed",String(i===j));});
    const band=i===19?"95–100%":(i*5)+"–<"+((i+1)*5)+"%";
    info.textContent=band+" score · "+number(hist.OR[i])+" original · "+number(hist.CG[i])+" generated";
  }
  hist.OR.forEach((count,i)=>{
    const g=svg("g",{role:"button",tabindex:"-1","class":"group-bin","aria-label":"Inspect score interval "+(i*5)+" to "+((i+1)*5)+" percent"});
    const ht=64*count/peak,hb=64*hist.CG[i]/peak;
    g.append(svg("rect",{x:i*30+1,y:2,width:28,height:141,rx:3,"class":"bin-hit"}),
      svg("rect",{x:i*30+5,y:71-ht,width:20,height:ht,rx:2,fill:"#b96640","pointer-events":"none"}),
      svg("rect",{x:i*30+5,y:75,width:20,height:hb,rx:2,fill:"#078574","pointer-events":"none"}));
    g.addEventListener("pointerenter",()=>inspect(i));g.addEventListener("click",()=>inspect(i));g.addEventListener("focus",()=>inspect(i));
    g.addEventListener("keydown",e=>{
      if(["ArrowLeft","ArrowRight","Home","End"].includes(e.key)){
        e.preventDefault();const j=e.key==="Home"?0:e.key==="End"?19:Math.min(19,Math.max(0,i+(e.key==="ArrowRight"?1:-1)));bins[j].focus();
      }else if(e.key===" "||e.key==="Enter"){e.preventDefault();inspect(i);}
    });
    bins.push(g);S.append(g);
  });
  const line=svg("line",{y1:2,y2:144,stroke:"#263b51","stroke-width":2,"stroke-dasharray":"5 3","pointer-events":"none"});S.append(line);
  const axis=el("div","axis");[0,25,50,75,100].forEach(n=>axis.append(el("span","",n+"%")));
  const tip=el("p","chart-hint","Select a bar to see its count. Both halves use the same scale.");
  chart.append(key,S,axis,info,tip);p.append(chart);
  return cut=>{const x=6*cut;shade.setAttribute("x",x);shade.setAttribute("width",600-x);
    line.setAttribute("x1",x);line.setAttribute("x2",x);inspect(Math.min(19,Math.floor(cut/5)));};
}

function threshold(host,d) {
  const p=panel(host,"threshold","Interactive experiment","Where would you draw the line?",
    "A review at or above the cutoff is flagged as generated. Move the cutoff to see who gets flagged and who gets missed.");
  const controls=el("div","cut-controls"), pres=group("Threshold presets");
  controls.innerHTML=`<label><span>Model cutoff</span><output class="cut-value"></output>
    <input type="range" min="0" max="100" step="1" aria-label="Decision threshold in percent"></label>`;
  const slider=$(controls,"input");slider.value=d.published;controls.append(pres);p.append(controls);
  const levels=[30,d.published,70];
  const presets=levels.map((n,i)=>{
    const b=btn(["Catch more · ","Published · ","Flag fewer · "][i]+n+"%","choice",()=>{slider.value=n;draw();});pres.append(b);return b;
  });
  const drawChart=histogram(p,d.hist);
  const counts=live(el("div","tradeoffs"));p.append(counts);
  function stat(title) {
    const c=el("div","stat");c.append(el("small","",title),el("strong",""),el("span","delta"));counts.append(c);return c;
  }
  const values=[stat("F1 for generated"),stat("Originals flagged"),stat("Generated missed"),stat("Generated found")];
  const reading=live(el("p","cut-reading")),line=el("p","footnote threshold-note");p.append(reading,line);
  const sample=el("div","error-reader");p.append(sample);
  sample.append(el("h4","","Read one of these errors"));
  const pick=group("Which error to inspect");sample.append(pick);
  let view="flagged";
  const types=["A flagged original","A missed generated review"].map((text,i)=>{
    const b=btn(text,"choice",()=>{view=i?"missed":"flagged";drawExample();});pick.append(b);return b;
  });
  const example=live(el("div","example-text"));sample.append(example);
  function drawExample(){
    choose(types,view==="flagged"?0:1);
    const ref=d.states[Number(slider.value)][view], ex=d.examples[ref];
    example.replaceChildren();
    if(!ex){example.append(el("p","empty","There are no reviews of this error type at this cutoff."));return;}
    example.append(el("span","example-meta","Test review #"+ref.padStart(5,"0")+" · "+ex.category+" · score "+(100*ex.score).toFixed(3)+"%"),
      el("blockquote","",ex.text),
      el("small","chart-hint","Closest error of this type to the selected cutoff. Source label: "+(ex.label==="OR"?"Amazon original.":"GPT-2 generated.")));
  }
  function draw(){
    const cut=Number(slider.value),s=d.states[cut],base=d.states[d.published];
    const out=$(controls,"output");out.textContent=cut+"%";slider.setAttribute("aria-valuetext",cut+" percent");
    slider.style.setProperty("--cut",cut+"%");choose(presets,levels.indexOf(cut));drawChart(cut);
    ["f1","fp","fn","tp"].forEach((key,i)=>{
      const v=s[key], diff=v-base[key];$(values[i],"strong").textContent=i===0?v.toFixed(3):number(v);
      $(values[i],".delta").textContent=diff===0?"Same as published":signed(diff,i===0?3:0)+" vs published";
    });
    const delta=(diff,zero)=>diff===0?zero:number(Math.abs(diff))+(diff>0?" more":" fewer");
    reading.textContent=cut===d.published
      ?"At the published cutoff, the model finds "+number(s.tp)+" of "+number(s.tp+s.fn)+" generated reviews and also flags "+number(s.fp)+" originals."
      :"Compared with "+d.published+"%, this cutoff finds "+delta(s.tp-base.tp,"the same number of")+" generated reviews and flags "+delta(s.fp-base.fp,"the same number of")+" originals.";
    line.textContent=number(d.rows)+" test reviews · "+d.category+". Published results use "+d.published+"%. This preview does not change the saved benchmark.";
    drawExample();
  }
  slider.addEventListener("input",draw);draw();
}

function flow(host,d) {
  const p=panel(host,"flow","Data preparation","Follow the reviews",
    "Select a stage to see how many original and generated reviews it contains. Training and test are separate parts of the cleaned data.");
  const stages=group("Dataset stage");stages.classList.add("stages");p.append(stages);
  const read=live(el("div","flow-read"));read.innerHTML=`<div class="flow-total"><b></b><span></span></div>
    <div class="flow-line" aria-hidden="true"><i></i><b></b></div><div class="hist-legend">
    <span class="dot or"></span><span class="dot cg"></span></div><p class="footnote"></p>`;
  p.append(read);const total=d.steps[0].original+d.steps[0].generated;
  const buttons=d.steps.map((stage,i)=>{const b=btn("","stage",()=>select(i));
    b.append(el("span","",stage.name),el("b","",number(stage.original+stage.generated)));stages.append(b);return b;});
  function select(i){const s=d.steps[i],n=s.original+s.generated;choose(buttons,i);
    $(read,".flow-total b").textContent=number(n)+" reviews";
    $(read,".flow-total span").textContent=(100*n/total).toFixed(1)+"% of the source";
    $(read,".flow-line i").style.width=100*s.original/total+"%";$(read,".flow-line b").style.width=100*s.generated/total+"%";
    $(read,".or").textContent=number(s.original)+" original";$(read,".cg").textContent=number(s.generated)+" generated";
    $(read,".footnote").textContent=s.note;
  }
  select(0);
}

export default function render({data,parentElement}) {
  const root=parentElement.querySelector(".visual-root");if(!root||!data||root.dataset.signature===data.signature)return;
  root.replaceChildren();root.dataset.signature=data.signature;
  const views={terms,rating,threshold,flow};if(views[data.kind])views[data.kind](root,data);
}
