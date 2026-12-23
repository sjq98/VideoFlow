'use strict'
const $=q=>document.querySelector(q), $$=q=>Array.from(document.querySelectorAll(q))
const paths={
  studio:'M3 4h18v16H3zM9 4v16M9 10h12',stack:'m12 3 10 5-10 5L2 8zM2 12l10 5 10-5M2 16l10 5 10-5',
  import:'M12 3v12m-5-5 5 5 5-5M4 14v6h16v-6',export:'M12 15V3M7 8l5-5 5 5M4 14v6h16v-6',
  check:'m4 12 5 5L20 6',search:'M17 10A7 7 0 1 1 3 10a7 7 0 0 1 14 0Zm-2 5 6 6',screen:'M3 4h18v13H3zM8 21h8m-4 0v-4',
  image:'M3 4h18v16H3zM3 17l6-6 5 5 3-3 4 4M16 9a1 1 0 1 0 2 0 1 1 0 0 0-2 0',
  prev:'M5 5v14M19 5 9 12l10 7Z',next:'M19 5v14M5 5l10 7-10 7Z',play:'M7 4 20 12 7 20Z',pause:'M7 5h3v14H7zM15 5h3v14h-3z',
  sound:'M3 9h4l5-5v16l-5-5H3zM16 8q4 4 0 8M19 5q7 7 0 14',silent:'M3 9h4l5-5v16l-5-5H3zM16 9l6 6m0-6-6 6',
  full:'M3 9V4h6M15 4h6v5M21 15v5h-6M9 20H3v-5',
  magic:'M10 4q1 8 8 9-7 1-8 9-1-8-8-9 7-1 8-9ZM19 1v7m-3-3.5h6',
  headset:'M3 16v-4a9 9 0 0 1 18 0v4M3 13h5v7H5q-2 0-2-2ZM21 13h-5v7h3q2 0 2-2Z',trash:'M4 6h16M9 6V3h6v3M6 6l1 15h10l1-15M10 10v7M14 10v7',close:'M5 5l14 14M19 5 5 19',
  swap:'M4 8h16l-4-4M20 16H4l4 4',cloud:'M8 18H6a4 4 0 0 1-1-8 7 7 0 0 1 14-1 5 5 0 0 1-1 10m-9-5 3 3 6-6',alert:'M12 3 2 21h20ZM12 10v4m0 3v.1',circle:'M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0Z',
  approved:'M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0ZM8 12l3 3 5-6',file:'M5 3h9l5 5v13H5zM9 12h6M9 16h6M14 3v5h5'
}
const icon=k=>'<svg viewBox="0 0 24 24" aria-hidden="true" fill="'+(['play','pause'].includes(k)?'currentColor':'none')+'" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="'+paths[k]+'"/></svg>'
$$('i[data-icon]').forEach(i=>i.outerHTML=icon(i.dataset.icon))
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>'&#'+c.charCodeAt(0)+';')
const styleNames={film:'光影大片',print:'杂志留白',beat:'律动快切'}
const player=$('#sound'),screen=$('#screen'),dlg=$('#dialog')
let scope=localStorage.vfscope==='mine'?'mine':'demo',state={mine:[],demo:[],jobs:[]},sel=new Set(),p
let pictures=[],meta=null,t=0,dirty=false,saveTimer,saving,changeId=0,loadId=0,audioId=0,busy=false
let toastTimer,modalMode='',fromJobs=false,playing=false
const audioKeys=['lang','voice','volume','music','copy','style']
const keys=o=>o&&JSON.stringify(audioKeys.map(k=>o[k]))
const tmpMeta=()=>({duration:12,cues:[]})
const nameLang=l=>l==='zh'?'中文':'EN'
const imgURL=k=>'/images/'+encodeURIComponent(k)
const thumb=k=>k?'<img class="thumb" alt="" src="'+imgURL(k)+'?thumb=1">':'<div class="thumb">'+icon('image')+'</div>'
function toast(msg){
  const el=dlg.open?($('#modalMessage')||$('#modal').appendChild(document.createElement('p'))):$('#toast')
  if(dlg.open){el.id='modalMessage';el.className='warn';el.textContent=msg;el.scrollIntoView({block:'nearest'});return}
  clearTimeout(toastTimer);el.textContent=msg;el.hidden=false;toastTimer=setTimeout(()=>el.hidden=true,3600)
}
async function api(path,data){
  const form=data instanceof FormData
  const res=await fetch('/api/'+path,data===undefined?{}:{method:'POST',body:form?data:JSON.stringify(data),headers:{'X-VideoFlow':'1',...(form?{}:{'Content-Type':'application/json'})}})
  const out=await res.json().catch(()=>({error:'服务暂不可用，请稍后重试'}))
  if(!res.ok||out.error)throw Error(out.error||'请求失败')
  return out
}
function act(node,handler){
  if(typeof node==='string')node=$(node)
  node.onclick=async e=>{try{await handler(e)}catch(err){toast(err.message)}}
}
function saveState(text,fail=false){
  const el=$('#saveState');el.className=fail?'error':''
  el.innerHTML=(text==='已保存'?icon('cloud'):'')+esc(text)
  if(fail){
    el.insertAdjacentHTML('beforeend','<button class="text" id="undo">撤销修改</button>')
    act('#undo',()=>{clearTimeout(saveTimer);$('#toast').hidden=true;select(p.id)})
  }
}
function mark(reload=true,clearApproval=true){
  if(clearApproval)p.approved=false
  dirty=true;changeId++;clearTimeout(saveTimer);saveState('正在保存…')
  saveTimer=setTimeout(()=>flush().catch(()=>{}),480)
  if(reload)invalidate()
  preview();approveText()
}
async function flush(){
  clearTimeout(saveTimer)
  if(saving){await saving;return flush()}
  if(!dirty||!p)return
  const id=changeId
  saving=api('save',p).then(({item})=>{
    p.rev=item.rev
    if(id===changeId){
      dirty=false;saveState('已保存')
      state[scope][state[scope].findIndex(q=>q.id===p.id)]=item
      library()
    }
  }).catch(e=>{saveState('未保存',true);toast(e.message);throw e}).finally(()=>saving=null)
  await saving
  if(dirty)return flush()
}
window.addEventListener('beforeunload',e=>{if(dirty){e.preventDefault();e.returnValue=''}})
function filtered(){
  const q=$('#query').value.toLowerCase()
  return state[scope].filter(x=>[x.name,x.sku,x.brand].join(' ').toLowerCase().includes(q))
}
function counts(){
  const rows=filtered(),n=rows.filter(x=>sel.has(x.id)).length
  $('#picked').textContent='已选 '+sel.size+' 件';$('#batchcount').textContent=sel.size||''
  $('#all').checked=!!n&&n===rows.length;$('#all').indeterminate=n>0&&n<rows.length;$('#all').disabled=!rows.length
}
function library(){
  const demo=scope==='demo',rows=filtered(),list=$('#list'),focused=document.activeElement
  $('#scope').innerHTML=(demo?'示例商品':'我的商品')+icon('swap')
  $('#scope').title=demo?'切换到我的商品':'切换到示例商品'
  $('#total').textContent=state[scope].length
  $('#match').innerHTML=demo?icon('stack')+'切换到我的商品':icon('image')+'批量匹配图片'
  list.innerHTML=rows.map(q=>'<div class="item '+(q.id===p?.id?'selected':'')+'"><input type="checkbox" aria-label="选择 '+esc(q.name)+'" data-id="'+q.id+'" '+(sel.has(q.id)?'checked':'')+'><button data-id="'+q.id+'" aria-pressed="'+(p?.id===q.id)+'">'+thumb(q.image)+'<span><strong>'+esc(q.name)+'</strong><small><b>'+esc(q.sku)+'</b> · '+nameLang(q.lang)+' · '+styleNames[q.style]+'</small></span><div class="flag '+(!q.image?'warn':q.approved?'ok':'')+'" title="'+(!q.image?'待补图':q.approved?'已审核':'待审核')+'">'+icon(!q.image?'alert':q.approved?'approved':'circle')+'</div></button></div>').join('')
  if(!rows.length){
    list.innerHTML='<div class="empty">'+($('#query').value?'未找到商品':'还没有商品')+'<button class="text">'+($('#query').value?'清除搜索':demo?'载入示例':'导入商品')+'</button></div>'
    act('#list button',()=>{if($('#query').value){$('#query').value='';library()}else if(demo)return examples();else importModal()})
  }
  $$('#list input').forEach(el=>el.onchange=()=>{if(el.checked)sel.add(el.dataset.id);else sel.delete(el.dataset.id);counts()})
  $$('#list button[data-id]').forEach(el=>act(el,async()=>{await flush();select(el.dataset.id,true)}))
  if(focused?.dataset?.id)list.querySelector(focused.tagName+'[data-id="'+focused.dataset.id+'"]')?.focus({preventScroll:true})
  counts()
}
$('#all').onchange=e=>{for(const q of filtered())e.target.checked?sel.add(q.id):sel.delete(q.id);library()}
$('#query').oninput=library
function voices(){
  const en=p.lang==='en'
  $('[data-key="voice"]').innerHTML='<option value="3">'+(en?'Emma · 英语':'晴音 · 中文')+'</option><option value="2">'+(en?'Bella · 英语':'清禾 · 中文')+'</option>'
  $('[data-key="voice"]').value=p.voice
}
function approveText(){
  $('#approve').innerHTML=icon(p?.approved?'approved':'check')+(p?.approved?'已通过':'审核通过')
  $('#approve').classList.toggle('approved',!!p?.approved)
}
function select(id,focus=false){
  pause();invalidate();const n=++loadId
  p=state[scope].find(q=>q.id===id)||state[scope][0]
  if(p)p={...p}
  pictures=[];t=0;dirty=false;saveState(p?'已保存':'')
  library();approveText()
  if(focus){
    const row=$('#list .selected button');row?.focus({preventScroll:true});row?.scrollIntoView({block:'nearest',inline:'nearest'})
  }
  $('#fields').hidden=!p
  $$('#approve,#single,#play,#next,#prev,#seek').forEach(el=>el.disabled=!p)
  $('#missing').hidden=!!p?.image;screen.hidden=!p?.image
  $('#missing').textContent=!p?'导入商品，开始创作':'缺少商品图 · 点击上传'
  $('#reel').replaceChildren()
  if(!p){clock();return}
  localStorage['vf_'+scope]=p.id
  voices()
  $$('[data-key]').forEach(el=>el.value=p[el.dataset.key])
  preview()
  if(p.image){
    const urls=[p.image,p.detail].filter(Boolean).map(imgURL)
    screen.getContext('2d').clearRect(0,0,1080,1920)
    VF.assets(urls).then(ims=>{
      if(n!==loadId)return
      pictures=ims;preview()
    }).catch(()=>{if(n===loadId){screen.hidden=true;$('#missing').hidden=false;toast('图片不可用，请更换商品图')}})
  }
  prepare()
}
function swatch(canvas,style,im){
  // Square crops let each template keep its own typography at small sizes.
  const c=canvas.getContext('2d'),paper='#f7f2e5',lime='#beff50'
  canvas.width=288;canvas.height=288
  const rect=(x,y,w,h,color)=>{c.fillStyle=color;c.fillRect(x,y,w,h)}
  function photo(x,y,w,h,z=1){
    const scale=Math.max(w/im.width,h/im.height)*z,a=im.width*scale,b=im.height*scale
    c.save();c.beginPath();c.rect(x,y,w,h);c.clip()
    c.drawImage(im,x+(w-a)/2,y+(h-b)/2,a,b);c.restore()
  }
  function text(y,face,color){c.fillStyle=color;c.textAlign='center';c.font=face;c.fillText((p.brand||p.name).length>13?(p.brand||p.name).slice(0,12)+'…':p.brand||p.name,144,y,224)}
  rect(0,0,288,288,paper)
  if(style==='print'){
    text(47,'italic 37px Georgia','#2c2e22')
    photo(25,61,238,186)
    rect(25,264,238,2,'#353625')
  }else if(style==='film'){
    photo(0,0,288,288,1.11)
    const grad=c.createLinearGradient(0,178,0,288)
    grad.addColorStop(0,'transparent');grad.addColorStop(1,'#19070098')
    rect(0,178,288,110,grad)
    text(257,'bold 31px Arial','#fff')
  }else{
    rect(0,0,288,288,'#161618');photo(0,62,288,163,1.02)
    text(46,'bold 39px Arial',lime)
    c.save();c.rotate(-.072);rect(-30,235,350,37,lime)
    c.fillStyle='#171719';c.font='bold 24px Arial';c.fillText(p.feature||p.name,122,261,245);c.restore()
  }
}
function preview(){
  $('#origin').textContent=p.source+'文案'
  $('#letters').textContent=p.copy.length+' / 480'
  $$('.volume input').forEach(el=>el.nextElementSibling.textContent=el.value+'%')
  const cuts=VF.styles[p.style]
  $('#shots').textContent=(cuts.length-1)+' 个镜头'
  const strip=$('#reel');strip.replaceChildren()
  for(let i=1;i<cuts.length;i++){
    const section=document.createElement('section');section.style.flex=cuts[i]-cuts[i-1]
    if(p.image){
      const img='<img alt="" src="'+imgURL(i%2?p.image:p.detail||p.image)+'?thumb=1">'
      section.innerHTML=img.repeat(Math.max(2,Math.round(20*(cuts[i]-cuts[i-1]))))+'<span>0'+i+'</span>'
    }
    strip.append(section)
  }
  $$('#templates button').forEach(el=>{
    const style=el.dataset.style;el.setAttribute('aria-pressed',style===p.style)
    const canvas=el.querySelector('canvas')
    if(pictures.length)swatch(canvas,style,pictures[0])
    else canvas.getContext('2d').clearRect(0,0,288,512)
  })
  clock()
}
function audioInfo(msg,fail=false){
  $('#audioInfo').textContent=msg;$('#audioInfo').className=fail?'error':''
}
function pause(){
  player.pause();playing=false;$('#play').innerHTML=icon('play')
  $('#play').setAttribute('aria-label','播放预览');$('#play').title='播放预览'
}
let prep,prepTimer
function invalidate(){
  pause();audioId++;meta=null;prep=null;clearTimeout(prepTimer);t=0
  $('#wave').getContext('2d').clearRect(0,0,1080,38)
  if(p){audioInfo('待合成 · 点击试听生成配音');prepTimer=setTimeout(()=>prepare(),1300)}
}
async function prepare(){
  clearTimeout(prepTimer)
  if(!p||meta)return meta
  if(prep)return prep
  const n=audioId,match=keys(p)
  audioInfo('正在本地合成配音… 首次生成约需数十秒')
  prep=api('audio',p).then(result=>{
    if(n!==audioId||keys(p)!==match)return
    meta=result;player.src='/audio/'+meta.key;player.load()
    const g=$('#wave').getContext('2d');g.fillStyle='#ad9fff'
    meta.levels.forEach((v,i)=>{const h=Math.min(34,2+v*130);g.fillRect(i*1080/128,19-h/2,5,h)})
    audioInfo('Kokoro 神经配音 · '+meta.cues.length+' 段字幕 · '+meta.duration.toFixed(1)+' 秒')
    clock();return meta
  }).catch(e=>{if(n===audioId){audioInfo(e.message,true);toast(e.message)}}).finally(()=>{if(n===audioId)prep=null})
  return prep
}
const fmt=seconds=>String(Math.floor(seconds/60)).padStart(2,'0')+':'+String(Math.floor(seconds)%60).padStart(2,'0')
function clock(){
  const length=meta?.duration||12
  $('#seek').value=1000*t/length;$('#head').style.left=t*100/length+'%'
  $('#time').textContent=fmt(t);$('#duration').textContent=meta?fmt(length):'--:--'
  if(p&&pictures.length)VF.draw(screen,p,pictures,meta||tmpMeta(),t)
}
function tick(){if(playing){t=player.currentTime;clock();requestAnimationFrame(tick)}}
async function toggle(listen=false){
  if(playing){pause();return}
  if(!p)return
  if(!listen&&!pictures.length){toast('请先补充商品图片');return}
  if(!meta&&!await prepare())return
  if(listen){player.muted=false;muteIcon();t=0}
  if(t>=meta.duration-.025)t=0
  player.currentTime=t;await player.play();playing=true
  $('#play').innerHTML=icon('pause');$('#play').setAttribute('aria-label','暂停');$('#play').title='暂停'
  tick()
}
player.onended=()=>{pause();t=0;clock()}
act('#play',()=>toggle());act('#listen',()=>toggle(true))
act('#full',()=>document.fullscreenElement?document.exitFullscreen():$('#player').requestFullscreen())
function muteIcon(){$('#mute').innerHTML=icon(player.muted?'silent':'sound');$('#mute').title=player.muted?'取消静音':'静音';$('#mute').setAttribute('aria-label',$('#mute').title)}
act('#mute',()=>{player.muted=!player.muted;muteIcon()})
function seek(f){t=f*(meta?.duration||12);if(meta)player.currentTime=t;clock()}
$('#seek').oninput=e=>seek(e.target.value/1000)
act('#prev',()=>seek(VF.styles[p.style].filter(x=>x<t/(meta?.duration||12)-.01).pop()||0))
act('#next',()=>seek(VF.styles[p.style].find(x=>x>t/(meta?.duration||12)+.01&&x<1)||0))
document.addEventListener('keydown',e=>{if(!dlg.open&&e.code==='Space'&&e.target===document.body){e.preventDefault();$('#play').click()}})
$$('[data-key]').forEach(el=>el.oninput=()=>{
  const k=el.dataset.key
  p[k]=['voice','volume','music'].includes(k)?+el.value:el.value
  if(k==='lang')voices()
  if(k==='copy')p.source='人工'
  mark(audioKeys.includes(k))
})
$$('#templates button').forEach(el=>act(el,()=>{if(p.style!==el.dataset.style){p.style=el.dataset.style;mark()}}))
act('#approve',async()=>{if(!p.image)throw Error('请先补图');p.approved=!p.approved;mark(false,false);await flush();toast(p.approved?'已通过审核':'已取消审核')})
act('#replace',()=>$('#imagefile').click())
act('#missing',()=>p?$('#imagefile').click():importModal())
$('#imagefile').onchange=async e=>{
  const file=e.target.files[0];if(!file)return
  const fd=new FormData();fd.append('image',file);e.target.value=''
  const current=p
  try{
    const out=await api('image',fd)
    if(current!==p)return
    p.image=out.image;p.detail='';mark(false);await flush();select(p.id);toast('商品图已更新')
  }catch(err){toast(err.message)}
}


