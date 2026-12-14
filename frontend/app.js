"use strict";
const $ = id => document.getElementById(id);
const cfg = window.PHISHGUARD_CONFIG;
const mode = cfg.mode === "aws" ? "aws" : "local";
const names = {dashboard:"Dashboard",url:"URL Scanner",email:"Email Scanner",message:"Scam Messages",history:"Scan History",analytics:"Analytics",settings:"Settings"};
const categories = {url:"URL",email:"Email",message:"Message"};
const color = {"HIGH RISK":"high","SUSPICIOUS":"suspicious","LOW INDICATORS":"low"};
let page = "dashboard", rows = [], result = null, authToken = null, currentHealth = "Checking…";
let scanBusy = false, routeVersion = 0;
const samples = {
 url:{content:"http://account-verify.example.invalid/login"},
 email:{subject:"Urgent: Account suspension warning",content:"Your account will be suspended. Act now and send your password and OTP to verify access. Visit http://account-verify.example.invalid/login."},
 message:{content:"Congratulations! You won a cash prize. Act now: pay a processing fee and send your OTP to claim your reward."}
};
function el(tag, value, className){
 const node=document.createElement(tag); if(value!==undefined) node.textContent=value; if(className) node.className=className; return node;
}
function showError(id, message){ const node=$(id); node.textContent=message||""; node.hidden=!message; }
function formatDate(value){return new Date(value).toLocaleString(undefined,{dateStyle:"medium",timeStyle:"short"});}
function riskPill(value){return el("span",value,"pill "+(color[value]||""));}
function connection(state,label){
 currentHealth=label; $("connection").className="connection "+state; $("connection").replaceChildren(el("i"),document.createTextNode(label)); $("setting-health").textContent=label;
}
function tokenAvailable(){return Boolean(authToken && authToken.expiry>Date.now());}
function b64url(bytes){return btoa(String.fromCharCode(...bytes)).replace(/\+/g,"-").replace(/\//g,"_").replace(/=+$/,"");}
async function signIn(){
 const verifier=b64url(crypto.getRandomValues(new Uint8Array(32)));
 const state=b64url(crypto.getRandomValues(new Uint8Array(24)));
 const challenge=b64url(new Uint8Array(await crypto.subtle.digest("SHA-256",new TextEncoder().encode(verifier))));
 sessionStorage.setItem("pkce",JSON.stringify({verifier,state}));
 const params=new URLSearchParams({client_id:cfg.clientId,response_type:"code",scope:"openid",redirect_uri:location.origin+"/",state,code_challenge:challenge,code_challenge_method:"S256"});
 location.assign(cfg.authDomain+"/oauth2/authorize?"+params);
}
async function initAuth(){
 if(mode!=="aws") return;
 const params=new URLSearchParams(location.search);
 if(params.has("code")||params.has("error")){
  const saved=JSON.parse(sessionStorage.getItem("pkce")||"null");
  sessionStorage.removeItem("pkce");
  history.replaceState({}, "",location.pathname+location.hash);
  if(!saved||params.get("state")!==saved.state||!params.get("code")) throw Error("Sign-in was not completed. Try again.");
  const body=new URLSearchParams({grant_type:"authorization_code",client_id:cfg.clientId,code:params.get("code"),redirect_uri:location.origin+"/",code_verifier:saved.verifier});
  const response=await fetch(cfg.authDomain+"/oauth2/token",{method:"POST",headers:{"Content-Type":"application/x-www-form-urlencoded"},body});
  if(!response.ok) throw Error("Sign-in token exchange failed.");
  const token=await response.json();
  authToken={value:token.access_token,expiry:Date.now()+token.expires_in*1000-30000};
  sessionStorage.setItem("phishguard-token",JSON.stringify(authToken));
 }else{
  try{authToken=JSON.parse(sessionStorage.getItem("phishguard-token")||"null");}catch{authToken=null;}
 }
}
async function api(path, options={}){
 const headers={"Accept":"application/json",...(options.headers||{})};
 if(mode==="aws"){
  if(!tokenAvailable()) throw Error("Sign in to access the cloud API.");
  headers.Authorization="Bearer "+authToken.value;
 }
 let response;
 try{response=await fetch(cfg.apiBase.replace(/\/$/,"")+path,{...options,headers,signal:AbortSignal.timeout(15000),cache:"no-store"});}
 catch{throw Error("Backend unavailable. Check the connection and try again.");}
 let json;try{json=await response.json();}catch{throw Error("The server returned an unexpected response.");}
 if(!response.ok || !json.ok){
  if(response.status===401&&mode==="aws"){authToken=null;sessionStorage.removeItem("phishguard-token");$("auth-button").textContent="Sign in";}
  throw Error(json.error||("Request failed ("+response.status+")."));
 }
 return json.data;
}
async function health(){
 if(mode==="aws"&&!tokenAvailable()){connection("offline","Sign in required");return false;}
 try{const data=await api("/health"); connection("online","Backend online"); $("setting-notification").textContent=mode==="local"?"Local simulation is enabled. No real email is sent.":data.notifications_enabled?"SNS notifications enabled. High-risk alerts require opt-in.":"SNS notifications are disabled.";return true;}
 catch(e){connection("offline","Backend unavailable");showError("global-error",e.message);return false;}
}
function table(target, data){
 const root=$(target); root.replaceChildren();
 if(!data.length){root.append(el("div","No matching scans. Run a scan to see records here.","empty"));return;}
 const wrap=el("div",undefined,"table-wrap"),t=el("table"),head=el("thead"),tr=el("tr");
 ["Scan type","Scan ID","Timestamp","Score","Classification"].forEach(v=>tr.append(el("th",v)));head.append(tr);t.append(head);
 const body=el("tbody");
 data.forEach(r=>{const row=el("tr"); row.append(el("td",categories[r.category]||r.category));const id=el("td",r.scan_id.slice(0,8)+"…");id.title=r.scan_id;row.append(id,el("td",formatDate(r.timestamp)),el("td",r.risk_score+" / 100"));const c=el("td");c.append(riskPill(r.classification));row.append(c);body.append(row);});
 t.append(body);wrap.append(t);root.append(wrap);
}
function bars(target, labels, total, risk=false){
 const root=$(target);root.replaceChildren();
 for(const [label,n] of Object.entries(labels)){
  const row=el("div",undefined,"bar-row");row.append(el("span",label),el("strong",String(n)));
  const progress=el("progress");progress.max=Math.max(total,1);progress.value=n;progress.setAttribute("aria-label",label);if(risk)progress.className=color[label];row.append(progress);root.append(row);
 }
}
function renderAnalytics(data){
 const h=data.risk["HIGH RISK"],s=data.risk.SUSPICIOUS,l=data.risk["LOW INDICATORS"];
 $("total").textContent=data.total;$("high").textContent=h;$("suspicious").textContent=s;$("low").textContent=l;$("donut-total").textContent=data.total;
 const pctH=data.total?h/data.total*100:0,pctS=data.total?(h+s)/data.total*100:0;
 $("donut").style.background=data.total?`conic-gradient(#fb7786 0% ${pctH}%,#f5bb64 ${pctH}% ${pctS}%,#49d8ab ${pctS}% 100%)`:"conic-gradient(#263a52 0% 100%)";
 $("risk-legend").replaceChildren();
 for(const [k,v] of Object.entries(data.risk)){const item=el("div",undefined,"legend-item");item.append(el("span",undefined,"dot "+color[k]),el("span",k),el("b",String(v)));$("risk-legend").append(item);}
 $("analytics-total").textContent=data.total;$("analytics-average").textContent=data.average_score;
 bars("analytics-risk",data.risk,data.total,true);bars("analytics-categories",{"URLs":data.categories.url,"Emails":data.categories.email,"Messages":data.categories.message},data.total);
 $("trend").replaceChildren();const max=Math.max(1,...data.trend.map(x=>x.count));
 data.trend.forEach(x=>{const item=el("div",undefined,"trend-item"),progress=el("progress");progress.max=max;progress.value=x.count;progress.setAttribute("aria-label",x.date);item.append(el("strong",String(x.count)),progress,el("span",x.date.slice(5)));$("trend").append(item);});
}
function filterHistory(){
 const term=$("search").value.toLowerCase().trim(),cat=$("filter-category").value,risk=$("filter-risk").value;
 table("history-table",rows.filter(r=>(!cat||r.category===cat)&&(!risk||r.classification===risk)&&(!term||[r.scan_id,r.timestamp,formatDate(r.timestamp),r.category,r.classification].some(v=>v.toLowerCase().includes(term)))));
}
async function refreshData(version=routeVersion){
 try{const [h,a]=await Promise.all([api("/history"),api("/analytics")]);if(version!==routeVersion)return;rows=h;table("recent",rows.slice(0,5));filterHistory();renderAnalytics(a);}
 catch(e){if(version===routeVersion){showError("global-error",e.message);}}
}
function resetScan(){
 if(scanBusy)return;
 $("scan-content").value="";$("subject").value="";$("notify").checked=false;$("counter").textContent="0 / 12,000";$("result").hidden=true;$("result-empty").hidden=false;showError("scan-error","");result=null;
}
function setupScanner(which){
 const isEmail=which==="email";
 $("scan-title").textContent=names[which];$("scan-description").textContent={url:"Evaluate suspicious link characteristics without opening the link.",email:"Inspect email text for common phishing and social engineering signals.",message:"Check SMS or chat content for common fraud patterns."}[which];
 $("input-help").textContent={url:"Paste the full URL as text.",email:"Paste the subject and message body.",message:"Paste the message exactly as received."}[which];
 $("subject-wrap").hidden=!isEmail;$("content-label").textContent={url:"Suspicious URL",email:"Email body",message:"Message content"}[which];
 $("scan-content").placeholder={url:"https://example.com",email:"Paste the email body here…",message:"Paste an SMS or chat message here…"}[which];
 $("scan-content").rows=which==="url"?4:7; resetScan();
}
async function route(){
 const next=location.hash.slice(1)||"dashboard";const previous=page;page=Object.hasOwn(names,next)?next:"dashboard";
 const version=++routeVersion;
 showError("global-error","");
 document.querySelectorAll(".page").forEach(x=>x.hidden=true);
 const scanner=["url","email","message"].includes(page);
 $(scanner?"scanner":page).hidden=false;$("breadcrumb").textContent=names[page];
 document.querySelectorAll(".nav").forEach(a=>{a.classList.toggle("active",a.dataset.page===page);if(a.dataset.page===page)a.setAttribute("aria-current","page");else a.removeAttribute("aria-current");});
 if(scanner && previous!==page){scanBusy=false;$("analyze").disabled=false;$("analyze").textContent="Analyze content →";setupScanner(page);}
 if(["dashboard","history","analytics"].includes(page)){
  if(await health())await refreshData(version);
 }
}
function renderResult(data){
 result=data;$("result-empty").hidden=true;$("result").hidden=false;
 $("score").textContent=data.risk_score;$("classification").textContent=data.classification;$("classification").className="pill "+color[data.classification];
 const hue={high:"#fb7786",suspicious:"#f5bb64",low:"#49d8ab"}[color[data.classification]];
 $("score-ring").style.background=`conic-gradient(${hue} 0% ${data.risk_score}%,#263a52 ${data.risk_score}% 100%)`;
 $("result-explanation").textContent=data.explanation;$("indicators").replaceChildren();
 if(!data.indicators.length)$("indicators").append(el("p","No configured warning signs matched."));
 data.indicators.forEach(i=>{const row=el("div",undefined,"indicator"),info=el("div");info.append(el("strong",i.name),el("p",i.explanation));row.append(info,el("b","+"+i.weight));$("indicators").append(row);});
 $("recommendations").replaceChildren(...data.recommendations.map(t=>el("li",t)));
 $("notification").textContent=data.notification.message;
}
$("scan-form").addEventListener("submit",async e=>{
 e.preventDefault();if(scanBusy)return;const version=routeVersion;
 scanBusy=true;$("analyze").disabled=true;$("analyze").textContent="Analyzing…";showError("scan-error","");
 try{const data=await api("/scan",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({type:page,content:$("scan-content").value,subject:page==="email"?$("subject").value:"",notify:$("notify").checked})});if(version===routeVersion)renderResult(data);}
 catch(err){if(version===routeVersion)showError("scan-error",err.message);}
 finally{if(version===routeVersion){scanBusy=false;$("analyze").disabled=false;$("analyze").textContent="Analyze content →";}}
});
$("sample").onclick=()=>{if(scanBusy)return;const s=samples[page];$("scan-content").value=s.content;$("subject").value=s.subject||"";$("scan-content").dispatchEvent(new Event("input"));};
$("scan-content").oninput=()=>{$("counter").textContent=$("scan-content").value.length.toLocaleString()+" / 12,000";};
$("clear").onclick=resetScan;
$("download").onclick=()=>{
 if(!result)return;
 const blob=new Blob([JSON.stringify(result,null,2)],{type:"application/json"}),url=URL.createObjectURL(blob),a=el("a");a.href=url;a.download="phishguard-"+result.scan_id+".json";document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),5000);
};
document.querySelectorAll("[data-go]").forEach(b=>b.onclick=()=>{location.hash=b.dataset.go;});
["search","filter-category","filter-risk"].forEach(id=>$(id).addEventListener(id==="search"?"input":"change",filterHistory));
$("refresh-history").onclick=()=>refreshData();$("refresh-analytics").onclick=()=>refreshData();$("check-health").onclick=()=>{showError("global-error","");health();};
window.addEventListener("hashchange",route);
(async()=>{
 $("mode-badge").textContent=mode==="local"?"LOCAL MODE":"AWS CLOUD";
 $("setting-mode").textContent=mode==="local"?"Local · SQLite":"AWS · DynamoDB";
 $("setting-api").textContent=cfg.apiBase||location.origin;
 $("setting-auth").textContent=mode==="local"?"Loopback-only local server":"Amazon Cognito JWT";
 $("setting-notification").textContent=mode==="local"?"High-risk notifications are simulated; no email is sent.":"Sign in to check the cloud notification configuration.";
 if(mode==="aws"){
  $("auth-button").hidden=false;
  try{await initAuth();}catch(e){showError("global-error",e.message);}
  $("auth-button").textContent=tokenAvailable()?"Sign out":"Sign in";
  $("auth-button").onclick=async()=>{try{if(tokenAvailable()){sessionStorage.removeItem("phishguard-token");authToken=null;location.assign(cfg.authDomain+"/logout?"+new URLSearchParams({client_id:cfg.clientId,logout_uri:location.origin+"/"}));}else await signIn();}catch(e){showError("global-error",e.message);}};
 }
 await route();if(!["dashboard","history","analytics"].includes(page))await health();
})();
