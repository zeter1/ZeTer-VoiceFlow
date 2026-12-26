"use strict";
const $=id=>document.getElementById("vf-"+id), all=selector=>[...document.querySelectorAll(selector)];
const bridge=window.chrome.webview;
const send=(action,value,extra={})=>bridge.postMessage({action,value,...extra});
const set=(key,value)=>send("set",{[key]:value});