function modal(title,html,mode='info',wide=false){
  pause();modalMode=mode
  $('#title').textContent=title;$('#modal').innerHTML=html;$('#modal').scrollTop=0;dlg.classList.toggle('wide',wide)
  if(!dlg.open)dlg.showModal()
}
function close(){dlg.close();modalMode='';$('#modal').replaceChildren()}
act('#close',close);dlg.addEventListener('cancel',e=>{e.preventDefault();close()})
dlg.addEventListener('click',e=>{if(e.target===dlg){const r=dlg.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)close()}})
function buttons(text){
  return '<div class="actions"><button class="outline" id="cancel">取消</button><button class="primary" id="confirm">'+text+'</button></div>'
}
function confirmAction(fn){
  act('#cancel',close)
  const btn=$('#confirm')
  act(btn,async()=>{if(btn.disabled)return;btn.disabled=true;try{await fn()}finally{btn.disabled=false}})
}
async function refresh(nextScope=scope,id,selected){
  state=await api('state');scope=nextScope;localStorage.vfscope=scope;$('#query').value=''
  sel=new Set(selected||[]);select(id||localStorage['vf_'+scope]);jobCount()
}
async function examples(){
  await flush();const out=await api('examples',{})
  close();await refresh('demo')
  sel=new Set(state.demo.map(q=>q.id));library()
  toast(out.added?'已补充 '+out.added+' 件示例，保留已有编辑':'已选中示例库中的 '+sel.size+' 件商品')
}
function importModal(match=false){
  modal(match?'批量匹配商品图':'导入商品',
    (match?'': '<div class="row"><h3>商品表格</h3><span>下载模板　<a download href="/samples/template.csv">CSV</a>　<a download href="/samples/template.xlsx">XLSX</a></span></div><label class="drop">'+icon('file')+'<span class="filetitle">拖放或选择 CSV / XLSX 文件</span><input id="sheet" type="file" accept=".csv,.xlsx" aria-label="商品表格"></label>')+
    '<div class="row"><h3>本地图片</h3><span class="help">JPG、PNG、WebP</span></div><label class="drop">'+icon('image')+'<span class="filetitle">拖放或选择多张图片</span><input multiple id="files" type="file" accept="image/png,image/jpeg,image/webp" aria-label="商品图片"></label>'+
    '<p>图片名与 SKU 或表格 image 列匹配。单独选图可补齐「我的商品」中缺失的图片，已有图片保持不变。</p>'+
    (match?'':'<p>每批最多 100 行，必填 sku 和 name。lang 填 zh 或 en，style 填 film、print 或 beat。留空 copy 将使用离线模板。<a href="/samples/catalog.xlsx" download>下载示例表格</a></p><div class="section row"><button id="examples" class="text">'+icon('stack')+'载入 10 件示例</button><span class="help">演示库独立保存</span></div>')+buttons(match?'匹配图片':'开始导入'),'import')
  $$('.drop input').forEach(el=>el.onchange=()=>{el.previousElementSibling.textContent=el.files.length>1?'已选择 '+el.files.length+' 张图片':el.files[0]?.name||'重新选择文件'})
  if(!match)act('#examples',examples)
  confirmAction(async()=>{
    await flush()
    const sheet=$('#sheet')?.files[0],fd=new FormData()
    if(sheet)fd.append('sheet',sheet)
    for(const file of $('#files').files)fd.append('images',file)
    $('#confirm').textContent='处理中…'
    let out
    try{out=await api('import',fd)}finally{if($('#confirm'))$('#confirm').textContent=match?'匹配图片':'开始导入'}
    if(out.ids.length)await refresh('mine',out.ids[0],out.ids)
    modal('导入结果','<div class="notice">新增 '+out.added+' 件商品　匹配 '+out.matched+' 张图片　待补图 '+out.missing+' 件</div>'+
      (out.issues.length?'<h3>需要处理的记录</h3><ul>'+out.issues.map(s=>'<li>'+esc(s)+'</li>').join('')+'</ul>':'<p>校验完成，已保存到「我的商品」。</p>')+
      '<div class="actions"><button class="outline" id="again">继续导入</button><button class="primary" id="finish">完成</button></div>')
    act('#finish',close);act('#again',()=>importModal())
  })
}
act('#import',()=>importModal())
async function changeScope(){await flush();await refresh(scope==='demo'?'mine':'demo')}
act('#scope',changeScope);act('#match',()=>scope==='mine'?importModal(true):changeScope())
act('#workspace',()=>{close();$('#query').focus()})
act('#delete',()=>{
  modal('删除商品','<p>确认从当前商品库删除「'+esc(p.name)+'」？已导出的视频会保留。</p>'+buttons('删除'))
  confirmAction(async()=>{await api('delete',p);sel.delete(p.id);close();await refresh(scope,null,sel);toast('已删除商品')})
})
act('#copy',()=>{
  modal('生成口播文案','<p>根据商品名、品牌、价格和卖点生成'+(p.lang==='zh'?'中文':'英文')+'口播。请核对商品事实，确认后再替换。</p><div class="notice">'+(state.llm?'已配置模型。点击 AI 生成将向所配模型发送以上四项商品资料。':'AI 未配置。可在启动前设置服务端 VF_LLM_URL、VF_LLM_MODEL 和 VF_LLM_KEY。')+'</div><div class="row"><button class="outline" id="rule">离线模板</button><button id="ai" class="primary" '+(state.llm?'':'disabled')+'>'+icon('magic')+'AI 生成</button></div><div id="candidate"></div>','copy')
  for(const ai of [false,true])act(ai?'#ai':'#rule',async()=>{
    const target=$('#candidate');target.textContent='正在生成…';$('#rule').disabled=$('#ai').disabled=true
    try{
      const out=await api('copy',{ai,item:p})
      if(!target.isConnected)return
      target.innerHTML='<div class="section">'+esc(out.text).replace(/\n/g,'<br>')+'</div>'+buttons('使用此文案')
      confirmAction(async()=>{p.copy=out.text;p.source=ai?'AI':'离线模板';$('[data-key="copy"]').value=p.copy;mark();close();await flush()})
    }catch(e){target.textContent=e.message}
    finally{if(target.isConnected){$('#rule').disabled=false;$('#ai').disabled=!state.llm}}
  })
})
function jobCount(){
  const active=state.jobs.filter(j=>['queued','running'].includes(j.state)).length
  $('#jobcount').textContent=active||state.jobs.length||''
  $('#jobcount').classList.toggle('running',!!active)
}
function showJobs(){
  const result=Object.groupBy(state.jobs,j=>j.batch)
  const html=Object.entries(result).map(([batch,arr])=>{
    const done=arr.filter(j=>j.state==='done').length
    return '<div class="row batchtitle"><b>'+new Date(arr[0].created*1000).toLocaleString('zh-CN',{hour12:false})+'　'+done+' / '+arr.length+' 已完成</b>'+(done?'<a download href="/zip/'+batch+'">下载本批 ZIP</a>':'')+'</div>'+
      arr.slice().reverse().map(j=>{
        const ready=j.state==='done',fail=j.state==='failed'
        return '<section class="job">'+thumb(j.image)+'<div class="jobtitle"><strong>'+esc(j.name)+'</strong><small>'+esc(j.sku)+' · '+nameLang(j.lang)+' · '+styleNames[j.style]+' · v'+j.rev+'</small></div><div class="state '+(fail?'warn':ready?'ok':'')+'">'+esc(j.note)+(j.state==='running'?' '+j.progress+'%<progress max="100" value="'+j.progress+'"></progress>':'')+'</div><div class="controls">'+
        (ready?'<button data-video="'+j.id+'">播放</button><a href="/video/'+j.id+'?download" download>下载</a>':fail?'<button data-fix="'+j.id+'">编辑</button><button data-retry="'+j.id+'">重试</button>':'')+
        (j.state==='running'?'':'<button title="移除任务" aria-label="移除任务" data-remove="'+j.id+'">'+icon('close')+'</button>')+'</div></section>'
      }).join('')
  }).join('')||'<div class="empty">尚无导出任务。勾选商品后，点击「批量导出」。</div>'
  const body=$('#modal'),y=body.scrollTop,was=modalMode==='jobs',focus=document.activeElement
  const key=Object.keys(focus.dataset||{})[0]
  modal('导出任务',html,'jobs',true)
  if(was){body.scrollTop=y;if(['video','retry','remove','fix'].includes(key))body.querySelector('[data-'+key+'="'+focus.dataset[key]+'"]')?.focus({preventScroll:true})}
  $$('[data-retry]').forEach(el=>act(el,async()=>{await flush();await api('retry',{id:el.dataset.retry});await poll()}))
  $$('[data-fix]').forEach(el=>act(el,async()=>{const j=state.jobs.find(j=>j.id===el.dataset.fix);await flush();await refresh(j.scope,j.pid);close();if(p?.id!==j.pid)toast('原商品已删除，请重新导入')}))
  $$('[data-remove]').forEach(el=>act(el,()=>{
    modal('移除任务','<p>排队中的任务将被取消。已导出的视频文件会保留在本机。</p>'+buttons('确认移除'))
    confirmAction(async()=>{await api('remove-job',{id:el.dataset.remove});await poll();showJobs()})
  }))
  $$('[data-video]').forEach(el=>act(el,()=>{
    const id=el.dataset.video
    modal('成片预览','<video controls autoplay playsinline src="/video/'+id+'"></video><div class="actions"><button id="back" class="outline">返回任务</button><a class="primary" style="display:flex;align-items:center" download href="/video/'+id+'?download">下载 MP4</a></div>','video')
    act('#back',showJobs)
  }))
}
async function poll(){
  const out=await api('jobs'),changed=JSON.stringify(state.jobs)!==JSON.stringify(out.jobs)
  state.jobs=out.jobs;jobCount()
  if(changed&&modalMode==='jobs')showJobs()
}
act('#jobs',async()=>{await poll();showJobs()})
async function exportModal(ids){
  await flush()
  if(!ids.length)throw Error('请先在商品库勾选要导出的商品')
  const rows=state[scope].filter(q=>ids.includes(q.id)),missing=rows.filter(q=>!q.image)
  modal(ids.length>1?'批量导出':'导出视频','<div class="notice"><b>'+rows.length+' 条视频</b>　1080 × 1920　·　24 fps　·　MP4<br>H.264 + AAC　·　内嵌字幕及独立 SRT</div><p>已审核 '+rows.filter(q=>q.approved).length+' / '+rows.length+'。确认后按当前版本排队，后续编辑不会影响本次导出。</p>'+
    (missing.length?'<p class="warn">'+missing.length+' 件尚未补图，将标为失败，可补图后单独重试。</p>':'')+
    '<ul>'+rows.map(q=>'<li>'+esc(q.name)+' · '+styleNames[q.style]+' · '+nameLang(q.lang)+(q.image?'':' · 缺图')+'</li>').join('')+'</ul>'+buttons('开始导出 '+rows.length+' 条'),'export')
  confirmAction(async()=>{await api('export',{ids});await poll();showJobs()})
}
act('#single',()=>exportModal([p.id]));act('#batch',()=>exportModal([...sel]))
async function init(){
  try{await refresh()}catch(e){modal('连接失败','<p>请检查本地服务是否正在运行。</p><button class="primary" id="retry">重新连接</button>');act('#retry',()=>location.reload())}
}
init()
setInterval(()=>{if(modalMode==='jobs'||state.jobs.some(j=>['running','queued'].includes(j.state)))poll().catch(()=>{})},1200)
