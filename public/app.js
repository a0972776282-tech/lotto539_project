'use strict';
const $=id=>document.getElementById(id);
let currentVersion=null, appVersion=null, busy=false, latestSnapshot=null;
function ballNodes(numbers, small=false){return numbers.map(n=>{const el=document.createElement('span');el.className='ball';el.textContent=String(n).padStart(2,'0');return el;});}
function numbersLine(label, nums, matched=[]){const p=document.createElement('p');p.append(label+' ');const span=document.createElement('span');span.className='numbers';nums.forEach(n=>{const s=document.createElement('span');s.textContent=String(n).padStart(2,'0');if(matched.includes(n))s.className='match';span.append(s,' ');});p.append(span);return p;}
function render(d){
 const r=d.report;latestSnapshot=d;
 $('reference-date').textContent=d.reference_date.replaceAll('-','/');
 $('reference-balls').replaceChildren(...ballNodes(r.reference_numbers));
 $('method').textContent=`依最近 ${r.selected_window} 期出現次數選出五個號碼；同次數按號碼排序。`;
 $('latest-date').textContent=`${r.latest_date} · 第 ${r.latest_issue} 期`;
 $('latest-balls').replaceChildren(...ballNodes(d.recent[0].numbers));
 $('test-range').textContent=`最後 ${r.test_periods} 期測試：${r.test_start} 至 ${r.test_end}`;
 $('mean').textContent=r.selected_test_mean_hits.toFixed(3);
 $('windows').replaceChildren(...r.windows.map(w=>{const tr=document.createElement('tr');[w.window+' 期',w.validation_mean_hits.toFixed(3),w.test_mean_hits.toFixed(3),(w.test_two_plus_rate*100).toFixed(1)+'%'].forEach(v=>{const td=document.createElement('td');td.textContent=v;tr.append(td);});return tr;}));
 $('evaluation-note').textContent=`前段 ${r.validation_periods} 期選窗，最後 ${r.test_periods} 期測試。${r.note}`;
 $('monthly-title').textContent=`${d.month.replace('-',' 年 ')} 月逐期結果`;
 const total=d.monthly.reduce((s,x)=>s+x.hits,0);
 $('monthly-summary').textContent=d.monthly.length?`${d.monthly.length} 期 · 平均對中 ${(total/d.monthly.length).toFixed(3)} 顆`:'本月尚無可顯示的開獎結果。';
 $('monthly').replaceChildren(...[...d.monthly].reverse().map(row=>{const card=document.createElement('article');card.className='draw';const head=document.createElement('div');head.className='draw-head';const date=document.createElement('strong');date.textContent=row.date;const count=document.createElement('span');count.className='hit-count';count.textContent=`對中 ${row.hits} 顆`;head.append(date,count);const tag=document.createElement('p');tag.className='tag';tag.textContent=`第 ${row.issue} 期 · ${row.kind} · 視窗 ${row.window} 期`;card.append(head,tag,numbersLine('參考',row.numbers,row.matched),numbersLine('開獎',row.actual,row.matched));return card;}));
 $('recent').replaceChildren(...d.recent.map(row=>{const card=document.createElement('article');card.className='draw';const p=document.createElement('p');p.textContent=`${row.date} · ${row.issue}`;card.append(p,numbersLine('',row.numbers));return card;}));
 $('source').textContent='最近同步來源：'+(r.update_source||'既有資料 / 台灣彩券');
 $('sync').textContent=r.source_checked_at?'雲端同步檢查：'+new Date(r.source_checked_at).toLocaleString('zh-TW',{timeZone:'Asia/Taipei'}):'';
 $('content').hidden=false;
}
async function getJSON(name){const res=await fetch(`${name}?t=${Date.now()}`,{cache:'no-store'});if(!res.ok)throw new Error(`HTTP ${res.status}`);return res.json();}
async function check(){
 if(busy)return;busy=true;$('refresh').disabled=true;
 try{
  const v=await getJSON('version.json');
  if(appVersion&&appVersion!==v.app_version){const url=new URL(location.href);url.searchParams.set('v',v.app_version);location.replace(url.href);return;}
  if(currentVersion!==v.version){const d=await getJSON('data.json');render(d);currentVersion=v.version;}
  appVersion=v.app_version;
  $('connection').textContent='已連線 · 自動檢查中';
  $('checked').textContent='頁面檢查：'+new Date().toLocaleString('zh-TW',{timeZone:'Asia/Taipei'});
  const today=new Intl.DateTimeFormat('en-CA',{timeZone:'Asia/Taipei',year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date());
  const age=(Date.parse(today)-Date.parse(latestSnapshot.report.latest_date))/86400000;
  const warning=age>2?'資料已超過兩天未更新，請核對官方最新開獎。':latestSnapshot.reference_date<today?'參考日期已過，正在等候新的開獎資料。':'';
  $('error').textContent=warning;$('error').hidden=!warning;
 }catch(e){$('connection').textContent='更新失敗';$('error').textContent='目前無法取得最新資料。'+(latestSnapshot?'保留上次畫面，請留意資料日期。':'請確認網路後重試。');$('error').hidden=false;}
 finally{busy=false;$('refresh').disabled=false;}
}
$('refresh').addEventListener('click',check);
document.addEventListener('visibilitychange',()=>{if(!document.hidden)check();});
window.addEventListener('online',check);window.addEventListener('pageshow',check);
setInterval(()=>{if(!document.hidden)check();},60000);check();
