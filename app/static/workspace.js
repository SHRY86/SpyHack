const $ = id => document.getElementById(id);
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
