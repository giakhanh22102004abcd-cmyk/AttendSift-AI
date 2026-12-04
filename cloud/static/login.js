'use strict';
const loginForm=document.getElementById('login');
const loginStatus=document.getElementById('status');
const loginButton=document.getElementById('loginButton');
const passwordField=document.getElementById('password');
const otpField=document.getElementById('otpCode');
document.getElementById('togglePassword').addEventListener('click',event=>{
    const show=passwordField.type==='password';
    passwordField.type=show?'text':'password';
    event.currentTarget.textContent=show?'Ẩn':'Hiện';
    event.currentTarget.setAttribute('aria-pressed',String(show));
    event.currentTarget.setAttribute('aria-label',show?'Ẩn mật khẩu':'Hiện mật khẩu');
});
loginForm.addEventListener('submit',async event=>{
    event.preventDefault();
    if(loginButton.disabled)return;
    loginStatus.hidden=false;loginStatus.dataset.kind='loading';loginStatus.textContent='Đang đăng nhập…';
    loginButton.disabled=true;loginForm.setAttribute('aria-busy','true');
    try{
        const response=await fetch('/login',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({password:passwordField.value,otp_code:otpField?.value||''})});
        const result=await response.json();
        if(!response.ok||!result.success)throw Error(result.error||'Đăng nhập chưa thành công. Vui lòng thử lại.');
        location.assign('/');
    }catch(error){
        loginStatus.dataset.kind='error';loginStatus.textContent=error instanceof TypeError?'Không kết nối được máy chủ. Kiểm tra kết nối và thử lại.':error.message;
        loginButton.disabled=false;passwordField.focus();
        if(otpField)otpField.value='';
    }finally{loginForm.setAttribute('aria-busy','false');}
});

const recoveryForm=document.getElementById('recovery');
const recoveryStatus=document.getElementById('recoveryStatus');
const recoveryButton=document.getElementById('recoveryButton');
const recoveryAvailable=document.body.dataset.recoveryEnabled==='true';
document.getElementById('recoveryFields').disabled=!recoveryAvailable;
document.getElementById('recoveryUnavailable').hidden=recoveryAvailable;
document.getElementById('recoveryFields').hidden=!recoveryAvailable;
function showRecovery(open){
    if(otpField)otpField.value='';
    loginForm.hidden=open;recoveryForm.hidden=!open;
    document.getElementById('login-title').textContent=open?'Lấy lại quyền truy cập.':'Chào mừng trở lại.';
    document.getElementById('authSubtitle').textContent=open?'Xác nhận bằng mã riêng của bạn.':'Mở không gian làm việc của bạn.';
    document.querySelector('.card-index').textContent=open?'02 / KHÔI PHỤC':'01 / ĐĂNG NHẬP';
    if(open&&recoveryAvailable)document.getElementById('recoveryCode').focus();
    else if(!open){recoveryForm.reset();recoveryStatus.hidden=true;passwordField.focus();}
}
document.getElementById('openRecovery').addEventListener('click',()=>showRecovery(true));
document.getElementById('backToLogin').addEventListener('click',()=>showRecovery(false));
recoveryForm.addEventListener('submit',async event=>{
    event.preventDefault();if(recoveryButton.disabled||!recoveryAvailable)return;
    recoveryStatus.hidden=false;recoveryStatus.dataset.kind='loading';recoveryStatus.textContent='Đang xác nhận mã khôi phục…';
    const data=Object.fromEntries(new FormData(recoveryForm));
    if(data.password!==data.confirm_password){recoveryStatus.dataset.kind='error';recoveryStatus.textContent='Hai mật khẩu mới chưa khớp nhau.';return;}
    recoveryButton.disabled=true;recoveryForm.setAttribute('aria-busy','true');
    try{
        const response=await fetch('/api/auth/recover',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});
        const result=await response.json();
        if(!response.ok||!result.success)throw Error(result.error||'Chưa khôi phục được. Vui lòng thử lại.');
        showRecovery(false);passwordField.value='';passwordField.type='password';
        document.getElementById('togglePassword').textContent='Hiện';document.getElementById('togglePassword').setAttribute('aria-pressed','false');document.getElementById('togglePassword').setAttribute('aria-label','Hiện mật khẩu');
        loginStatus.hidden=false;loginStatus.dataset.kind='success';loginStatus.textContent='Đã đặt mật khẩu mới. Đăng nhập để tiếp tục.';
    }catch(error){recoveryStatus.dataset.kind='error';recoveryStatus.textContent=error instanceof TypeError?'Không kết nối được máy chủ. Vui lòng thử lại.':error.message;}
    finally{recoveryButton.disabled=false;recoveryForm.setAttribute('aria-busy','false');}
});
