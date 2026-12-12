// The warped grid is decorative. Only the explorer and the live plots show measurements.
const $ = id => document.getElementById(id);
function mesh() {
  const canvas=$("mesh"), g=canvas.getContext("2d");
  const w=innerWidth,h=innerHeight,scale=Math.min(devicePixelRatio,2);
  canvas.width=w*scale;canvas.height=h*scale;
  g.scale(scale,scale);
  function point(x,y) {
    const u=x/w, v=y/h, centre=.37+.13*Math.sin(v*4.5-.6);
    const curve=Math.exp(-((u-centre)**2)/.045);
    return [x+curve*(centre-u)*w*.65+42*Math.sin(5*v+4*u),
      y+77*Math.sin(6*u-1.6*v)*Math.sin(1+3*v)+curve*60*Math.cos(7*v)];
  }
  g.lineWidth=.85;
  g.strokeStyle="rgba(236,206,102,.16)";
  for(let k=0;k<2;k++){
    for(let i=-160;i<(k?w:h)+180;i+=k?46:44){
      g.beginPath();
      for(let j=-150;j<(k?h:w)+180;j+=6) g.lineTo(...point(k?i:j,k?j:i));
      g.stroke();
    }
  }
}
mesh();
window.addEventListener("resize",mesh);
const tabs=[...document.querySelectorAll("#tabs button")];
function openTab(tab){
  for(const node of tabs) {
    const active=node===tab;
    node.setAttribute("aria-selected",active);
    node.tabIndex=active?0:-1;
    $(node.getAttribute("aria-controls")).hidden=!active;
  }
}
for(const [i,tab] of tabs.entries()){
  tab.onclick=()=>openTab(tab);
  tab.onkeydown=e=>{
    const target={ArrowLeft:i-1,ArrowRight:i+1,Home:0,End:tabs.length-1}[e.key];
    if(target===undefined)return;
    e.preventDefault();
    const next=tabs[(target+tabs.length)%tabs.length];
    openTab(next);next.focus();
  };
}
export function firstTab(){openTab(tabs[0]);}
firstTab();
