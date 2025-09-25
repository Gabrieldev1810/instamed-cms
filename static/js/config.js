const body = document.getElementById('body');

const theme_dark = document.getElementById('toggle_dark');
const menuBtn = document.getElementById('chat_menu_button');
const menu = document.getElementById('chat_menu_wrap');
const menu_ul = document.getElementById('chat_menu_ul');
const prompt_btns = document.getElementById('chat_promt_btns');

theme_dark.addEventListener("change", function(e){ 
    if(this.checked){ 
        body.classList.add("theme-dark"); 
    } else{ 
        body.classList.remove("theme-dark"); 
    } 
});

menuBtn.addEventListener('click', (e) => { 
    e.stopPropagation(); 
    menu.classList.toggle('chat_menu_active'); 
});

document.addEventListener('click', (e) => { 
    if (!menu.contains(e.target) && !menuBtn.contains(e.target)){ 
        menu.classList.remove('chat_menu_active'); 
    } 
});

const tmp_params = new URLSearchParams(window.location.search);
const uri_params = new URLSearchParams();
for(const [key, value] of tmp_params.entries()){ 
    uri_params.set(key.toLowerCase(), value.toLowerCase()); 
}

if(uri_params.has("theme") && uri_params.get("theme")=="dark"){ 
    theme_dark.checked=true; 
    theme_dark.dispatchEvent(new Event("change"));  
}
if(uri_params.has("microphone") && uri_params.get("microphone")=="1"){ 
    setMicrophone(); 
}
if(uri_params.has("audio") && uri_params.get("audio")=="1"){ 
    setAudio(); 
}
if(uri_params.has("call") && uri_params.get("call")=="1"){ 
    setCall(); 
}
if(uri_params.has("photos") && uri_params.get("photos")=="1"){ 
    setPhotos(); 
}

if(uri_params.has("mode")) { 
    if(uri_params.get("mode")=="full"){ 
        setMicrophone(); 
        setAudio(); 
        setCall(); 
        setPhotos(); 
    }
}

function setMicrophone(e){ 
    if(document.getElementById("button_microphone")) return false; 
    prompt_btns.insertAdjacentHTML("afterbegin", `<button id="button_microphone" class="grey-button chat-mic-button" title="Start Voice Session"><i class="la la-microphone"></i></button>`); 
}

function setAudio(e){ 
    if(document.getElementById("toggle_audio")) return false; 
    menu_ul.insertAdjacentHTML("afterbegin", `<li><div class="chat-menu-toggle"> <input type="checkbox" id="toggle_audio" class="" checked /><label for="toggle_audio">Audio Toggle</label> </div></li>`); 
}

function setCall(e){ 
    if(document.getElementById("input_phone")) return false; 
    menu_ul.insertAdjacentHTML("afterbegin", `<li><div class="chat-menu-input"> <input type="tel" id="input_phone" placeholder="+63 000-000-0000" /><button id="button_call" class="primary-button" ><i class="la la-phone"></i></button></div> </li> <div class="chat-menu-dvr"></div>`); 
}

function setPhotos(e){ 
    if(document.getElementById("button_upload_photo")) return false; 
    menu_ul.insertAdjacentHTML("afterbegin", `<li><a href="#" class="chat-menu-link" id="button_upload_photo" ><i class="la la-photo"></i><p>Add Photos</p></a></li><div class="chat-menu-dvr"></div>`); 
}