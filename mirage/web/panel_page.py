"""Página que ven los viewers. Un solo archivo, sin recursos externos (no filtra nada a terceros)."""

PANEL_HTML = r"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, nofollow">
<title>Mirage · Panel</title>
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Cpath d='M16 2l12 7v14l-12 7-12-7V9z' fill='none' stroke='%2322D3EE' stroke-width='3'/%3E%3C/svg%3E">
<style>
:root{
  --bg:#0B0F14;--side:#080B10;--card:#131922;--alt:#0E131A;--hover:#1B2432;--line:#202938;
  --text:#E8EEF5;--muted:#8793A3;--faint:#546074;
  --accent:#22D3EE;--accent-dim:#0F3640;--safe:#34D399;--safe-dim:#12342A;--warn:#FBBF24;--warn-dim:#3A2E10;
  --danger:#F43F5E;--danger-dim:#3B1420;--purple:#C4B5FD;--purple-dim:#2A2150;
  --mono:Consolas,"Cascadia Mono","DejaVu Sans Mono",monospace;
}
*{box-sizing:border-box}
html,body{margin:0;background:var(--bg);color:var(--text);font:15px/1.5 "Segoe UI",system-ui,-apple-system,Roboto,sans-serif}
button,input{font:inherit;color:inherit}
:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.wrap{max-width:1080px;margin:0 auto;padding:0 20px}

