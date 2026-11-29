const id=new URLSearchParams(location.search).get("id");
document.getElementById("fileLabel").textContent=id?`File ID: ${id}`:"Missing file ID";
document.getElementById("openForm").addEventListener("submit",async e=>{
 e.preventDefault(); const box=document.getElementById("viewer"); box.innerHTML="<div class='notice'>Verifying password...</div>";
 try{
  const r=await fetch("/api/open",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({file_id:id,password:document.getElementById("password").value})});
  const d=await r.json(); if(!r.ok)throw new Error(d.error||"Unable to open");
  const src=`data:${d.mime};base64,${d.data}`;
  let html="";
  if(d.mime.startsWith("image/")) html=`<img src="${src}" alt="Secure content" draggable="false">`;
  else if(d.mime.startsWith("video/")) html=`<video src="${src}" controls controlsList="nodownload" disablePictureInPicture></video>`;
  else if(d.mime==="application/pdf") html=`<iframe src="${src}" width="100%" height="600"></iframe>`;
  else if(d.mime.startsWith("text/")) html=`<pre>${atob(d.data).replace(/[&<>]/g,m=>({"&":"&amp;","<":"&lt;",">":"&gt;"}[m]))}</pre>`;
  else html=`<div class="notice">This file type is protected and stored securely. Browser preview is not available for this format.</div>`;
  box.innerHTML=html;
  document.addEventListener("contextmenu",e=>e.preventDefault());
  document.addEventListener("keydown",e=>{if((e.ctrlKey||e.metaKey)&&["s","p"].includes(e.key.toLowerCase()))e.preventDefault()});
 }catch(err){box.innerHTML=`<div class="error">${err.message}</div>`}
});
