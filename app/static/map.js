// Local equirectangular map with broad, rounded centres and city reference points.
export function areaMap(root,data) {
  const points=data.areas.filter(a=>a.centre);
  if(!points.length)return;
  const canvas=document.createElement("canvas");
  canvas.width=900; canvas.height=410;
  canvas.setAttribute("aria-label","Approximate areas numbered in rank order. City labels provide geographic context.");
  root.append(canvas);
  const g=canvas.getContext("2d"), mid=points[0].centre;
  const cos=Math.max(.15,Math.cos(mid[0]*Math.PI/180));
  const scale=Math.min(82,...points.map(a=>Math.min(160/(.01+Math.abs(a.centre[0]-mid[0])),380/(.01+cos*Math.abs(a.centre[1]-mid[1])))));
  const xy=([lat,lon])=>[450+scale*cos*(lon-mid[1]),205-scale*(lat-mid[0])];
  g.fillStyle="#f9fafb";g.fillRect(0,0,900,410);
  g.font="15px system-ui";g.fillStyle="#4b5563";g.strokeStyle="#e5e7eb";
  const step=scale<10?30:scale<35?5:1;
  for(let v=-180;v<=180;v+=step){
    const [x,y]=xy([v,v]);
    g.beginPath();g.moveTo(x,0);g.lineTo(x,410);g.stroke();
    g.fillText(Math.abs(v)+"°"+(v<0?"W":"E"),x+4,20);
    if(Math.abs(v)<=90){
      g.beginPath();g.moveTo(0,y);g.lineTo(900,y);g.stroke();
      g.fillText(Math.abs(v)+"°"+(v<0?"S":"N"),4,y-4);
    }
  }
  const used=points.map(a=>xy(a.centre));
  for(const [name,centre] of Object.entries(data.anchors)){
    const [x,y]=xy(centre);
    if(x<50||x>810||y<40||y>395||used.some(([a,b])=>Math.abs(x-a)<110 && Math.abs(y-b)<32))continue;
    used.push([x,y]);g.fillText("• "+name,x,y);
  }
  points.forEach(a=>{
    const [x,y]=xy(a.centre);
    g.beginPath();g.arc(x,y,27,0,Math.PI*2);g.fillStyle="#11182720";g.fill();
    g.beginPath();g.arc(x,y,15,0,Math.PI*2);g.fillStyle="#111827";g.fill();
    g.fillStyle="white";g.textAlign="center";g.fillText(data.areas.indexOf(a)+1,x,y+5);
  });
}
