/* Read-only view of stored results. No requests, payroll writes or AI calls. */
'use strict';
(() => {
    const dashboard=document.getElementById('control-dashboard');if(!dashboard)return;
    const panel=document.createElement('section');panel.className='dash-panel people-summary';panel.id='people-summary';
    panel.innerHTML=`<header><div><span class="panel-code">PEOPLE / ATTENDANCE TOTALS</span><h2>Từ từng tin nhắn, đến tổng của từng người.</h2></div><span class="summary-orbit" aria-hidden="true"></span></header>
      <div class="summary-top"><p id="people-scope">Đang đọc kết quả của phiên gần nhất…</p><span id="people-status">CHỜ DỮ LIỆU</span></div>
      <div class="people-kpis"><article><span>Nhân sự có kết quả</span><strong id="people-count">—</strong><i aria-hidden="true"></i></article><article><span>Tổng OT thực tế · phút</span><strong id="people-ot">—</strong><i aria-hidden="true"></i></article><article><span>Tổng ngày nghỉ</span><strong id="people-leave">—</strong><i aria-hidden="true"></i></article><article><span>Dòng chờ kiểm tra · chưa cộng</span><strong id="people-held">—</strong><i aria-hidden="true"></i></article></div>
      <div class="people-tools"><div class="people-filters" role="group" aria-label="Nhóm nhân sự"><button type="button" data-people-filter="all" aria-pressed="true">Tất cả</button><button type="button" data-people-filter="official" aria-pressed="false">Chính thức</button><button type="button" data-people-filter="contractor" aria-pressed="false">CTV</button></div><label>Tìm người<input id="people-search" type="search" placeholder="Tên hoặc mã nhân sự" autocomplete="off"></label><button type="button" id="people-evidence">Mở phiên để đối chiếu ↗</button></div>
      <div class="people-table-wrap"><table><caption class="people-caption">Tổng theo người · kết quả đã lưu, tách riêng dòng cần kiểm tra</caption><thead><tr><th scope="col" hidden>Mã / định danh</th><th scope="col">Họ tên</th><th scope="col">Nhóm</th><th scope="col">Tổng OT (phút)</th><th scope="col">Tổng ngày nghỉ</th><th scope="col">Số sự kiện</th></tr></thead><tbody id="people-rows"></tbody></table></div>
      <footer hidden><span class="people-signal" aria-hidden="true"></span><p id="people-note">Chỉ cộng các dòng đủ điều kiện của phiên; không cộng dồn nhiều tháng. Hiệu ứng ánh sáng minh họa, số liệu chỉ đổi khi kết quả đổi.</p></footer>`;
    dashboard.querySelector('.dash-metrics').after(panel);
    const $=id=>document.getElementById(id),number=new Intl.NumberFormat('vi-VN',{maximumFractionDigits:2});
    const escape=value=>String(value??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
    const rosterWarning=document.createElement('p');rosterWarning.id='people-roster-warning';rosterWarning.className='people-roster-warning';rosterWarning.hidden=true;panel.querySelector('.summary-top').after(rosterWarning);
    const rosterActions=document.createElement('div');rosterActions.className='people-file-tools';rosterActions.hidden=true;
    rosterActions.innerHTML='<button type="button" data-roster-go="employees">Kiểm tra danh sách nhân viên</button><button type="button" data-roster-go="export">Tạo phiên theo danh sách hiện tại</button>';
    rosterWarning.after(rosterActions);
    rosterActions.addEventListener('click',event=>{const button=event.target.closest('[data-roster-go]');if(button)document.querySelector('.nav [data-section="'+button.dataset.rosterGo+'"]').click();});
    let current=null,filter='official',people=[],held=0;
    let pageIndex=0,pageKey='';const pageSize=6;
    let workbook=null,uploaded=false,workbookRequest=0;
    const fileTools=document.createElement('div');fileTools.className='people-file-tools';
    fileTools.innerHTML='<button type="button" id="people-read-file">Đọc file Excel để hiển thị</button><input type="file" id="people-workbook-file" accept=".xlsx" hidden><button type="button" id="people-session-file">Dùng file của phiên đang xem</button>';
    panel.querySelector('.people-tools').after(fileTools);
    const pager=document.createElement('nav');pager.className='people-pagination';pager.setAttribute('aria-label','Trang nhân viên');
    pager.innerHTML='<span id="people-page-status" role="status" aria-live="polite"></span><button type="button" id="people-page-prev">← Trước</button><button type="button" id="people-page-next">Sau →</button>';
    panel.querySelector('.people-table-wrap').after(pager);
    const sumField=(items,key)=>items.some(p=>p[key]===null)?'—':number.format(items.reduce((sum,p)=>sum+p[key],0));
    function draw(){
        panel.querySelector('header h2').textContent=filter==='official'?'Chấm công — Nhân viên chính thức':filter==='contractor'?'CTV — Tổng theo từng người':'Tổng hợp nhân sự — tách riêng chính thức và CTV';
        const query=$('people-search').value.trim().toLocaleLowerCase('vi');
        const visible=people.filter(p=>(filter==='all'||p.classification===filter)&&(!query||(p.name+' '+p.id).toLocaleLowerCase('vi').includes(query)));
        const complete=!!workbook||current?.mode==='demo';
        $('people-count').textContent=complete?number.format(visible.length):'—';
        $('people-ot').textContent=complete?sumField(visible,'ot'):'—';
        $('people-leave').textContent=complete?sumField(visible,'leave'):'—';
        $('people-held').textContent=complete?number.format(held):'—';
        const nextKey=JSON.stringify([filter,query,current?.session?.session_id,uploaded]);
        if(pageKey!==nextKey){pageIndex=0;pageKey=nextKey;}
        pageIndex=Math.min(pageIndex,Math.max(0,Math.ceil(visible.length/pageSize)-1));
        const start=pageIndex*pageSize,pageRows=visible.slice(start,start+pageSize);
        $('people-page-status').textContent=visible.length?`${start+1} - ${start+pageRows.length} / ${number.format(visible.length)}`:'0 / 0';
        $('people-page-prev').disabled=pageIndex===0;
        $('people-page-next').disabled=start+pageSize>=visible.length;
        pager.hidden=visible.length<=pageSize;
        panel.dataset.groupFilter=filter;
        panel.querySelector('thead th:nth-child(3)').hidden=filter!=='all';
        const maximum=Math.max(1,...visible.map(p=>p.ot));
        $('people-rows').innerHTML=visible.length?pageRows.map((p,i)=>`<tr data-visual-style="--person-delay:-${i%8*.65}s"><td hidden><code>${escape(p.id)}</code></td><th scope="row"><details class="person-details"><summary>${escape(p.name)}</summary><div><code>${escape(p.id)}</code><br><span>${p.classification==='official'?'Ch\u00ednh th\u1ee9c':'CTV'}</span></div></details></th><td ${filter==='all'?'':'hidden'}><span class="people-group ${p.classification}">${p.classification==='official'?'Chính thức':'CTV'}</span></td><td class="people-ot-cell"><strong>${p.ot===null?'—':number.format(p.ot)}</strong><span class="people-ot-track" aria-hidden="true"><i data-visual-style="width:${Math.max(0,p.ot||0)/maximum*100}%"></i></span></td><td class="people-number">${p.leave===null?'—':number.format(p.leave)}</td><td class="people-number">${p.count}</td></tr>`).join(''):`<tr><td colspan="6" class="people-empty">${complete?'Không có người phù hợp với bộ lọc.':'Xuất Excel từ phiên này hoặc chọn file chấm công để hiển thị đúng các sheet.'}</td></tr>`;
        const headings=Array.from(panel.querySelectorAll('thead th'),cell=>cell.textContent);
        panel.querySelectorAll('#people-rows tr').forEach(row=>{
            Array.from(row.cells).forEach((cell,index)=>{if(cell.colSpan===1)cell.dataset.label=headings[index];});
        });
        applyNeuralStyles(panel);
        panel.querySelectorAll('[data-people-filter]').forEach(button=>button.setAttribute('aria-pressed',String(button.dataset.peopleFilter===filter)));
        $('people-evidence').disabled=uploaded||!current?.session||current?.mode!=='live';
        showRosterGuidance();
    }
    function showRosterGuidance(){
        if(current?.mode==='demo'){rosterWarning.hidden=true;rosterActions.hidden=true;return;}
        const official=people.filter(p=>p.classification==='official').length;
        const contractors=people.filter(p=>p.classification==='contractor').length;
        const pendingOfficial=(current?.rows||[]).filter(r=>r.display?.pending_official).length;
        let warning='';
        if(!uploaded&&current?.currentRosterActive===0)
            warning='Danh sách nhân viên chính thức đang trống. Tài khoản quản trị không thay thế danh sách nhân viên. Vào Nhân viên để nhập danh sách, sau đó tạo phiên mới.';
        else if(!uploaded&&current?.rosterActive===0&&current?.currentRosterActive>0)
            warning='Phiên đang xem được tạo khi danh sách chính thức còn trống. Danh sách hiện đã có nhân viên; hãy tạo phiên mới để áp dụng. File Excel cũ giữ nguyên phân nhóm của phiên.';
        else if(!uploaded&&Number.isInteger(current?.rosterRevision)&&Number.isInteger(current?.currentRosterRevision)&&current.rosterRevision!==current.currentRosterRevision)
            warning='Danh sách nhân viên đã thay đổi sau khi tạo phiên này. Tạo phiên mới để dùng danh sách hiện tại; file cũ không tự đổi phân nhóm.';
        else if(!uploaded&&workbook&&!official&&pendingOfficial)
            warning=`Có ${pendingOfficial} dòng chính thức đang chờ kiểm tra nên chưa có trong tổng kết. Mở phiên để đối chiếu tin nguồn và xác nhận các dòng đủ căn cứ.`;
        else if(workbook&&!official&&contractors)
            warning='File Excel đang xem có kết quả CTV nhưng không có tổng chính thức. Nếu có người bị xếp sai nhóm, đối chiếu họ tên/tên thường dùng trong Nhân viên rồi tạo phiên mới. Không chuyển toàn bộ CTV sang chính thức.';
        rosterWarning.textContent=warning;rosterWarning.hidden=!warning;rosterActions.hidden=!warning||uploaded;
    }
    function showWorkbook(value){
        workbook=value;people=value.people||[];held=value.pending||0;rosterWarning.hidden=true;
        $('people-scope').textContent=`Nguồn bảng: ${value.filename} · Chính thức: 2_CHAM_CONG / 3_TONG_KET · CTV: 5_CTV`;
        $('people-status').textContent='HIỂN THỊ TỪ FILE EXCEL';
        $('people-note').textContent=value.missing_cached_values?'Có ô công thức chưa lưu giá trị trong file: hiển thị —, không tự đoán thành 0. Mở và lưu lại bằng Excel rồi chọn lại file.':'';
        $('people-note').closest('footer').hidden=!value.missing_cached_values;
        draw();
    }
    async function useSessionFile(){
        const request=++workbookRequest;
        if(uploaded)return;
        workbook=null;people=[];held=0;draw();
        if(current?.mode==='demo'){people=current.peopleSummary?.people||[];held=current.peopleSummary?.pending||0;draw();return;}
        if(!current?.session)return;
        try{
            const response=await fetch((window.NeuralCloud ? '/api/sessions/' : '/api/export/')+encodeURIComponent(current.session.session_id)+'/workbook-summary');
            const payload=await response.json();if(request!==workbookRequest||uploaded)return;
            if(!response.ok||payload.success!==true)throw Error(payload.error||'Không đọc được file Excel.');
            if(payload.data.available)showWorkbook(payload.data);
            else{$('people-status').textContent='CHƯA CÓ FILE EXCEL ĐÃ XUẤT';draw();}
        }catch(error){if(request===workbookRequest&&!uploaded){rosterWarning.hidden=false;rosterWarning.textContent=error.message;$('people-status').textContent='CHƯA ĐỌC ĐƯỢC FILE EXCEL';}}
    }
    window.addEventListener('dashboard:summary',event=>{
        current=event.detail;if(uploaded)return;panel.dataset.stale='false';
        const session=current.session,complete=['review','ready','exported'].includes(session?.status);
        $('people-scope').textContent=session?`Phiên đang xem · ${String(session.month).padStart(2,'0')}/${session.year} · ${session.session_id}`:'Chưa có phiên phân tích. Chọn tháng và phân tích trong tab Xuất công.';
        rosterWarning.hidden=true;
        $('people-status').textContent=current.mode==='demo'?'DỮ LIỆU GIẢ LẬP':!complete?'CHỜ PHÂN TÍCH XONG':held?'CÒN DÒNG CẦN KIỂM TRA':'ĐÃ CÓ KẾT QUẢ';
        panel.dataset.review=String(held>0);useSessionFile();
    });
    $('people-read-file').addEventListener('click',()=>$('people-workbook-file').click());
    $('people-workbook-file').addEventListener('change',async()=>{
        const file=$('people-workbook-file').files[0];if(!file)return;
        const request=++workbookRequest,body=new FormData();body.append('file',file);
        $('people-read-file').disabled=true;
        try{
            const response=await fetch('/api/dashboard/workbook-summary',{method:'POST',headers:{'X-CSRF-Token':document.querySelector('meta[name="csrf-token"]').content},body});
            const payload=await response.json();if(request!==workbookRequest)return;
            if(!response.ok||payload.success!==true)throw Error(payload.error||'Không đọc được file.');
            uploaded=true;showWorkbook(payload.data);
        }catch(error){rosterWarning.hidden=false;rosterWarning.textContent=error.message;}
        finally{$('people-read-file').disabled=false;$('people-workbook-file').value='';}
    });
    $('people-session-file').addEventListener('click',()=>{uploaded=false;useSessionFile();});
    window.addEventListener('dashboard:summary-stale',()=>{panel.dataset.stale='true';$('people-status').textContent='CHƯA LÀM MỚI ĐƯỢC · DỮ LIỆU CÓ THỂ CŨ';});
    window.addEventListener('dashboard:summary-fresh',()=>{if(panel.dataset.stale==='true'&&current)window.dispatchEvent(new CustomEvent('dashboard:summary',{detail:current}));});
    panel.addEventListener('click',event=>{const button=event.target.closest('[data-people-filter]');if(button){filter=button.dataset.peopleFilter;draw();}});
    $('people-search').addEventListener('input',draw);
    $('people-page-prev').addEventListener('click',()=>{pageIndex--;draw();});
    $('people-page-next').addEventListener('click',()=>{pageIndex++;draw();});
    $('people-evidence').addEventListener('click',()=>document.getElementById('dash-open-evidence')?.click());
    draw();
})();
