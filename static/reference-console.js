/* Task-first overview; existing data bindings and actions remain attached. */
'use strict';
(() => {
    const root=document.getElementById('control-dashboard');if(!root)return;
    root.classList.add('reference-console','work-overview');root.dataset.consoleView='neural';
    const nav=document.querySelector('body > .nav'),overview=document.getElementById('dashboard-nav');
    const syncNavigation=()=>{if(root.hidden)return;nav?.querySelectorAll('.nav-item').forEach(button=>{const expected=button===overview;if(button.classList.contains('active')!==expected)button.classList.toggle('active',expected);if(button===overview)button.setAttribute('aria-current','page');});};
    const observer=new MutationObserver(syncNavigation);if(nav)observer.observe(nav,{subtree:true,attributes:true,attributeFilter:['class']});syncNavigation();
    window.addEventListener('pagehide',event=>{if(!event.persisted)observer.disconnect();});
    root.querySelector('.dash-topline h1').textContent='Tổng quan chấm công';
    root.querySelector('.dash-topline p').textContent='Kiểm tra nhân viên, đối chiếu kết quả và xuất bảng công.';
    // The header already names the page; a second label above the title adds no information.
    root.querySelector('.dash-kicker').hidden=true;
    const actions=document.createElement('div');actions.className='overview-actions';
    // One primary action; the three workflow steps live in the journey below, not in a second button row.
    actions.innerHTML='<button type="button" data-dashboard-go="export" class="overview-primary">Tạo / xuất bảng công <span aria-hidden="true">↗</span></button>';
    const people=root.querySelector('.people-summary'),kpis=people.querySelector('.people-kpis');
    kpis.classList.add('overview-kpis');
    const brief=document.createElement('div');brief.className='overview-brief';
    const liveSummary=root.querySelector('.dash-live-summary');liveSummary.before(brief);brief.append(liveSummary,actions);
    brief.after(kpis);kpis.after(people);
    const journey=document.createElement('section');journey.className='overview-journey';
    journey.setAttribute('aria-labelledby','overview-journey-title');
    journey.innerHTML='<header><div><span class="journey-kicker">QUY TRÌNH CHẤM CÔNG</span><h2 id="overview-journey-title">Từ dữ liệu nguồn đến bảng công</h2></div><p>Kiểm tra theo thứ tự. Mỗi bước mở đúng trang cần làm.</p></header><ol><li><button type="button" data-dashboard-go="employees"><span class="journey-number" aria-hidden="true">01</span><span><strong>Chuẩn bị nhân sự</strong><small>Kiểm tra danh sách chính thức và tên thường dùng</small></span><span class="journey-arrow" aria-hidden="true">↗</span></button></li><li><button type="button" data-dashboard-go="sync"><span class="journey-number" aria-hidden="true">02</span><span><strong>Đồng bộ tin nhắn</strong><small>Chọn phòng, kiểm tra tin nguồn trong kỳ</small></span><span class="journey-arrow" aria-hidden="true">↗</span></button></li><li><button type="button" data-dashboard-go="export"><span class="journey-number" aria-hidden="true">03</span><span><strong>Đối chiếu và xuất công</strong><small>Chọn tháng, rà soát dòng nghi vấn, tải Excel</small></span><span class="journey-arrow" aria-hidden="true">↗</span></button></li></ol>';
    brief.after(journey);
    const makeDetails=(id,title,description,nodes)=>{
        const details=document.createElement('details');details.id=id;details.className='overview-details';
        const summary=document.createElement('summary');
        const heading=document.createElement('strong');heading.textContent=title;
        const copy=document.createElement('span');copy.textContent=description;summary.append(heading,copy);
        const body=document.createElement('div');body.className='overview-detail-body';body.append(...nodes);
        details.append(summary,body);root.querySelector('.dashboard-footer').before(details);return details;
    };
    const evidence=makeDetails('overview-evidence','Đối chiếu từng bản ghi','Xem tin nguồn và kết quả phân tích.',[root.querySelector('.interpretation-panel')]);
    const evidenceActions=document.createElement('details');evidenceActions.className='evidence-actions';
    const evidenceActionSummary=document.createElement('summary');evidenceActionSummary.textContent='Thao tác với phiên';
    const evidenceActionButtons=document.createElement('div');
    evidenceActionButtons.append(...evidence.querySelectorAll('.explanation-toolbar>button'));
    evidenceActions.append(evidenceActionSummary,evidenceActionButtons);evidence.querySelector('.explanation-steps').after(evidenceActions);
    const statistics=makeDetails('overview-statistics','Thống kê và nhật ký','Tin nhắn, trạng thái phiên và hoạt động gần đây.',[root.querySelector('.dash-metrics'),root.querySelector('.dash-upper'),root.querySelector('.dash-bottom')]);
    const statBody=statistics.querySelector('.overview-detail-body');
    const statPanels=Array.from(statBody.children),statTabs=document.createElement('div');
    statTabs.className='statistics-tabs';statTabs.setAttribute('role','tablist');statTabs.setAttribute('aria-label','Nội dung thống kê');
    const activateStat=index=>{
        Array.from(statTabs.children).forEach((button,i)=>{button.setAttribute('aria-selected',String(i===index));button.tabIndex=i===index?0:-1;statPanels[i].hidden=i!==index;});
    };
    ['Chỉ số','Biểu đồ','Kết quả'].forEach((label,index)=>{
        const button=document.createElement('button');button.type='button';button.textContent=label;
        button.id='statistics-tab-'+index;button.setAttribute('role','tab');button.setAttribute('aria-controls','statistics-panel-'+index);
        statPanels[index].id='statistics-panel-'+index;statPanels[index].setAttribute('role','tabpanel');statPanels[index].setAttribute('aria-labelledby',button.id);
        button.addEventListener('click',()=>activateStat(index));
        button.addEventListener('keydown',event=>{
            const keys={ArrowRight:(index+1)%3,ArrowLeft:(index+2)%3,Home:0,End:2};
            if(!(event.key in keys))return;event.preventDefault();activateStat(keys[event.key]);statTabs.children[keys[event.key]].focus();
        });
        statTabs.append(button);
    });
    statBody.prepend(statTabs);activateStat(0);
    const motion=root.querySelector('#dash-motion').closest('label');
    const visual=makeDetails('overview-visual','Xem mô phỏng 5D','Mở khi cần xem luồng dữ liệu.',[motion,root.querySelector('.neural-panel')]);
    const stream=visual.querySelector('.process-stream');
    if(stream){
        const more=document.createElement('details');more.className='visual-record-details';
        const label=document.createElement('summary');label.textContent='Chi tiết bản ghi minh họa';
        more.append(label,stream);visual.querySelector('.neural-footer').before(more);
    }
    const visualTools=makeDetails('overview-visual-tools','Tùy chọn mô hình 5D','Hiệu ứng và chi tiết bản ghi.',[motion,...visual.querySelectorAll('.visual-record-details')]);
    visual.open=true;
    // Supplementary file tools are available on demand instead of crowding the roster.
    const fileTools=people.querySelectorAll('.people-file-tools')[1];
    if(fileTools){
        const details=document.createElement('details');details.className='people-file-options';
        const summary=document.createElement('summary');summary.textContent='Chi tiết nguồn / Excel';
        people.querySelector('header').append(people.querySelector('#people-status'));
        details.append(summary,people.querySelector('.summary-top'),fileTools);
        people.querySelector('.people-pagination').after(details);
    }
    const layout=document.createElement('div');layout.className='overview-layout';
    const main=document.createElement('div');main.className='overview-main';
    const side=document.createElement('aside');side.className='overview-side';side.setAttribute('aria-label','Thông tin kỳ công và công cụ');
    const context=document.createElement('section');context.className='overview-context';
    const title=document.createElement('h2');title.textContent='Kỳ đang xem';
    context.append(title,root.querySelector('.dashboard-footer'));
    side.append(context,...root.querySelectorAll(':scope > .overview-details:not(#overview-visual)'));
    const comparison=document.createElement('div');comparison.className='overview-comparison';
    comparison.append(statistics,visualTools);side.append(comparison);
    const paired=matchMedia('(min-width:1001px)');
    // Update both synchronously on activation so queued toggle events cannot undo the choice.
    [statistics,visualTools].forEach(details=>details.querySelector(':scope > summary').addEventListener('click',event=>{
        if(!paired.matches)return;
        event.preventDefault();const open=!details.open;statistics.open=open;visualTools.open=open;
    }));
    const syncComparison=()=>{if(paired.matches)visualTools.open=statistics.open;};
    paired.addEventListener('change',syncComparison);
    window.addEventListener('pagehide',event=>{if(!event.persisted)paired.removeEventListener('change',syncComparison);});
    main.append(people);layout.append(main,side);
    const hero=document.createElement('div');hero.className='overview-hero';
    hero.append(kpis,visual);journey.after(hero);hero.after(layout);
})();
