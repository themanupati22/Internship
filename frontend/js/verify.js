document.getElementById("verifyForm").addEventListener("submit",async e=>{
 e.preventDefault(); const out=document.getElementById("verifyResult"); out.innerHTML="<div class='notice'>Checking integrity...</div>";
 const fd=new FormData(); fd.append("file_id",document.getElementById("fileId").value.trim()); fd.append("file",document.getElementById("verifyFile").files[0]);
 try{const r=await fetch("/api/verify",{method:"POST",body:fd});const d=await r.json(); if(!r.ok)throw new Error(d.error||"Verification failed");
 const cls=d.status==="AUTHENTIC"?"success":"error";
 out.innerHTML=`<div class="${cls}"><h2>${d.status}</h2><p>${d.message}</p><p><b>File ID:</b> ${d.file_id}</p><p><b>Format match:</b> ${d.format_match}</p><p><b>Submitted SHA-256:</b> ${d.submitted_sha256}</p><p><b>Registered SHA-256:</b> ${d.registered_sha256}</p></div>`;
 }catch(err){out.innerHTML=`<div class="error">${err.message}</div>`}
});
