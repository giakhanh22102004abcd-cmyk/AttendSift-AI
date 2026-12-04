'use strict';
const EXPORT_ACCEPTANCE_MESSAGE='Hãy tích “Tôi đồng ý tạo bản tạm” trước khi tạo bảng; lịch sử tin nhắn chưa được xác minh đầy đủ.';
const $=id=>document.getElementById(id);let sid=null,current=null,selected=null;
const csrf=document.querySelector('meta[name="csrf-token"]').content;
const status=(text,kind='info')=>{$('status').textContent=text;$('notice').hidden=!text;$('notice').dataset.kind=kind;};
async function api(path,data){const response=await fetch(path,{method:data===undefined?'GET':'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':csrf},body:data===undefined?undefined:JSON.stringify(data)});if(response.status===401){location.assign('/login');throw Error('Cần đăng nhập.');}const value=await response.json();if(!response.ok||!value.success){const error=Error(value.error||'Thao tác thất bại.');error.retryable=value.retryable===true;throw error;}return value.data;}
const month=id=>{const [year,month]=$ (id).value.split('-').map(Number);return {month,year};};
function article(parent,title,content){const node=document.createElement('article'),strong=document.createElement('strong'),pre=document.createElement('pre');strong.textContent=title;pre.textContent=content;node.append(strong,pre);parent.append(node);return node;}
function bind(id,action){$(id).addEventListener('click',async()=>{const button=$(id);button.disabled=true;try{await action();}catch(error){status(error.message,'error');}finally{button.disabled=false;}});}
const headerActions=document.createElement('div');headerActions.className='header-actions';
const version=$('appVersion');version.textContent='Bộ phận AI · Nhóm phát triển';headerActions.append(version);
const rosterPanel=document.createElement('div');rosterPanel.className='roster-export-note';
rosterPanel.innerHTML='<p id="exportRosterStatus" role="status">Phân nhóm theo danh sách nhân viên tại lúc tạo phiên.</p><button type="button" id="manageExportRoster">Kiểm tra danh sách nhân viên</button>';
$('acceptRisk').closest('label').before(rosterPanel);
$('manageExportRoster').addEventListener('click',()=>document.querySelector('.nav [data-section="employees"]').click());
async function loadRosterStatus(){
 const roster=await api('/api/employees'),count=roster.employees.filter(p=>p.active).length;
 $('exportRosterStatus').textContent=count?`Danh sách chính thức: ${count} nhân viên đang hoạt động. Tạo phiên mới sau khi thay đổi danh sách; báo cáo cũ giữ nguyên phân nhóm.`:'Chưa có nhân viên chính thức. Nhập danh sách trước khi tạo bảng; nếu xác nhận danh sách trống, người xác định được sẽ được xếp CTV.';
 rosterPanel.dataset.empty=String(count===0);
}
const logout=document.createElement('button');logout.id='logout';logout.textContent='Đăng xuất';headerActions.append(logout);document.querySelector('body > .header').append(headerActions);
async function loadConfig(){
 const config=await api('/api/config');
 $('roomName').textContent=config.room.room_name||config.room.room_id||'Chưa chọn nhóm';
 $('chatworkStatus').textContent=config.has_chatwork_key?'Đã kết nối Chatwork.':'Chưa kết nối Chatwork.';
 $('aiStatus').textContent=config.has_ai_key?'Đã kết nối dịch vụ phân tích.':'Chưa kết nối dịch vụ phân tích.';
 $('provider').value=config.ai_provider;
 $('model').value=config.ai_model||'';
 updateProviderAddress();
 return config;
}
function updateProviderAddress(){$('baseUrl').value=({gemini:'https://generativelanguage.googleapis.com/v1beta',openai:'https://api.openai.com/v1',anthropic:'https://api.anthropic.com/v1'})[$('provider').value];}
for(const id of ['chatworkForm','aiForm'])$(id).addEventListener('submit',event=>event.preventDefault());
$('provider').addEventListener('change',()=>{$('model').value='';updateProviderAddress();});
bind('saveAI',async()=>{status('Đang kiểm tra kết nối AI…');await api('/api/config/ai',{provider:$('provider').value,model:$('model').value,api_key:$('aiKey').value});$('aiKey').value='';await loadConfig();status('Đã kiểm tra và lưu kết nối AI.');});
bind('saveChatwork',async()=>{status('Đang kiểm tra Chatwork…');await api('/api/config/chatwork',{api_key:$('chatworkKey').value});$('chatworkKey').value='';await loadConfig();$('roomsButton').click();status('Đã kiểm tra và lưu kết nối Chatwork.');});
document.querySelectorAll('[data-go]').forEach(button=>button.addEventListener('click',()=>document.querySelector('[data-section="'+button.dataset.go+'"]').click()));
document.querySelectorAll('[data-section]').forEach(button=>{button.dataset.tab=button.dataset.section;button.addEventListener('click',()=>{const tab=button.dataset.tab;status('');document.querySelectorAll('[data-section]').forEach(item=>{const active=item===button;item.classList.toggle('active',active);item.setAttribute('aria-current',active?'page':'false');});document.body.dataset.page=tab;['sync','export','history','settings','employees'].forEach(id=>{$(id).hidden=id!==tab;$(id).classList.toggle('active',id===tab);});if(tab==='employees')globalThis.personnelUI.load().catch(error=>status(error.message));if(tab==='export')loadRosterStatus().catch(error=>status(error.message,'error'));if(tab==='settings')loadConfig().catch(error=>status(error.message));if(tab==='sync'&&!messageDataLoaded)loadMessages().catch(error=>status('Không tải được tin đã lưu: '+error.message));});});
bind('logout',async()=>{await api('/logout',{});location.assign('/login');});
bind('syncButton',async()=>{
 status('Đang đồng bộ…');
 const result=await api('/api/sync',{});
 $('lastSync').textContent=new Date().toLocaleString('vi-VN');
 // Sync and listing are distinct operations. Do not require a second button click.
 try {
  const loaded=await loadMessages();
  status(`Đồng bộ: ${result.received} tin nhận, ${result.added} tin mới, ${result.updated} tin sửa. ${loaded ? 'Danh sách đã làm mới.' : 'Đang chờ tải danh sách.'} API chỉ trả cửa sổ gần nhất.`);
 } catch(error) {
  status(`Đã đồng bộ ${result.received} tin nhưng chưa tải được danh sách: ${error.message}. Hãy bấm “Lọc tin nhắn” để thử lại.`);
 }
});
let cachedMessages=[];
let messageDataLoaded=false;
let messageRequestId=0;
const vnDateFormatter=new Intl.DateTimeFormat('en-GB',{
 timeZone:'Asia/Ho_Chi_Minh',year:'numeric',month:'2-digit',day:'2-digit'
});
const vnTimeFormatter=new Intl.DateTimeFormat('en-GB',{
 timeZone:'Asia/Ho_Chi_Minh',year:'numeric',month:'2-digit',day:'2-digit',
 hour:'2-digit',minute:'2-digit',second:'2-digit',hourCycle:'h23'
});
function messageTime(raw){
 if(raw===null||raw===undefined||raw==='')return '';
 const date=new Date(raw);
 if(Number.isNaN(date.getTime()))return String(raw);
 const parts=Object.fromEntries(vnTimeFormatter.formatToParts(date).map(part=>[part.type,part.value]));
 return `${parts.day}/${parts.month}/${parts.year} ${parts.hour}:${parts.minute}:${parts.second}`;
}
function messageDay(raw){
 const date=new Date(raw);
 if(Number.isNaN(date.getTime()))return null;
 const parts=Object.fromEntries(vnDateFormatter.formatToParts(date).map(part=>[part.type,part.value]));
 return `${parts.year}-${parts.month}-${parts.day}`;
}
function emptyMessage(text,warning=false){
 const line=document.createElement('p');
 line.className=warning?'warning':'empty';
 line.textContent=text;
 $('messages').replaceChildren(line);
}
function renderMessages(){
 const start=$('messageStart').value,end=$('messageEnd').value;
 if(start&&end&&start>end){
  emptyMessage('Khoảng ngày không hợp lệ: “Từ ngày” phải trước hoặc bằng “Đến ngày”. Hãy sửa lại ngày hoặc xóa bộ lọc.',true);
  $('messageViewSummary').textContent=`Đã tải ${cachedMessages.length} tin; chưa lọc vì khoảng ngày bị ngược.`;
  return;
 }
 const sender=$('messageSender').value.trim().toLocaleLowerCase('vi');
 const keyword=$('messageKeyword').value.trim().toLocaleLowerCase('vi');
 const messages=cachedMessages.filter(message=>{
  const day=messageDay(message.send_time);
  return day!==null&&(!start||day>=start)&&(!end||day<=end)
   &&String(message.name||'').toLocaleLowerCase('vi').includes(sender)
   &&String(message.body||'').toLocaleLowerCase('vi').includes(keyword);
 }).sort((a,b)=>Date.parse(b.send_time)-Date.parse(a.send_time)
  ||String(b.message_id||'').localeCompare(String(a.message_id||''),'en',{numeric:true}));
 $('messageViewSummary').textContent=`Đang hiển thị ${messages.length}/${cachedMessages.length} tin đã tải trong kỳ · Mới nhất trước.`;
 if(!messages.length){
  emptyMessage(cachedMessages.length
   ?'Có tin đã lưu nhưng không có tin khớp bộ lọc hiện tại. Hãy kiểm tra ngày, tháng, tên người gửi hoặc từ khóa.'
   :'Chưa có tin đã lưu trong kỳ này. Kiểm tra nhóm, tháng xem rồi thử đồng bộ.');
  return;
 }
 const table=document.createElement('table'),head=document.createElement('thead'),tr=document.createElement('tr');
 for(const title of ['Thời gian','Người gửi','Nội dung gốc']){
  const th=document.createElement('th');th.textContent=title;tr.append(th);
 }
 head.append(tr);table.append(head);
 const body=document.createElement('tbody');
 for(const message of messages){
  const row=document.createElement('tr');
  for(const [index,value] of [messageTime(message.send_time),message.name,message.body].entries()){
   const cell=document.createElement('td');
   if(index===2){
    const detail=document.createElement('details'),summary=document.createElement('summary'),content=document.createElement('p');
    summary.textContent='Nhấn để xem tin nhắn';content.textContent=value??'';
    content.style.whiteSpace='pre-wrap';detail.append(summary,content);cell.append(detail);
   }else cell.textContent=value??'';
   if(index===0)cell.style.whiteSpace='nowrap';
   if(index===2)cell.className='message-body';row.append(cell);
  }
  body.append(row);
 }
 table.append(body);$('messages').replaceChildren(table);
}
async function loadMessages(){
 const data=month('sourceMonth');
 if(!Number.isInteger(data.month)||data.month<1||data.month>12||!Number.isInteger(data.year)){
  throw Error('Hãy chọn tháng cần xem hợp lệ.');
 }
 const requestId=++messageRequestId;
 const result=await api(`/api/messages?month=${data.month}&year=${data.year}`);
 if(requestId!==messageRequestId)return false; // Do not show a stale month after a faster response.
 cachedMessages=Array.isArray(result.messages)?result.messages:[];
 messageDataLoaded=true;
 renderMessages();
 return true;
}
bind('messagesButton',async()=>{
 await loadMessages();
 status(`Đã tải ${cachedMessages.length} tin trong kỳ; ${cachedMessages.filter(message=>messageDay(message.send_time)?.startsWith($('sourceMonth').value)).length} tin gửi trong tháng.`);
});
for(const id of ['messageSender','messageKeyword','messageStart','messageEnd']){
 $(id).addEventListener('input',renderMessages);
}
$('sourceMonth').addEventListener('change',()=>{
 // Date filters from another month must not silently hide this month's results.
 $('messageStart').value='';$('messageEnd').value='';
 loadMessages().then(()=>status('Đã cập nhật tin theo tháng xem.'))
  .catch(error=>status(`Không tải được tin nhắn: ${error.message}`));
});
async function loadSession(){
 current=await api('/api/sessions/'+sid);
 $('reviewPanel').hidden=false;
 $('step2').classList.add('active');
 $('exportMonth').value=current.year+'-'+String(current.month).padStart(2,'0');
 renderResults();
 $('progress').textContent='Đã xử lý '+current.progress.completed+'/'+current.progress.total+' tin · '+current.status;
}
function renderResults(){
 const active=current.results.filter(event=>!event.is_excluded);
 const pending=active.filter(event=>event.display?.pending);
 $('exportButton').disabled=!['ready','review','exported'].includes(current.status);
 $('reviewSummary').textContent=active.length+' dòng · '+pending.length+' dòng sẽ chuyển sang sheet 4 Excel (không tính công)';
 const rows=$('reviewFilter').value==='pending'?pending:active;
 $('results').replaceChildren();
 if(!rows.length){const text=document.createElement('p');text.className='empty';text.textContent=pending.length?'Không có dòng phù hợp.':'Không còn dòng cần kiểm tra. Chọn “Tất cả kết quả” để xem bảng.';$('results').append(text);return;}
 const table=document.createElement('table'),head=document.createElement('thead'),titles=document.createElement('tr');
 for(const title of ['Nhân viên','Nhóm','Ngày','Sự kiện','OT (phút)','Không bù','Trạng thái','']){const th=document.createElement('th');th.textContent=title;titles.append(th);}head.append(titles);table.append(head);
 const body=document.createElement('tbody');
 for(const event of rows){const row=document.createElement('tr');for(const value of [event.employee_name,({official:'Chính thức',contractor:'CTV',unresolved:'Cần kiểm tra'})[event.classification]||'Phiên cũ',event.event_date,event.event_type,event.ot_minutes||0,event.minutes_not_compensated||0,event.display?.label||'']){const cell=document.createElement('td');cell.textContent=value;row.append(cell);}const cell=document.createElement('td'),button=document.createElement('button');button.textContent='Xem / sửa';button.addEventListener('click',()=>openReview(event));cell.append(button);row.append(cell);body.append(row);}
 table.append(body);$('results').append(table);
}
$('reviewFilter').addEventListener('change',()=>{if(current)renderResults();});
async function createFreshAttendanceSession(){
 const selection={...month('exportMonth'),accept_risk:$('acceptRisk').checked,...await globalThis.personnelUI.confirmRoster()};
 status('Đang lấy tin nhắn mới nhất từ Chatwork trước khi tạo bảng…');
 await api('/api/sync',{});
 messageDataLoaded=false;
 const value=await api('/api/sessions',selection);
 return value;
}
async function analyzeBatch(sessionId){
 for(let attempt=0;;attempt++){
  try{return await api('/api/sessions/'+sessionId+'/analyze',{});}
  catch(error){
   if(!error.retryable||attempt>=3)throw Error(error.message+' Tiến độ đã lưu được giữ nguyên. Nhấn tạo bảng / tiếp tục phân tích để thử lại.');
   const delay=3*2**attempt;
   status('AI tạm thời chưa sẵn sàng. Thử lại sau '+delay+' giây ('+(attempt+1)+'/3); giữ nguyên tiến độ.');
   await new Promise(resolve=>setTimeout(resolve,delay*1000));
  }
 }
}
bind('analyzeButton',async()=>{if(!$('acceptRisk').checked){$('acceptRisk').focus();throw Error(EXPORT_ACCEPTANCE_MESSAGE);}const value=await createFreshAttendanceSession();sid=value.session_id;$('exportButton').disabled=true;let running=true;while(running){status('Đang xử lý từng lô; tiến độ được lưu sau mỗi lô.');const progress=await analyzeBatch(sid);$('progress').textContent=`Đã xử lý ${progress.completed}; còn ${progress.remaining} tin`;running=progress.remaining>0;}await loadSession();await downloadAttendanceExcel();status('Đã xuất Excel 5 sheet; các dòng chưa xác minh nằm ở sheet 4 để kiểm tra sau.');});
async function downloadAttendanceExcel(){
 if(!sid)throw Error('Tạo hoặc mở phiên trước.');
 const data=await api(`/api/sessions/${sid}/export`,{});
 $('step3').classList.add('active');$('exportDone').hidden=false;
 $('reviewPanel').hidden=true;
 $('exportFilename').textContent='Cham_cong_'+String(current.month).padStart(2,'0')+'_'+current.year+'.xlsx';
 $('download').href=data.download_url;location.assign(data.download_url);
}
bind('exportButton',downloadAttendanceExcel);
bind('rawButton',async()=>{const response=await fetch('/api/raw',{method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':csrf},body:JSON.stringify(month('exportMonth'))});if(!response.ok){const data=await response.json();throw Error(data.error||'Xuất tin thất bại.');}const blob=await response.blob(),url=URL.createObjectURL(blob),link=document.createElement('a');link.href=url;link.download=`TinNhan_${$('exportMonth').value}.xlsx`;link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);status('Đã xuất tin nguồn.');});
function openReview(event){selected=event;$('reviewSources').replaceChildren();for(const message of current.snapshot.filter(m=>(event.source_message_ids||[]).includes(m.message_id)))article($('reviewSources'),`${message.name} · ${message.send_time}`,message.body);$('reviewIssues').textContent=[...(event.validation_errors||[]),...(event.validation_warnings||[])].join('\n');renderReviewFields(event);globalThis.personnelUI.reviewInputs($('reviewFields'),current.employee_registry,event);$('reviewDialog').showModal();}
bind('confirmReview',async()=>{await api(`/api/sessions/${sid}/review`,{event_id:selected.event_id,changes:reviewChanges()});$('reviewDialog').close();await loadSession();status('Đã lưu xác nhận.');});
bind('excludeReview',async()=>{await api(`/api/sessions/${sid}/review`,{event_id:selected.event_id,exclude:true});$('reviewDialog').close();await loadSession();status('Chỉ giữ tin nguồn cho dòng này.');});
$('closeReview').addEventListener('click',()=>$('reviewDialog').close());
let savedSessions=[],savedActions=[];
function renderHistory(){
 const start=$('historyStart').value,end=$('historyEnd').value,kind=$('historyType').value,outcome=$('historyStatus').value;
 const inRange=item=>{const day=(item.created_at||'').slice(0,10);return (!start||day>=start)&&(!end||day<=end);};
 $('sessions').replaceChildren();$('actions').replaceChildren();
 for(const item of savedSessions.filter(inRange)){
  const row=article($('sessions'),item.month+'/'+item.year+' · '+item.status,item.error_message||item.session_id),button=document.createElement('button');
  button.textContent='Mở phiên';button.addEventListener('click',async()=>{sid=item.session_id;try{await loadSession();document.querySelector('[data-tab="export"]').click();}catch(error){status(error.message,'error');}});row.append(button);
  if(item.status==='exported'){const link=document.createElement('a');link.textContent='Tải Excel';link.href='/api/sessions/'+item.session_id+'/download';row.append(link);}
 }
 for(const item of savedActions.filter(item=>inRange(item)&&(!kind||item.kind===kind)&&(!outcome||item.status===outcome)))article($('actions'),item.created_at+' · '+item.kind+' · '+item.status,item.summary);
 for(const id of ['sessions','actions'])if(!$(id).children.length){const empty=document.createElement('p');empty.className='empty';empty.textContent='Chưa có dữ liệu phù hợp.';$(id).append(empty);}
}
bind('historyButton',async()=>{[savedSessions,savedActions]=await Promise.all([api('/api/sessions'),api('/api/history')]);renderHistory();});
bind('filterHistory',async()=>{renderHistory();});
bind('roomsButton',async()=>{const rooms=await api('/api/rooms');$('rooms').replaceChildren();rooms.forEach(room=>{const option=document.createElement('option');option.value=String(room.room_id);option.textContent=room.name;$('rooms').append(option);});});
bind('roomButton',async()=>{await api('/api/room',{room_id:$('rooms').value});messageDataLoaded=false;cachedMessages=[];await loadConfig();await loadMessages();status('Đã lưu phòng cloud và tải tin nhắn của nhóm đã chọn.');});
const today=new Date();const initial=`${today.getFullYear()}-${String(today.getMonth()+1).padStart(2,'0')}`;$('sourceMonth').value=initial;$('exportMonth').value=initial;

const reviewSpec=[['employee_name','Họ tên','text'],['event_date','Ngày sự kiện','date'],['event_type','Loại sự kiện','text'],['ot_minutes','Số phút OT','number'],['minutes_not_compensated','Phút không bù','number'],['minutes_compensated','Phút đã bù','number'],['leave_days','Số ngày nghỉ','number'],['ot_used_minutes','Phút tăng ca dùng nghỉ bù','number'],['ot_credit_date','Ngày dùng tăng ca nghỉ bù','date'],['identity_evidence','Bằng chứng tên trong tin nguồn','text'],['start_time','Giờ bắt đầu','time'],['end_time','Giờ kết thúc','time'],['reason','Lý do','text'],['event_subtype','Loại nghỉ','text'],['hours_compensation','Hình thức làm bù','text']];
function renderReviewFields(values){$('reviewFields').replaceChildren();for(const [key,title,type] of reviewSpec){const label=document.createElement('label');label.textContent=title;const input=document.createElement('input');input.id='review-'+key;input.type=type;if(type==='number'){input.min='0';input.step='any';}input.value=values[key]??'';label.append(input);$('reviewFields').append(label);}}
function reviewChanges(){const changes={};for(const [key,,type] of reviewSpec){const value=$('review-'+key).value;changes[key]=value===''?null:type==='number'?Number(value):value;}return globalThis.personnelUI.reviewChanges(changes);}
loadConfig().then(config=>{if(config.room?.room_id)return loadMessages();}).catch(error=>status(error.message));
