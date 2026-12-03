/* The Line and the Hand: the campaign's rules. No drawing, no DOM.
   It changes nothing in engine.js: it wraps the functions LH exports, builds each mission's board on top of a normal battle,
   and decides for itself when a mission is won or lost. A page that does not load this file plays exactly as before.
   The missions themselves (maps, decks, words) are in missions.js. */
(function(root,LH){
'use strict';
var C=LH.C,FOES=LH.FOES,O={},MS={},ORDER=[],CUR=null;
['newRun','move','unmove','hold','tend','engage','play','redraw','endHand','pressOn','leave','closeClash','endTurn','enemyStep','nm','preview','effects','clashEffects','cardText','ansText','playable','nextBattle','ground','labels'].forEach(function(k){O[k]=LH[k]});

/* ---------- cards the campaign adds. Arts carry the rank the page had given them by that chapter. ---------- */
var ROM=['','I','II','III','IV','V'];
function add(id,c){C[id]=c}
function ranks(base,art,name,tree,kind,list){list.forEach(function(v){var c={n:name,r:ROM[v.r],t:tree,k:kind,art:art};for(var k in v)if(k!=='r')c[k]=v[k];add(base+v.r,c)})}
/* what he has before any Art: his own body */
add('c_step',{n:'A Step',t:'foot',k:'Attack',c:1,m:1,dmg:5,art:'darrow1'});
add('c_brace',{n:'Brace',t:'foot',k:'Skill',c:1,blk:5,art:'darrow1'});
add('c_shoulder',{n:'Shoulder',t:'foot',k:'Attack',c:1,m:1,dmg:5,art:'darrow1'});
add('c_word',{n:'A Plain Word',t:'eye',k:'Attack',c:1,m:1,dmg:5,art:'darrow1'});
add('c_stand',{n:'Stand',t:'foot',k:'Skill',c:1,blk:5,art:'darrow1'});
add('c_pull',{n:'Pull',t:'foot',k:'Attack',c:1,m:1,dmg:6,art:'darrow1'});
add('c_slack',{n:'Let It Have the Weight',t:'breath',k:'Skill',c:1,blk:8,art:'long_breath'});
add('c_wood',{n:'Wooden Sword',t:'blade',k:'Attack',c:1,m:1,dmg:5,art:'darrow1'});
add('c_bind',{n:'The Bind',t:'blade',k:'Skill',c:1,blk:4,halve:1,art:'seated_blade'});
add('c_stick',{n:'The Stick',t:'foot',k:'Attack',c:1,m:1,dmg:5,art:'darrow'});
add('c_bar',{n:'The Stick, Barred',t:'foot',k:'Skill',c:1,blk:8,art:'darrow'});
add('c_patience',{n:'Patience',t:'blade',k:'Attack',c:1,m:1,dmg:7,art:'high-guard'});
add('c_guard',{n:'Guard',t:'foot',k:'Skill',c:1,blk:6,art:'darrow'});
/* the whetstone at the road's camp: each plain card of his own has a honed twin, three better (as the game's Strike, 7 to 10, and Guard, 6 to 9) */
['c_step','c_brace','c_shoulder','c_word','c_stand','c_pull','c_slack','c_wood','c_bind','c_stick','c_bar','c_patience','c_guard'].forEach(function(id){var c=C[id],d={};for(var k in c)d[k]=c[k];d.r='honed';if(c.dmg)d.dmg=c.dmg+3;else d.blk=c.blk+3;add(id+'h',d);c.hone=id+'h'});
ranks('c_still','stillwater','Stillwater Stance','foot','Skill',[{r:1,c:1,blk:7},{r:2,c:1,blk:9},{r:3,c:1,blk:11}]);
ranks('c_mend','menders_patience',"The Mender's Patience",'bind','Skill',[{r:1,c:1,ex:1,heal:4},{r:2,c:1,ex:1,heal:5},{r:3,c:1,ex:1,heal:6,cleanse:1},{r:4,c:1,ex:1,heal:8,cleanse:1}]);
ranks('c_eye','wardens_eye',"Warden's Eye",'eye','Skill',[{r:1,c:0,draw:1},{r:2,c:0,draw:1,open:1},{r:3,c:0,draw:2},{r:4,c:0,draw:2,open:1}]);
ranks('c_breath','long_breath','The Long Breath','breath','Skill',[{r:1,c:0,ex:1,en:1},{r:2,c:0,ex:1,en:2}]);
ranks('c_ground','groundbreaker','Groundbreaker','foot','Attack',[{r:2,c:2,m:1,dmg:8,push:1},{r:3,c:2,m:1,dmg:10,push:1}]);
ranks('c_far','far_cast','The Far Cast','cast','Attack',[{r:1,c:1,dmg:6}]);
ranks('c_seated','seated_blade','The Seated Blade','blade','Attack',[{r:2,c:1,m:1,dmg:6,dmgStood:10}]);
ranks('c_hand','measured_hand','The Measured Hand','cast','Attack',[{r:1,c:0,dmg:3},{r:2,c:0,dmg:4}]);
ranks('c_over','overwall','Overwall','cast','Attack',[{r:1,c:1,dmg:6,pierce:1}]);
/* the Arts that came later (the sheet, as of the week each mission retells): a fall taken without harm, one blow that staggers, the road */
ranks('c_soft','soft_landing','Soft Landing','foot','Skill',[{r:1,c:0,blk:4}]);
ranks('c_hammer','hammerfall','Hammerfall','blade','Attack',[{r:1,c:2,ex:1,m:1,dmg:10,halve:1}]);
ranks('c_road','long_road','The Long Road','breath','Skill',[{r:1,c:0,draw:1,again:1}]);
/* on his sheet, and in no day a mission has retold yet: they go with him on the road, and into the mission that first retells a day he had them */
ranks('c_counsel','morning_counsel',"Morning's Counsel",'eye','Skill',[{r:1,c:0,ex:1,counsel:1}]);
ranks('c_gate','wicket_gate','The Wicket Gate','cast','Attack',[{r:1,c:1,dmg:5,mark:1}]);
var NOW=['c_counsel1','c_gate1'];
/* the Knight Who Fell, with the Grace in him: the Arts that are sealed now */
add('g_thunder',{n:'Thunderstep',r:'the Grace',t:'foot',k:'Attack',c:1,m:1,dmg:12,art:'thunderstep'});
add('g_turning',{n:'The Turning Blade',r:'the Grace',t:'blade',k:'Attack',c:1,m:1,dmg:9,hits:2,art:'turning_blade'});
add('g_stoop',{n:"Hawk's Stoop",r:'the Grace',t:'foot',k:'Attack',c:1,m:1,dmg:10,pierce:1,art:'high-guard'});
add('g_anchor',{n:'Anchor',r:'the Grace',t:'foot',k:'Skill',c:1,blk:14,art:'stillwater'});
add('g_quick',{n:'The Quickening',r:'the Grace',t:'eye',k:'Skill',c:0,draw:2,en:1,art:'wardens_eye'});
add('frost',{n:'Frost',t:'bind',k:'Wound',c:0,dead:1});
add('turn',{n:'Turn',t:'foot',k:'Skill',c:0,art:'darrow1'});
/* lent by whoever stands with him. Each needs its risen twin (the engine asks for id+'2' after two fights). */
function lend(id,c,up){c.lent=1;c.c=0;add(id,c);var d={};for(var k in c)d[k]=c[k];for(k in up)d[k]=up[k];d.r='risen';add(id+'2',d)}
lend('c_now',{n:'Maelis: "Now"',t:'bind',k:'Skill',en:1,art:'maelis'},{draw:1});
lend('c_bro',{n:"A Brother's Shoulder",t:'foot',k:'Skill',blk:4,art:'brother'},{blk:6});
lend('c_raesh',{n:"Rae's Shoulder",t:'foot',k:'Attack',dmg:6,art:'rae1'},{dmg:8});
lend('c_lampw',{n:"Wren's Lamp",t:'eye',k:'Skill',draw:1,art:'wren1'},{draw:2});
lend('c_ashdrop',{n:'Ash on the Drop Side',t:'foot',k:'Skill',blk:4,art:'ash1'},{blk:6});
lend('c_lamp',{n:'The Lamp',t:'eye',k:'Skill',halve:1,pin:1,art:'wren'},{draw:1});
lend('c_wide',{n:'"Ride Wide"',t:'eye',k:'Skill',blk:6,art:'aldric'},{blk:8});
/* ---------- growing, by cards: a fighter's marks buy a rank for one of the cards in that fighter's own hand ---------- */
function variant(id,rank,over){var c={},b=C[id],k;for(k in b)if(k!=='p')c[k]=b[k];for(k in over)c[k]=over[k];c.r=ROM[rank];c.base=id;add(id+'_'+rank,c)}
variant('hew',2,{dmg:10});variant('hew',3,{dmg:12});variant('fast',2,{blk:10});variant('fast',3,{blk:12});variant('bellow',2,{draw:1});variant('bellow',3,{draw:1,blk:4});
variant('legs',2,{dmg:8});variant('legs',3,{dmg:10});variant('worry',2,{dmg:6});variant('worry',3,{dmg:8});variant('slip',2,{blk:6});variant('slip',3,{blk:6,draw:1});
variant('stone',2,{dmg:7});variant('stone',3,{dmg:9});variant('count',2,{open:1});variant('count',3,{open:1,draw:1});variant('duck',2,{blk:7});variant('duck',3,{blk:9});
var GROW={H:['hew','fast','bellow'],A:['legs','worry','slip'],W:['stone','count','duck']},LEVELS=[3,7,12,18,25,33];
/* ---------- a fighter's deck: the basics everyone carries, under the cards that are that fighter's own ---------- */
add('b_strike',{n:'Strike',t:'blade',k:'Attack',c:1,dmg:5,basic:1});   /* not held to arm's length: whoever can reach can strike */
add('b_guard',{n:'Guard',t:'foot',k:'Skill',c:1,blk:5,basic:1});
var KIT={H:['b_strike','b_strike','b_guard','b_guard','hew','hew','fast','fast','bellow'],
  A:['b_strike','b_strike','b_guard','legs','legs','worry','worry','slip','slip'],
  W:['b_strike','b_strike','b_guard','stone','stone','stone','count','count','duck']};
/* ---------- combos: one card sets it up, another pays. The card says what it wants; when it has it, it is played as its stronger twin. ---------- */
var COMBO={
  hew:{when:function(K){return K.block>=6},up:{dmg:4},text:'From behind 6 block or more, 4 harder.'},                          /* Stand Fast, then Hew */
  legs:{when:function(K){return !!K.open},up:{dmg:4},text:'On an Open foe, 4 harder, before the half again.'},                 /* Worry, then Take the Legs */
  slip:{when:function(K){return (K._atk||0)>=1},up:{draw:1},text:'After a blow this hand, draw 1 as well.'},                   /* bite, then away */
  stone:{when:function(K){return (K._atk||0)>=1},up:{dmg:3},text:'After another blow this hand, 3 harder.'},                   /* the second stone finds the range */
  c_stick:{when:function(K){return !!K.open||!!K.pin||!!(K.d&&K.d.pinned)},up:{dmg:4},text:'On a foe who is Open or Pinned, 4 harder.'},   /* a friend's work, or the Eye's, then the stick */
  c_patience:{when:function(K){return !!K.open||!!K.pin||!!(K.d&&K.d.pinned)},up:{dmg:4},text:'On a foe who is Open or Pinned, 4 harder.'}
};
function twin(id){var b=C[id],c={},k,cb=COMBO[b.base||id];for(k in b)c[k]=b[k];for(k in cb.up)c[k]=(c[k]||0)+cb.up[k];c.base=b.base||id;c.combo=1;add(id+'_c',c)}
Object.keys(COMBO).forEach(function(id){twin(id);[2,3].forEach(function(r){if(C[id+'_'+r])twin(id+'_'+r)})});
/* the card as it would be played right now: its twin, if what it wants is there */
function eff(K,id){var c=C[id],cb=c&&COMBO[c.base||id];return cb&&K&&C[id+'_c']&&!c.combo&&cb.when(K)?id+'_c':id}
/* words between friends: fights with someone beside him make a bond. At the first, that friend's lent card comes already risen; at the second, he starts with block when they stand with him. The words are the page's. */
var BOND1=3,BOND2=8,BONDS={
  Hollis:['"We\'re in the middle of a lesson," said Hollis.','Chapter 5'],
  Wren:['"Technically he weighs about two of me," said Wren.','Chapter 2'],
  Rae:['"Don\'t teach him that, Wren," said Rae.','Chapter 5'],
  Maelis:['"And you\'ve walked to your stone," said Maelis.','Chapter 5'],
  Ash:['Ash got there first and lay down across the sill, the way she lay across every door now that had somebody behind it.','Chapter 4']};
function rankOf(picks,id){var n=1;(picks||[]).forEach(function(q){if(q===id)n++});return Math.min(3,n)}
function grown(deck,picks){return deck.map(function(id){var b=(C[id]&&C[id].base)||id,r=rankOf(picks,b);return r>1&&C[b+'_'+r]?b+'_'+r:b})}
function levelOf(marks){var n=0;LEVELS.forEach(function(t){if((marks||0)>=t)n++});return n}
/* the road is a supplement to the missions, never a way round them: its marks (r) count only as far as the next rank the
   missions' own marks (m) have not reached yet. roadRoom is how many more it can still bring; marksOf what counts. */
function roadRoom(g){var nx=LEVELS[levelOf(g.m)];return nx?Math.max(0,nx-g.m-(g.r||0)):0}
function marksOf(g){var nx=LEVELS[levelOf(g.m)];return g.m+Math.min(g.r||0,nx?nx-g.m:0)}
function growAll(G,grow,bond,kit){grow=grow||{};bond=bond||{};G.u.forEach(function(u){if(u.side!==0)return;
  if(GROW[u.id]&&u.deck&&u.deck.length&&(kit||(grow[u.id]&&grow[u.id].length)))setDeck(G,u,grown(kit?KIT[u.id]:u.deck,grow[u.id]||[]));
  if((bond[u.n]||0)>=BOND1)u.fights=Math.max(u.fights||0,2)})}
function earnOf(G){return G.earn||(G.earn={marks:{},bond:{}})}
function roadWon(G){if(!G.over||!(G.over.win||G.over.done)||G.over.paid||!G.rf||G.rf.n!==G.run.n)return;G.over.paid=1;var e=earnOf(G).marks;for(var id in G.rf.ids)e[id]=(e[id]||0)+1}
function bondUp(G,K){if(K.a!==G.u[0])return;(K.p.lend||[]).forEach(function(o){if(!BONDS[o.n])return;var e=earnOf(G).bond;e[o.n]=(e[o.n]||0)+1;if(((CP.bond||{})[o.n]||0)>=BOND2)K.block+=2})}
/* on the road a fighter earns by the battle won, one mark for each he fought in, not by the fight */
function markUp(G,K){var a=K.a,e=earnOf(G).marks;
  if(!G.ms){if(GROW[a.id]){var f=G.rf&&G.rf.n===G.run.n?G.rf:(G.rf={n:G.run.n,ids:{}});f.ids[a.id]=1}roadWon(G);return}
  if(GROW[a.id])e[a.id]=(e[a.id]||0)+1+(K.d.hp<=0?1:0);
  if(G.cs&&G.cs.tally){var t=G.cs.tally[a.n]||(G.cs.tally[a.n]={f:0,d:0,k:0});t.f++;t.d+=K.dealt||0;if(K.d.hp<=0)t.k++}}

/* ---------- something on the map besides foes: a thing to reach. What it gives is a card, a breath of luck, or a moment's rest. ---------- */
function findAt(G,u){var S=G.cs;if(!S||!S.finds||u.side!==0)return;S.finds.forEach(function(f){if(f.got||f.x!==u.x||f.y!==u.y)return;f.got=1;S.found=(S.found||0)+1;
  if(f.pool&&f.pool.length){var pk=f.pool[lcg((G.seed|0)^(f.wx*7919+f.wy*104729+0x51ed))(f.pool.length)];for(var pkk in pk)f[pkk]=pk[pkk]}
  var D=G.u[0],t=(f.to==='self'&&u.dk)?u:D,msg=f.t||'';
  if(f.card&&C[f.card]&&t.dk){t.deck.push(f.card);t.dk.draw.push(f.card);msg+=' '+C[f.card].n+' goes to the top of '+(t===D?'his':t.n+'\'s')+' pile.'}
  if(f.heal){u.hp=Math.min(u.max,u.hp+f.heal);msg+=' '+u.n+' is the better for it by '+f.heal+'.'}
  if(f.insp){G.run.insp+=f.insp;msg+=' Inspiration, '+f.insp+' more.'}
  log(G,(f.n?f.n+'. ':'')+msg.replace(/^ /,''),'good')})}

/* ---------- a map longer than the board: the view follows the company, and nobody is left behind ---------- */
function march(G){
  var M=MS[G.ms],Wd=M&&M.world,S=G.cs;if(!Wd||G.clash||G.over||!S)return 0;var rest=Wd.rows.length-7-S.top;if(rest<=0)return 0;
  var rear=7,lead=0;G.u.forEach(function(u){if(u.side===0&&u.hp>0&&!u.still){rear=Math.min(rear,u.y);lead=Math.max(lead,u.y)}});
  var k=Math.min(rear,rest);if(k<1||lead<4)return 0;
  S.top+=k;S.scrolls=(S.scrolls||0)+1;S.scrolled=k;G.map.rows=Wd.rows.slice(S.top,S.top+7);G.map.name=M.map.name+new Array(S.scrolls+1).join('​');
  G.u=G.u.filter(function(u){if(u.side===2)return true;u.y-=k;u.from=null;return u.y>=0});
  S.finds.forEach(function(f){f.y-=k});
  S.ahead=S.ahead.filter(function(a){var y=a.Y-S.top;if(y<0||y>6)return y>6;spawn(G,a.k,a.x,y);return false});
  return k;
}

/* words for cards whose effect is the story's, not a number */
var CT={turn:'Plant the left foot and turn on it, fast and low, the way he has ten thousand times.',frost:'The warmth is gone.'};

/* ---------- foes and ordeals. hp, atk and ans here are exactly what the mission plays with (no difficulty scaling). ---------- */
var FD={
  Z:{n:'',key:'zz',t:'foot',hp:1,mov:0,rng:0,atk:0,boss:1,ans:[{b:0,d:0}]},   /* never seen: the engine wants a captain on every board */
  wend:{n:'The Wend',key:'wend',t:'cast',hp:90,mov:0,rng:1,atk:1,ordeal:1,ans:[{b:0,d:6},{b:0,d:8}]},
  hall1:{n:'The Length of the Hall',key:'hall',t:'foot',hp:20,mov:0,rng:1,atk:1,ordeal:1,ans:[{b:0,d:6},{b:0,d:8}]},
  hall2:{n:'Without the Stick',key:'hall',bare:1,t:'foot',hp:24,mov:0,rng:1,atk:1,ordeal:1,ans:[{b:0,d:8},{b:0,d:10}]},
  doorman:{n:'Third Man',key:'greycloak',t:'blade',hp:28,mov:0,rng:1,atk:5,tough:1,ans:[{b:4,d:7},{b:0,d:9}]},   /* his shoulder in the gap: the wicket shuts when he is put back out */
  seeker:{n:'Grey Cloak',key:'greycloak',t:'blade',hp:20,mov:0,rng:0,atk:1,scripted:1,ans:[{b:0,d:1}]},
  question:{n:'The Question',key:'question',t:'foot',hp:25,mov:0,rng:1,atk:1,ordeal:1,ans:[{b:0,d:10},{b:4,d:12}]},
  sliver:{n:'The Black Glass',key:'sliver',t:'foot',hp:30,mov:0,rng:1,atk:1,ordeal:1,tough:99,fixed:1,ans:[{b:0,d:14},{b:0,d:19},{b:0,d:25}]},   /* the cold climbs: its order is the scene's */
  spar:{n:'Hollis',key:'hollis-foe',t:'blade',hp:46,mov:0,rng:1,atk:6,proper:1,ans:[{b:6,d:11},{b:0,d:15},{b:9,d:10}]},
  guest:{n:"Confessor's Man",key:'guest',t:'blade',hp:18,mov:2,rng:1,atk:5,ans:[{b:3,d:6},{b:0,d:8}]},
  bigman:{n:'Big Man',key:'guest',t:'blade',hp:40,mov:2,rng:1,atk:11,tough:1,ans:[{b:5,d:11},{b:0,d:14}]},
  last:{n:'The Last Hundred',key:'steps',t:'foot',hp:16,mov:0,rng:1,atk:1,ordeal:1,ans:[{b:0,d:11},{b:0,d:13}]},
  reach:{n:'The Long Reach',key:'steps',t:'foot',hp:22,mov:0,rng:1,atk:1,ordeal:1,ans:[{b:0,d:13},{b:0,d:15}]},
  elbow:{n:'The Elbow',key:'steps',t:'foot',hp:18,mov:0,rng:1,atk:1,ordeal:1,ans:[{b:4,d:14},{b:0,d:16}]},
  shins:{n:'The Shins',key:'steps',t:'foot',hp:14,mov:0,rng:1,atk:1,ordeal:1,ans:[{b:0,d:12},{b:0,d:13}]},
  /* for the fights told larger than the page tells them */
  pike:{n:'Levy Pike',key:'pikeman',t:'foot',hp:20,mov:2,rng:1,atk:5,ans:[{b:5,d:6},{b:0,d:9}]},
  pitch:{n:'Boy with a Pitchfork',key:'pitchfork',t:'cast',hp:16,mov:2,rng:2,atk:5,ans:[{b:0,d:5},{b:0,d:7}]},          /* reaches two tiles; Cast, so Hollis is his answer */
  horn:{n:'Boy with the Horn',key:'hornboy',t:'foot',hp:16,mov:2,rng:1,atk:4,rally:1,ans:[{b:3,d:3},{b:4,d:2}]},      /* while he stands, the others strike harder */
  lymer:{n:'Lymer',key:'lymer',t:'cast',hp:18,mov:4,rng:1,atk:7,ans:[{b:0,d:4,n:2},{b:0,d:3,n:3}]},                 /* the grey cloaks' hound: quick, and it bites more than once */
  lister:{n:'Grey Cloak with the List',key:'greycloak',t:'blade',hp:28,mov:2,rng:1,atk:7,rally:1,ans:[{b:4,d:9},{b:0,d:11}]},
  darkmail:{n:'Dark Coat in Mail',key:'darkcoat',t:'foot',hp:30,mov:3,rng:1,atk:8,tough:2,ans:[{b:5,d:8},{b:0,d:11}]},
  darklead:{n:'First Rider',key:'darkcoat',t:'blade',hp:30,mov:4,rng:1,atk:9,rally:1,enrage:3,ans:[{b:0,d:10},{b:6,d:8}]},
  sergeant:{n:'Levy Sergeant',key:'sergeant',t:'blade',hp:34,mov:2,rng:1,atk:7,enrage:3,ans:[{b:6,d:9},{b:0,d:12}]},
  cloak:{n:'Grey Cloak',key:'greycloak',t:'blade',hp:34,mov:3,rng:1,atk:8,ans:[{b:0,d:11},{b:5,d:9}]},
  darkcoat:{n:'Dark Coat',key:'darkcoat',t:'blade',hp:26,mov:4,rng:1,atk:9,ans:[{b:0,d:6,n:2},{b:0,d:5,n:3}]},
  ysra:{n:'Ysra Tal',key:'ysra-tal',t:'blade',hp:62,mov:3,rng:1,atk:11,proper:1,ans:[{b:0,d:6,n:3},{b:8,d:15},{b:0,d:19}]},
  walker:{n:'Walker',key:'walker',t:'foot',hp:22,mov:1,rng:1,atk:7,barbed:1,ans:[{b:0,d:12},{b:0,d:15}]}
};
FOES.Z=FD.Z;

/* ---------- the fire: camp cards he may carry into the larger fights, paid for in stars ---------- */
var DEEP=3,PACK=3,SHOP=LH.POOL.filter(function(id){return !C[id].spoil&&!C[id].spoilKill});

/* ---------- small tools ---------- */
function lcg(seed){var s=(seed|0)||1;return function(n){s=(Math.imul(s,1664525)+1013904223)|0;return ((s>>>8)%n+n)%n}}
function shuffle(a,rn){a=a.slice();for(var i=a.length-1;i>0;i--){var j=rn(i+1),t=a[i];a[i]=a[j];a[j]=t}return a}
function clone(o){return JSON.parse(JSON.stringify(o))}
function U(G,id){for(var i=0;i<G.u.length;i++)if(G.u[i].id===id)return G.u[i];return null}
function up(u){return !!u&&u.hp>0}
function foes(G){return G.u.filter(function(o){return o.side===1&&o.hp>0})}
function mates(G){return G.u.filter(function(o){return o.side===0&&o.hp>0})}
function foe(G,type){return G.u.filter(function(o){return o.side===1&&o.type===type&&o.hp>0})[0]||null}
function on(u,x,y){return !!u&&u.x===x&&u.y===y}
function dist(a,b){return Math.abs(a.x-b.x)+Math.abs(a.y-b.y)}
function log(G,t,c){G.log.push([t,c||'',1]);if(G.log.length>6)G.log.splice(0,G.log.length-6);if(c==='good'||c==='hurt')toast(G,t,c)}
/* said aloud over the board: a beat of the story as it happens, someone new beside him */
function toast(G,t,kind,img){if(G.cs&&G.cs.toasts)G.cs.toasts.push({t:t,k:kind||'',img:img||''})}
/* a rule, the first time it matters. The screen shows each once, ever, and keeps them to read again. */
var TIPS={
  brk:['Broken','His tree beats theirs. Land one hit and the answer this hand is halved.'],
  lent:['A lent card','Whoever stands beside him lends a card. It costs nothing, and it is gone when the fight ends.'],
  far:['From two tiles','Only thrown cards reach from here, on one less breath. Most foes cannot answer at all.'],
  guard:['Guard','Block he did not need stays as guard through their turn. Guard that holds a blow whole strikes back.'],
  held:['Held breath','Breath he did not spend is held, up to 2, for his next hand.'],
  wound:['A Wound','A dead card in the hand until the battle ends. The Mender\'s Patience, or a tending hand, sets one aside.'],
  tough:['Tough','Every blow on this one lands for less. One big blow beats two small ones.'],
  flurry:['Several blows','The answer comes as several small blows. Block soaks each in turn.'],
  rally:['The others strike harder','While this one stands, every other foe strikes harder. Send this one off first.'],
  enrage:['Half health','At half health this one strikes harder. Finish it quickly, or block.'],
  ordeal:['Not a man','A river, a stair, the cold: what he deals is ground covered, and its answer is what it costs him.'],
  rounds:['Press on, or break off','After the answer he may press on for another round, a little dearer each time, or break off with what he has.'],
  cover:['Cover','Whoever stands in cover takes less on their turn, and a foe in cover starts with block.'],
  rise:['Risen','After two fights a friend\'s lent card comes back stronger.'],
  combo:['A combo','Some cards want something first: block already up, a foe laid Open, a blow already struck. Played then, they land harder. The card says what it wants.']
};
function tip(G,id){if(G.cs&&G.cs.tips&&TIPS[id]&&G.cs.tips.indexOf(id)<0)G.cs.tips.push(id)}
/* How it plays, with the campaign's own words after the game's */
var glossG=LH.gloss;LH.gloss=function(){function Y(id,n,t){return {id:id,n:n,t:t}}return glossG().concat([{id:'cp',h:'The campaign',items:[
  Y('stars','Stars','A mission gives a star for each thing on its list, up to three. Only the best telling of each counts, and they are spent at the fire.'),
  Y('marks','Marks and ranks','Hollis, Ash and Wren earn a mark for each fight they take in a mission, and one more for a foe sent off. A rank comes at '+LEVELS.join(', ')+' marks: it raises every copy of one card, for good.'),
  Y('roadmarks','Marks on the road','One mark for each battle won, to each of them who fought in it. The road takes them as far as their next rank and no further: the ranks beyond come from the missions.'),
  Y('fire','The fire and the pack','Stars buy cards at the fire. The pack goes into the fights told larger than the page; the page\'s own scenes keep the page\'s deck.'),
  Y('find','Found on the ground','A ◆ on the board is something to pick up: whoever steps onto it takes it.'),
  Y('bond','Bonds','Darrow\'s fights beside a friend bring a bond: that friend\'s lent card comes already risen. A second bond adds 2 block when Darrow fights beside them.')]}])};
function tipsFor(G,K){
  var d=K.d;if(K.canBreak)tip(G,'brk');if(K.p&&K.p.lend&&K.p.lend.length){tip(G,'lent');if(K.hand.some(function(c){return C[c]&&C[c].r==='risen'}))tip(G,'rise')}if(K.p&&K.p.far)tip(G,'far');if(K.p&&K.p.wood)tip(G,'cover');
  if(d.ordeal)tip(G,'ordeal');else{if(d.tough)tip(G,'tough');if(d.ans.some(function(x){return x.n>1}))tip(G,'flurry');if(d.rally)tip(G,'rally');if(d.enrage)tip(G,'enrage')}
}
/* hot: the rule matters now, and the screen opens it in full rather than folding it to a line */
function hint(G,t,hot){G.cs.hint=t||'';G.cs.hot=!!hot}
/* a pile set by hand: these ids are drawn first, in this order; the rest of the deck is shuffled under them */
function stack(G,u,ids){var rest=u.deck.slice(),rn=lcg(G.seed^0x5bd1);ids.forEach(function(id){var j=rest.indexOf(id);if(j>=0)rest.splice(j,1)});u.dk={draw:shuffle(rest,rn).concat(ids.slice().reverse()),disc:[],gone:[]}}
/* one step toward a tile, round the walls and round whoever stands in the way; false when there is no way */
function stepToward(G,u,gx,gy){
  var seen={},q=[[gx,gy,0]];seen[gx+','+gy]=0;
  while(q.length){var c=q.shift();[[1,0],[-1,0],[0,1],[0,-1]].forEach(function(d){var x=c[0]+d[0],y=c[1]+d[1],k=x+','+y;if(!LH.ok(G,x,y)||seen[k]!==undefined)return;var w=LH.at(G,x,y);if(w&&w!==u)return;seen[k]=c[2]+1;q.push([x,y,c[2]+1])})}
  var here=seen[u.x+','+u.y];if(here===undefined||here===0)return false;
  var best=null;[[1,0],[-1,0],[0,1],[0,-1]].forEach(function(d){var x=u.x+d[0],y=u.y+d[1],k=x+','+y;if(seen[k]!==undefined&&seen[k]<here&&!LH.at(G,x,y)&&(!best||seen[k]<best[2]))best=[x,y,seen[k]]});
  if(!best)return false;u.x=best[0];u.y=best[1];return true;
}
function spawn(G,type,x,y,over){
  if(!G.tpl[type]||LH.at(G,x,y))return null;var o=clone(G.tpl[type]);G.cs.n=(G.cs.n||0)+1;o.id=type+'_s'+G.cs.n;o.x=x;o.y=y;o.hp=o.max;if(over)for(var k in over)o[k]=over[k];G.u.push(o);return o;
}
var api={U:U,up:up,foes:foes,mates:mates,foe:foe,on:on,dist:dist,log:log,hint:hint,toast:toast,tip:tip,stack:stack,stepToward:stepToward,spawn:spawn};

/* ---------- a mission's board, built on a normal battle ---------- */
function setDeck(G,u,deck,first){u.deck=deck.slice();if(first)stack(G,u,first);else u.dk={draw:shuffle(u.deck,lcg(G.seed^(u.id.charCodeAt(0)*7919))),disc:[],gone:[]}}
function dress(G,u,p){
  for(var k in p)if(k!=='at'&&k!=='deck'&&k!=='first'&&k!=='from'&&k!=='hp')u[k]=p[k];
  if(p.hp){u.hp=u.max=p.hp}
  if(p.deck)setDeck(G,u,p.deck,p.first);else if(p.deck===null){delete u.deck;delete u.dk;u.hn=0;u.br=0}
  if(p.at){u.x=p.at[0];u.y=p.at[1]}
  if(p.still){u.mov=0;u.rng=0;u.throws=0;u.tend=0;u.tends=0}
}
function start(id,opts){
  var M=MS[id];if(!M)throw new Error('no such mission: '+id);opts=opts||{};
  var lvl=opts.level!==undefined?opts.level:(CP.level||0),pack=M.tall?(opts.pack||CP.pack||[]).filter(function(c){return SHOP.indexOf(c)>=0}).slice(0,PACK):[];
  var pos={},keys=[],fl=[['Z',0,0]];['D','H','A','W','R'].forEach(function(k){pos[k]=(M.party[k]&&M.party[k].at)||[0,0]});
  (M.foes||[]).forEach(function(f,i){var key=f.k+'_'+i;FOES[key]=FD[f.k];keys.push(key);fl.push([key,f.at?f.at[0]:0,f.at?f.at[1]:0])});
  var keep=LH.MAPS[0],G;LH.MAPS[0]={name:M.map.name,rows:M.map.rows,pos:pos,foes:fl};
  try{G=O.newRun({seed:opts.seed,rounds:M.rounds||1,level:0,deck:['c_brace']})}finally{LH.MAPS[0]=keep;keys.forEach(function(k){delete FOES[k]})}
  G.ms=id;G.cs={hint:'',turnsHeld:0,clashes:0,hurt:0,result:null,level:lvl,pack:pack,toasts:[],tips:[],tally:{},finds:[],found:0,top:0,ahead:[]};G.earn={marks:{},bond:{}};G.tpl={};G.run.insp=M.insp||0;G.run.spoils=0;
  /* the marker captain: off the board, on nobody's side */
  var z=U(G,'Z');z.side=2;z.x=-9;z.y=-9;
  /* the foes, with the mission's own numbers */
  var gone=[],vr=lcg((G.seed|0)^0x2f1d);
  (M.foes||[]).forEach(function(f,i){var u=U(G,f.k+'_'+i),d=FD[f.k];u.type=f.k;u.hp=u.max=d.hp;u.atk=d.atk;u.ans=d.ans.map(function(x){return {b:x.b||0,d:x.d,n:x.n||1}});
    for(var k in f)if(k!=='k'&&k!=='at'&&k!=='tpl')u[k]=f[k];if(f.hp)u.max=f.hp;
    if(lvl&&!d.scripted){u.ans.forEach(function(x){x.d=Math.max(1,x.d+(x.n>1?1:2)*lvl)});if(!d.ordeal){u.atk=Math.max(1,u.atk+2*lvl);u.hp=u.max=Math.max(1,Math.round(u.max*(1+.1*lvl)))}}
    if(M.vary!==0&&!d.scripted){if(!d.fixed)u.ai=vr(u.ans.length);u.ans.forEach(function(x){x.d=Math.max(1,x.d+vr(3)-1)})}
    var far=!!M.world&&f.at&&f.at[1]>6;if(f.tpl||far){G.tpl[f.k]=clone(u);gone.push(u);if(far)G.cs.ahead.push({k:f.k,x:f.at[0],Y:f.at[1]})}});
  /* the company: who is here, and what each can do in this chapter */
  var tplR=clone(U(G,'R')),tplW=clone(U(G,'W'));
  ['D','H','A','W','R'].forEach(function(k){var u=U(G,k);if(!M.party[k]){if(k!=='D')gone.push(u);return}dress(G,u,M.party[k])});
  (M.party.more||[]).forEach(function(p){var u=clone(p.from==='R'?tplR:tplW);u.id=p.id;u.fights=0;u.guard=0;u.bank=0;dress(G,u,p);G.u.splice(G.u.indexOf(z),0,u)});
  G.u=G.u.filter(function(u){return gone.indexOf(u)<0});
  if(!M.party.D.hp)G.u[0].hp=G.u[0].max;
  /* a deeper deck: three more of his plain cards (never an Art), so the draw matters and a good card in the hand is luck worth having */
  var D0=G.u[0];if(M.deep!==0&&D0.deck&&D0.deck.length>=9){var cnt={},pl,add=[];D0.deck.forEach(function(c){if(!C[c].r&&!C[c].ex&&!C[c].lent&&!C[c].dead)cnt[c]=(cnt[c]||0)+1});
    pl=Object.keys(cnt).sort(function(a,b){return cnt[b]-cnt[a]||(a<b?-1:1)}).slice(0,2);for(var di=0;pl.length&&di<DEEP;di++)add.push(pl[di%pl.length]);if(add.length)setDeck(G,D0,D0.deck.concat(add),M.party.D.first)}
  /* what he bought at the fire goes with him into the fights told larger than the page, and nowhere else */
  if(pack.length)setDeck(G,G.u[0],G.u[0].deck.concat(pack),M.party.D.first);
  ['H','A','W'].forEach(function(k){var u=U(G,k);if(u&&u.deck&&u.deck.length&&M.party[k]&&M.party[k].deck===undefined)setDeck(G,u,KIT[k])});
  growAll(G,opts.grow||CP.grow,opts.bond||CP.bond);
  (M.finds||[]).concat((M.world&&M.world.finds)||[]).forEach(function(f){var o=clone(f);o.x=o.wx=f.at[0];o.y=o.wy=f.at[1];o.got=0;G.cs.finds.push(o)});
  G.log=[[M.open||'','',1]];CUR=G;
  if(M.on&&M.on.start)M.on.start(G,G.cs,api);
  rest(G);relog(G);return G;
}

/* ---------- what is said: the engine's sentences, turned to fit who or what is on the board ---------- */
var PRO={she:[[/\bHe\b/g,'She'],[/\bhe\b/g,'she'],[/\bHis\b/g,'Her'],[/\bhis\b/g,'her'],[/\bhim\b/g,'her']],
  it:[[/\bHe\b/g,'It'],[/\bhe\b/g,'it'],[/\bHis\b/g,'Its'],[/\bhis\b/g,'its'],[/\bhim\b/g,'it'],[/ · strikes for \d+ on its turn\./g,'.']],
  they:[[/\bHe is\b/g,'They are'],[/\bHe has\b/g,'They have'],[/\bHe (strikes|braces|cannot|will)\b/g,'They $1'],[/\bHe\b/g,'They'],[/\bhe\b/g,'they'],[/\bHis\b/g,'Their'],[/\bhis\b/g,'their'],[/\bhim\b/g,'them']]};
/* cover is whatever the place has: the engine calls it the wood */
var COVER={yard:'in the hay',road:'behind the wall',court:'in the drifted snow',hall:'behind a cot',under:'behind a pillar',tower:'on the stair',steps:'against the cliff'};
var RULES={};
function rules(M){
  if(RULES[M.id])return RULES[M.id];var r=[];
  Object.keys(FD).forEach(function(k){var d=FD[k];if(d.n&&(d.proper||d.bare||/^The /.test(d.n))){var nm=d.n.replace(/^The /,'');r.push([new RegExp('\\b[Tt]he (The )?'+nm.replace(/[.*+?^${}()|[\]\\]/g,'\\$&')+'\\b','g'),function(m){return (d.proper||d.bare?'':(m.charAt(0)==='T'?'The ':'the '))+nm}])}});
  var cv=COVER[M.map.theme];if(cv)r.push([/\b([Ii])n the wood\b/g,function(m,i){return (i==='I'?cv.charAt(0).toUpperCase():cv.charAt(0))+cv.slice(1)}]);
  (PRO[M.pro]||[]).forEach(function(p){r.push(p)});
  (M.say||[]).forEach(function(p){r.push(p)});
  r.push([/^Their turn(\.?)$/,function(m,d){return (M.their||(M.pro==='it'?'Time passes':'Their turn'))+d}]);
  if(M.pro==='it')r.push([/^They move$/,'Nothing here waits for him']);
  if(M.rally)r.push([/\bThe banner is up\b/g,M.rally[1]],[/^Banner$/,M.rally[0]]);
  r.push([/A man down\. /g,''],[/ is down\./g,' '+(M.down||'gives way')+'.'],[/They hold where they stand\./g,M.idle||''],[/The run ends here\.?/g,''],[/Three crossings, three captains/g,'']);
  r.push([/\bwill (strike|brace|pull|wear|press|tell|climb)s\b/g,'will $1']);
  return RULES[M.id]=r;
}
function say(G,s){if(typeof s!=='string'||!s||!G||!G.ms)return s;rules(MS[G.ms]).forEach(function(p){s=s.replace(p[0],p[1])});return s}
function relog(G){G.log=G.log.map(function(l){return l[2]?l:[say(G,l[0]),l[1],1]}).filter(function(l){return l[0]})}
LH.nm=function(u,cap){var s=O.nm(u,cap);return CUR&&CUR.ms?say(CUR,s):s};
LH.ansText=function(a){var s=O.ansText(a);return CUR&&CUR.ms?say(CUR,s):s};
LH.cardText=function(id,K){if(CT[id])return CT[id];var c=C[id],cb=c&&!c.combo&&COMBO[c.base||id],s;
  if(cb&&K&&K.hand&&eff(K,id)!==id)s=O.cardText(id+'_c',K)+' <em>Combo.</em>';else s=O.cardText(id,K)+(cb?' '+cb.text:'');
  return CUR&&CUR.ms?say(CUR,s):s};
LH.playable=function(G,i){return say(G,O.playable(G,i))};
LH.preview=function(G,a,d){var p=O.preview(G,a,d);if(G.ms){p.txt=say(G,p.txt);p.chips=p.chips.map(function(c){return [say(G,c[0]),c[1],c[2]]})}return p};
function sayFx(G,l){return l.map(function(e){e.label=say(G,e.label);e.text=say(G,e.text);return e})}
/* ---------- the ground of each place: what each letter of its map is there. [kind, name, what it does (the engine's words if none)] ---------- */
var NO='No way through.',SLOW='Slow going: two steps to enter.';
var PLACE={
  ford:{'~':['deep','The Wend in flood',NO],f:['slow','The ford',SLOW],w:['cover','Trees'],d:['road','The road']},
  hall:{'~':['wall','The cots',NO],'.':['open','The hall floor']},
  court:{'~':['wall','The wall',NO],w:['cover','Drifted snow'],f:['door','The wicket','A door for one man stooping. One step.'],d:['road','The gatehouse stair','Where the wounded stand.'],b:['door','The tower door','The way up to the bell.'],'.':['open','The court']},
  under:{'~':['wall','Rock',NO],'.':['open','The undercroft floor']},
  tower:{'~':['wall','The tower wall',NO],d:['road','The stair'],b:['door','The door above','The way up to the bell.'],'.':['open','A landing']},
  steps:{'~':['deep','The drop',NO+' The cliff falls away into cloud.'],d:['road','The Steps'],w:['cover','Against the cliff'],'.':['open','A landing']},
  yard:{w:['cover','Hay'],d:['road','The road'],'.':['open','The yard']},
  road:{w:['cover','The fold wall'],d:['road','The track']},
  weir:{f:['slow','Ice',SLOW],d:['road','The keeper\'s stone','Firm footing in the middle of the ice.'],w:['cover','Trees']},
  bridge:{'~':['deep','The river',NO],b:['road','The bridge','The only way over.'],d:['road','The road']}};
LH.ground=function(G,x,y){var g=O.ground(G,x,y);if(!G.ms)return g;var M=MS[G.ms],p=(PLACE[M.map.theme]||{})[LH.ter(G,x,y)];
  if(p){g={k:p[0],n:p[1],t:p[2]||(p[0]==='cover'?LH.COVER_T:g.t)}}
  var lb=LH.labels(G).filter(function(l){return l[0]===x&&l[1]===y})[0];if(lb&&lb[3])g={k:g.k,n:lb[3],t:lb[4]||g.t};return g};
/* a caption on a tile that has a name: [x, y, caption, its name in full, what it is] */
LH.labels=function(G){if(!G.ms)return [];var M=MS[G.ms],l=typeof M.labels==='function'?M.labels(G,G.cs,api):(M.labels||[]);return (G.cs.top&&M.world)?[]:l};
LH.effects=function(G,u){if(u.side===2)return [];var l=O.effects(G,u);return G.ms?sayFx(G,l.filter(function(e){return e.id!=='life'})):l};   /* a mission is not a run */
/* a mission's own state, shown where a hand is played: [side a|d, icon, label, what it means, tone, number] */
LH.clashEffects=function(G){var f=O.clashEffects(G);if(G.ms){f.a=sayFx(G,f.a);f.d=sayFx(G,f.d);var M=MS[G.ms];
  if(M.chips)M.chips(G,G.cs,api).forEach(function(c){f[c[0]].unshift({id:c[1],label:c[2],text:c[3],tone:c[4]||'plain',n:c[5]===undefined?null:c[5],own:1})})}return f};   /* own: the mission's word, not one How it plays tells */

/* ---------- winning and losing: the mission's own ---------- */
function ev(G,name,a,b){var M=MS[G.ms];if(M.on&&M.on[name])return M.on[name](G,G.cs,api,a,b)}
function finish(G,res,why){
  var M=MS[G.ms],S=G.cs;if(S.result)return;S.result=res;S.why=why||'';
  var t=res==='won'?(typeof M.win==='function'?M.win(G,S):M.win):((M.lose&&M.lose[why])||(M.lose&&M.lose.any)||{t:'Not this time',s:''});
  S.stars=(M.stars?M.stars(G,S,api):[]).map(function(s){return [s[0],res==='won'&&!!s[1]]});
  G.over=(res==='won'&&!t.somber)?{done:1,cp:1,t:t.t,s:t.s}:{lost:1,cp:1,t:t.t,s:t.s};
  G.run.renown=0;
}
function check(G){
  var M=MS[G.ms],S=G.cs;if(S.result)return;
  if(G.over){var r=M.fallen?M.fallen(G,S,api):'lost';return finish(G,r==='won'?'won':'lost',G.over.night?'night':'down')}
  if(G.clash)return;
  var f=M.fail&&M.fail(G,S,api);if(f)return finish(G,'lost',f);
  if(M.goal&&M.goal(G,S,api))return finish(G,'won');
}
/* someone who is only there to be seen (a watcher on the bank, a man on his cot) never has a turn to take */
function rest(G){G.u.forEach(function(u){if(u.still&&u.side===0){u.attacked=true;u.moved=true;u.free=false}})}
function after(G){CUR=G;march(G);relog(G);check(G)}

/* ---------- the wrapped moves. Each does what the engine does, then lets the mission look at the board. ---------- */
/* the game's own settings (its difficulty, its try-everything deck) are for a run of the game: a mission takes only the seed */
LH.nextBattle=function(G){var r=O.nextBattle(G);if(r&&CP.road&&!G.ms)growAll(G,CP.grow,CP.bond,true);return r};
LH.newRun=function(opts){
  /* a board set down earlier and picked up again */
  if(CP.resumeG){var g=CP.resumeG;CP.resumeG=null;CP.pending=null;CUR=g.ms?g:null;return g}
  if(CP.pending){var id=CP.pending;CP.pending=null;return start(id,{seed:opts&&opts.seed})}
  /* the road: a run of the game itself, with the deck he has in the campaign and the pack from the fire */
  if(CP.road){var o={};for(var k in opts)o[k]=opts[k];o.deck=CP.road.slice();CUR=null;var R=O.newRun(o);growAll(R,CP.grow,CP.bond,true);return R}
  return O.newRun(opts)};
LH.move=function(G,u,x,y){var r=O.move(G,u,x,y);if(r&&G.ms){findAt(G,u);ev(G,'moved',u);after(G)}return r};
LH.hold=function(G,u){var r=O.hold(G,u);if(r&&G.ms){ev(G,'held',u);after(G)}return r};
LH.tend=function(G,u,t){var r=O.tend(G,u,t);if(r&&G.ms){ev(G,'tended',u,t);after(G)}return r};
LH.engage=function(G,a,d){if(!G.ms){var K0=O.engage(G,a,d);if(K0&&CP.road)bondUp(G,K0);return K0}CUR=G;ev(G,'before',a,d);var K=O.engage(G,a,d);if(K){G.cs.clashes++;bondUp(G,K);K.p.txt=say(G,K.p.txt);tipsFor(G,K);ev(G,'engage',K)}return K};
LH.play=function(G,i){
  var K=G.clash,on=!!K&&(!!G.ms||!!CP.road),id=on?K.hand[i]:null,tw=on?eff(K,id):id,sw=on&&tw!==id&&!O.playable(G,i);
  if(sw)K.hand[i]=tw;
  var fx=O.play(G,i);
  if(sw){if(!fx)K.hand[i]=id;else{var dk=K.a.dk;['disc','gone'].forEach(function(p){var j=dk[p].lastIndexOf(tw);if(j>=0)dk[p][j]=id});fx.unshift({k:'status',who:'a',t:'Combo'});if(G.ms)tip(G,'combo')}}
  if(fx&&on){K._n=(K._n||0)+1;if(C[id]&&C[id].k==='Attack')K._atk=(K._atk||0)+1}
  if(fx&&G.ms){var x=ev(G,'play',id,fx);if(x)x.forEach(function(e){fx.push(e)})}return fx};
LH.endHand=function(G){if(G.ms&&G.clash&&G.clash.phase==='play')ev(G,'ending',G.clash);var K=G.clash,fx=O.endHand(G);if(fx&&G.ms){if(fx[0]&&fx[0].n)G.cs.hurt+=fx[0].n;if(fx.some(function(e){return e.k==='wound'}))tip(G,'wound');if(K&&K.phase==='choice')tip(G,'rounds');ev(G,'ended',K,fx)}return fx};
LH.pressOn=function(G){var r=O.pressOn(G);if(r&&G.clash){G.clash._n=0;G.clash._atk=0}if(r&&G.ms)ev(G,'round',G.clash);return r};
LH.closeClash=function(G){var K=G.clash,r=O.closeClash(G);if(r&&(G.ms||CP.road))markUp(G,K);if(r&&G.ms){if(K.a.hp>0&&K.a.guard>0)tip(G,'guard');if(K.a.hp>0&&K.a.bank>0)tip(G,'held');ev(G,'clashEnd',K);after(G)}return r};
LH.endTurn=function(G){
  if(G.ms&&!G.over&&!G.clash&&G.phase==='player'){ev(G,'night');after(G);if(G.over)return false;
    foes(G).forEach(function(e){if(e.ordeal){e._r=e.rng;e.rng=0}})}   /* an ordeal answers in the clash and nowhere else */
  return O.endTurn(G);
};
LH.enemyStep=function(G){
  var e=O.enemyStep(G);
  if(e&&!G.ms&&CP.road)roadWon(G);   /* a captain put down by a guard that held */
  if(e&&G.ms){if(e.k!=='turn'&&e.target)ev(G,'struck',e);if(e.k==='turn'){G.u.forEach(function(u){if(u._r!==undefined){u.rng=u._r;delete u._r}});if(!G.over)ev(G,'turn',G.turn);rest(G)}after(G)}
  return e;
};

/* ---------- what is new in a mission: worked out from the missions themselves, so it cannot drift from them ---------- */
var PROF={};
function rk(id){return Math.max(0,ROM.indexOf(C[id].r||''))}
function profile(id){
  if(PROF[id])return PROF[id];var keep=CUR,G=start(id,{seed:1,level:0,pack:[],grow:{},bond:{}});CUR=keep;
  var D=G.u[0],M=MS[id],p={all:{},here:{},fights:{},tends:{},lends:{},img:{},cards:{},foes:{},mov:D.mov,br:D.br,hn:D.hn,hp:D.max,rounds:M.rounds||1,insp:M.insp||0,thr:(D.throws>0&&D.far)?1:0,tall:!!M.tall};
  G.u.forEach(function(u){
    if(u.side===0&&u.id!=='D'&&u.hp>0){p.all[u.n]=1;p.img[u.n]=u.img;if(u.lend)p.lends[u.n]=u.lend;if(!u.still){p.here[u.n]=1;if(u.deck&&u.deck.length)p.fights[u.n]=1;if(u.tend&&u.tends>0)p.tends[u.n]=1}}
    if(u.side===1&&u.hp>0&&u.n&&!p.foes[u.type])p.foes[u.type]=u});
  for(var t in G.tpl)if(!p.foes[t])p.foes[t]=G.tpl[t];
  (D.deck||[]).forEach(function(c){p.cards[C[c].n]=c});
  return PROF[id]=p;
}
function habit(u){
  if(u.ordeal)return 'not a man: what he deals is ground covered, and its answer is what it costs him';
  var h=[];if(u.rng>1)h.push('reaches two tiles');if(u.tough)h.push('takes less from every blow');if(u.ans&&u.ans.some(function(x){return x.n>1}))h.push('answers with several small blows');
  if(u.barbed)h.push('leaves a Wound where a blow lands');if(u.rally)h.push('makes the others strike harder');if(u.enrage)h.push('strikes harder at half health');if(u.scripted)h.push('does not fight: walks for what was sent for');
  return h.join(', ');
}
function news(id){
  var i=ORDER.indexOf(id),out=[];if(i<=0)return out;
  var P=profile(id),prev=profile(ORDER[i-1]),S={all:{},here:{},fights:{},tends:{},cards:{},foes:{},rounds:1,insp:0,thr:0,tall:0,ordeal:0},n,j;
  for(j=0;j<i;j++){var q=profile(ORDER[j]);['all','here','fights','tends','foes'].forEach(function(k){for(var x in q[k])S[k][x]=1});
    for(n in q.cards)S.cards[n]=Math.max(S.cards[n]||0,rk(q.cards[n])+1);for(n in q.foes)if(q.foes[n].ordeal)S.ordeal=1;
    S.rounds=Math.max(S.rounds,q.rounds);S.insp=Math.max(S.insp,q.insp);S.thr=Math.max(S.thr,q.thr);S.tall=Math.max(S.tall,q.tall?1:0)}
  /* who is beside him */
  for(n in P.here){var f=P.fights[n],t=P.tends[n];
    if(!S.here[n])out.push({k:'join',who:n,img:P.img[n],t:n+(S.all[n]?' stands with him now.':' is with him here for the first time.')+(f?' '+n+' fights with a hand of cards: tap to choose who goes in.':t?' '+n+' tends: tap, then a hurt friend alongside.':'')});
    else if(f&&!S.fights[n])out.push({k:'join',who:n,img:P.img[n],t:n+' fights beside him now, with a hand of cards.'});
    else if(t&&!S.tends[n])out.push({k:'join',who:n,img:P.img[n],t:n+' can tend now: tap, then a hurt friend alongside.'})}
  /* what he carries */
  var lost=0;for(n in prev.cards)if(!P.cards[n]&&C[prev.cards[n]].r==='the Grace')lost++;
  if(lost)out.push({k:'lost',t:'The Grace is gone, and the Arts that stood on it are sealed.'});
  for(n in P.cards){var c=P.cards[n],r=rk(c);
    if(!S.cards[n])out.push({k:'card',id:c,t:(C[c].r?'A new Art: ':'A new card: ')+n+(C[c].r?' '+C[c].r:'')+'.'});
    else if(r+1>S.cards[n])out.push({k:'card',id:c,t:n+' has risen to '+C[c].r+'.'})}
  /* his body */
  var b=[];if(P.mov!==prev.mov)b.push(P.mov===0?'he cannot move':'he moves '+P.mov+(P.mov===1?' step':' steps')+' a turn');
  if(P.hp!==prev.hp&&P.hp>0&&prev.hp>0)b.push('health '+P.hp+' (it was '+prev.hp+')');if(P.br!==prev.br&&P.br>0&&prev.br>0)b.push(P.br+' breath a hand (it was '+prev.br+')');if(P.hn!==prev.hn&&P.hn>0&&prev.hn>0)b.push('a hand of '+P.hn);
  if(b.length){var bs=b.join(', ');out.push({k:'body',t:bs.charAt(0).toUpperCase()+bs.slice(1)+'.'})}
  /* rules that begin here */
  if(P.rounds>1&&S.rounds<2)out.push({k:'rule',t:TIPS.rounds[1]});
  if(P.insp&&!S.insp)out.push({k:'rule',t:'Inspiration: he may throw in the hand for a new one. It is spent when he does, and a mission gives him one, now and then two.'});
  if(P.thr&&!S.thr)out.push({k:'rule',t:'Once a battle he can open a fight from two tiles, with a thrown card.'});
  if(P.tall&&!S.tall)out.push({k:'rule',t:'A fight told larger than the page: the pack from the fire goes with him.'});
  /* what he meets */
  for(n in P.foes){var u=P.foes[n],h=habit(u);if(S.foes[n]||!h)continue;if(u.ordeal&&S.ordeal){continue}out.push({k:'foe',key:u.key,t:u.n+': '+h+'.'})}
  return out;
}
/* ---------- the fire's shelf fills as he goes: each mission told leaves one card the company can spare, and stars open the last three ---------- */
var GIFT={p0:'bandage',p1:'stitch',c1:'closeup',c2:'readline',c3:'bellow',c4a:'hewT',c4b:'callco',c4c:'secondwind',c5b:'twice',c5c:'pinshot',c6:'finish',c6b:'follow',c7:'digin'},STARGIFT=[[12,'legs'],[22,'bloodup'],[30,'steady']];
function shelf(done){var out=[],stars=0;ORDER.forEach(function(id){if(done&&done[id]){stars+=done[id].stars||0;if(GIFT[id]&&SHOP.indexOf(GIFT[id])>=0)out.push(GIFT[id])}});
  STARGIFT.forEach(function(g){if(stars>=g[0]&&SHOP.indexOf(g[1])>=0)out.push(g[1])});return out}

/* ---------- what the screen asks ---------- */
function progress(){try{return JSON.parse(root.localStorage.getItem('lh-campaign')||'{}')}catch(e){return {}}}
var CP={NOW:NOW,KIT:KIT,COMBO:COMBO,eff:eff,DEEP:DEEP,pending:null,road:null,resumeG:null,grow:{},bond:{},GROW:GROW,LEVELS:LEVELS,BONDS:BONDS,BOND1:BOND1,BOND2:BOND2,rankOf:rankOf,grown:grown,levelOf:levelOf,roadRoom:roadRoom,marksOf:marksOf,growAll:growAll,march:march,pack:[],level:0,PACK:PACK,SHOP:SHOP,TIPS:TIPS,GIFT:GIFT,STARGIFT:STARGIFT,shelf:shelf,news:news,profile:profile,habit:habit,MS:MS,ORDER:ORDER,FD:FD,api:api,start:start,say:say,check:check,
  add:function(M){MS[M.id]=M;ORDER.push(M.id)},
  mission:function(G){return G&&G.ms?MS[G.ms]:null},
  objective:function(G){var M=MS[G.ms];return typeof M.objective==='function'?M.objective(G,G.cs,api):M.objective},
  top:function(G){var M=MS[G.ms];return M.top?M.top(G,G.cs,api):'Turn '+G.turn},
  goals:function(G){var M=MS[G.ms],l=M.marks?M.marks(G,G.cs,api):[];(G.cs.finds||[]).forEach(function(f){if(!f.got&&f.y>=0&&f.y<7)l.push([f.x,f.y,'find'])});return l},
  progress:progress};
/* off the board (a menu, a card read at the fire) the words are the game's own: no mission's wording rides along */
CP.rest=function(){CUR=null};
root.CP=CP;
})(typeof module!=='undefined'&&module.exports?module.exports:window,typeof module!=='undefined'&&module.exports?require('./engine.js').LH:window.LH);