header{border-bottom:1px solid var(--line);background:var(--side);position:sticky;top:0;z-index:5}
header .wrap{display:flex;align-items:center;gap:14px;height:62px}
.logo{display:flex;align-items:center;gap:10px;font-weight:700;font-size:17px}
.logo svg{width:26px;height:26px}
.chan{color:var(--muted);font-size:14px;display:flex;align-items:center;gap:8px;min-width:0}
.chan b{color:var(--text);font-weight:600;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.dot{width:8px;height:8px;border-radius:50%;background:var(--faint);flex:none}
.dot.on{background:var(--safe);box-shadow:0 0 0 3px var(--safe-dim)}
.right{margin-left:auto;display:flex;align-items:center;gap:12px}
.me{display:flex;align-items:center;gap:8px;font-size:14px;color:var(--muted)}
.me b{color:var(--text)}
.lang{display:flex;border:1px solid var(--line);border-radius:9px;overflow:hidden}
.lang button{background:none;border:0;padding:4px 10px;font-size:12.5px;font-weight:700;color:var(--muted);cursor:pointer}
.lang button[aria-pressed=true]{background:var(--hover);color:var(--text)}
.chip{display:inline-block;font-size:11.5px;font-weight:700;padding:2px 8px;border-radius:7px;background:var(--hover);color:var(--muted);white-space:nowrap}
.r-all{background:var(--safe-dim);color:var(--safe)}.r-sub{background:var(--accent-dim);color:var(--accent)}
.r-mod{background:var(--warn-dim);color:var(--warn)}.r-broadcaster{background:var(--purple-dim);color:var(--purple)}
.r-danger{background:var(--danger-dim);color:var(--danger)}

.gate{min-height:calc(100vh - 62px);display:grid;place-items:center;padding:40px 0}
.gate-box{width:min(460px,100%);background:var(--card);border:1px solid var(--line);border-radius:18px;padding:30px}
.gate h1{font-size:22px;margin:0 0 6px}
.gate p{color:var(--muted);margin:0 0 20px}
.field{display:flex;gap:10px}
.input{flex:1;min-width:0;background:var(--alt);border:1px solid var(--line);border-radius:11px;padding:10px 13px}
.input::placeholder{color:var(--faint)}
.input.mono{font-family:var(--mono)}
.btn{border:0;border-radius:11px;padding:10px 18px;font-weight:700;cursor:pointer;background:var(--accent);color:#04161B;white-space:nowrap}
.btn:hover{filter:brightness(1.1)}
.btn.ghost{background:transparent;border:1px solid var(--line);color:var(--text)}
.btn.small{padding:6px 12px;font-size:13px}
.btn:disabled{opacity:.5;cursor:default;filter:none}
.code-line{display:flex;align-items:center;gap:12px;background:var(--alt);border:1px dashed var(--accent);border-radius:14px;padding:16px 18px;margin:4px 0 14px}
.code-line code{font:700 26px/1 var(--mono);letter-spacing:3px;color:var(--accent);flex:1;user-select:all}
.code-line .pre{color:var(--muted);font:600 22px/1 var(--mono)}
.wait{display:flex;align-items:center;gap:10px;color:var(--muted);font-size:13.5px}
.spin{width:14px;height:14px;border:2px solid var(--line);border-top-color:var(--accent);border-radius:50%;animation:sp 1s linear infinite;flex:none}
@keyframes sp{to{transform:rotate(360deg)}}
.err{color:var(--danger);font-size:13.5px;min-height:20px;margin-top:10px}

.tabs{display:flex;gap:6px;margin:26px 0 18px;border-bottom:1px solid var(--line);overflow-x:auto}
.tab{background:none;border:0;padding:10px 4px;margin-right:18px;color:var(--muted);font-weight:700;cursor:pointer;border-bottom:2px solid transparent;margin-bottom:-1px;white-space:nowrap}
.tab[aria-selected=true]{color:var(--text);border-bottom-color:var(--accent)}
.tab.risky[aria-selected=true]{border-bottom-color:var(--danger)}
.tools{display:flex;gap:10px;align-items:center;margin-bottom:16px;flex-wrap:wrap}
.tools .input{max-width:280px}
.tools .count{color:var(--faint);font-size:13px;margin-left:auto}

.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:12px;padding-bottom:60px}
.key{position:relative;overflow:hidden;text-align:left;background:var(--card);border:1px solid var(--line);border-radius:14px;padding:14px 16px 13px;cursor:pointer;display:flex;flex-direction:column;gap:6px;min-height:118px}
.key:hover:not(.locked){border-color:#2c3a50;background:#161e29}
.key .top{display:flex;align-items:center;gap:8px}
.key .name{font:700 17px/1.2 var(--mono);color:var(--accent)}
.key .top .chip{margin-left:auto}
.key .desc{color:var(--muted);font-size:13.5px;line-height:1.4;flex:1}
.key .foot{display:flex;align-items:center;gap:8px;font-size:12.5px;color:var(--faint)}
.key .foot .needs{margin-left:auto;color:var(--accent);font-weight:600}
.key .cd{position:absolute;left:0;bottom:0;height:3px;background:var(--accent);width:0}
.key.cooling .name{color:var(--muted)}
.key.cooling .foot .t{color:var(--warn);font-weight:700}
.key.locked{cursor:default;background:var(--alt)}
.key.locked .name{color:var(--faint)}
.key.locked .needs{display:none}
.key.fired{animation:fire .6s ease-out}
@keyframes fire{0%{box-shadow:0 0 0 0 rgba(34,211,238,.55)}100%{box-shadow:0 0 0 14px rgba(34,211,238,0)}}
.key.denied{animation:deny .35s}
@keyframes deny{25%{transform:translateX(-4px)}75%{transform:translateX(4px)}}
.empty{color:var(--faint);padding:30px 0}

/* ventana para comandos con texto */
dialog{background:var(--card);color:var(--text);border:1px solid var(--line);border-radius:18px;padding:0;width:min(520px,calc(100vw - 24px));max-height:calc(100vh - 40px)}
dialog::backdrop{background:rgba(3,6,10,.72)}
.dlg{padding:24px 24px 20px}
.dlg-head{display:flex;align-items:center;gap:10px;margin-bottom:4px}
.dlg-head .name{font:700 20px var(--mono);color:var(--accent)}
.dlg-head .x{margin-left:auto;background:none;border:0;color:var(--muted);font-size:22px;cursor:pointer;line-height:1;padding:2px 6px}
.dlg .lead{color:var(--muted);margin:0 0 16px;font-size:14px}
.dlg label.l{display:block;font-weight:700;font-size:13.5px;margin-bottom:6px}
.dlg .row{display:flex;gap:10px}
.dlg .hint{color:var(--faint);font-size:12.5px;margin-top:8px}
.quick{display:flex;flex-wrap:wrap;gap:8px;margin-top:12px}
.quick button{background:var(--alt);border:1px solid var(--line);border-radius:9px;padding:6px 12px;cursor:pointer;font-size:13.5px}
.quick button:hover{border-color:var(--accent);color:var(--accent)}
.keys{display:grid;grid-template-columns:repeat(auto-fill,minmax(88px,1fr));gap:8px}
.keys button{background:var(--alt);border:1px solid var(--line);border-bottom-width:3px;border-radius:10px;padding:12px 6px;cursor:pointer;font:700 14px var(--mono)}
.keys button:hover{border-color:var(--accent);color:var(--accent)}
.preview{margin-top:14px;background:var(--alt);border:1px solid var(--line);border-radius:10px;padding:10px 12px;font:13px var(--mono);color:var(--muted);word-break:break-all}
.preview b{color:var(--accent);font-weight:700}

/* bandas de advertencia */
.warnbar{border:1px solid #5B1C2D;background:var(--danger-dim);color:#FECDD3;border-radius:12px;padding:12px 16px;font-size:13.5px;margin-bottom:14px}
.warnbar b{color:#fff}
.noaccess{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:22px;color:var(--muted)}

/* terminal */
.console{background:#05080B;border:1px solid var(--line);border-radius:14px;overflow:hidden;margin-bottom:60px}
.console .bar{display:flex;align-items:center;gap:10px;padding:9px 14px;border-bottom:1px solid var(--line);font-size:12.5px;color:var(--muted)}
.console .bar span:last-child{margin-left:auto}
.out{height:min(56vh,520px);overflow:auto;padding:12px 14px;font:13px/1.5 var(--mono);white-space:pre-wrap;word-break:break-word}
.out .cmd{color:var(--accent)}.out .err{color:var(--danger);font-size:13px;margin:0;min-height:0}.out .sys{color:var(--faint)}
.prompt{display:flex;align-items:center;gap:8px;border-top:1px solid var(--line);padding:8px 12px}
.prompt label{font:700 14px var(--mono);color:var(--danger)}
.prompt input{flex:1;background:transparent;border:0;font:14px var(--mono);padding:6px 2px;outline:none}
.allowed{display:flex;flex-wrap:wrap;gap:6px;margin:-4px 0 12px}
.allowed .chip{font-family:var(--mono);cursor:pointer}

/* archivos */
.fs{background:var(--card);border:1px solid var(--line);border-radius:14px;overflow:hidden;margin-bottom:60px;position:relative}
.fs-bar{display:flex;align-items:center;gap:8px;padding:10px 12px;border-bottom:1px solid var(--line);flex-wrap:wrap}
.crumbs{display:flex;align-items:center;gap:2px;flex-wrap:wrap;min-width:0;flex:1;font-size:14px}
.crumbs button{background:none;border:0;color:var(--muted);cursor:pointer;padding:3px 6px;border-radius:6px;max-width:220px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.crumbs button:hover{background:var(--hover);color:var(--text)}
.crumbs button:last-child{color:var(--text);font-weight:700}
.crumbs i{color:var(--faint);font-style:normal}
.fs-sub{display:flex;gap:10px;align-items:center;padding:8px 12px;border-bottom:1px solid var(--line)}
.fs-sub .input{padding:7px 11px;font-size:14px;max-width:260px}
.fs-sub span{margin-left:auto;color:var(--faint);font-size:12.5px}
.rows{max-height:min(60vh,600px);overflow:auto}
.frow{display:grid;grid-template-columns:28px 1fr 96px 140px auto;gap:10px;align-items:center;padding:8px 14px;border-bottom:1px solid #18202b;cursor:pointer;font-size:14px}
.frow:hover{background:#161e29}
.frow .ic{font-size:17px;text-align:center}
.frow .nm{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.frow .sz,.frow .dt{color:var(--faint);font-size:12.5px;text-align:right;white-space:nowrap}
.frow.up{color:var(--muted)}
.acts{display:flex;gap:4px;min-width:0}
.acts button,.acts a{background:none;border:1px solid transparent;border-radius:7px;cursor:pointer;font-size:14px;padding:3px 7px;color:var(--muted);text-decoration:none;line-height:1.2}
.acts button:hover,.acts a:hover{border-color:var(--line);background:var(--hover);color:var(--text)}
.acts .del:hover{border-color:var(--danger);color:var(--danger)}
.btn.danger{background:var(--danger);color:#fff;border-color:var(--danger)}
.drop{position:absolute;inset:0;background:rgba(15,54,64,.88);border:2px dashed var(--accent);border-radius:14px;display:grid;place-items:center;font-weight:700;font-size:18px;color:var(--accent);z-index:3}
.uploads{padding:0 12px}
.upl{display:grid;grid-template-columns:1fr 160px 48px;gap:10px;align-items:center;font-size:13px;padding:8px 0;border-bottom:1px solid #18202b}
.upl .n{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.upl .b{height:6px;background:var(--hover);border-radius:3px;overflow:hidden}
.upl .b i{display:block;height:100%;width:0;background:var(--accent)}
.upl.ok .b i{background:var(--safe)}.upl.bad .b i{background:var(--danger)}
.upl .p{text-align:right;color:var(--muted)}
.viewer{display:grid;place-items:center;background:#05080B;border-radius:10px;min-height:120px;overflow:hidden}
.viewer img,.viewer video{max-width:100%;max-height:62vh;display:block}
.viewer audio{width:100%;margin:20px}
.viewer pre{margin:0;padding:14px;width:100%;max-height:62vh;overflow:auto;font:12.5px/1.5 var(--mono);white-space:pre-wrap;word-break:break-word;color:#D6DEE8;align-self:stretch}
.viewer .none{color:var(--muted);padding:30px;text-align:center}
dialog.wide{width:min(980px,calc(100vw - 24px))}

#toast{position:fixed;left:50%;bottom:22px;transform:translateX(-50%);background:var(--hover);border:1px solid var(--line);border-radius:12px;padding:10px 18px;font-weight:600;font-size:14px;opacity:0;transition:opacity .2s;pointer-events:none;max-width:90vw;z-index:20}
#toast.show{opacity:1}#toast.ok{border-color:var(--safe)}#toast.bad{border-color:var(--danger)}#toast.warn{border-color:var(--warn)}
[hidden]{display:none!important}
@media (max-width:620px){.chan span{display:none}.me .chip{display:none}.code-line code{font-size:21px}
  .frow{grid-template-columns:26px 1fr 74px auto}.frow .dt{display:none}.upl{grid-template-columns:1fr 90px 40px}}
@media (prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}
</style>
</head>
<body>
<header><div class="wrap">
  <div class="logo"><svg viewBox="0 0 32 32" aria-hidden="true"><path d="M16 2l12 7v14l-12 7-12-7V9z" fill="none" stroke="#22D3EE" stroke-width="3"/></svg>Mirage</div>
  <div class="chan"><i class="dot" id="dot"></i><span data-t="channel"></span><b id="chan">—</b></div>
  <div class="right">
    <div class="me" id="me" hidden><b id="meName"></b><span class="chip" id="meRole"></span></div>
    <div class="lang" role="group" aria-label="Language"><button id="lEs" aria-pressed="true">ES</button><button id="lEn" aria-pressed="false">EN</button></div>
  </div>
</div></header>

<main class="wrap">
  <section class="gate" id="gate" hidden>
    <div class="gate-box">
      <div id="gPass" hidden>
        <h1 data-t="pass_title"></h1>
        <p data-t="pass_sub"></p>
        <form class="field" id="passForm" autocomplete="off">
          <input class="input" id="pass" type="password" data-ph="pass_ph" maxlength="100">
          <button class="btn" data-t="enter"></button>
        </form>
      </div>
      <div id="gCode" hidden>
        <h1 data-t="code_title"></h1>
        <p id="codeSub"></p>
        <div class="code-line"><span class="pre">%web</span><code id="code"></code><button class="btn ghost" id="copy" data-t="copy"></button></div>
        <div class="wait"><i class="spin"></i><span id="waitTxt"></span></div>
      </div>
      <div class="err" id="gErr"></div>
    </div>
  </section>

  <section id="app" hidden>
    <div class="tabs" role="tablist">
      <button class="tab" role="tab" id="tCmds" aria-selected="true" data-t="tab_cmds"></button>
      <button class="tab risky" role="tab" id="tTerm" aria-selected="false" hidden data-t="tab_term"></button>
      <button class="tab risky" role="tab" id="tFiles" aria-selected="false" hidden data-t="tab_files"></button>
    </div>

    <div id="pCmds">
      <div class="tools"><input class="input" id="q" type="search" data-ph="search"><span class="count" id="count"></span></div>
      <div class="grid" id="grid"></div>
    </div>

    <div id="pTerm" hidden>
      <div class="warnbar" id="termWarn"></div>
      <div class="allowed" id="allowed" hidden></div>
      <div class="console" id="console">
        <div class="bar"><span class="chip r-danger" id="shell"></span><span id="termInfo"></span><span id="termCd"></span></div>
        <div class="out" id="out" role="log" aria-live="polite"></div>
        <form class="prompt" id="termForm" autocomplete="off">
          <label for="line">&gt;</label>
          <input id="line" maxlength="500" spellcheck="false" data-ph="term_ph">
          <button class="btn small" data-t="send"></button>
        </form>
      </div>
      <div class="noaccess" id="noTerm" hidden></div>
    </div>

    <div id="pFiles" hidden>
      <div class="warnbar" id="fsWarn"></div>
      <div class="fs" id="fsBox">
        <div class="fs-bar">
          <div class="crumbs" id="crumbs"></div>
          <button class="btn ghost small" id="fsUp" data-t="fs_up"></button>
          <button class="btn ghost small" id="fsMk" data-t="fs_mkdir"></button>
          <button class="btn small" id="fsUpl" data-t="fs_upload"></button>
          <input type="file" id="fsFile" multiple hidden>
        </div>
        <div class="fs-sub"><input class="input" id="fsQ" type="search" data-ph="fs_filter"><span id="fsCount"></span></div>
        <div class="uploads" id="uploads"></div>
        <div class="rows" id="rows"></div>
        <div class="drop" id="drop" hidden data-t="fs_drop"></div>
      </div>
      <div class="noaccess" id="noFiles" hidden></div>
    </div>
  </section>
</main>

<dialog id="argDlg"><form class="dlg" id="argForm" method="dialog" autocomplete="off">
  <div class="dlg-head"><span class="name" id="aName"></span><button type="button" class="x" id="aX" aria-label="Close">×</button></div>
  <p class="lead" id="aLead"></p>
  <div id="aBody"></div>
</form></dialog>

<dialog id="viewDlg" class="wide"><div class="dlg">
  <div class="dlg-head"><b id="vName" style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap"></b><span class="chip" id="vSize"></span>
    <button type="button" class="x" id="vX" aria-label="Close">×</button></div>
  <div class="viewer" id="vBody" style="margin:14px 0"></div>
  <div class="row" style="display:flex;gap:10px;justify-content:flex-end"><button class="btn ghost small danger" id="vDel" data-t="fs_delete"></button><button class="btn ghost small" id="vRun" data-t="fs_run"></button><a class="btn ghost small" id="vDl" style="text-decoration:none" data-t="fs_download"></a></div>
</div></dialog>

<div id="toast" role="status"></div>

<script>
"use strict";
const I18N={
 es:{channel:"Canal",pass_title:"Este panel tiene contraseña",pass_sub:"Pedísela al streamer o a sus mods.",pass_ph:"Contraseña",enter:"Entrar",
  code_title:"Verificá que sos vos",code_sub:"Escribí esto en el chat de #{c} para entrar con tu cuenta de Twitch:",copy:"Copiar",copied:"Copiado",
  waiting:"Esperando tu mensaje en el chat… (vence en {s})",expired:"El código venció. Recargá la página para pedir otro.",
  tab_cmds:"Comandos",tab_term:"Terminal",tab_files:"Archivos",search:"Buscar comando",n_cmds:"{n} comandos",none:"No hay comandos disponibles ahora mismo.",
  role_all:"Todos",role_sub:"Subs",role_vip:"VIPs",role_mod:"Mods",role_broadcaster:"Streamer",role_list:"una lista de usuarios",danger:"Peligroso",
  ready:"Listo",cd:"Cooldown {s}s",points:"Solo con puntos del canal",only:"Solo {r}",needs:"✎ Escribís algo",send:"Enviar",
  fired:"%{c} enviado",term_ph:"Escribí un comando",
  term_warn:"<b>Terminal real.</b> Lo que escribas se ejecuta en la PC del streamer y queda registrado con tu usuario. Todos los que tienen acceso ven la salida.",
  term_info:"Cola: {q}",no_access:"Activado, pero solo para: {r}.",term_wait:"Podés enviar en {s}s",term_ready:"Listo para enviar",
  offline:"Bot desconectado del chat",
  a_heart_l:"Pulsaciones por minuto",a_heart_lead:"Cambia el pulsómetro que se ve en el stream.",
  a_press_lead:"Tocá una tecla y se presiona en la PC del streamer.",
  a_type_l:"Texto a escribir",a_type_lead:"Se escribe letra por letra donde esté el cursor del streamer.",a_type_ph:"hola chat",
  a_popup_l:"Mensaje del cartel",a_popup_lead:"Aparece un cartel en la pantalla del streamer con tu mensaje.",a_popup_ph:"¡Saludos desde el chat!",
  a_link_l:"Link",a_link_lead:"Se abre en el navegador del streamer. Los links bloqueados no se abren.",
  a_taskkill_l:"Nombre del programa (proceso)",a_taskkill_lead:"Cierra a la fuerza ese programa en la PC del streamer.",
  a_cmd_l:"Comando de CMD",a_cmd_lead:"Se ejecuta en la consola del streamer.",
  a_powershell_l:"Comando de PowerShell",a_powershell_lead:"Se ejecuta en PowerShell en la PC del streamer.",
  a_custom_l:"Texto",a_custom_lead:"Este comando usa el texto que escribas.",a_custom_ph:"Escribí acá…",
  a_preview:"Se va a enviar:",a_empty:"Escribí algo primero.",
  k_space:"Espacio",k_enter:"Enter",k_esc:"Esc",k_shift:"Shift",k_ctrl:"Ctrl",
  fs_warn:"<b>Archivos reales.</b> Estás viendo la PC del streamer. Todo lo que abras, subas, ejecutes o borres queda registrado con tu usuario.",
  fs_up:"⬆ Subir nivel",fs_mkdir:"Nueva carpeta",fs_upload:"Subir archivos",fs_filter:"Filtrar en esta carpeta",fs_items:"{n} elementos",
  fs_drop:"Soltá los archivos para subirlos acá",fs_root:"Este equipo",fs_download:"Descargar",fs_no_preview:"No se puede previsualizar este tipo de archivo. Podés descargarlo.",
  fs_truncated:"(vista recortada: el archivo es más grande)",fs_mkdir_q:"Nombre de la carpeta nueva",fs_uploaded:"Subido: {n}",fs_empty:"Carpeta vacía",
  fs_too_big:"Supera el máximo de {m} MB",fs_parent:"..",fs_run:"▶ Ejecutar",fs_delete:"🗑 Borrar",fs_run_q:"¿Ejecutar «{n}» en la PC del streamer?",fs_delete_q:"¿Borrar «{n}» para siempre? No va a la papelera.",fs_ran:"Ejecutado: {n}",fs_deleted:"Borrado: {n}",fs_created:"Carpeta creada",
  r_points:"Este comando solo se activa canjeando puntos del canal.",r_off:"El streamer desactivó este comando.",r_role:"No tenés permiso para este comando.",
  r_cooldown:"En cooldown, esperá {s}s.",r_unknown:"Ese comando ya no existe.",r_busy:"La app está ocupada, probá de nuevo.",r_slow_down:"Más despacio.",
  r_not_verified:"Tu sesión venció. Recargá la página.",r_term_denied:"No tenés acceso a la terminal.",r_filtered:"Bloqueado por los filtros de seguridad.",
  r_not_listed:"Ese comando no está en la lista permitida.",r_queue_full:"La terminal tiene la cola llena.",r_bad_password:"Contraseña incorrecta.",
  r_too_many:"Demasiados intentos, esperá un minuto.",r_full:"El panel está lleno.",r_error:"Algo falló en la app.",r_net:"Sin conexión con el panel.",
  r_fs_denied:"No tenés acceso a los archivos.",r_denied:"Windows no deja abrir eso (permiso denegado).",r_not_found:"No existe o ya no está.",
  r_outside:"Esa carpeta está fuera de lo que el streamer compartió.",r_upload_off:"El streamer no permite subir archivos.",r_too_big:"El archivo es demasiado grande.",
  r_bad_name:"Nombre no válido.",r_upload_failed:"La subida falló.",r_bad_path:"Ruta no válida.",r_perm_preview:"El streamer no permite ver el contenido.",r_perm_download:"El streamer no permite descargar.",r_perm_run:"El streamer no permite ejecutar.",r_perm_mkdir:"El streamer no permite crear carpetas.",r_perm_upload:"El streamer no permite subir archivos.",r_perm_delete:"El streamer no permite borrar.",r_protected:"Eso no se puede borrar.",r_run_failed:"No se pudo ejecutar.",r_delete_failed:"No se pudo borrar (¿está en uso?)."},
 en:{channel:"Channel",pass_title:"This panel has a password",pass_sub:"Ask the streamer or their mods for it.",pass_ph:"Password",enter:"Enter",
  code_title:"Verify it's you",code_sub:"Type this in #{c}'s chat to sign in with your Twitch account:",copy:"Copy",copied:"Copied",
  waiting:"Waiting for your chat message… (expires in {s})",expired:"The code expired. Reload the page to get a new one.",
  tab_cmds:"Commands",tab_term:"Terminal",tab_files:"Files",search:"Search commands",n_cmds:"{n} commands",none:"No commands available right now.",
  role_all:"Everyone",role_sub:"Subs",role_vip:"VIPs",role_mod:"Mods",role_broadcaster:"Streamer",role_list:"a list of users",danger:"Dangerous",
  ready:"Ready",cd:"Cooldown {s}s",points:"Channel points only",only:"{r} only",needs:"✎ You type something",send:"Send",
  fired:"%{c} sent",term_ph:"Type a command",
  term_warn:"<b>Real terminal.</b> Whatever you type runs on the streamer's PC and is logged with your username. Everyone with access sees the output.",
  term_info:"Queue: {q}",no_access:"On, but only for: {r}.",term_wait:"You can send in {s}s",term_ready:"Ready to send",
  offline:"Bot disconnected from chat",
  a_heart_l:"Beats per minute",a_heart_lead:"Changes the heart rate monitor shown on stream.",
  a_press_lead:"Tap a key and it gets pressed on the streamer's PC.",
  a_type_l:"Text to type",a_type_lead:"It's typed letter by letter wherever the streamer's cursor is.",a_type_ph:"hello chat",
  a_popup_l:"Popup message",a_popup_lead:"A popup with your message shows up on the streamer's screen.",a_popup_ph:"Greetings from chat!",
  a_link_l:"Link",a_link_lead:"Opens in the streamer's browser. Blocked links won't open.",
  a_taskkill_l:"Program name (process)",a_taskkill_lead:"Force-closes that program on the streamer's PC.",
  a_cmd_l:"CMD command",a_cmd_lead:"Runs in the streamer's console.",
  a_powershell_l:"PowerShell command",a_powershell_lead:"Runs in PowerShell on the streamer's PC.",
  a_custom_l:"Text",a_custom_lead:"This command uses the text you type.",a_custom_ph:"Type here…",
  a_preview:"It will send:",a_empty:"Type something first.",
  k_space:"Space",k_enter:"Enter",k_esc:"Esc",k_shift:"Shift",k_ctrl:"Ctrl",
  fs_warn:"<b>Real files.</b> You're looking at the streamer's PC. Everything you open, upload, run or delete is logged with your username.",
  fs_up:"⬆ Up a level",fs_mkdir:"New folder",fs_upload:"Upload files",fs_filter:"Filter this folder",fs_items:"{n} items",
  fs_drop:"Drop the files to upload them here",fs_root:"This PC",fs_download:"Download",fs_no_preview:"This file type can't be previewed. You can download it.",
  fs_truncated:"(preview cut: the file is bigger)",fs_mkdir_q:"New folder name",fs_uploaded:"Uploaded: {n}",fs_empty:"Empty folder",
  fs_too_big:"Over the {m} MB limit",fs_parent:"..",fs_run:"▶ Run",fs_delete:"🗑 Delete",fs_run_q:"Run “{n}” on the streamer's PC?",fs_delete_q:"Delete “{n}” forever? It doesn't go to the recycle bin.",fs_ran:"Started: {n}",fs_deleted:"Deleted: {n}",fs_created:"Folder created",
  r_points:"This command only fires through channel points.",r_off:"The streamer turned this command off.",r_role:"You don't have permission for this command.",
  r_cooldown:"On cooldown, wait {s}s.",r_unknown:"That command no longer exists.",r_busy:"The app is busy, try again.",r_slow_down:"Slow down.",
  r_not_verified:"Your session expired. Reload the page.",r_term_denied:"You don't have terminal access.",r_filtered:"Blocked by the safety filters.",
  r_not_listed:"That command isn't on the allowed list.",r_queue_full:"The terminal queue is full.",r_bad_password:"Wrong password.",
  r_too_many:"Too many attempts, wait a minute.",r_full:"The panel is full.",r_error:"Something failed in the app.",r_net:"Can't reach the panel.",
  r_fs_denied:"You don't have file access.",r_denied:"Windows won't open that (access denied).",r_not_found:"It doesn't exist anymore.",
  r_outside:"That folder is outside what the streamer shared.",r_upload_off:"The streamer doesn't allow uploads.",r_too_big:"The file is too big.",
  r_bad_name:"Invalid name.",r_upload_failed:"The upload failed.",r_bad_path:"Invalid path.",r_perm_preview:"The streamer doesn't allow viewing contents.",r_perm_download:"The streamer doesn't allow downloads.",r_perm_run:"The streamer doesn't allow running files.",r_perm_mkdir:"The streamer doesn't allow creating folders.",r_perm_upload:"The streamer doesn't allow uploads.",r_perm_delete:"The streamer doesn't allow deleting.",r_protected:"That can't be deleted.",r_run_failed:"It couldn't be run.",r_delete_failed:"It couldn't be deleted (is it in use?)."}
};
/* Cómo se pide el texto de cada comando */
const ARGS={
  heart:{input:"number",min:30,max:300,ph:"120",quick:["60","90","140","200","300"]},
  press:{keys:["space","enter","esc","shift","ctrl","up","down","left","right","w","a","s","d"]},
  type:{input:"text",max:200},popup:{input:"text",max:200},
  link:{input:"url",ph:"https://…",max:300},
  taskkill:{input:"text",ph:"notepad.exe",quick:["notepad.exe","mspaint.exe","chrome.exe","explorer.exe"],mono:1},
  cmd:{input:"text",mono:1,max:300},powershell:{input:"text",mono:1,max:300},custom:{input:"text",max:300}
};
const KEY_LABEL={up:"↑",down:"↓",left:"←",right:"→"};
const $=id=>document.getElementById(id);
let lang=localStorage.getItem("mirage_lang")||((navigator.language||"es").toLowerCase().startsWith("es")?"es":"en");
let L=I18N[lang], S=null, state=null, stateAt=0, codeExp=0, termSince=0, termLeft=0, termLeftAt=0, tab="cmds";
let sid=localStorage.getItem("mirage_sess")||"";

function t(k,v){let s=L[k]??I18N.es[k]??k;if(v)for(const x in v)s=s.split("{"+x+"}").join(v[x]);return s}
function applyLang(l){
  lang=I18N[l]?l:"es";L=I18N[lang];document.documentElement.lang=lang;localStorage.setItem("mirage_lang",lang);
  $("lEs").setAttribute("aria-pressed",lang==="es");$("lEn").setAttribute("aria-pressed",lang==="en");
  document.querySelectorAll("[data-t]").forEach(e=>e.textContent=t(e.dataset.t));
  document.querySelectorAll("[data-ph]").forEach(e=>e.placeholder=t(e.dataset.ph));
  $("termWarn").innerHTML=t("term_warn");$("fsWarn").innerHTML=t("fs_warn");
  if(state){if(state.me){renderCmds();renderRisky();if(fsData)renderFs()}else if(!$("gCode").hidden)$("codeSub").textContent=t("code_sub",{c:state.channel})}
}
$("lEs").onclick=()=>applyLang("es");$("lEn").onclick=()=>applyLang("en");
let toastT;function toast(msg,kind){const e=$("toast");e.textContent=msg;e.className="show "+(kind||"");clearTimeout(toastT);toastT=setTimeout(()=>e.className="",2800)}
function whoText(x){const g=(x.groups||[]).map(v=>t("role_"+v));if(x.listed)g.push(t("role_list"));return g.length?g.join(", "):t("role_broadcaster")}
function reason(r){return t("r_"+(r.reason||"error"),{s:r.left??""})}
function el(tag,cls,text){const e=document.createElement(tag);if(cls)e.className=cls;if(text!=null)e.textContent=text;return e}

async function api(path,body){
  const opt={headers:{"X-Session":sid}};
  if(body!==undefined){opt.method="POST";opt.headers["Content-Type"]="application/json";opt.body=JSON.stringify(body)}
  const res=await fetch(path,opt);let data={};try{data=await res.json()}catch(e){}
  data._status=res.status;return data;
}

/* ---------- entrada ---------- */
async function newSession(pw){
  $("gErr").textContent="";
  let r;try{r=await api("/api/session",{password:pw||""})}catch(e){$("gErr").textContent=t("r_net");return}
  if(!r.ok){$("gErr").textContent=reason(r);if(r.reason==="bad_password")showPass();return}
  sid=r.session;localStorage.setItem("mirage_sess",sid);codeExp=Date.now()+r.ttl*1000;showCode(r.code);
}
function showPass(){$("gate").hidden=false;$("app").hidden=true;$("gPass").hidden=false;$("gCode").hidden=true;setTimeout(()=>$("pass").focus(),50)}
function showCode(code){
  $("gate").hidden=false;$("app").hidden=true;$("gPass").hidden=true;$("gCode").hidden=false;
  $("code").textContent=code;$("codeSub").textContent=t("code_sub",{c:state?state.channel:""});
}
$("passForm").onsubmit=e=>{e.preventDefault();newSession($("pass").value)};
$("copy").onclick=()=>{navigator.clipboard&&navigator.clipboard.writeText("%web "+$("code").textContent).then(()=>toast(t("copied"),"ok"))};

/* ---------- estado ---------- */
/* Ritmo de consulta: rápido con la pestaña a la vista, lento en segundo plano y con espera
   creciente si falla la conexión, para no saturar el túnel ni la PC del streamer. */
let fails=0;
function pace(fast){return fails?Math.min(15000,1500*2**fails):document.hidden?8000:fast}
async function poll(){
  try{const r=await api("/api/state");if(r._status>=500||r._status===429)throw 0;state=r;stateAt=performance.now();fails=0}
  catch(e){fails=Math.min(fails+1,4);setTimeout(poll,pace(3000));return}
  $("chan").textContent=state.channel?"#"+state.channel:"—";
  $("dot").className="dot"+(state.connected?" on":"");$("dot").title=state.connected?"":t("offline");
  if(state.me){
    $("gate").hidden=true;$("app").hidden=false;$("me").hidden=false;
    $("meName").textContent=state.me.user;const rc=$("meRole");rc.textContent=t("role_"+state.me.role);rc.className="chip r-"+state.me.role;
    renderCmds();renderRisky();
  }else{
    $("me").hidden=true;
    if(state.pending_code){codeExp=Date.now()+state.pending_ttl*1000;showCode(state.pending_code)}
    else if(state.password){if($("gPass").hidden)showPass()}
    else if(!S){S=1;newSession("")}
  }
  setTimeout(poll,pace(state.me?1500:2000));
}
setInterval(()=>{
  if(!$("gCode").hidden&&codeExp){const s=Math.max(0,Math.round((codeExp-Date.now())/1000));
    $("waitTxt").textContent=s?t("waiting",{s:Math.floor(s/60)+":"+String(s%60).padStart(2,"0")}):t("expired")}
},500);

/* ---------- comandos ---------- */
const keys=new Map();
function leftOf(c){return Math.max(0,c.left-(performance.now()-stateAt)/1000)}
function descOf(c){return (c.desc&&(c.desc[lang]||c.desc.es))||""}
function renderCmds(){
  const q=$("q").value.trim().toLowerCase().replace(/^%/,"");
  const list=state.commands.filter(c=>!q||c.name.includes(q)||descOf(c).toLowerCase().includes(q));
  $("count").textContent=t("n_cmds",{n:state.commands.length});
  const grid=$("grid"),seen=new Set();
  if(!list.length){grid.innerHTML="";grid.append(el("p","empty",t("none")));keys.clear();return}
  grid.querySelector(".empty")?.remove();
  list.forEach((c,i)=>{
    seen.add(c.name);let k=keys.get(c.name);
    if(!k){k=buildKey(c);keys.set(c.name,k)}
    k.data=c;updateKey(k);
    if(grid.children[i]!==k.el)grid.insertBefore(k.el,grid.children[i]||null);
  });
  for(const [n,k] of keys)if(!seen.has(n)){k.el.remove();keys.delete(n)}
}
function buildKey(c){
  const e=el("div","key");e.tabIndex=0;e.setAttribute("role","button");
  const top=el("div","top"),name=el("span","name","%"+c.name),chip=el("span");top.append(name,chip);
  const desc=el("div","desc"),foot=el("div","foot"),ft=el("span","t"),needs=el("span","needs");foot.append(ft,needs);
  const bar=el("i","cd");e.append(top,desc,foot,bar);
  const k={el:e,chip,desc,ft,needs,bar,data:c};
  e.onclick=()=>onKey(k);
  e.onkeydown=ev=>{if((ev.key==="Enter"||ev.key===" ")&&ev.target===e){ev.preventDefault();onKey(k)}};
  return k;
}
function updateKey(k){
  const c=k.data,left=leftOf(c);
  k.desc.textContent=descOf(c);
  if(c.danger){k.chip.textContent=t("danger");k.chip.className="chip r-danger"}
  else{k.chip.textContent=t("role_"+c.role);k.chip.className="chip r-"+c.role}
  const locked=!c.allowed;
  k.el.classList.toggle("locked",locked);k.el.classList.toggle("cooling",!locked&&left>0);
  k.el.setAttribute("aria-disabled",locked?"true":"false");
  k.ft.textContent=c.points?t("points"):locked?t("only",{r:t("role_"+c.role)}):left>0?left.toFixed(1)+"s":(c.cooldown?t("cd",{s:c.cooldown}):t("ready"));
  k.needs.textContent=c.args?(c.kind==="press"?"⌨":t("needs")):"";
  k.bar.style.width=(!locked&&left>0&&c.cooldown)?(left/c.cooldown*100)+"%":"0";
}
function tickKeys(){if(state&&state.me&&tab==="cmds")for(const k of keys.values())updateKey(k);requestAnimationFrame(tickKeys)}
requestAnimationFrame(tickKeys);
$("q").oninput=()=>state&&renderCmds();

function onKey(k){
  const c=k.data;
  if(!c.allowed){toast(c.points?t("r_points"):t("r_role"),"warn");k.el.classList.remove("denied");void k.el.offsetWidth;k.el.classList.add("denied");return}
  if(c.args){openArg(k);return}
  run(k,"");
}

/* ventana para escribir el texto del comando */
let argKey=null;
function openArg(k){
  argKey=k;const c=k.data,kind=c.kind||"custom",spec=ARGS[kind]||ARGS.custom,body=$("aBody");
  $("aName").textContent="%"+c.name;
  $("aLead").textContent=kind==="custom"?(descOf(c)||t("a_custom_lead")):t("a_"+kind+"_lead");
  body.innerHTML="";
  if(spec.keys){
    const g=el("div","keys");
    spec.keys.forEach(key=>{const b=el("button",null,KEY_LABEL[key]||L["k_"+key]||key.toUpperCase());
      b.type="button";b.onclick=()=>{run(k,key);};g.append(b)});
    body.append(g);
  }else{
    const lab=el("label","l",t("a_"+kind+"_l"));lab.htmlFor="aIn";
    const row=el("div","row"),inp=el("input","input"+(spec.mono?" mono":""));
    inp.id="aIn";inp.type=spec.input==="number"?"number":"text";if(spec.min!=null){inp.min=spec.min;inp.max=spec.max}
    inp.maxLength=spec.max||300;inp.placeholder=spec.ph||L["a_"+kind+"_ph"]||"";
    const send=el("button","btn",t("send"));send.type="submit";
    row.append(inp,send);body.append(lab,row);
    if(spec.quick){const qd=el("div","quick");spec.quick.forEach(v=>{const b=el("button",null,v);b.type="button";b.onclick=()=>{inp.value=v;upd();inp.focus()};qd.append(b)});body.append(qd)}
    const pv=el("div","preview");body.append(pv);
    const upd=()=>{pv.innerHTML="";pv.append(t("a_preview")+" ");const b=el("b",null,"%"+c.name+(inp.value.trim()?" "+inp.value.trim():""));pv.append(b)};
    inp.oninput=upd;upd();
    setTimeout(()=>inp.focus(),30);
  }
  $("argDlg").showModal();
}
$("argForm").onsubmit=e=>{
  e.preventDefault();const inp=$("aIn");if(!inp||!argKey)return;
  const v=inp.value.trim();if(!v){toast(t("a_empty"),"warn");inp.focus();return}
  run(argKey,v,true);
};
$("aX").onclick=()=>$("argDlg").close();
$("argDlg").addEventListener("click",e=>{if(e.target===$("argDlg"))$("argDlg").close()});

async function run(k,args,closeAfter){
  let r;try{r=await api("/api/run",{command:k.data.name,args})}catch(e){toast(t("r_net"),"bad");return}
  if(r.ok){toast(t("fired",{c:k.data.name})+(k.data.kind==="press"&&args?" ("+(KEY_LABEL[args]||L["k_"+args]||args.toUpperCase())+")":""),"ok");
    k.el.classList.remove("fired");void k.el.offsetWidth;k.el.classList.add("fired");
    k.data.left=k.data.cooldown+(performance.now()-stateAt)/1000;
    if(closeAfter)$("argDlg").close();}
  else{toast(reason(r),r.reason==="cooldown"?"warn":"bad");if(r._status===401){localStorage.removeItem("mirage_sess");sid=""}}
}

/* ---------- pestañas ---------- */
function setTab(n){tab=n;
  [["cmds","tCmds","pCmds"],["term","tTerm","pTerm"],["files","tFiles","pFiles"]].forEach(([k,b,p])=>{$(b).setAttribute("aria-selected",n===k);$(p).hidden=n!==k});
  if(n==="term")setTimeout(()=>$("line").focus(),30);
  if(n==="files"&&!fsData)fsOpen(state.files&&state.files.home||"");
}
$("tCmds").onclick=()=>setTab("cmds");$("tTerm").onclick=()=>setTab("term");$("tFiles").onclick=()=>setTab("files");
function renderRisky(){
  const term=state.terminal;$("tTerm").hidden=!term;
  if(!term&&tab==="term")setTab("cmds");
  if(term){
    $("console").hidden=!term.allowed;$("termWarn").hidden=!term.allowed;
    $("noTerm").hidden=term.allowed;$("noTerm").textContent=t("no_access",{r:whoText(term)});
    $("shell").textContent=term.shell;
    const al=$("allowed");
    if(term.allowed&&term.list){al.hidden=false;if(al.dataset.v!==term.list.join()){al.dataset.v=term.list.join();al.innerHTML="";
      term.list.forEach(c=>{const s=el("span","chip",c);s.onclick=()=>{$("line").value=c+" ";$("line").focus()};al.append(s)})}}
    else al.hidden=true;
  }
  const fs=state.files;$("tFiles").hidden=!fs;
  if(!fs&&tab==="files")setTab("cmds");
  if(fs){
    $("fsBox").hidden=!fs.allowed;$("fsWarn").hidden=!fs.allowed;
    $("noFiles").hidden=fs.allowed;$("noFiles").textContent=t("no_access",{r:whoText(fs)});
    const P=fs.perms||{};$("fsUpl").hidden=!P.upload;$("fsMk").hidden=!P.mkdir;
  }
}

/* ---------- terminal ---------- */
async function pollTerm(){
  if(state&&state.me&&state.terminal&&state.terminal.allowed){
    try{const r=await api("/api/term?since="+termSince);
      if(r.lines){const out=$("out"),stick=out.scrollTop+out.clientHeight>=out.scrollHeight-30;
        r.lines.forEach(l=>{out.append(el("div",l.k==="out"?"":l.k,l.t||" "))});
        while(out.children.length>800)out.firstChild.remove();
        if(r.last<termSince)out.innerHTML="";termSince=r.last;if(stick)out.scrollTop=out.scrollHeight;
        $("termInfo").textContent=t("term_info",{q:r.busy});termLeft=r.left;termLeftAt=performance.now();
        if(r.more){setTimeout(pollTerm,150);return}}
    }catch(e){}
  }
  setTimeout(pollTerm,document.hidden?10000:tab==="term"?900:4000);
}
setInterval(()=>{const s=Math.max(0,termLeft-(performance.now()-termLeftAt)/1000);$("termCd").textContent=s>0?t("term_wait",{s:s.toFixed(1)}):t("term_ready")},200);
$("termForm").onsubmit=async e=>{
  e.preventDefault();const line=$("line").value.trim();if(!line)return;
  let r;try{r=await api("/api/term",{line})}catch(x){toast(t("r_net"),"bad");return}
  if(r.ok){$("line").value="";termLeft=state.terminal.cooldown;termLeftAt=performance.now()}
  else toast(reason(r),r.reason==="cooldown"?"warn":"bad");
};

/* ---------- archivos ---------- */
let fsData=null;
const ICON={dir:"📁",drive:"💽",image:"🖼️",video:"🎬",audio:"🎵",text:"📄",file:"📦"};
function fmtSize(n){if(n==null)return"";const u=["B","KB","MB","GB","TB"];let i=0;while(n>=1024&&i<4){n/=1024;i++}return(i?n.toFixed(1):n)+" "+u[i]}
function fmtDate(s){if(!s)return"";const d=new Date(s*1000);return d.toLocaleDateString(lang)+" "+d.toLocaleTimeString(lang,{hour:"2-digit",minute:"2-digit"})}
function rawUrl(p,dl){return "/api/fs/raw?path="+encodeURIComponent(p)+"&s="+encodeURIComponent(sid)+(dl?"&dl=1":"")}
async function fsOpen(path){
  let r;try{r=await api("/api/fs/list?path="+encodeURIComponent(path||""))}catch(e){toast(t("r_net"),"bad");return}
  if(!r.ok){toast(reason(r),"bad");return}
  fsData=r;$("fsQ").value="";renderFs();
}
function renderFs(){
  const d=fsData,cr=$("crumbs");cr.innerHTML="";
  const home=state.files&&state.files.home;
  const root=el("button",null,home?"📁 "+(home.replace(/\\+$/,"").split("\\").pop()||home):"💻 "+t("fs_root"));
  root.onclick=()=>fsOpen(home||"");cr.append(root);
  if(d.path){
    let rel=home?d.path.slice(home.length):d.path;const parts=rel.split("\\").filter(Boolean);let acc=home||"";
    parts.forEach((p,i)=>{acc=home?acc.replace(/\\$/,"")+"\\"+p:(i===0?p+"\\":acc.replace(/\\$/,"")+"\\"+p);
      const target=acc;cr.append(el("i",null,"›"));const b=el("button",null,p);b.onclick=()=>fsOpen(target);cr.append(b)});
  }
  $("fsUp").disabled=d.parent==null;
  const q=$("fsQ").value.trim().toLowerCase(),rows=$("rows");rows.innerHTML="";
  const list=d.entries.filter(e=>!q||e.name.toLowerCase().includes(q));
  $("fsCount").textContent=t("fs_items",{n:d.entries.length});
  if(!list.length)rows.append(el("p","empty",t("fs_empty")));
  list.forEach(e=>{
    const r=el("div","frow");r.tabIndex=0;r.setAttribute("role","button");
    r.append(el("span","ic",ICON[e.kind]||"📦"),el("span","nm",e.name),el("span","sz",e.dir?"":fmtSize(e.size)),el("span","dt",fmtDate(e.mtime)),rowActs(e));
    const go=()=>e.dir?fsOpen(e.path):view(e);r.onclick=go;r.onkeydown=ev=>{if(ev.key==="Enter"&&ev.target===r){ev.preventDefault();go()}};
    rows.append(r);
  });
  if(rows.querySelector(".empty"))rows.querySelector(".empty").style.padding="24px 16px";
}
function perm(n){return !!(state&&state.files&&state.files.perms&&state.files.perms[n])}
function rowActs(e){
  const a=el("span","acts");if(e.kind==="drive")return a;
  const stop=f=>ev=>{ev.stopPropagation();f()};
  if(!e.dir&&perm("download")){const d=el("a",null,"⬇");d.href=rawUrl(e.path,1);d.setAttribute("download",e.name);d.title=t("fs_download");d.onclick=ev=>ev.stopPropagation();a.append(d)}
  if(!e.dir&&perm("run")){const b=el("button",null,"▶");b.title=t("fs_run");b.onclick=stop(()=>fsRun(e));a.append(b)}
  if(perm("delete")){const b=el("button","del","🗑");b.title=t("fs_delete");b.onclick=stop(()=>fsDel(e));a.append(b)}
  return a;
}
let fsBusy=false;
async function fsAct(url,e,q,okKey){
  if(fsBusy||!confirm(t(q,{n:e.name})))return false;fsBusy=true;
  let r;try{r=await api(url,{path:e.path})}catch(x){r={reason:"net"}}finally{fsBusy=false}
  if(r.ok){toast(t(okKey,{n:e.name}),"ok");return true}
  toast(reason(r),"bad");return false;
}
async function fsRun(e){await fsAct("/api/fs/run",e,"fs_run_q","fs_ran")}
async function fsDel(e){if(await fsAct("/api/fs/delete",e,"fs_delete_q","fs_deleted")){$("viewDlg").open&&$("viewDlg").close();fsOpen(fsData.path)}}
$("fsQ").oninput=()=>fsData&&renderFs();
$("fsUp").onclick=()=>{if(fsData&&fsData.parent!=null)fsOpen(fsData.parent)};
async function view(e){
  $("vName").textContent=e.name;$("vSize").textContent=fmtSize(e.size);
  const b=$("vBody");b.innerHTML="";$("vDl").href=rawUrl(e.path,1);$("vDl").setAttribute("download",e.name);
  $("vDl").hidden=!perm("download");$("vRun").hidden=!perm("run");$("vDel").hidden=!perm("delete");
  $("vRun").onclick=()=>fsRun(e);$("vDel").onclick=()=>fsDel(e);
  if(!perm("preview"))b.append(el("div","none",t("r_perm_preview")));
  else if(e.kind==="image"){const i=el("img");i.alt=e.name;i.src=rawUrl(e.path);b.append(i)}
  else if(e.kind==="video"){const v=el("video");v.controls=true;v.src=rawUrl(e.path);v.preload="metadata";b.append(v)}
  else if(e.kind==="audio"){const a=el("audio");a.controls=true;a.src=rawUrl(e.path);b.append(a)}
  else if(e.kind==="text"){const sp=el("div","spin");b.append(sp);
    api("/api/fs/text?path="+encodeURIComponent(e.path)).then(r=>{b.innerHTML="";
      if(!r.ok){b.append(el("div","none",reason(r)));return}
      b.append(el("pre",null,r.text+(r.truncated?"\n\n"+t("fs_truncated"):"")))}).catch(()=>{b.innerHTML="";b.append(el("div","none",t("r_net")))})}
  else b.append(el("div","none",t("fs_no_preview")));
  $("viewDlg").showModal();
}
$("vX").onclick=()=>$("viewDlg").close();
$("viewDlg").addEventListener("close",()=>{$("vBody").innerHTML=""});
$("viewDlg").addEventListener("click",e=>{if(e.target===$("viewDlg"))$("viewDlg").close()});
$("fsMk").onclick=async()=>{
  const name=prompt(t("fs_mkdir_q"));if(!name)return;
  const r=await api("/api/fs/mkdir",{dir:fsData.path||"",name});
  if(r.ok){toast(t("fs_created"),"ok");fsOpen(fsData.path)}else toast(reason(r),"bad");
};
$("fsUpl").onclick=()=>$("fsFile").click();
$("fsFile").onchange=()=>{upload([...$("fsFile").files]);$("fsFile").value=""};
function upload(files){
  if(!fsData||!perm("upload"))return;
  const dir=fsData.path||"",max=state.files.max_mb*1048576;
  files.forEach(f=>{
    const row=el("div","upl"),n=el("span","n",f.name),bw=el("span","b"),bi=el("i"),p=el("span","p","0%");bw.append(bi);row.append(n,bw,p);$("uploads").append(row);
    if(f.size>max){row.classList.add("bad");p.textContent="✕";n.textContent=f.name+" · "+t("fs_too_big",{m:state.files.max_mb});setTimeout(()=>row.remove(),6000);return}
    const x=new XMLHttpRequest();
    x.open("POST","/api/fs/upload?dir="+encodeURIComponent(dir)+"&name="+encodeURIComponent(f.name));
    x.setRequestHeader("X-Session",sid);x.setRequestHeader("Content-Type","application/octet-stream");
    x.upload.onprogress=e=>{if(e.lengthComputable){const v=e.loaded/e.total*100;bi.style.width=v+"%";p.textContent=Math.floor(v)+"%"}};
    x.onload=()=>{let r={};try{r=JSON.parse(x.responseText)}catch(e){}
      if(x.status===200&&r.ok){row.classList.add("ok");bi.style.width="100%";p.textContent="✓";toast(t("fs_uploaded",{n:r.name}),"ok");if(fsData&&fsData.path===dir)fsOpen(dir)}
      else{row.classList.add("bad");p.textContent="✕";toast(reason(r.reason?r:{reason:x.status===413?"too_big":"upload_failed"}),"bad")}
      setTimeout(()=>row.remove(),5000)};
    x.onerror=()=>{row.classList.add("bad");p.textContent="✕";toast(t("r_net"),"bad");setTimeout(()=>row.remove(),5000)};
    x.send(f);
  });
}
let dragN=0;
$("fsBox").addEventListener("dragenter",e=>{if(perm("upload")&&e.dataTransfer.types.includes("Files")){e.preventDefault();dragN++;$("drop").hidden=false}});
$("fsBox").addEventListener("dragover",e=>{if(!$("drop").hidden)e.preventDefault()});
$("fsBox").addEventListener("dragleave",()=>{if(--dragN<=0){dragN=0;$("drop").hidden=true}});
$("fsBox").addEventListener("drop",e=>{e.preventDefault();dragN=0;$("drop").hidden=true;upload([...e.dataTransfer.files])});

document.addEventListener("visibilitychange",()=>{if(!document.hidden&&state){fails=0}});
applyLang(lang);poll();pollTerm();
</script>
</body>
</html>
"""
