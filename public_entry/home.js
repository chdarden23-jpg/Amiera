(() => {
  const dialog=document.getElementById("public-bubble-dialog");
  const open=document.getElementById("public-bubble-open");
  const frame=document.getElementById("public-bubble-frame");
  let sizing=null;
  open.addEventListener("click",()=>{
    const view=document.createElement("iframe");
    view.src="/static/approved-public/breathing.html";
    view.title="ANEIRA public breathing experience";
    view.allow="autoplay";
    view.addEventListener("load",()=>{
      const root=view.contentDocument?.getElementById("aneiraGoldenLotus");
      if (!root) return;
      const fit=()=>{view.style.height=Math.ceil(root.getBoundingClientRect().height)+"px";};
      fit(); sizing=new ResizeObserver(fit); sizing.observe(root);
    });
    frame.replaceChildren(view);
    dialog.showModal();
  });
  dialog.querySelector(".entry-demo-close").addEventListener("click",()=>dialog.close());
  dialog.addEventListener("close",()=>{sizing?.disconnect();sizing=null;frame.replaceChildren();open.focus({preventScroll:true});});
})();
