"use strict";
const $=s=>document.getElementById(s), D=JSON.parse($("source").textContent), S=D.study, E=S.effects;
const cities=[...new Set(Object.values(D.stores))].sort(), weeks=Array.from({length:8},(_,i)=>i+1);
const dates=["All 8 weeks","28 Sep","05 Oct","12 Oct","19 Oct","26 Oct","02 Nov","09 Nov","16 Nov"];
const arms={All:"Both groups",control:"Control",free_delivery:"Free delivery"};
const fmt=(n,p=0)=>Number(n).toLocaleString("en-IN",{minimumFractionDigits:p,maximumFractionDigits:p});
const money=(n,p=2)=>(n<0?"−":"")+"₹"+fmt(Math.abs(n),p), pct=n=>fmt(n,2)+"%", signed=(n,p=2)=>(n>0?"+":"")+fmt(n,p);
const tone=n=>n<0?"neg":"pos", esc=s=>String(s).replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;");
const defaults={city:"All",band:"Night",week:0,group:"All",store:""}, state={...defaults}, messages=[];
const cell=(geo=state.store||state.city,band=state.band,w=state.week,arm=state.group)=>D.cells[[geo,band,w,arm].join("|")];
const heading=(eyebrow,title,desc)=>`<div class="over">${eyebrow}</div><h1>${title}</h1><p class="sub">${desc}</p>`;
const table=(headers,rows)=>`<div class="scroll space"><table><thead><tr>${headers.map(s=>`<th>${s}</th>`).join("")}</tr></thead><tbody>${rows.map(r=>`<tr>${r.map(v=>`<td>${v}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`;
const stat=(name,n,note)=>`<section class="card"><h3>${name}</h3><div class="big">${n}</div><div class="sub">${note}</div></section>`;
function dropdown(key,name,opts){
 return `<label>${name}<select id="${key}">${Object.entries(opts).map(([k,v])=>`<option value="${k}" ${k===String(state[key])?"selected":""}>${v}</option>`).join("")}</select></label>`;
}
function view(){
 const {city,band,group,week,store}=state, s=cell(), byCity=city==="All";
 const opts=Object.fromEntries(dates.map((d,i)=>[i,i?`W${i} · ${d}`:d]));
 const filters=dropdown("city","City",{All:"All cities",...Object.fromEntries(cities.map(c=>[c,c]))})+
 dropdown("band","Hour band",{All:"All hours",Night:"Night · 00–04",Day:"Day · 04–24"})+dropdown("week","Week starting",opts)+dropdown("group","Experiment group",arms);
 $("page").innerHTML=`<div class="between"><div>${heading("Trading review",store|| (city==="All"?"Network":city)+" performance", "Explore delivered orders by local time. Choose a city to inspect individual stores.")}</div><button id="export">Download CSV</button></div>
 <div class="filters">${filters}<button id="reset">Reset filters</button></div><div id="detail"></div>`;
 for(const k of ["city","band","week","group"]) $(k).onchange=e=>{state[k]=k==="week"?Number(e.target.value):e.target.value;if(k==="city"||k==="band")state.store="";view()};
 $("reset").onclick=()=>{Object.assign(state,defaults);view()};
 $("export").onclick=()=>{
  if(!s)return;
  const lines=[["location","band","week","arm",...Object.keys(s)], [store||city,band,week,group,...Object.values(s)]];
  const url=URL.createObjectURL(new Blob([lines.map(x=>x.join(",")).join("\n")],{type:"text/csv"}));
  const a=document.createElement("a");a.href=url;a.download="zippto-selection.csv";a.click();setTimeout(()=>URL.revokeObjectURL(url),3000);
 };
 if(!s){$("detail").innerHTML='<div class="card">No deliveries in this selection. Try a wider filter.</div>';$("export").disabled=true;return}
 const n=s.orders,cm=s.cm/n;
 const kpi=(title,v,note,focus=false)=>`<div class="kpi ${focus?"focus":""}"><div class="metric">${title}</div><b class="${focus?tone(cm):""}">${v}</b><small>${note}</small></div>`;
 const volumes=weeks.map(w=>cell(undefined,band,w,group)?.orders||0), high=Math.max(...volumes);
 const geoList=byCity?cities:Object.keys(D.stores).filter(id=>D.stores[id]===city);
 const geoRows=geoList.map(geo=>[geo,cell(geo)]).filter(([,r])=>r).sort((a,b)=>b[1].cm/b[1].orders-a[1].cm/a[1].orders);
 const box=(label,v,total=false)=>`<div class="box ${total?"total":""}"><span>${label}</span><b ${total?`class="${tone(v)}"`:""}>${money(v/n)}</b></div>`;
 $("detail").innerHTML=(store?`<p style="margin-bottom:12px"><button class="link" id="parent">Back to ${city}</button> / ${store}</p>`:"")+
 `<div class="kpis">${kpi("Orders",fmt(n),fmt(s.buyers)+" buyers")}${kpi("Gross GMV",s.gmv>=1e7?money(s.gmv/1e7)+" cr":s.gmv>=1e5?money(s.gmv/1e5)+" L":money(s.gmv,0),"Before refunds")}${kpi("Avg. basket",money(s.gmv/n),"GMV per order")}${kpi("CM / order",money(cm),"After store costs",true)}${kpi("Repeat rate",pct(s.repeat),"2+ orders in slice")}${kpi("On time",pct(100*s.on_time/n),"Within promise")}</div>
 <div class="split"><section class="card"><div class="between"><h2>Weekly demand</h2><div class="legend"><i></i> ${week?"Selected week":"Latest week"}</div></div><p class="sub">All eight weeks · Select a bar to filter the review.</p>
 <div class="bars">${volumes.map((v,i)=>`<button aria-label="Week ${i+1}, ${v} orders" class="bar ${i+1===(week||8)?"sel":""}" data-week="${i+1}">${fmt(v)}<span style="height:${78*v/high}%"></span><label>${dates[i+1]}</label></button>`).join("")}</div></section>
 <section class="card"><h2>Where each rupee goes</h2><p class="sub">22% of the discounted basket plus delivery fees</p>
 ${box("Goods margin",.22*(s.gmv-s.discount))}${box("Delivery fees",s.fee)}${box("Net revenue",s.revenue,true)}${box("Rider cost",-s.rider)}${box("Packaging",-s.pack)}${box("Night store cost",-s.fixed)}${box("Contribution",s.cm,true)}</section></div>
 <section class="card space"><div class="between"><div><h2>${byCity?"City comparison":city+" stores"}</h2><p class="sub">Select a ${byCity?"city":"store"} for detail. Ranked by contribution per order.</p></div>${byCity?"":'<button id="back">All cities</button>'}</div>
 ${table([byCity?"City":"Store","Orders","GMV","AOV","CM / order","Total CM","Repeat","On time","Refunds / GMV"],geoRows.map(([geo,r])=>[ `<button class="link" data-geo="${geo}">${geo}</button>`,fmt(r.orders),money(r.gmv,0),money(r.gmv/r.orders),`<b class="${tone(r.cm)}">${money(r.cm/r.orders)}</b>`,money(r.cm,0),pct(r.repeat),pct(100*r.on_time/r.orders),pct(100*r.refund/r.gmv)]))}
 <p class="note">Gross GMV ${money(s.gmv)} · Refunds ${money(s.refund)} · Net GMV ${money(s.gmv-s.refund)}. Fees and costs follow the supplied cost sheet.</p></section>`;
 document.querySelectorAll("[data-week]").forEach(b=>b.onclick=()=>{const w=+b.dataset.week;state.week=week===w?0:w;view()});
 document.querySelectorAll("[data-geo]").forEach(b=>b.onclick=()=>{state[byCity?"city":"store"]=b.dataset.geo;view();window.scrollTo(0,0)});
 if($("back"))$("back").onclick=()=>{state.city="All";state.store="";view()};
 if($("parent"))$("parent").onclick=()=>{state.store="";view()};
}
function experiment(){
 const b=S.balance, t=S.trend, x=i=>52+i*75, y=v=>168-2.9*v;
 const line=t.map((r,i)=>`${x(i)},${y(r.lift)}`).join(" ");
 $("page").innerHTML=heading("Randomized offer","The lift faded by week eight","Full experiment · All 42,000 assigned users, including non-buyers. Differences are free delivery minus control.")+
 `<div class="statgrid">${stat("Night frequency",signed(E[1].lift)+"%",`95% CI ${pct(E[1].lift_low)} to ${pct(E[1].lift_high)}`)}${stat("Conversion",signed(E[0].diff)+" pp","95% interval includes zero")}${stat("Variable CM / user",money(E[6].diff),"Excludes shared fixed costs")}</div>
 <div class="split"><section class="card"><h2>Weekly order lift</h2><p class="sub">Relative to control · Vertical lines show pointwise 95% intervals</p>
 <svg viewBox="0 0 620 220" role="img" aria-label="Weekly order lift with confidence intervals" style="width:100%;margin-top:16px">${[0,20,40].map(v=>`<path d="M36 ${y(v)}H610" stroke="${v?"#e0e7ec":"#6f8499"}"/><text x="0" y="${y(v)+4}" font-size="13">${v}%</text>`).join("")}<polyline fill="none" stroke="#087461" stroke-width="3" points="${line}"/>${t.map((r,i)=>`<g><title>W${i+1} ${pct(r.lift)} [${pct(r.lift_low)}, ${pct(r.lift_high)}]</title><path stroke="#49897c" stroke-width="2" d="M${x(i)} ${y(r.lift_low)}V${y(r.lift_high)}"/><circle cx="${x(i)}" cy="${y(r.lift)}" r="5" fill="#087461"/><text x="${x(i)}" text-anchor="middle" y="216" font-size="14">W${i+1}</text><text x="${x(i)}" y="${y(r.lift_high)-7}" text-anchor="middle" font-size="14" font-weight="600">${fmt(r.lift,1)}%</text></g>`).join("")}</svg></section>
 <section class="card"><h2>Randomization checks</h2>${[["Free delivery",fmt(b.free)],["Control",fmt(b.control)],["50/50 split · p",fmt(b.srm,3)],["City mix · p",fmt(b.city_p,3)],["Prior orders · standardized difference",fmt(b.smd,4)],["Fee mismatches",D.quality.fee_leaks]].map(r=>`<div class="box">${r[0]}<b>${r[1]}</b></div>`).join("")}<p class="note">Shared riders and store capacity can still affect both arms.</p></section></div>
 <div class="card space"><h2>What changed per user?</h2>${table(["Outcome","Control","Free delivery","Difference","95% CI of difference","p-value"],E.map(r=>[r.metric,fmt(r.control,4),fmt(r.free_delivery,4),signed(r.diff,4),`${fmt(r.low,4)} to ${fmt(r.high,4)}`,r.p<.001?"&lt;0.001":fmt(r.p,3)]))}
 <p class="note">INR for financial measures. Conversion differences use percentage points. Ratios use customer-level uncertainty. Buyer frequency is conditional on purchase. The final row compares weeks 5–8 with weeks 1–4.</p></div>`;
}
function forecast(){
 const f=S.forecast, [no,yes]=S.halo;
 $("page").innerHTML=heading("Demand planning","Four weeks under the current offer","Network-wide estimate with the same capacity, pricing and experiment mix. A fee change requires a fresh forecast.")+
 `<div class="statgrid">${stat("Four-week total",fmt(f.point*4),"23 Nov – 20 Dec 2026")}${stat("Orders / week",fmt(f.point),f.model+" baseline")}${stat("Weekly scenario",fmt(f.low)+"–"+fmt(f.high),"Largest observed weekly swing either way")}</div>
 <div class="split"><section class="card"><h2>Weekly plan</h2>${table(["Week starting","Low","Base","High"],["23 Nov","30 Nov","07 Dec","14 Dec"].map(x=>[x,fmt(f.low),fmt(f.point),fmt(f.high)]))}<p class="note">These are planning scenarios. Eight observations cannot establish seasonal patterns or reliable interval coverage.</p></section><section class="card"><h2>Backtest error</h2><p class="sub">Mean absolute error in orders over four rolling one-week forecasts</p>${Object.entries(f.mae).map(([a,v])=>`<div class="box">${a}<b>${fmt(v,2)}</b></div><div class="track"><div style="width:${100*v/Math.max(...Object.values(f.mae))}%"></div></div>`).join("")}</section></div>
 <section class="card space"><h2>Do night buyers order more during the day?</h2>${table(["Observed cohort","Customers","Prior day orders / user","Post-launch day orders / user","Change"],[yes,no].map(r=>[r.night_buyer?"Night buyer":"No night orders",fmt(r.customers),fmt(r.baseline,3),fmt(r.post,3),signed(r.change,3)]))}<p class="note">These self-selected groups have nearly identical post-launch day volume. Random assignment changed day orders by ${signed(E[7].diff,3)} per user (95% CI ${fmt(E[7].low,3)} to ${fmt(E[7].high,3)}). There is no clear daytime halo.</p></section>`;
}
function answers(){
 $("page").innerHTML=heading("Answer table","Twelve business questions","Expand a result to see its executed DuckDB query. See sql/clean.sql for the underlying tables.")+D.answers.map(r=>`<details class="card space"><summary>Q${r.number} &nbsp; ${esc(r.question)}</summary><pre>${esc(r.sql)}</pre></details><div style="margin:7px 16px;color:#076851;font-weight:600">${esc(r.answer).replaceAll("INR ","₹")}</div>`).join("");
}
function respond(question){
 const t=question.toLowerCase(), id=t.match(/^(?:q|question\s*)\s*(\d+)\??$/);
 if(id&&D.answers[id[1]-1])return D.answers[id[1]-1].question+" · "+D.answers[id[1]-1].answer;
 if(/forecast|predict/.test(t))return `Current offer · ${fmt(S.forecast.point)} orders per week, ${fmt(4*S.forecast.point)} over four weeks.`;
 if(/halo|cannibal/.test(t))return "Day orders per assigned user changed by "+signed(E[7].diff,3)+" (p = "+fmt(E[7].p,3)+"). No clear halo.";
 const wk=t.match(/\b(?:week\s*|w)(\d+)\b/),w=wk?+wk[1]:0;
 if(wk&&(w<1||w>8))return "Use a launch week from 1 to 8.";
 if(/lift|conversion|experiment|effect/.test(t)){
  const r=w?S.trend[w-1]:E[1];
  return `${w?"Week "+w:"Eight weeks"} · Network night frequency lift ${signed(r.lift)}% (95% CI ${pct(r.lift_low)} to ${pct(r.lift_high)}). Full-period conversion difference ${signed(E[0].diff)} percentage points.`;
 }
 if(/worst|lowest/.test(t))return "Lowest full-period night CM per order · "+D.answers[6].answer;
 const geo=cities.find(c=>t.includes(c.toLowerCase()))||"All", b=/\bday(time)?\b/.test(t)?"Day":/night/.test(t)?"Night":"All", arm=/free/.test(t)?"free_delivery":/control/.test(t)?"control":"All";
 const m=cell(geo,b,w,arm),n=m.orders;
 const info=`${geo==="All"?"Network":geo} · ${b==="All"?"All hours":b} · ${w?"W"+w:"8 weeks"} · ${arms[arm]}. `;
 const values=[[/margin|profit|\bcm\b/,`CM per order ${money(m.cm/n)}, total ${money(m.cm)}.`],[/repeat/,`Repeat rate ${pct(m.repeat)} among ${fmt(m.buyers)} buyers.`],[/refund/,`Refunds ${money(m.refund)} (${pct(m.refund/m.gmv*100)} of GMV).`],[/on.time|punctual/,`On time ${pct(m.on_time/n*100)}.`],[/aov|basket|average order/,`AOV ${money(m.gmv/n)}.`],[/gmv/,`GMV ${money(m.gmv)}, net GMV ${money(m.gmv-m.refund)}.`],[/orders|volume|demand/,`${fmt(n)} orders.`]];
 const hit=values.find(([re])=>re.test(t));
 if(/versus|\bvs\b|compare|and day|and night|20\d\d|december|january|delhi|chennai|kolkata|pune/.test(t)||cities.filter(c=>t.includes(c.toLowerCase())).length>1)return "Try one available city and one time band per question, or use Q1–Q12 for standard comparisons.";
 return hit?info+hit[1]:"I can look up orders, AOV, GMV, repeat, margin, on-time rate, refunds, lift, the forecast or Q1–Q12. Try one supported metric.";
}
function ask(){
 $("page").innerHTML=heading("Metric lookup","Ask the data","Local, rule-based answers from verified results. Specify a city, day or night, group and week 1–8. Unspecified filters use the full network or period.")+
 `<section class="card space"><div class="tags">${["Night margin in Hyderabad","Bengaluru night repeat","Week 8 lift","Q12","Daytime halo","4-week forecast"].map(s=>`<button>${s}</button>`).join("")}</div>
 <div id="chat" class="chat" aria-live="polite"></div><form id="ask"><input id="question" aria-label="Ask a question" maxlength="200" required placeholder="Try Mumbai night orders in week 2"><button class="submit">Ask</button></form><p class="note">Experiment effects and forecasts always cover the full network. Supported cities are ${cities.join(", ")}.</p></section>`;
 const draw=()=>{$("chat").innerHTML=messages.map(([q,r])=>`<div class="msg me">${esc(q)}</div><div class="msg">${esc(r)}</div>`).join("");$("chat").scrollTop=$("chat").scrollHeight};
 $("ask").onsubmit=e=>{e.preventDefault();const v=$("question").value.trim();if(v)messages.push([v,respond(v)]);$("question").value="";draw()};
 document.querySelectorAll(".tags button").forEach(e=>e.onclick=()=>{$("question").value=e.textContent;$("ask").requestSubmit()});draw();
}
const pages={"Overview":view,"Experiment":experiment,"Forecast & halo":forecast,"12 answers":answers,"Ask the data":ask};
function show(p){
 $("tabs").innerHTML=Object.keys(pages).map(k=>`<button class="${p===k?"active":""}" aria-pressed="${p===k}">${k}</button>`).join("");
 document.querySelectorAll("nav button").forEach(b=>b.onclick=()=>show(b.textContent));
 pages[p]();
}
show("Overview");
