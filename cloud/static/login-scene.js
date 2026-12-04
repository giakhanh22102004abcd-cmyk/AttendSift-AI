/* Wire spider animation and ambient light. No application data or API access. */
'use strict';
(() => {
    const scene=document.getElementById('neuralCanvas'),ambient=document.getElementById('ambientCanvas');
    if(!scene||!ambient)return;
    const ctx=scene.getContext('2d'),back=ambient.getContext('2d');if(!ctx||!back)return;
    const hologram=window.createLoginSpider?.(scene.parentElement);
    const control=document.getElementById('motionToggle');
    let paused=false,frame=0,last=0,time=0,disposed=false;
    let x=0,y=0,targetX=0,targetY=0,w=1,h=1,aw=1,ah=1;
    const draw=()=>{
        ctx.clearRect(0,0,w,h);back.clearRect(0,0,aw,ah);
        const angle=.4+x*.3+Math.sin(time*.32)*.12,c=Math.cos(angle),s=Math.sin(angle),radius=Math.min(w*.21,h*.4);
        const project=p=>{const rx=p[0]*c-p[2]*s,rz=p[0]*s+p[2]*c,k=4/(4+rz);return [w/2+rx*radius*k,h*.48+(-p[1]+rz*.3)*radius*k];};
        const pose=window.loginSpiderPose?.(time)||[];
        pose.forEach((leg,i)=>{
            const points=leg.map(project);ctx.lineWidth=1.1;ctx.strokeStyle=i%2?'#637187':'#b98b00';ctx.beginPath();points.forEach((p,j)=>j?ctx.lineTo(...p):ctx.moveTo(...p));ctx.stroke();
            points.forEach(p=>{ctx.fillStyle='#806000';ctx.beginPath();ctx.arc(...p,2,0,Math.PI*2);ctx.fill();});
        });
        const body=[[0,.35,-.7],[-.27,.35,-.2],[-.3,.35,.45],[0,.35,.95],[.3,.35,.45],[.27,.35,-.2],[0,.35,-.7]].map(project);
        ctx.strokeStyle='#b98b00';ctx.beginPath();body.forEach((p,i)=>i?ctx.lineTo(...p):ctx.moveTo(...p));ctx.stroke();
        for(let i=0;i<36;i++){
            const px=(i*197.3+time*(i%2?3:-2)+aw*2) % aw,py=(i*113.7+Math.sin(time*.3+i)*14) % ah;
            back.fillStyle=`rgba(255,204,0,${.12+(i%4)*.04})`;back.fillRect(px,py,i%7===0?2:1,i%7===0?2:1);
        }
        document.querySelector('.flow-art').style.transform=`perspective(900px) rotateX(${-y*5}deg) rotateY(${x*7}deg)`;
        document.querySelector('.auth-card').style.transform=`perspective(1400px) rotateX(${-y*1.3}deg) rotateY(${x*1.7}deg)`;
        hologram?.render(time,x,y);
    };
    function loop(now){frame=0;if(paused||document.hidden||disposed)return;if(last&&now-last<32){frame=requestAnimationFrame(loop);return;}const delta=last?Math.min(.05,(now-last)/1000):0;last=now;time+=delta;x+=(targetX-x)*.05;y+=(targetY-y)*.05;draw();frame=requestAnimationFrame(loop);}
    function update(){control.textContent=paused?'Bật hiệu ứng':'Tạm dừng hiệu ứng';control.setAttribute('aria-pressed',String(paused));document.body.dataset.motion=paused?'paused':'running';cancelAnimationFrame(frame);frame=0;last=0;if(paused){x=y=0;draw();}else if(!document.hidden&&!disposed)frame=requestAnimationFrame(loop);}
    function resize(){const ratio=Math.min(devicePixelRatio||1,2);const rect=scene.parentElement.getBoundingClientRect();w=Math.max(1,rect.width);h=Math.max(1,rect.height);aw=innerWidth;ah=innerHeight;scene.width=w*ratio;scene.height=h*ratio;ambient.width=aw*ratio;ambient.height=ah*ratio;ctx.setTransform(ratio,0,0,ratio,0,0);back.setTransform(ratio,0,0,ratio,0,0);draw();}
    document.addEventListener('pointermove',event=>{if(event.pointerType==='touch'||paused)return;targetX=(event.clientX/innerWidth-.5)*2;targetY=(event.clientY/innerHeight-.5)*2;},{passive:true});
    document.documentElement.addEventListener('pointerleave',()=>{targetX=targetY=0;});
    control.addEventListener('click',()=>{paused=!paused;update();});
    document.addEventListener('visibilitychange',update);window.addEventListener('resize',resize);
    window.addEventListener('pagehide',event=>{if(event.persisted)return;disposed=true;cancelAnimationFrame(frame);hologram?.dispose();});
    resize();update();
})();
