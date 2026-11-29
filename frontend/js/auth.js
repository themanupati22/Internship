document.addEventListener("DOMContentLoaded",function(){

const registerForm=document.getElementById("registerForm");
const loginForm=document.getElementById("loginForm");

if(registerForm){
registerForm.addEventListener("submit",async function(e){
e.preventDefault();
const name=document.getElementById("registerName").value.trim();
const email=document.getElementById("registerEmail").value.trim().toLowerCase();
const password=document.getElementById("registerPassword").value;
const confirm=document.getElementById("confirmPassword").value;
const message=document.getElementById("registerMessage");
message.innerHTML="";

if(password!==confirm){message.innerHTML='<div class="auth-error">Passwords do not match.</div>';return;}
if(password.length<6){message.innerHTML='<div class="auth-error">Password must contain at least 6 characters.</div>';return;}

try{
const r=await fetch("/api/register",{method:"POST",headers:{"Content-Type":"application/json","Accept":"application/json"},body:JSON.stringify({name:name,email:email,password:password})});
const data=await r.json();
if(!r.ok)throw new Error(data.error||"Registration failed.");
message.innerHTML='<div class="auth-success">Account created successfully. Opening login...</div>';
setTimeout(()=>window.location.href="/login.html",800);
}catch(err){
message.innerHTML='<div class="auth-error">'+err.message+"</div>";
}
});
}

if(loginForm){
loginForm.addEventListener("submit",async function(e){
e.preventDefault();
const email=document.getElementById("loginEmail").value.trim().toLowerCase();
const password=document.getElementById("loginPassword").value;
const message=document.getElementById("loginMessage");
message.innerHTML="";

try{
const r=await fetch("/api/login",{method:"POST",headers:{"Content-Type":"application/json","Accept":"application/json"},body:JSON.stringify({email:email,password:password})});
const data=await r.json();
if(!r.ok)throw new Error(data.error||"Invalid email or password");
message.innerHTML='<div class="auth-success">Login successful. Opening Secure Protection...</div>';
setTimeout(function(){window.location.href="/upload.html";},800);
}catch(err){
message.innerHTML='<div class="auth-error">'+err.message+"</div>";
}
});
}

});
