(() => {
  const dialog=document.getElementById("public-bubble-dialog");
  const open=document.getElementById("public-bubble-open");
  const frame=document.getElementById("public-bubble-frame");
  let sizing=null, request=null;
  open.addEventListener("click",async()=>{
    if (dialog.open) return;
    const current=new AbortController();
    request=current;
    dialog.showModal();
    try {
      // The breathing component belongs to this public page. Embed its own
      // first-party markup locally, not a separately framed network page.
      // The existing anti-framing security headers remain unchanged.
      const response=await fetch("/static/approved-public/breathing.html",{
        credentials:"same-origin",redirect:"error",signal:current.signal
      });
      if(!response.ok) throw Error("Breathing demo unavailable");
      const markup=await response.text();
      if(current.signal.aborted || request!==current || !dialog.open) return;
      const view=document.createElement("iframe");
      view.title="ANEIRA public breathing experience";
      view.allow="autoplay";
      view.srcdoc=markup;
      view.addEventListener("load",()=>{
        const root=view.contentDocument?.getElementById("aneiraGoldenLotus");
        if (!root || !view.isConnected) return;
        const fit=()=>{view.style.height=Math.ceil(root.getBoundingClientRect().height)+"px";};
        fit(); sizing=new ResizeObserver(fit); sizing.observe(root);
      });
      frame.replaceChildren(view);
    } catch (error) {
      if(current.signal.aborted || request!==current) return;
      const notice=document.createElement("p");
      notice.setAttribute("role","status");
      notice.textContent="Unable to open the breathing demo. Please close and try again.";
      frame.replaceChildren(notice);
    }
  });
  dialog.querySelector(".entry-demo-close").addEventListener("click",()=>dialog.close());
  dialog.addEventListener("close",()=>{
    request?.abort();request=null;sizing?.disconnect();sizing=null;
    frame.replaceChildren();open.focus({preventScroll:true});
  });
})();
