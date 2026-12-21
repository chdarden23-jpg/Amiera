/* Global account appearance, using the existing authenticated preference API. */
(() => {
 const root=document.documentElement, opener=document.getElementById("dc-change"),
 dialog=document.getElementById("dc-colors"), status=document.getElementById("dc-color-status");
 if(!opener||!dialog||!status)return;
 const options=[...dialog.querySelectorAll(".dc-option")];
 let current=root.dataset.aneiraTheme, saving=false;
 const paint=()=>options.forEach(b=>b.setAttribute("aria-pressed",String(b.dataset.color===current)));
 paint();
 opener.addEventListener("click",()=>{status.textContent="";paint();dialog.showModal()});
 dialog.addEventListener("click",e=>{if(e.target===dialog&&!saving)dialog.close()});
 dialog.addEventListener("close",()=>opener.focus({preventScroll:true}));
 for(const option of options)option.addEventListener("click",async()=>{
  if(saving)return;
  const theme=option.dataset.color;
  if(!["botanical","amethyst"].includes(theme))return;
  if(theme===current){dialog.close();return}
  saving=true;options.forEach(b=>b.disabled=true);
  status.textContent="Saving appearance…";
  try{
   const response=await fetch("/api/member-account/preferences",{method:"PATCH",credentials:"same-origin",headers:{"Content-Type":"application/json"},body:JSON.stringify({global_theme:theme})});
   if(!response.ok||(await response.json()).global_theme!==theme)throw Error("Could not save appearance");
   current=theme;root.dataset.aneiraTheme=theme;
   const meta=document.querySelector('meta[name="theme-color"]');
   if(meta)meta.content=theme==="amethyst"?"#2D1133":"#102D23";
   paint();status.textContent="";dialog.close();
  }catch(e){status.textContent="Could not save appearance. Please try again."}
  finally{saving=false;options.forEach(b=>b.disabled=false)}
 });
})();
