/* Jointed wire spider inspired by the supplied reference. Decorative only. */
'use strict';
// Alternating four-leg support: feet sweep back while planted, then lift and reach.
window.loginSpiderPose=time=>{
    const bob=Math.sin(time*5.6)*.045;
    return Array.from({length:8},(_,i)=>{
        const side=i<4?-1:1,slot=i%4;
        const phase=(time*.70+(slot%2)*.5+(side===1?.5:0))%1;
        const stance=.63, swing=Math.max(0,(phase-stance)/(1-stance));
        const travel=phase<stance?.42-phase/stance*.84:-.42+swing*.84;
        const lift=phase<stance?0:Math.sin(swing*Math.PI)*.48;
        const spread=[-1.30,-.50,.48,1.32][slot];
        return [[side*.23,.31+bob,(slot-1.5)*.24],
                [side*(.66+Math.sin(swing*Math.PI)*.13),.72+bob,spread*.64+travel*.25],
                [side*(1.13+Math.sin(swing*Math.PI)*.1),.12+lift*.65,spread+travel*.65],
                [side*(1.43+(slot===0||slot===3?-.13:.17)),-.82+lift,spread*1.18+travel]];
    });
};
window.createLoginSpider=host=>{
    host.dataset.scene='spider';
    if(!window.THREE)return null;
    const T=window.THREE;
    let renderer;
    try{renderer=new T.WebGLRenderer({alpha:true,antialias:true,preserveDrawingBuffer:true,powerPreference:'low-power'});}
    catch{return null;}
    renderer.setPixelRatio(Math.min(devicePixelRatio||1,1.5));renderer.setClearColor(0,0);
    renderer.domElement.className='login-webgl';renderer.domElement.setAttribute('aria-hidden','true');host.prepend(renderer.domElement);
    const scene=new T.Scene(),camera=new T.PerspectiveCamera(39,1,.1,40);
    camera.position.set(1.2,3.8,6.2);camera.lookAt(0,-.1,0);
    const spider=new T.Group(),room=new T.Group();scene.add(spider,room);
    function line(points,color,opacity=1){
        return new T.Line(new T.BufferGeometry().setFromPoints(points.map(p=>new T.Vector3(...p))),new T.LineBasicMaterial({color,transparent:true,opacity}));
    }
    function wireBody(radius,color,scale,position){
        const source=new T.OctahedronGeometry(radius),edges=new T.EdgesGeometry(source);source.dispose();
        const mesh=new T.LineSegments(edges,new T.LineBasicMaterial({color,transparent:true,opacity:.9}));
        mesh.scale.set(...scale);mesh.position.set(...position);spider.add(mesh);return mesh;
    }
    const abdomen=wireBody(.47,0xb98b00,[.8,.6,1.35],[0,.35,.35]);
    const thorax=wireBody(.32,0x637187,[.9,.65,1.1],[0,.35,-.26]);
    const spine=line([[0,.35,.93],[0,.35,-.68]],0xa87d00,.65);spider.add(spine);
    const pulse=new T.Mesh(new T.SphereGeometry(.065,12,8),new T.MeshBasicMaterial({color:0xb98b00}));pulse.position.set(0,.37,-.24);spider.add(pulse);
    for(const side of[-1,1]){const eye=new T.Mesh(new T.SphereGeometry(.027,8,6),new T.MeshBasicMaterial({color:0x806000}));eye.position.set(side*.09,.37,-.57);spider.add(eye);}
    const legs=window.loginSpiderPose(0).map((points,index)=>{
        const limb=line(points,index%2?0x637187:0xc2980f,.9);limb.geometry.setAttribute('position',new T.BufferAttribute(new Float32Array(12),3));spider.add(limb);
        const joints=points.map((_,j)=>{const sphere=new T.Mesh(new T.SphereGeometry(j===1?.038:.026,8,6),new T.MeshBasicMaterial({color:j===0?0xa87d00:0xba8c00}));spider.add(sphere);return sphere;});
        const packet=new T.Mesh(new T.SphereGeometry(.022,8,6),new T.MeshBasicMaterial({color:0x806000}));spider.add(packet);
        return {limb,joints,packet};
    });
    const grid=new T.GridHelper(6.2,24,0xc5b778,0xd9e0e8);grid.position.y=-.86;grid.material.transparent=true;grid.material.opacity=.34;room.add(grid);
    const stations=[];
    for(let i=0;i<4;i++){
        const station=new T.Group(),side=i%2?-1:1,z=i<2?-1.25:1.3;
        station.position.set(side*2.03,-.40,z);
        const box=new T.BoxGeometry(.72,.52,.10),edges=new T.EdgesGeometry(box);box.dispose();
        station.add(new T.LineSegments(edges,new T.LineBasicMaterial({color:0x7d8a9b,transparent:true,opacity:.65})));
        const trace=line([[-.28,.1,.14],[-.18,.15,.06],[-.08,.12,0],[.02,.22,-.04],[.12,.16,-.09],[.26,.25,-.15]],i%2?0x637187:0xb98b00,.8);station.add(trace);room.add(station);stations.push(trace);
    }
    let width=0,height=0;
    function render(time,x,y){
        const w=Math.max(1,host.clientWidth),h=Math.max(1,host.clientHeight);
        if(w!==width||h!==height){width=w;height=h;renderer.setSize(w,h,false);camera.aspect=w/h;camera.updateProjectionMatrix();}
        // Traverse the stage and turn, rather than walking in place.
        spider.position.set(Math.sin(time*.48)*.44,0,Math.sin(time*.70)*.33);
        spider.rotation.y=x*.18+Math.sin(time*.48)*.52;
        spider.rotation.x=y*.055;
        const pose=window.loginSpiderPose(time);
        legs.forEach(({limb,joints,packet},i)=>{
            const points=pose[i],array=limb.geometry.attributes.position.array;
            points.forEach((point,j)=>{array.set(point,j*3);joints[j].position.set(...point);});limb.geometry.attributes.position.needsUpdate=true;
            const p=(time*.8+i*.19)%1,segment=Math.min(2,Math.floor(p*3)),mix=p*3-segment;
            packet.position.set(...points[segment].map((v,k)=>v+(points[segment+1][k]-v)*mix));
        });
        const bob=Math.sin(time*5.6)*.045;abdomen.position.y=thorax.position.y=.35+bob;spine.position.y=bob;pulse.position.y=.37+bob;pulse.scale.setScalar(1+Math.sin(time*3)*.18);
        stations.forEach((trace,i)=>{trace.material.opacity=.5+Math.sin(time*1.5+i)*.25;});
        renderer.render(scene,camera);
    }
    function dispose(){scene.traverse(item=>{item.geometry?.dispose();if(item.material)for(const material of(Array.isArray(item.material)?item.material:[item.material]))material.dispose();});renderer.dispose();renderer.domElement.remove();}
    host.dataset.renderMode='webgl';return {render,dispose};
};
