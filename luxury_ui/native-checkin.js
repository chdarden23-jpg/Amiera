/* Appearance selection lives exclusively in My Account. */
(()=>{const opener=document.getElementById("dc-change");if(!opener)return;opener.textContent="My Account";opener.addEventListener("click",e=>{e.preventDefault();location.assign("/my-account")});})();
