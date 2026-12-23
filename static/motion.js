/* The editor and encoder call the same time-based canvas compositor. */
(() => {
  const W=1080,H=1920,clamp=t=>Math.max(0,Math.min(1,t)),ease=t=>1-(1-clamp(t))**4
  const styles={
    film:[0,.28,.52,.75,1],
    print:[0,.38,.7,1],
    beat:[0,.155,.28,.47,.57,.79,1]
  }
  const fonts={bold:'bold %px Arial,"Microsoft YaHei",sans-serif',normal:'%px Arial,"Microsoft YaHei",sans-serif',
    serif:'italic %px Georgia,"SimSun",serif',roman:'%px Georgia,"SimSun",serif',mono:'bold %px Consolas,monospace'}
  const load=async url=>{const img=new Image(); img.src=url; await img.decode();return img}
  async function assets(urls){return Promise.all(urls.map(load))}
  function draw(canvas,p,images,meta,t) {
    const g=canvas.getContext('2d',{alpha:false})
    g.save();g.scale(canvas.width/W,canvas.height/H)
    const u=clamp(t/meta.duration),cuts=styles[p.style],i=Math.min(cuts.length-2,cuts.filter(x=>x<=u).length-1)
    const start=cuts[i],local=(u-start)/(cuts[i+1]-start),seconds=(u-start)*meta.duration
    const zh=p.lang==='zh',last=i===cuts.length-2,enter=ease(seconds*1.6),intro=ease(seconds*1.8+.45)
    const white='#fffdf3',black='#141414',mint='#c1fa41'
    const rect=(x,y,w,h,c)=>{g.fillStyle=c;g.fillRect(x,y,w,h)}
    function line(x,y,x2,y2,c,w=2){g.strokeStyle=c;g.lineWidth=w;g.beginPath();g.moveTo(x,y);g.lineTo(x2,y2);g.stroke()}
    function font(size,face){g.font=fonts[face].replace('%',size)}
    function split(s,max){
      const words=String(s).match(/[a-zA-Z0-9][a-zA-Z0-9.'’\-]*|./gu)||[]
      let lines=[],cur=''
      for (let word of words){
        if(g.measureText(cur+word).width>max){
          if(cur.trim())lines.push(cur.trim())
          cur=''
          if(g.measureText(word).width>max){
            for(const ch of word){if(g.measureText(cur+ch).width>max){lines.push(cur);cur=''} cur+=ch}
            continue
          }
        }
        cur+=word
      }
      if(cur.trim())lines.push(cur.trim())
      return lines
    }
    function type(s,x,y,size,c,face='bold',align='center',width=942,rows=1,leading=1.2){
      if(!s)return
      let lines
      do{font(size,face);lines=split(s,width);if((lines.length<=rows&&(lines.length<2||size<=96))||size<22)break;size-=2}while(size>0)
      if(lines.length>rows){
        while(lines.length>rows&&size>9){size--;font(size,face);lines=split(s,width)}
      }
      g.textAlign=align;g.textBaseline='middle';g.fillStyle=c
      lines.forEach((s,k)=>g.fillText(s,x,y+(k-(lines.length-1)/2)*size*leading,width))
    }
    function burst(x,y,r,c,angle){
      g.save();g.translate(x,y);g.rotate(angle)
      for(let a=0;a<8;a++){g.rotate(Math.PI/8);rect(-r,-r*.077,r*2,r*.154,c)}
      g.restore()
    }
    function grad(y1,y2,c){
      const a=g.createLinearGradient(0,y1,0,y2);a.addColorStop(0,c);a.addColorStop(1,'transparent');rect(0,Math.min(y1,y2),W,Math.abs(y1-y2),a)
    }
    function photo(n,z,dx=0,dy=0,x=0,y=0,w=W,h=H){
      const im=images[n%images.length],iw=im.width,ih=im.height
      g.save();g.beginPath();g.rect(x,y,w,h);g.clip()
      const paint=(factor,ox=0,oy=0)=>g.drawImage(im,x+(w-iw*factor)/2+ox,y+(h-ih*factor)/2+oy,iw*factor,ih*factor)
      if(p.image.startsWith('VF')){
        const q=Math.max(w/iw,h/ih)*z
        paint(q,Math.min(Math.abs(dx),(iw*q-w)/2)*Math.sign(dx),Math.min(Math.abs(dy),(ih*q-h)/2)*Math.sign(dy))
      }else{
        rect(x,y,w,h,'#e8dfd1')
        g.save();g.globalAlpha=.32;paint(Math.max(w/iw,h/ih)*1.3);g.restore()
        rect(x,y,w,h,'#fffcf2ab')
        const q=Math.min(w*.96/iw,Math.min(h*.86,1050)/ih)*(.9+clamp((z-1)*2)*.1)
        paint(q,dx*.09,dy*.06)
      }
      g.restore()
    }
    const subtitle=(color=white,y=1644,shadow=true)=>{
      const c=meta.cues.find(c=>c.start<=t&&c.end>=t)
      if(!c)return
      g.save();g.globalAlpha=clamp((t-c.start)*12)
      if(shadow){g.shadowColor='#000b';g.shadowBlur=11;g.shadowOffsetY=3}
      type(c.text,540,y+12*(1-ease((t-c.start)*6)),zh?54:51,color,'bold','center',928,2)
      g.restore()
    }
    rect(0,0,W,H,black)
    if(p.style==='film'){
      const palette=['#942b12','#562417','#112137','#244733','#fff2d6','#032e72','#4a1f10','#244425','#30224c','#59160f']
      const ink=p.image.startsWith('VF')?palette[Number(p.image.slice(2,4))-1]:'#171616'
      if(!i)photo(0,1.002+.073*local+.032*(1-enter),0,15*local)
      if(i===1)photo(1,1.29-.12*local,85-150*local,190-215*local)
      if(i===2)photo(0,1.6-.14*local,115*local-55,-205+240*local)
      if(last)photo(0,1.1-.1*ease(local),0,16)
      if(!p.image.startsWith('VF'))grad(0,550,'#fffdf8ec')
      grad(H,1350,'#200e08b8')
      if(!i||last){
        const longBrand=(p.brand||p.sku).length>9
        if(!longBrand){line(335,110,406,110,ink);line(674,110,745,110,ink)}
        type((p.brand||p.sku).toUpperCase(),540,112,42,ink,'bold','center',longBrand?906:248)
        type(p.name,540,265+(1-intro)*75,zh?135:134,ink,zh?'bold':'serif','center',966,2,1.04)
        if(p.feature)type(p.feature,540,415,42,ink,'normal','center',828,2)
      }else{
        grad(0,500,'#10090598')
        burst(98,118,36,white,t*.65)
        type(p.brand,162,119,45,white,'bold','left',620)
        type(i===1?'01 / 02':'02 / 02',1008,119,32,white,'mono','right',180)
        if(i===2)type(p.feature,540,290,61,white,'bold','center',907,2)
      }
      if(last&&p.price){
        const y=1434+80*(1-enter)
        g.fillStyle=white;g.beginPath();g.roundRect(278,y-68,524,136,68);g.fill()
        type(p.price||p.brand||p.sku,540,y,74,black,'bold','center',469)
      }
      subtitle()
      line(68,1787,1012,1787,'#fff9')
      type((p.brand||p.sku).toUpperCase(),70,1830,35,white,'bold','left',410)
      burst(540,1830,22,white,t*.8)
      type(last?(zh?'臻选系列':'COLLECTION'):p.price,1010,1829,42,white,'bold','right',413)
      if(i&&seconds<.42){g.save();g.globalAlpha=.36*(1-enter);rect(0,0,W,H,'#ffe6c0');g.restore()}
    }
    if(p.style==='print'){
      const paper='#f6f1e4',ink='#2b3427'
      rect(0,0,W,H,paper)
      type((p.brand||p.sku).toUpperCase(),64,97,46,ink,'bold','left',637)
      type('Nº 0'+(i+1),1016,96,49,ink,'serif','right',240)
      line(64,160,1016,160,ink,3)
      if(i===1){
        photo(1,1.04+local*.13,-22,145*local,0,194,800+208*enter,1175)
        g.save();g.translate(1047,1340);g.rotate(-Math.PI/2)
        type(p.name,0,0,33,ink,'roman','left',1120);g.restore()
        type(p.feature||p.name,540,1476,55,ink,'roman','center',920,2)
      }else{
        const y=last?249:499
        if(!last)type(p.name,540,324+(1-intro)*70,zh?117:132,ink,zh?'bold':'serif','center',957,2,1.04)
        g.save();g.beginPath();g.rect(60,y,960,(last?996:907)*intro);g.clip()
        photo(0,1.006+.035*local,4,-4,60,y,960,last?996:907);g.restore()
        if(last){
          type(p.name,540,1350,82,ink,'serif','center',927,2,1.05)
          type(p.price,540,1498,58,ink,'roman')
        }else type(p.feature,540,1492,45,ink,'normal','center',906,2)
      }
      subtitle(ink,1640,false)
      line(64,1753,1016,1753,ink)
      type(last?'':p.price,64,1822,53,ink,'roman','left',396)
      type(zh?'臻选系列':'THE COLLECTION',1016,1818,31,ink,'normal','right',477)
      burst(540,1821,31,ink,-t*.37)
    }
    if(p.style==='beat'){
      const alt=i===1||i===4,fg=alt?black:mint,bg=alt?mint:black
      rect(0,0,W,H,bg)
      type(p.brand||p.sku,60,119,78,fg,'bold','left',693)
      for(let k=0;k<5;k++){g.save();g.translate(827+k*41,121);g.transform(1,0,-.34,1,0,0);rect(-11,-32,22,64,fg);g.restore()}
      const y=alt?214:487,ph=alt?1154:894
      photo(alt||i===3?1:0,(alt?1.22:1.051)-(alt?.105:.047)*local+.08*(1-enter),35-70*local,0,0,y,W,ph)
      if(!alt)type(p.name.toUpperCase(),54+115*(1-intro),335,zh?133:131,white,'bold','left',967,2,1.02)
      g.save();g.translate(0,1435);g.rotate(-.055)
      rect(-20,-50,1140,124,fg)
      const banner=(p.feature||p.name).toUpperCase()
      font(50,'bold');let step=g.measureText(banner).width+143
      if(last||i===0){
        type(banner,540,12,52,bg,'bold','center',977,2)
      }else for(let x=-(t*150%step);x<W+200;x+=step){
        burst(x,10,25,bg,t);type(banner,x+75,13,50,bg,'bold','left',step-127)
      }
      g.restore();subtitle(alt?black:white,1617,false)
      type(p.price,56,1791,last?112:90,fg,'bold','left',737)
      type(String(i+1).padStart(2,'0')+' / 06',1015,1798,38,fg,'mono','right',198)
      if(i&&seconds<.26)rect(0,y,W*(1-ease(seconds/.26)),ph,fg)
    }
    g.restore()
  }
  window.VF={draw,assets,styles}
})()
