(()=>{'use strict';
 const root=document.getElementById('aneira-breath-anchor');
 if(!root)return;
 try{
   const data=JSON.parse(sessionStorage.getItem('aneira-breath-affirmation')||'null');
   sessionStorage.removeItem('aneira-breath-affirmation');
   if(data&&typeof data.text==='string'&&data.text.trim()&&Date.now()-Number(data.created)<900000){
     document.getElementById('aneira-breath-words').textContent=data.text.slice(0,1500);
     root.hidden=false;
   }
 }catch(error){sessionStorage.removeItem('aneira-breath-affirmation');}
})();
