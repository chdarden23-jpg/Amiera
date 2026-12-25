"use strict";
const q=new URLSearchParams(location.search);
const requestedPlan=["monthly","annual"].includes(q.get("plan")) ? q.get("plan") : null;
const $=id=>document.getElementById(id);
const password=$("password"), feedback=$("feedback"), submit=$("submitButton");
const visibility=$("passwordVisibility");
visibility.addEventListener("click",()=>{
  const visible=password.type==="password";
  password.type=visible?"text":"password";
  visibility.setAttribute("aria-pressed",String(visible));
  visibility.setAttribute("aria-label",visible?"Hide password":"Show password");
});
submit.addEventListener("click",()=>password.setCustomValidity(""));
for(const field of [$("email"),password])field.addEventListener("input",()=>{password.setCustomValidity("");feedback.textContent=""});
$("memberForm").addEventListener("submit",async e=>{
  e.preventDefault();
  feedback.textContent="";
  password.setCustomValidity("");
  submit.disabled=true;
  try{
    const r=await fetch("/api/login",{method:"POST",headers:{"Content-Type":"application/json"},credentials:"same-origin",body:JSON.stringify({email:$("email").value,password:password.value})});
    const d=await r.json();
    if(!r.ok)throw Error(d.detail||d.message||"Unable to complete request");
    if(q.get("checkout_session")){location.assign("/create-account?status=returned&session_id="+encodeURIComponent(q.get("checkout_session")));return}
    if(!d.administrator&&!d.membership_active){location.assign("/create-account"+(requestedPlan?"?plan="+requestedPlan:""));return}
    location.assign("/app");
  }catch(err){
    const message=typeof err.message==="string"?err.message:"Unable to complete request";
    feedback.textContent=message;
    password.setCustomValidity(message);
    password.reportValidity();
  }finally{submit.disabled=false}
});
