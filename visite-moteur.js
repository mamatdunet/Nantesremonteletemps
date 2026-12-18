// Visite commentée, à la manière d'un documentaire : lecture automatique, voix off, sous-titres, lieux mis en lumière.
// Les étapes sont dans visite.js. Chaque étape : un titre (t), l'année de départ (a), l'image de comparaison (f : une autre année
// ou un fond IGN ; absent = pas de comparaison), une vue de départ (x, y, z en Lambert-93) et une suite de phrases (seq).
// Chaque phrase porte son texte (s ; v = le même en toutes lettres pour la voix) et, au besoin :
//   im   : 0 l'image ancienne, 1 l'image de comparaison (valable jusqu'au prochain im) ; bat : nombre de battements avant/après ;
//   zone : lieux mis en lumière (p = contour du lieu, en Lambert-93 ; n = nom affiché ; e = place de l'étiquette, sinon le sommet le plus au nord) ;
//   vue  : x, y, z, la caméra s'y rend pendant la phrase ; fig : une photo oblique montrée le temps de la phrase (src, leg, u).
// La voix vient de audio/visite-01.mp3 … et les débuts de phrase de audio/reperes.js (fabrication/voix.py) ; sans ces fichiers,
// la synthèse vocale du navigateur prend le relais, ou à défaut l'étape dure le temps de la lecture.
(function(){
  var C=window.CARTE,VISITE=window.VISITE||[],REPERES=window.REPERES||[];
  if(!C||!VISITE.length)return;
  var map=C.map,el=C.el;
  var etape=-1,avant=null,anim=0,calme=window.matchMedia&&matchMedia('(prefers-reduced-motion:reduce)').matches;
  var joue=false,son=true,vit=1,VITS=[1,1.25,1.5,.85],audio=null,sansFichier=false,voix='',dit=null,ditFini=false;
  var T=0,T0=0,D=1,der=0,repos=0,horl=0,chg=0,seg=-1,img=0,deb=[0],zcle='',BAT=2.6,manuel=false,glisse=false,vol=false,zvu=0,att=0;
  var synth=window.speechSynthesis&&window.SpeechSynthesisUtterance?window.speechSynthesis:null;
  map.createPane('projo').style.zIndex=450;map.getPane('projo').style.pointerEvents='none';
  var projo=L.layerGroup().addTo(map),rprojo=L.svg({pane:'projo',padding:2});
  function dire(s){return s.v||s.s;}
  function estime(e){var n=0;e.seq.forEach(function(s){n+=dire(s).length+1;});return Math.max(6,n/15);}
  function minuter(i){ // début de chaque phrase : mesuré sur l'enregistrement, sinon réparti au prorata des longueurs
    var e=VISITE[i],r=REPERES[i];
    if(voix==='f'&&r&&r.t&&r.t.length===e.seq.length){deb=r.t.slice();return;}
    var n=0,tot=0;e.seq.forEach(function(s){tot+=dire(s).length+1;});
    deb=e.seq.map(function(s){var t=n/tot*D;n+=dire(s).length+1;return t;});
  }
  function nomImage(e,apres){var v=apres?e.f:e.a;return /^\d{4}$/.test(v)?(v==='1923'?'Vers 1923':v):C.nomFond(v);}
  function epoque(e,apres){var t=nomImage(e,apres);el('epoque').textContent=t;el('epoque').classList.toggle('auj',t==="Aujourd'hui");
    el('bascule').textContent='Voir '+nomImage(e,!apres).toLowerCase();}
  function fondre(im,vite){ // fondu entre l'image ancienne et l'image de comparaison
    img=im;chg=horl;C.volet.style.transition='opacity '+(vite?1.3:3)+'s ease-in-out';
    el('opacite').value=im?0:100;C.volet.style.opacity=im?0:1;epoque(VISITE[etape],im);}
  function imageA(tv){ // image voulue à l'instant tv ; un battement alterne avant et après toutes les BAT secondes
    var q=VISITE[etape].seq,k=seg;while(k>=0&&q[k].im===undefined)k--;
    if(k<0)return {im:0};
    if(!q[k].bat||calme)return {im:q[k].im};
    var n=2*q[k].bat-1,ph=Math.floor((tv-deb[k])/BAT),fin=q[k].im;
    return {im:ph>=n?fin:(ph%2===0?fin:1-fin),bat:true};
  }
  function eclairer(zs){ // chaque lieu est entouré d'un contour tracé sur sa forme réelle ; il se montre franchement, puis s'allège pour laisser voir l'image
    var pane=map.getPane('projo');
    if(!zs||!zs.length){zvu=0;pane.style.opacity=0;return;}
    var cle=JSON.stringify(zs);zvu=1;pane.style.opacity=vol?0:1;if(cle===zcle)return;
    zcle=cle;projo.clearLayers();
    zs.forEach(function(z){var haut=z.p[0];z.p.forEach(function(p){if(p[1]>haut[1])haut=p;});if(z.e)haut=z.e;
      L.polygon(z.p.map(function(p){return [p[1],p[0]];}),{pane:'projo',renderer:rprojo,interactive:false,color:'#ffd23f',weight:3,lineJoin:'round',fillColor:'#ffd23f',fillOpacity:.14,className:'contour'}).addTo(projo);
      if(z.n){var m=L.marker([haut[1],haut[0]],{pane:'projo',interactive:false,keyboard:false,icon:L.divIcon({className:'etiq',html:'<span></span>',iconSize:[0,0]})}).addTo(projo);
        m.getElement().firstChild.textContent=z.n;}
    });
  }
  function etroit(){return map.getSize().x<700;}
  // place libre pour le sujet : sous l'étiquette d'époque, au-dessus du sous-titre et du panneau
  function libre(){var s=map.getSize(),h=etroit()?134:64,b=el('visite').offsetHeight+(etroit()?96:84);return {h:h,b:b,w:s.x-(etroit()?20:60),ht:Math.max(140,s.y-h-b)};}
  function bornes(zs){var b=L.latLngBounds([]);zs.forEach(function(z){z.p.forEach(function(p){b.extend([p[1],p[0]]);});});return b;}
  function dedans(zs){var f=libre(),s=map.getSize(),b=bornes(zs),p=map.latLngToContainerPoint(b.getNorthWest()),q=map.latLngToContainerPoint(b.getSouthEast());
    return p.x>=(s.x-f.w)/2&&q.x<=(s.x+f.w)/2&&p.y>=f.h+34&&q.y<=s.y-f.b;}
  function cadre(v,zs){ // le sujet reste au-dessus du panneau ; un lieu entouré doit tenir en entier dans la place libre : on recule et on recentre s'il le faut
    var f=libre(),z=v[2]-(etroit()&&!zs?1:0),c=L.latLng(v[1],v[0]);
    if(zs&&zs.length){var b=bornes(zs),p0=map.project(b.getSouthWest(),0),p1=map.project(b.getNorthEast(),0),
        zf=Math.floor(2*Math.log(Math.min(f.w/Math.abs(p1.x-p0.x),(f.ht-40)/Math.abs(p1.y-p0.y)))/Math.LN2)/2;
      if(zf<z)z=zf;
      var pc=map.project(c,z),q0=map.project(b.getSouthWest(),z),q1=map.project(b.getNorthEast(),z);
      if(Math.min(q0.x,q1.x)<pc.x-f.w/2||Math.max(q0.x,q1.x)>pc.x+f.w/2||Math.min(q0.y,q1.y)<pc.y-f.ht/2+40||Math.max(q0.y,q1.y)>pc.y+f.ht/2){
        var m=map.project(b.getCenter(),z);m.y-=20;c=map.unproject(m,z);}}
    var p=map.project(c,z);p.y+=(f.b-f.h)/2;var d=map.unproject(p,z);return [d.lng,d.lat,z];}
  function camera(v,dur,vite,zs){v=cadre(v,zs);
    if(calme){map.setView([v[1],v[0]],v[2],{animate:false});return;}
    if(Math.abs(map.getZoom()-v[2])>.05){
      vol=true;map.getPane('projo').style.opacity=0;
      map.once('moveend',function(){vol=false;map.getPane('projo').style.opacity=zvu;});
      map.flyTo([v[1],v[0]],v[2],{duration:Math.max(1.1,Math.min(dur*.45,3))});}
    else if(vite)map.panTo([v[1],v[0]],{animate:true,duration:Math.max(.8,Math.min(dur*.35,1.6))});
    else map.panTo([v[1],v[0]],{animate:true,duration:Math.max(1,dur),easeLinearity:1});
  }
  function centreZone(zs){var z=(zs||[])[0];if(!z)return null;var x=0,y=0;z.p.forEach(function(p){x+=p[0];y+=p[1];});return [x/z.p.length,y/z.p.length];}
  function soustitre(){ // la phrase dite s'affiche seule, en sous-titre, au-dessus du panneau
    var q=VISITE[etape].seq,n=el('v-texte'),ici=Math.max(0,seg);
    if(n.dataset.e!==String(etape)){n.dataset.e=etape;n.textContent='';q.forEach(function(s){var sp=document.createElement('span');sp.textContent=s.s+' ';n.appendChild(sp);});}
    Array.prototype.forEach.call(n.children,function(sp,k){sp.classList.toggle('ici',k===ici);});
    var f=q[ici].fig,fg=el('figure');fg.classList.toggle('vu',!!f);
    if(f){var im=fg.querySelector('img'),a=fg.querySelector('a');if(im.getAttribute('src')!==f.src)im.src=f.src;im.alt=f.leg;a.textContent=f.leg;a.href=f.u;}
  }
  function entrer(j){var s=VISITE[etape].seq[j];seg=j;manuel=false;soustitre();
    var du=((j+1<deb.length?deb[j+1]:D)-Math.min(T,D))/vit,cz;
    if(s.vue)camera(s.vue,du,!!s.zone,s.zone);else if(s.zone&&!dedans(s.zone)){cz=centreZone(s.zone);camera([cz[0],cz[1],map.getZoom()],du,true,s.zone);}
    eclairer(s.zone);}
  function taire(){if(audio){audio.onerror=null;audio.pause();}dit=null;if(synth)synth.cancel();}
  function parler(i,j0){ // un fichier son s'il existe, sinon la voix du navigateur à partir de la phrase j0, sinon rien
    var e=VISITE[i];voix='';j0=j0||0;
    if(son&&!sansFichier){
      voix='f';if(!audio)audio=new Audio();
      audio.onerror=function(){sansFichier=true;if(etape===i&&joue)parler(i);};
      audio.src='audio/visite-'+(i<9?'0':'')+(i+1)+'.mp3';audio.defaultPlaybackRate=audio.playbackRate=vit;
      var pr=audio.play();if(pr&&pr.catch)pr.catch(function(x){if(x&&x.name==='NotAllowedError'&&etape===i)jouer(false);});
      D=(REPERES[i]&&REPERES[i].d)||estime(e);minuter(i);T=0;return;
    }
    D=estime(e);
    var fr=synth?synth.getVoices().filter(function(w){return /^fr/i.test(w.lang);}):[];
    if(son&&synth&&!(synth.getVoices().length&&!fr.length))voix='s'; // pas de voix française sur cet appareil : mieux vaut le silence
    minuter(i);T=T0=deb[j0];
    if(voix!=='s')return;
    ditFini=false;
    var u=new SpeechSynthesisUtterance(e.seq.slice(j0).map(dire).join(' '));
    u.lang='fr-FR';u.rate=.95*vit;if(fr.length)u.voice=fr.filter(function(w){return /^fr.FR/i.test(w.lang);})[0]||fr[0];
    u.onend=u.onerror=function(){if(dit!==u)return;if(T-T0<(D-T0)*.4)voix='';else ditFini=true;}; // une voix qui s'arrête aussitôt n'a rien dit
    synth.cancel();dit=u;synth.speak(u);
  }
  function mmss(t){t=Math.max(0,Math.round(t));return Math.floor(t/60)+':'+String(t%60).padStart(2,'0');}
  function rendu(dt){ // met l'écran dans l'état voulu à l'instant T ; l'horloge est celle du fichier son quand il y en a un
    if(voix==='f'){if(isFinite(audio.duration)&&audio.duration>0&&Math.abs(audio.duration-D)>.02){D=audio.duration;minuter(etape);}T=audio.currentTime;}else T+=dt*vit;
    var fin=voix==='f'?audio.ended:voix==='s'?(ditFini||T>D*1.7):T>=D,t=Math.min(T,D),j=0;
    if(fin)repos+=dt*vit;horl+=dt;
    while(j+1<deb.length&&deb[j+1]<=t)j++;
    if(j!==seg)entrer(j);
    var x=imageA(t+repos);if(!manuel&&x.im!==img)fondre(x.im,x.bat);
    if(!glisse){el('curseur').value=Math.round(1000*t/D);el('temps').textContent=mmss(t)+' / '+mmss(D);}
    return fin;
  }
  function pas(t){
    if(etape<0||!joue)return;
    var dt=Math.min(.25,(t-der)/1000);der=t;
    if(rendu(dt)&&repos>1.8&&horl-chg>3.2){ // la voix a fini et l'image est posée : un silence, puis l'étape suivante
      if(etape<VISITE.length-1){aller(etape+1);return;}
      joue=false;boutons();return;}
    anim=requestAnimationFrame(pas);
  }
  function ico(d,trait){return '<svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true" '+(trait?'fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"':'fill="currentColor"')+'>'+d+'</svg>';}
  var ICO={lire:ico('<path d="M7 4.5v15l12.5-7.5z"/>'),pause:ico('<path d="M6.5 4.5h4v15h-4zM13.5 4.5h4v15h-4z"/>'),
    son:ico('<path d="M4 9.5h3.5L12.5 5v14l-5-4.5H4z" fill="currentColor" stroke="none"/><path d="M16 9a4.5 4.5 0 0 1 0 6M18.6 6.4a8 8 0 0 1 0 11.2"/>',1),
    muet:ico('<path d="M4 9.5h3.5L12.5 5v14l-5-4.5H4z" fill="currentColor" stroke="none"/><path d="M16.5 9.5l5 5M21.5 9.5l-5 5"/>',1),
    prec:ico('<path d="M14.5 5.5L8 12l6.5 6.5"/>',1),suiv:ico('<path d="M9.5 5.5L16 12l-6.5 6.5"/>',1)};
  function boutons(){var j=el('jouer'),ip=joue?'pause':'lire',t=joue?'Mettre en pause':'Lecture';
    if(j.dataset.i!==ip){j.dataset.i=ip;j.innerHTML=ICO[ip];}j.title=t;j.setAttribute('aria-label',t);
    var sn=el('son'),ts=son?'Couper la voix':'Rétablir la voix';sn.innerHTML=son?ICO.son:ICO.muet;sn.setAttribute('aria-pressed',String(!son));sn.title=ts;sn.setAttribute('aria-label',ts);
    el('vitesse').textContent=String(vit).replace('.',',')+'×';}
  function jouer(oui){
    if(etape<0||oui===joue)return;joue=oui;boutons();cancelAnimationFrame(anim);
    if(!joue){map.stop();if(voix==='f')audio.pause();else{dit=null;if(synth)synth.cancel();}return;}
    var fini=voix==='f'?audio.ended:T>=D;
    if(fini||T===0){aller(etape);return;}
    if(voix==='f'){var pr=audio.play();if(pr&&pr.catch)pr.catch(function(){});}
    else if(son){var t=T;parler(etape,Math.max(0,seg));if(voix==='f'){try{audio.currentTime=t;}catch(x){}}}
    seg=-1;der=performance.now();anim=requestAnimationFrame(pas);
  }
  function sauter(r){ // clic sur la barre d'avancement
    if(etape<0)return;var t=Math.max(0,Math.min(.995,r))*D,j=0;repos=0;
    if(voix==='f'){try{audio.currentTime=t;}catch(x){}T=t;if(joue&&(audio.paused||audio.ended)){var pr=audio.play();if(pr&&pr.catch)pr.catch(function(){});}}
    else if(voix==='s'&&joue){while(j+1<deb.length&&deb[j+1]<=t)j++;parler(etape,j);}
    else T=t;
    seg=-1;if(!joue)rendu(0);
  }
  function attendre(i){ // la voix ne part qu'une fois la carte arrivée et ses images chargées, avec un délai de garde
    var k=++att,t0=performance.now(),bon=0,b=el('lecteur');
    (function voir(){
      if(k!==att)return;
      if(etape!==i||!joue){b.classList.remove('charge');return;}
      var dt=performance.now()-t0,ok=!(vol&&dt<3500);
      map.eachLayer(function(l){if(l.isLoading&&l.isLoading())ok=false;});
      bon=ok?bon+1:0;
      if(dt>700){b.classList.toggle('charge',bon<2);if(bon<2)el('temps').textContent='Chargement…';}
      if((bon>=2&&dt>300)||dt>12000){b.classList.remove('charge');parler(i);der=performance.now();anim=requestAnimationFrame(pas);return;}
      setTimeout(voir,150);
    })();
  }
  function aller(i){
    if(i<0||i>=VISITE.length)return;
    var e=VISITE[i],cmp=!!e.f;
    etape=i;C.visite=true;cancelAnimationFrame(anim);map.stop();taire();voix='';
    el('v-etape').textContent='Étape '+(i+1)+' sur '+VISITE.length;el('v-titre').textContent=e.t;
    el('prec').disabled=i===0;el('prec').innerHTML=ICO.prec;
    if(i===VISITE.length-1){el('suiv').textContent='Fin';el('suiv').title='Terminer la visite';}else{el('suiv').innerHTML=ICO.suiv;el('suiv').title='Étape suivante';}
    el('suiv').setAttribute('aria-label',el('suiv').title);
    el('bascule').hidden=!cmp;manuel=false;
    C.volet.style.transition='none';el('opacite').value=100;C.regler(e.a,e.f||'','fondu');C.volet.style.opacity=1;img=0;epoque(e,0);
    T=0;repos=0;seg=-1;chg=horl;D=estime(e);minuter(i);el('curseur').value=0;el('temps').textContent='0:00 / '+mmss((REPERES[i]&&REPERES[i].d)||D);
    eclairer(null);soustitre();
    var v0=cadre([e.x,e.y,e.z]);
    if(calme)map.setView([v0[1],v0[0]],v0[2],{animate:false});
    else{vol=true;map.once('moveend',function(){vol=false;});map.flyTo([v0[1],v0[0]],v0[2],{duration:2.4});}
    boutons();att++;el('lecteur').classList.remove('charge');
    if(joue)attendre(i);
  }
  function visiter(lecture){ // lancée par un clic, la voix peut partir ; par le lien #visite, on attend que le visiteur appuie sur Lecture
    el('notice').hidden=true;avant=C.etat();
    if(!avant.plie)C.plier();C.reperes(false);document.body.classList.add('docu');
    el('visite').hidden=false;el('epoque').hidden=false;joue=!!lecture;aller(0);
  }
  function quitter(){
    if(etape<0)return;etape=-1;C.visite=false;joue=false;att++;cancelAnimationFrame(anim);map.stop();taire();
    document.body.classList.remove('docu');el('visite').hidden=true;el('epoque').hidden=true;el('figure').classList.remove('vu');el('v-texte').dataset.e='';
    map.getPane('projo').style.opacity=0;projo.clearLayers();zcle='';C.volet.style.transition='';
    if(avant){el('opacite').value=avant.op;C.regler(avant.an,avant.fond,avant.mode);if(!avant.plie)C.plier();if(avant.rep)C.reperes(true);avant=null;}
  }
  el('visiter').hidden=false;el('visiter').textContent='▶ Visite commentée : '+VISITE.length+' étapes';
  el('visiter').addEventListener('click',function(){visiter(true);});
  el('v-fermer-visite').addEventListener('click',quitter);
  el('jouer').addEventListener('click',function(){jouer(!joue);});
  el('prec').addEventListener('click',function(){joue=true;boutons();aller(etape-1);});
  el('suiv').addEventListener('click',function(){if(etape===VISITE.length-1){quitter();return;}joue=true;boutons();aller(etape+1);});
  el('son').addEventListener('click',function(){son=!son;boutons();if(etape<0)return;
    if(!son){taire();voix='';}else if(joue){var t=T;parler(etape,Math.max(0,seg));if(voix==='f'){try{audio.currentTime=t;}catch(x){}}}});
  el('vitesse').addEventListener('click',function(){vit=VITS[(VITS.indexOf(vit)+1)%VITS.length];boutons();
    if(audio)audio.defaultPlaybackRate=audio.playbackRate=vit;if(joue&&voix==='s')parler(etape,Math.max(0,seg));});
  var cur=el('curseur');
  cur.addEventListener('pointerdown',function(){glisse=true;});
  cur.addEventListener('input',function(){glisse=true;el('temps').textContent=mmss(this.value/1000*D)+' / '+mmss(D);});
  cur.addEventListener('change',function(){glisse=false;sauter(this.value/1000);});
  el('bascule').addEventListener('click',function(){if(etape<0)return;manuel=true;fondre(1-img,true);});
  document.addEventListener('keydown',function(ev){
    if(etape<0)return;
    if(ev.key==='Escape'){quitter();return;}
    var t=ev.target.tagName;if(t==='INPUT'||t==='SELECT')return;
    if(ev.key===' '&&t!=='BUTTON'){ev.preventDefault();jouer(!joue);}
    else if(ev.key==='ArrowRight')el('suiv').click();else if(ev.key==='ArrowLeft'&&etape>0)el('prec').click();});
  if(C.depart)visiter(false);
})();
