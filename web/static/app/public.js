
$(document).ready(function() {
	$(".sub-menu a.sub-menu-a").click(function() {
		$(this).next(".sub").slideToggle("slow").siblings(".sub:visible").slideUp("slow");
	});
});

/**
 * HTML 转义: 用于把动态数据拼进 HTML 文本/属性时, 防止 XSS 注入
 * 例: '<td>' + htmlEncode(name) + '</td>'
 *     '<input value="' + htmlEncode(val) + '">'
 */
function htmlEncode(s) {
	if (s === null || typeof s === 'undefined') {
		return '';
	}
	return String(s).replace(/[&<>"']/g, function (c) {
		return {
			'&': '&amp;',
			'<': '&lt;',
			'>': '&gt;',
			'"': '&quot;',
			"'": '&#39;'
		}[c];
	});
}

/**
 * JS 字符串转义: 用于拼进内联事件 (onclick="fn('...')") 的 JS 字符串字面量
 * 输出统一使用 \x / \u 十六进制转义, 不残留任何 HTML 元字符, 避免二次解码
 * 例: onclick="fn(\'' + jsEncode(name) + '\')"
 */
function jsEncode(s) {
	if (s === null || typeof s === 'undefined') {
		return '';
	}
	return String(s).replace(/[\\'"<>&\r\n\u2028\u2029]/g, function (c) {
		switch (c) {
			case '\\': return '\\\\';
			case "'": return "\\'";
			case '"': return '\\"';
			case '\r': return '\\r';
			case '\n': return '\\n';
			case '<': return '\\x3c';
			case '>': return '\\x3e';
			case '&': return '\\x26';
			default: return '\\u' + ('0000' + c.charCodeAt(0).toString(16)).slice(-4);
		}
	});
}

function toSize(a) {
	var d = [" B", " KB", " MB", " GB", " TB", " PB"];
	var e = 1024;
	for(var b = 0; b < d.length; b++) {
		if(a < e) {
			return(b == 0 ? a : a.toFixed(2)) + d[b]
		}
		a /= e;
	}
}

function toSizePos(a, pos = 0) {
	var d = [" B", " KB", " MB", " GB", " TB", " PB"];
	var e = 1024;
	var r = {};
	for(var b = 0; b < d.length; b++) {
		if (pos > 0){
			if (b == pos){
				r['name'] = (b == 0 ? a : a.toFixed(2)) + d[b];
				r['pos'] = b;
				return r
			}
		} else {
			if( a < e) {
				r['name'] = (b == 0 ? a : a.toFixed(2)) + d[b];
				r['pos'] = b;
				return r
			}
		}
		a /= e;
	}
}

function toSizeMB(a) {
	var d = [" KB", " MB"];
	var e = 1024;
	var i = 0;
	for(var b = 0; b < d.length; b++) {
		a /= e;
		i = b;
	}
	return a.toFixed(2) + d[i]
}

function toTrim(x) {
    return x.replace(/^\s+|\s+$/gm,'');
}

function inArray(f, arr){
	for (var i = 0; i < arr.length; i++) {
		if (f == arr[i]) {
			return true;
		}
	}
	return false;
}

// "2026-11-13 20:56:16" 转时间戳(秒),换成 / 分隔以兼容 Safari
var parseTimeToSec = function(t){
    if (!t){
        return null;
    }
    var ms = Date.parse(String(t).replace(/-/g, '/'));
    return isNaN(ms) ? null : ms / 1000;
};

// 秒数转可读时长
var formatSecond = function(s){
    if (s === null || !isFinite(s)){
        return '--';
    }
    if (s <= 0){
        return '已同步';
    }
    s = Math.round(s);
    var d = Math.floor(s / 86400);
    var h = Math.floor(s % 86400 / 3600);
    var m = Math.floor(s % 3600 / 60);
    if (d > 0){
        return d + '天' + h + '小时';
    }
    if (h > 0){
        return h + '小时' + m + '分';
    }
    if (m > 0){
        return m + '分' + (s % 60) + '秒';
    }
    return s + '秒';
};

//表格头固定
function tableFixed(name) {
    var tableName = document.querySelector('#' + name);
    tableName.addEventListener('scroll', scrollHandle);
}

function escapeHTML(a){
    a = "" + a;
    return a.replace(/&/g, "&amp;").replace(/</g, "&lt;").
    replace(/>/g, "&gt;").replace(/"/g, '&quot;').
    replace(/'/g,"‘").replace(/\(/g,"&#40;").replace(/\&#60;/g,"&lt;").
    replace(/\&#62;/g,"&gt;").replace(/`/g,"&#96;").replace(/=/g,"＝");
}

function scrollHandle(e) {
    var scrollTop = this.scrollTop;
    //this.querySelector('thead').style.transform = 'translateY(' + scrollTop + 'px)';
    $(this).find("thead").css({ "transform": "translateY(" + scrollTop + "px)", "position": "relative", "z-index": "1" });
}


//转换单们到MB
function toSizeM(byteLen) {
    var a = parseInt(byteLen) / 1024 / 1024;
    return a || 0;
}

//字节单位转换MB
function toSizeG(bytes){
	var c = 1024 * 1024;
	var b = 0;
	if(bytes > 0){
		var b = (bytes/c).toFixed(2);
	}
	return b;
}

//to unixtime
function toUnixTime(txt){
        var unix = new Date(Date.parse(txt.replace(/-/g,'/'))).getTime();
        return unix/1000;
    }

function randomStrPwd(b) {
	b = b || 32;
	// &!@%
	var c = "AaBbCcDdEeFfGHhiJjKkLMmNnPpRSrTsWtXwYxZyz2345678";
	var a = c.length;
	var d = "";
	for(i = 0; i < b; i++) {
		d += c.charAt(Math.floor(Math.random() * a))
	}
	return d
}

function getRandomString(len) {
	len = len || 32;
	var chars = 'ABCDEFGHJKMNPQRSTWXYZabcdefhijkmnprstwxyz2345678'; // 默认去掉了容易混淆的字符oOLl,9gq,Vv,Uu,I1  
	var maxPos = chars.length;
	var pwd = '';
	for (i = 0; i < len; i++) {
		pwd += chars.charAt(Math.floor(Math.random() * maxPos));
	}
	return pwd;
}

//验证IP地址
function isValidIP(ip) {
    var reg = /^(\d{1,2}|1\d\d|2[0-4]\d|25[0-5])\.(\d{1,2}|1\d\d|2[0-4]\d|25[0-5])\.(\d{1,2}|1\d\d|2[0-4]\d|25[0-5])\.(\d{1,2}|1\d\d|2[0-4]\d|25[0-5])$/
    return reg.test(ip);
}

function isContains(str, substr) {
    return str.indexOf(substr) >= 0;
}


function filterPath(path){
	var path_arr = path.split('/');
	var path_new = [];
	for (var i = 0; i < path_arr.length; i++) {
		if (path_arr[i]!=''){
			path_new.push(path_arr[i]);
		}
	}
	var rdata = "/"+path_new.join('/');
	return rdata;
}

function msgTpl(msg, args){
	if (typeof args == 'string'){
		return msg.replace('{1}', args);
	} else if (typeof args == 'object'){
		for (var i = 0; i < args.length; i++) {
			rep = '{' + (i + 1) + '}';
			msg = msg.replace(rep, args[i]);
		}	
	}
	return msg;
}

function refresh() {
	window.location.reload()
}

function windowOpen(url){
	window.open((window.MW_BASE || '') + url );
}

function windowDownload(fileName){
	windowOpen('/files/download?filename='+encodeURIComponent(fileName));
}


function mwsPost(path, args, callback){
	$.post(path, args, function(rdata){
		if(typeof(callback) == 'function'){
			callback(rdata);
		}
	},'json');
}

function syncPost(path, args){
	var retData;
	 $.ajax({
		type : 'post',
		url : path,  
		data : args,  
		async : false,  
		dataType:'json',
		success : function(data){  
        	retData = data;
		} 
    });
	return retData;
}

function repeatPwd(a) {
	$("#MyPassword").val(randomStrPwd(a))
}

$(".menu-icon").click(function() {
	$(".sidebar-scroll").toggleClass("sidebar-close");
	$(".main-content").toggleClass("main-content-open");
	if($(".sidebar-close")) {
		$(".sub-menu").find(".sub").css("display", "none");
	}
});

var Upload, percentage;
Date.prototype.format = function(b) {
	var c = {
		"M+": this.getMonth() + 1,
		"d+": this.getDate(),
		"h+": this.getHours(),
		"m+": this.getMinutes(),
		"s+": this.getSeconds(),
		"q+": Math.floor((this.getMonth() + 3) / 3),
		S: this.getMilliseconds()
	};
	if(/(y+)/.test(b)) {
		b = b.replace(RegExp.$1, (this.getFullYear() + "").substr(4 - RegExp.$1.length))
	}
	for(var a in c) {
		if(new RegExp("(" + a + ")").test(b)) {
			b = b.replace(RegExp.$1, RegExp.$1.length == 1 ? c[a] : ("00" + c[a]).substr(("" + c[a]).length))
		}
	}
	return b
};

function getLocalTime(a) {
	a = a.toString();
	if(a.length > 10) {
		a = a.substring(0, 10)
	}
	return new Date(parseInt(a) * 1000).format("yyyy/MM/dd hh:mm:ss")
}

function getFormatTime(tm, format) {
	if (format == undefined) format = "yyyy/MM/dd hh:mm:ss";
	tm = tm.toString();
	if (tm.length > 10) {
	  tm = tm.substring(0, 10);
	}
	var data = new Date(parseInt(tm) * 1000);
	var o = {
	  "M+": data.getMonth() + 1, //month
	  "d+": data.getDate(), //day
	  "h+": data.getHours(), //hour
	  "m+": data.getMinutes(), //minute
	  "s+": data.getSeconds(), //second
	  "q+": Math.floor((data.getMonth() + 3) / 3), //quarter
	  "S": data.getMilliseconds() //millisecond
	}
	if (/(y+)/.test(format)) format = format.replace(RegExp.$1,
	    (data.getFullYear() + "").substr(4 - RegExp.$1.length));
	for (var k in o)
	  if (new RegExp("(" + k + ")").test(format))
	    format = format.replace(RegExp.$1,RegExp.$1.length == 1 ? o[k] : ("00" + o[k]).substr(("" + o[k]).length));
	return format;
}

// 格式化时间戳为 YYYY-MM-DD HH:ii:ss
function formatTimestamp(timestamp) {
    if (!timestamp || timestamp === '') return '';
    var date = new Date(timestamp * 1000); // 假设是秒级时间戳
    var year = date.getFullYear();
    var month = String(date.getMonth() + 1).padStart(2, '0');
    var day = String(date.getDate()).padStart(2, '0');
    var hours = String(date.getHours()).padStart(2, '0');
    var minutes = String(date.getMinutes()).padStart(2, '0');
    var seconds = String(date.getSeconds()).padStart(2, '0');
    return year + '-' + month + '-' + day + ' ' + hours + ':' + minutes + ':' + seconds;
}

function changePathCallback(default_dir, callback) {
	var c = layer.open({
		type: 1,
		area: "650px",
		title: '选择目录',
		closeBtn: 1,
		shift: 5,
		shadeClose: false,
		content: "<div class='changepath'>\
			<div class='path-top'>\
				<button type='button' class='btn btn-default btn-sm' onclick='backFile()'>\
					<span class='glyphicon glyphicon-share-alt'></span>返回\
				</button>\
				<div class='place' id='PathPlace'>当前路径：<span></span></div>\
			</div>\
			<div class='path-con'>\
				<div class='path-con-left'>\
					<dl><dt id='changecomlist' onclick='backMyComputer()'>计算机</dt></dl>\
				</div>\
				<div class='path-con-right'>\
					<ul class='default' id='computerDefautl'></ul>\
					<div class='file-list divtable'>\
						<table class='table table-hover' style='border:0 none'>\
							<thead>\
								<tr class='file-list-head'>\
									<th width='40%'>文件名</th>\
									<th width='20%'>修改时间</th>\
									<th width='10%'>权限</th>\
									<th width='10%'>所有者</th>\
									<th width='10%'></th>\
								</tr>\
							</thead>\
							<tbody id='tbody' class='list-list'></tbody>\
						</table>\
					</div>\
				</div>\
			</div>\
		</div>\
		<div class='getfile-btn' style='margin-top:0'>\
			<button type='button' class='btn btn-default btn-sm pull-left' onclick='createFolder()'>新建文件夹</button>\
			<button type='button' class='btn btn-danger btn-sm mr5 btn-close'>关闭</button>\
			<button type='button' class='btn btn-success btn-sm btn-choose'>选择</button>\
		</div>",
		success:function(layero,layer_index){
			$('.btn-close').click(function(){
				layer.close(layer_index);
			});

			$('.btn-choose').click(function(){
				var a = $("#PathPlace").find("span").text();
				a = a.replace(new RegExp(/(\\)/g), "/");
				a_len = a.length;
				if (a[a_len-1] == '/'){
					a = a.substr(0,a_len-1);
				}
				callback(a);
				layer.close(layer_index);
			});
		}
	});
	getDiskList(default_dir);
	activeDisk();
}

function changePath(d) {
	setCookie('SetId', d);
	setCookie('SetName', '');
	var c = layer.open({
		type: 1,
		area: "650px",
		title: '选择目录',
		closeBtn: 1,
		shift: 5,
		shadeClose: false,
		content: "<div class='changepath'>\
			<div class='path-top'>\
				<button type='button' class='btn btn-default btn-sm' onclick='backFile()'><span class='glyphicon glyphicon-share-alt'></span>返回</button>\
				<div class='place' id='PathPlace'>当前路径：<span></span></div>\
			</div>\
			<div class='path-con'>\
				<div class='path-con-left'><dl><dt id='changecomlist' onclick='backMyComputer()'>计算机</dt></dl></div>\
				<div class='path-con-right'>\
					<ul class='default' id='computerDefautl'></ul>\
					<div class='file-list divtable'>\
						<table class='table table-hover' style='border:0 none'>\
							<thead>\
								<tr class='file-list-head'>\
									<th width='40%'>文件名</th>\
									<th width='20%'>修改时间</th>\
									<th width='10%'>权限</th>\
									<th width='10%'>所有者</th>\
									<th width='10%'></th>\
								</tr>\
							</thead>\
							<tbody id='tbody' class='list-list'></tbody>\
						</table>\
					</div>\
				</div>\
			</div>\
		</div>\
		<div class='getfile-btn' style='margin-top:0'>\
			<button type='button' class='btn btn-default btn-sm pull-left' onclick='createFolder()'>新建文件夹</button>\
			<button type='button' class='btn btn-danger btn-sm mr5' onclick=\"layer.close(getCookie('changePath'))\">关闭</button>\
			<button type='button' class='btn btn-success btn-sm' onclick='getfilePath()'>选择</button>\
		</div>"
	});
	setCookie("changePath", c);
	var b = $("#" + d).val();
	tmp = b.split(".");
	if(tmp[tmp.length - 1] == "gz") {
		tmp = b.split("/");
		b = "";
		for(var a = 0; a < tmp.length - 1; a++) {
			b += "/" + tmp[a]
		}
		setCookie("SetName", tmp[tmp.length - 1])
	}
	b = b.replace(/\/\//g, "/");
	getDiskList(b);
	activeDisk();
}

function getDiskList(b) {
	var d = "";
	var a = "";
	var c = "path=" + b + "&disk=True&row=1000";
	$.post("/files/get_dir", c, function(h) {
		// console.log(h);
		// if(h.dir != undefined) {
		// 	for(var f = 0; f < h.dir.length; f++) {
		// 		a += "<dd onclick=\"getDiskList('" + h.dir[f].path + "')\"><span class='glyphicon glyphicon-hdd'></span>&nbsp;" + h.dir[f].path + "</dd>";
		// 	}
		// 	$("#changecomlist").html(a);
		// }
		for(var f = 0; f < h.dir.length; f++) {
			var g = h.dir[f].split(";");
			var e = g[0];
		
			if(isChineseChar(e)) {
				if(e.length > 10) {
					e = e.substring(0, 10) + "...";
				}
			} else{
				if(e.length > 20) {
					e = e.substring(0, 20) + "...";
				}
			}

			d += "<tr>\
				<td onclick=\"getDiskList('" + jsEncode(h.path + "/" + g[0]) + "')\" title='" + htmlEncode(g[0]) + "'>\
					<span class='glyphicon glyphicon-folder-open'></span>" + htmlEncode(e) + "</td><td>" + getLocalTime(g[2]) + "</td>\
				<td>" + htmlEncode(g[3]) + "</td>\
				<td>" + htmlEncode(g[4]) + "</td>\
				<td><span class='delfile-btn' onclick=\"newDelFile('" + jsEncode(h.path + "/" + g[0]) + "')\">X</span></td>\
			</tr>";
		}
		if(h.files != null && h.files != "") {
			for(var f = 0; f < h.files.length; f++) {
				var g = h.files[f].split(";");
				var e = g[0];
				if(isChineseChar(e)) {
					if(e.length > 10) {
						e = e.substring(0, 10) + "..."
					}
				} else{
					if(e.length > 20) {
						e = e.substring(0, 20) + "..."
					}
				}

				d += "<tr>\
					<td title='" + htmlEncode(g[0]) + "'><span class='glyphicon glyphicon-file'></span>" + htmlEncode(e) + "</td>\
					<td>" + getLocalTime(g[2]) + "</td>\
					<td>" + htmlEncode(g[3]) + "</td>\
					<td>" + htmlEncode(g[4]) + "</td>\
					<td></td>\
				</tr>";
			}
		}
		$(".default").hide();
		$(".file-list").show();
		$("#tbody").html(d);
		if(h.path.substr(h.path.length - 1, 1) != "/") {
			h.path += "/";
		}
		$("#PathPlace").find("span").html(htmlEncode(h.path));
		activeDisk();
		return;
	},'json');
}

function createFolder() {
	var a = "<tr>\
		<td colspan='2'><span class='glyphicon glyphicon-folder-open'></span><input id='newFolderName' class='newFolderName' type='text' value=''></td>\
		<td colspan='3'><button id='nameOk' type='button' class='btn btn-success btn-sm'>确定</button>\
			&nbsp;&nbsp;<button id='nameNOk' type='button' class='btn btn-default btn-sm'>取消</button></td>\
		</tr>";
	if($("#tbody tr").length == 0) {
		$("#tbody").append(a)
	} else {
		$("#tbody tr:first-child").before(a)
	}
	$(".newFolderName").focus();
	$("#nameOk").click(function() {
		var c = $("#newFolderName").val();
		var b = $("#PathPlace").find("span").text();
		newTxt = b.replace(new RegExp(/(\/\/)/g), "/") + c;
		var d = "path=" + newTxt;
		$.post("/files/create_dir", d, function(e) {
			if(e.status == true) {
				layer.msg(e.msg, {
					icon: 1
				})
			} else {
				layer.msg(e.msg, {
					icon: 2
				})
			}
			getDiskList(b);
		},'json');
	});
	$("#nameNOk").click(function() {
		$(this).parents("tr").remove()
	})
}

function newDelFile(c) {
	var a = $("#PathPlace").find("span").text();
	newTxt = c.replace(new RegExp(/(\/\/)/g), "/");
	var b = "path=" + newTxt + "&empty=True";
	$.post("/files/delete_dir", b, function(d) {
		if(d.status == true) {
			layer.msg(d.msg, {
				icon: 1
			})
		} else {
			layer.msg(d.msg, {
				icon: 2
			})
		}
		getDiskList(a);
	},'json');
}

function activeDisk() {
	var a = $("#PathPlace").find("span").text().substring(0, 1);
	switch(a) {
		case "C":
			$(".path-con-left dd:nth-of-type(1)").css("background", "#eee").siblings().removeAttr("style");
			break;
		case "D":
			$(".path-con-left dd:nth-of-type(2)").css("background", "#eee").siblings().removeAttr("style");
			break;
		case "E":
			$(".path-con-left dd:nth-of-type(3)").css("background", "#eee").siblings().removeAttr("style");
			break;
		case "F":
			$(".path-con-left dd:nth-of-type(4)").css("background", "#eee").siblings().removeAttr("style");
			break;
		case "G":
			$(".path-con-left dd:nth-of-type(5)").css("background", "#eee").siblings().removeAttr("style");
			break;
		case "H":
			$(".path-con-left dd:nth-of-type(6)").css("background", "#eee").siblings().removeAttr("style");
			break;
		default:
			$(".path-con-left dd").removeAttr("style")
	}
}

function backMyComputer() {
	// $(".default").show();
	// $(".file-list").hide();
	// $("#PathPlace").find("span").html("");
	// activeDisk();
	return;
}

function backFile() {
	var c = $("#PathPlace").find("span").text();
	if(c.substr(c.length - 1, 1) == "/") {
		c = c.substr(0, c.length - 1)
	}
	var d = c.split("/");
	var a = "";
	if(d.length > 1) {
		var e = d.length - 1;
		for(var b = 0; b < e; b++) {
			a += d[b] + "/"
		}
		getDiskList(a.replace("//", "/"))
	} else {
		a = d[0]
	}
	if(d.length == 1) {}
}

function getfilePath() {
	var a = $("#PathPlace").find("span").text();
	a = a.replace(new RegExp(/(\\)/g), "/");
	a_len = a.length;
	if (a[a_len-1] == '/'){
		a = a.substr(0,a_len-1);
	}

	$("#" + getCookie("SetId")).val(a + getCookie("SetName"));
	layer.close(getCookie("changePath"));
	return a;
}

function setCookie(a, c) {
	var b = 30;
	var d = new Date();
	d.setTime(d.getTime() + b * 24 * 60 * 60 * 1000);
	document.cookie = a + "=" + escape(c) + ";path=/;expires=" + d.toGMTString();
}

function getCookie(b) {
	var a, c = new RegExp("(^| )" + b + "=([^;]*)(;|$)");
	if(a = document.cookie.match(c)) {
		return unescape(a[2])
	} else {
		return null
	}
}

function autoHeight() {
	var a = $("body").height() - 40;
	$(".main-content").css("min-height", a);
}

/**
 * 统一消息提示(默认转义)
 * 后端消息里可能包含用户可控内容(如任务名/库名), layui 会按 HTML 渲染,
 * 因此这里默认做 HTML 转义, 仅保留 <br> 换行, 防止存储型 XSS。
 * 确实需要渲染可信 HTML 的调用方, 使用 showMsgHtml() 或传 allowHtml=true。
 */
function showMsg(msg, callback ,icon, time, allowHtml){

	if (typeof time == 'undefined'){
		time = 2000;
	}

	if (typeof icon == 'undefined' || icon === null){
		icon = {};
	}

	// 统一由 layer.msg 的全局拦截做安全处理(见文件末尾 sanitizeMsgHtml),
	// 这里仅传递是否允许渲染可信 HTML 的开关
	if (allowHtml){
		icon = $.extend({}, icon, { allowHtml: true });
	}

	var loadT = layer.msg(msg, icon);
	setTimeout(function() {
		layer.close(loadT);
		if (typeof callback == 'function'){
			callback();
		}
	}, time);
}

// 允许渲染后端可信 HTML 的提示(仅用于确定来源安全的场景)
function showMsgHtml(msg, callback, icon, time){
	showMsg(msg, callback, icon, time, true);
}

function openPath(a) {
	setCookie("open_dir_path", a);
	window.location.href = (window.MW_BASE || "") + "/files/index";
}

function onlineEditFile(k, f, callback) {
	if(k != 0) {
		var l = $("#PathPlace input").val();
		var h = encodeURIComponent($("#textBody").val());
		var a = $("select[name=encoding]").val();
		var loadT = layer.msg('正在保存,请稍候...', {icon: 16,time: 0});
		$.post("/files/save_body", "data=" + h + "&path=" + encodeURIComponent(f) + "&encoding=" + a, function(data) {
			if(k == 1) {
				layer.close(loadT);
			}
			layer.msg(data.msg, {icon: data.status ? 1 : 2});
			if (data.status && typeof(callback) == 'function'){
				callback(k, f);
			}
		},'json');
		return
	}
	
	var g = f.split(".");
	var b = g[g.length - 1];
	var d;
	switch(b) {
		case "html":
			var j = {
				name: "htmlmixed",
				scriptTypes: [{
					matches: /\/x-handlebars-template|\/x-mustache/i,
					mode: null
				}, {
					matches: /(text|application)\/(x-)?vb(a|script)/i,
					mode: "vbscript"
				}]
			};
			d = j;
			break;
		case "htm":
			var j = {
				name: "htmlmixed",
				scriptTypes: [{
					matches: /\/x-handlebars-template|\/x-mustache/i,
					mode: null
				}, {
					matches: /(text|application)\/(x-)?vb(a|script)/i,
					mode: "vbscript"
				}]
			};
			d = j;
			break;
		case "js":
			d = "text/javascript";
			break;
		case "json":
			d = "application/ld+json";
			break;
		case "css":
			d = "text/css";
			break;
		case "php":
			d = "application/x-httpd-php";
			break;
		case "tpl":
			d = "application/x-httpd-php";
			break;
		case "xml":
			d = "application/xml";
			break;
		case "sql":
			d = "text/x-sql";
			break;
		case "conf":
			d = "text/x-nginx-conf";
			break;
		default:
			var j = {
				name: "htmlmixed",
				scriptTypes: [
					{matches: /\/x-handlebars-template|\/x-mustache/i,mode: null}, 
					{matches: /(text|application)\/(x-)?vb(a|script)/i,mode: "vbscript"}
				]
			};
			d = j;
	}

	

	var codding = ["utf-8", "GBK", "GB2312", "BIG5"];
	var code_mirror = null;
	var code_timer = null;

	function getBody(callback){
		$.post("/files/get_body", "path=" + encodeURIComponent(f), function(rdata) {
			if (typeof(callback) == 'function'){
				callback(rdata);
			}
		},'json');
	}

	
	function renderBody(callback){
		getBody(function(rdata){
			if(rdata.status === false){
				layer.close(r);
				layer.msg(rdata.msg,{icon:5});
				return;
			}

			if (typeof(callback) == 'function'){
				callback(rdata);
			}
			
			var coding_html = "";
			for(var p = 0; p < codding.length; p++) {
				var coding_selected = rdata.data.encoding == codding[p] ? "selected" : "";
				coding_html += '<option value="' + codding[p] + '" ' + coding_selected + ">" + codding[p] + "</option>";
			}

			$("select[name=encoding]").html(coding_html);
		});
	}

	var r = layer.open({
		type: 1,
		shift: 5,
		closeBtn: 1,
		area: ["90%", "90%"],
		btn:['保存', '关闭', '刷新', '开启自动刷新', '关闭自动刷新'],
		title: "在线编辑[" + f + "]",
		shade: 0.0000001,
		content: '<form class="bt-form pd20">\
			<div class="line">\
				<p style="color:red;margin-bottom:10px">提示：Ctrl+F 搜索关键字，Ctrl+G 查找下一个，Ctrl+S 保存，Ctrl+Shift+R 查找替换!\
					<select class="bt-input-text" name="encoding" style="width: 74px;position: absolute;top: 31px;right: 19px;height: 22px;z-index: 9999;border-radius: 0;"><option value="utf-8" selected>utf-8</option></select>\
				</p>\
				<textarea class="mCustomScrollbar bt-input-text" id="textBody" style="width:100%;margin:0 auto;line-height: 1.8;position: relative;top: 10px;" value=""/>\
			</div>\
		</form>',
		success:function(layero){
			$(layero).hide();
			var layer_id = $(layero).attr('id').replace("layui-layer","");
			var loading = layer.msg('正在读取文件,请稍候...', {icon: 16,time: 0});
			renderBody(function(rdata){
				$('#layui-layer-shade'+layer_id).css('opacity',0.3);
				$(layero).show();
				layer.close(loading);
				

				$("#textBody").text(rdata.data.data);
				var q = $(window).height() * 0.9;
				$("#textBody").height(q - 160);

				code_mirror = CodeMirror.fromTextArea(document.getElementById("textBody"), {
					extraKeys: {
						"Ctrl-F": "findPersistent",
						"Ctrl-H": "replaceAll",
						"Ctrl-S": function() {
							$("#textBody").text(code_mirror.getValue());
							onlineEditFile(2, f, callback);
						},
						"Cmd-S":function() {
							$("#textBody").text(code_mirror.getValue());
							onlineEditFile(2, f, callback);
						},
					},
					mode: d,
					lineNumbers: true,
					matchBrackets: true,
					matchtags: true,
					autoMatchParens: true
				});
				code_mirror.focus();
				code_mirror.setSize("auto", q - 150);

				$(window).resize(function(){
	                var q = $(window).height() * 0.9;
	                code_mirror.setSize("auto", q - 150);
	            });
			});
		},
		end:function(){
			clearInterval(code_timer);
		},
		yes:function(){
			$("#textBody").text(code_mirror.getValue());
			onlineEditFile(1, f, callback);
		},
		btn3:function(){
			var loading_refresh = layer.msg('正在刷新中,请稍候...', {icon: 16,time: 0});
			renderBody(function(rdata){
				layer.close(loading_refresh);
				code_mirror.setValue(rdata.data.data);
			});
			return false;
		},
		btn4:function(){
			code_timer = setInterval(function(){
				renderBody(function(rdata){
					code_mirror.setValue(rdata.data.data);
					var scrollInfo = code_mirror.getScrollInfo();
					code_mirror.scrollTo(null, scrollInfo.height);
				});
			},5000);
			layer.msg('开启自动刷新成功', {icon: 1,time: 1000});
			return false;
		},
		btn5:function(){
			clearInterval(code_timer);
			layer.msg('关闭自动刷新成功', {icon: 1,time: 1000});
			return false;
		}
	});
	
}

function divcenter() {
	$(".layui-layer").css("position", "absolute");
	var c = $(window).width();
	var b = $(".layui-layer").outerWidth();
	var g = $(window).height();
	var f = $(".layui-layer").outerHeight();
	var a = (c - b) / 2;
	var e = (g - f) / 2 > 0 ? (g - f) / 2 : 10;
	var d = $(".layui-layer").offset().left - $(".layui-layer").position().left;
	var h = $(".layui-layer").offset().top - $(".layui-layer").position().top;
	a = a + $(window).scrollLeft() - d;
	e = e + $(window).scrollTop() - h;
	$(".layui-layer").css("left", a + "px");
	$(".layui-layer").css("top", e + "px")
}

function copyText(value) {
	var clipboard = new ClipboardJS('#mw_copys');
    clipboard.on('success', function (e) {
        layer.msg('复制成功',{icon:1,time:2000});
    });

    clipboard.on('error', function (e) {
        layer.msg('复制失败，浏览器不兼容!',{icon:2,time:2000});
    });
    $("#mw_copys").attr('data-clipboard-text',value);
    $("#mw_copys").click();
}

function copyPass(value){
	if (value == ''){
		layer.msg('空,不能复制',{icon:2,time:2000});
		return;
	}
	copyText(value);
}

function isChineseChar(b) {
	var a = /[\u4E00-\u9FA5\uF900-\uFA2D]/;
	return a.test(b)
}

function safeMessage(j, h, g, f) {
	if(f == undefined) {
		f = ""
	}
	var d = Math.round(Math.random() * 9 + 1);
	var c = Math.round(Math.random() * 9 + 1);
	var e = "";
	e = d + c;
	sumtext = d + " + " + c;
	setCookie("vcodesum", e);
	var mess = layer.open({
		type: 1,
		title: j,
		area: "350px",
		closeBtn: 1,
		shadeClose: true,
		content: "<div class='bt-form webDelete pd20 pb70'>\
			<p>" + h + "</p>" + f + "<div class='vcode'>"+lan.bt.cal_msg+"<span class='text'>" + sumtext + "</span>=<input type='number' id='vcodeResult' value=''></div>\
			<div class='bt-form-submit-btn'>\
				<button type='button' class='btn btn-danger btn-sm bt-cancel'>"+lan.public.cancel+"</button>\
				<button type='button' id='toSubmit' class='btn btn-success btn-sm' >"+lan.public.ok+"</button></div>\
			</div>"
	});
	$("#vcodeResult").focus().keyup(function(a) {
		if(a.keyCode == 13) {
			$("#toSubmit").click()
		}
	});
	$(".bt-cancel").click(function(){
		layer.close(mess);
	});
	$("#toSubmit").click(function() {
		var a = $("#vcodeResult").val().replace(/ /g, "");
		if(a == undefined || a == "") {
			layer.msg('请正确输入计算结果!');
			return
		}
		if(a != getCookie("vcodesum")) {
			layer.msg('请正确输入计算结果!');
			return
		}
		layer.close(mess);
		g();
	})
}
//isAction();

function isAction() {
	hrefs = window.location.href.split("/");
	name = hrefs[hrefs.length - 1];
	if(!name) {
		$("#memuA").addClass("current");
		return
	}
	$("#memuA" + name).addClass("current")
}

var W_window = $(window).width();
if(W_window <= 980) {
	$(window).scroll(function() {
		var a = $(window).scrollTop();
		$(".sidebar-scroll").css({
			position: "absolute",
			top: a
		})
	})
} else {
	$(".sidebar-scroll").css({
		position: "fixed",
		top: "0"
	})
}
$(function() {
	$(".fb-ico").hover(function() {
		$(".fb-text").css({
			left: "36px",
			top: 0,
			width: "80px"
		})
	}, function() {
		$(".fb-text").css({
			left: 0,
			width: "36px"
		})
	}).click(function() {
		$(".fb-text").css({
			left: 0,
			width: "36px"
		});
		$(".zun-feedback-suggestion").show()
	});
	$(".fb-close").click(function() {
		$(".zun-feedback-suggestion").hide()
	});
	$(".fb-attitudes li").click(function() {
		$(this).addClass("fb-selected").siblings().removeClass("fb-selected")
	})
});

$("#signout").click(function() {
	layer.confirm('您真的要退出面板吗?', {icon:3,closeBtn: 1}, function() {
		window.location.href = (window.MW_BASE || "") + "/login?signout=True"
	});
	return false
});


var openWindow = null;
var downLoad = null;
var speed = null;

function task() {
	messageBox();
}

function removeTask(b) {
	var a = layer.msg('正在删除,请稍候...', {
		icon: 16,
		time: 0,
		shade: [0.3, "#000"]
	});
	$.post("/task/remove_task", "id=" + b, function(c) {
		layer.close(a);
		layer.msg(c.msg, {
			icon: c.status ? 1 : 5
		});
	},'json').error(function(){
		layer.msg(lan.bt.task_close,{icon:1});
	});
}

//获取任务总数
function getTaskCount() {
	$.get("/task/count", '', function(data) {
		$(".task").text(data.data);
	},'json');
}
// getTaskCount();
// 用 setTimeout 链 + 完成回调替代 setInterval, 防止请求堆积; 页面隐藏时跳过
(function taskCountPoll(){
	if (!document.hidden) {
		$.get("/task/count", '', function(data) {
			$(".task").text(data.data);
		},'json').always(function(){
			setTimeout(taskCountPoll, 15000);
		});
	} else {
		setTimeout(taskCountPoll, 15000);
	}
})();

function setSelectChecked(c, d) {
	var a = document.getElementById(c);
	for(var b = 0; b < a.options.length; b++) {
		if(a.options[b].innerHTML == d) {
			a.options[b].selected = true;
			break
		}
	}
}

function jump() {
	layer.closeAll();
	window.location.href = (window.MW_BASE || "") + "/soft";
}

function installTips() {
	$(".fangshi label").mouseover(function() {
		var a = $(this).attr("data-title");
		layer.tips(a, this, {tips: [1, "#787878"],time: 0});
	}).mouseout(function() {
		$(".layui-layer-tips").remove()
	})
}


// function fly(a) {
// 	var b = $("#task").offset();
// 	$("." + a).click(function(d) {
// 		var e = $(this);
// 		var c = $('<span class="yuandian"></span>');
// 		c.fly({
// 			start: {
// 				left: d.pageX,
// 				top: d.pageY
// 			},
// 			end: {
// 				left: b.left + 10,
// 				top: b.top + 10,
// 				width: 0,
// 				height: 0
// 			},
// 			onEnd: function() {
// 				layer.closeAll();
// 				layer.msg(lan.bt.task_add, {icon: 1});
// 				getTaskCount();
// 			}
// 		});
// 	});
// };

function flySlow(a) {
	// fly 插件使用 position:fixed，必须用视口坐标(getBoundingClientRect)，
	// 不能用文档坐标(offset)，否则页面滚动或窗口 resize 后位置会偏移
	var taskRect = $("#task")[0].getBoundingClientRect();
	var d = $("." + a)[0].getBoundingClientRect();
	var c = $('<span class="yuandian"></span>');
	c.fly({
		start: {
			left: d.left,
			top: d.top,
		},
		end: {
			left: taskRect.left + 10,
			top: taskRect.top + 10,
			width: 0,
			height: 0
		},
		speed: 0.65,
		onEnd: function() {
			layer.closeAll();
			layer.msg(lan.bt.task_add, {icon: 1});
			getTaskCount();
			$('.yuandian').remove();
		}
	});
	
};

function readerTableChecked(){
    $('thead').find('input').unbind('click').bind('click',function(){
        $('tbody').find('tr').each(function(i,obj){
        	var fin = $(this).find('td')[0];
        	checked = $(fin).find('input').prop('checked');
        	$(fin).find('input').prop('checked',!checked);
        });
    });    
}

//检查选中项
function checkSelect(){
	setTimeout(function(){
		var num = $('tbody').find('input[type="checkbox"]:checked').length;
        if (num == 1) {
            $('button[batch="true"]').hide();
            $('button[batch="false"]').show();
        }else if (num>1){
            $('button[batch="true"]').show();
            $('button[batch="false"]').show();
		}else{
            $('button[batch="true"]').hide();
            $('button[batch="false"]').hide();
		}
	},5);
}

//处理排序
function listOrder(skey,type,obj){
	or = getCookie('order');
	orderType = 'desc';
	if(or){
		if(or.split(' ')[1] == 'desc'){
			orderType = 'asc';
		} else if(or.split(' ')[1] == 'asc'){
			orderType = 'none';
		}
	}
	setCookie('order',skey + ' ' + orderType);
	getWeb(1);
	$(obj).find(".glyphicon-triangle-bottom").remove();
	$(obj).find(".glyphicon-triangle-top").remove();
	$(obj).find(".glyphicon-stop").remove();
	if(orderType == 'none'){
		$(obj).append("<span class='glyphicon glyphicon glyphicon-stop' style='margin-left:5px;color:#bbb'></span>");
	} else if(orderType == 'asc') {
		$(obj).append("<span class='glyphicon glyphicon-triangle-bottom' style='margin-left:5px;color:#bbb'></span>");
	} else {
		$(obj).append("<span class='glyphicon glyphicon-triangle-top' style='margin-left:5px;color:#bbb'></span>");
	}
}


//获取关联列表
function getPanelList(){
	var con ='';
	$.post("/setting/get_panel_list",function(rdata){
		if (!rdata.status){
			return;
		}

		var rdata = rdata.data;

		for(var i=0; i<rdata.length; i++){
			con +='<h3 class="mypcip mypcipnew" style="opacity:.6;cursor: pointer;" data-id="'+htmlEncode(rdata[i].id)+'" data-url="'+htmlEncode(rdata[i].url)+'">\
				<span class="f14 cw">'+htmlEncode(rdata[i].title)+'</span>\
				<em class="btedit" onclick="bindPanel(0,\'c\',\''+jsEncode(rdata[i].title)+'\',\''+jsEncode(rdata[i].id)+'\',\''+jsEncode(rdata[i].url)+'\',\''+jsEncode(rdata[i].username)+'\',\''+jsEncode(rdata[i].password)+'\')"></em>\
				</h3>';
		}

		$("#newbtpc").html(con);
		$(".mypcipnew").hover(function(){
			$(this).css("opacity","1");
		},function(){
			$(this).css("opacity",".6");
		}).click(function(){
			// 通过登录密钥向目标面板换取一次性票据后跳转,
			// 密码/密钥不会出现在浏览器 URL 中
			var pid = $(this).attr("data-id");
			var murl = $(this).attr("data-url");
			$.post("/setting/panel_quick_login", "id=" + encodeURIComponent(pid), function(rdata) {
				if (rdata.status && rdata.data && rdata.data.url) {
					window.open(rdata.data.url);
					return;
				}
				layer.msg(rdata.msg || '快捷登录失败', {icon: 2});
				if (murl) {
					window.open(murl);
				}
			}, 'json');
			return;
			// layer.open({
			// 	type: 2,
			// 	title: false,
			//  	closeBtn: 0, //不显示关闭按钮
			// 	shade: [0],
			// 	area: ['340px', '215px'],
			// 	offset: 'rb', //右下角弹出
			// 	time: 5, //2秒后自动关闭
			// 	anim: 2,
			// 	content: [murl, 'no']
			// });
			// window.open(murl);
			// 
			// var loginForm ='<div id="panel_form" style="display:none"><form id="toBtpanel" action="'+now_url.origin+'/do_login" method="post" target="btpfrom">\
			// 	<input name="username" value="'+user+'" type="text">\
			// 	<input name="password" value="'+pw+'" type="password">\
			// 	<input name="code" id="bt_code" value="" type="text">\
			// </form><iframe name="btpfrom" src=""></iframe></div>';
			// $("body").append(loginForm);
			// // console.log($("panel_form").html());
			// layer.msg('正在打开面板...',{icon:16,shade: [0.3, '#000'],time:1000});
			// setTimeout(function(){
			// 	$("#toBtpanel").submit();
			// },1000);
			// setTimeout(function(){
			// 	window.open(murl);
			// },2000);
		});
		$(".btedit").click(function(e){
			e.stopPropagation();
		});
	},'json');
}
getPanelList();

//添加面板快捷登录
function bindPanel(a,type,ip,btid,url,user,pw){
	var titleName = '关联面板';
	if(type == "b"){
		btn = "<button type='button' class='btn btn-success btn-sm' onclick=\"bindPanel(1,'b')\">添加</button>";
	} else {
		titleName = '修改关联' + htmlEncode(ip);
		btn = "<button type='button' class='btn btn-default btn-sm' onclick=\"bindPaneldel('"+jsEncode(btid)+"')\">删除</button>\
		<button type='button' class='btn btn-success btn-sm' onclick=\"bindPanel(1,'c','"+jsEncode(ip)+"','"+jsEncode(btid)+"')\" style='margin-left:7px'>修改</button>";
	}
	if(url == undefined) url="http://";
	if(user == undefined) user="";
	if(pw == undefined) pw="";
	if(ip == undefined) ip="";
	if(a == 1) {
		var gurl = "/setting/add_panel_info";
		var btaddress = $("#btaddress").val();
		if(!btaddress.match(/^(http|https)+:\/\/([\w-]+\.)+[\w-]+:\d+/)){
			layer.msg('面板地址格式不正确，示例：<p>http://192.168.0.1:8888</p>',{icon:5,time:5000});
			return;
		}
		var btpassword = encodeURIComponent($("#btpassword").val());
		var bttitle = $("#bttitle").val();
		var data = "title="+bttitle+"&url="+encodeURIComponent(btaddress)+"&username=&password="+btpassword;
		if(btaddress =="" || btpassword=="" || bttitle==""){
			layer.msg(lan.bt.panel_err_empty,{icon:8});
			return;
		}
		if(type=="c"){
			gurl = "/setting/set_panel_info";
			data = data+"&id="+btid;
		}
		$.post(gurl, data, function(b) {
			if(b.status) {
				layer.closeAll();
				layer.msg(b.msg, {icon: 1});
				getPanelList();
			} else {
				layer.msg(b.msg, {icon: 2})
			}
		},'json');
		return
	}
	layer.open({
		type: 1,
		area: "400px",
		title: titleName,
		closeBtn: 1,
		shift: 5,
		shadeClose: false,
		content: "<div class='bt-form pd20 pb70'>\
				<div class='line'><span class='tname'>面板地址</span>\
				<div class='info-r'><input class='bt-input-text' type='text' name='btaddress' id='btaddress' value='"+htmlEncode(url)+"' placeholder='面板地址' style='width:100%'/></div>\
				</div>\
				<div class='line'><span class='tname'>登录密钥</span>\
				<div class='info-r'><input class='bt-input-text' type='text' name='btpassword' id='btpassword' value='"+htmlEncode(pw)+"' placeholder='目标面板的快捷登录密钥' style='width:100%'/></div>\
				</div>\
				<div class='line'><span class='tname'>备注</span>\
				<div class='info-r'><input class='bt-input-text' type='text' name='bttitle' id='bttitle' value='"+htmlEncode(ip)+"' placeholder='备注' style='width:100%'/></div>\
				</div>\
				<div class='line'><ul class='help-info-text c7'>\
					<li>收藏其它服务器面板资料，实现一键登录面板功能</li><li>面板备注不可重复</li>\
					<li>登录密钥请在目标面板『面板设置 - 快捷登录密钥』中复制</li>\
					<li><font style='color:red'>目标面板开启二次验证时无法快捷登录。</font></li></ul>\
				</div>\
				<div class='bt-form-submit-btn'><button type='button' class='btn btn-danger btn-sm' onclick=\"layer.closeAll()\">关闭</button> "+btn+"</div>\
			</div>",

		success:function(){
			$("#btaddress").on("input",function(){
				var str =$(this).val();
				var isip = /([\w-]+\.){2,6}\w+/;
				var iptext = str.match(isip);
				if(iptext) {
					var bttitle_val = $("#bttitle").val();
					if (bttitle_val == '') {
						$("#bttitle").val(iptext[0]);
					}
				}
			}).blur(function(){
				var str =$(this).val();
				var isip = /([\w-]+\.){2,6}\w+/;
				var iptext = str.match(isip);
				if(iptext) {
					var bttitle_val = $("#bttitle").val();
					if (bttitle_val == '') {
						$("#bttitle").val(iptext[0]);
					}
				}
			});
		}
	});
}
//删除快捷登录
function bindPaneldel(id){
	$.post("/setting/del_panel_info","id="+id,function(rdata){
		layer.closeAll();
		layer.msg(rdata.msg,{icon:rdata.status?1:2});
		getPanelList();
	},'json');
}

// 快捷登录开关(默认关闭)
function setQuickLogin(){
	var checked = $('#cfg_quick_login').prop("checked");
	$.post('/setting/set_quick_login', {}, function(rdata){
		if(!rdata.status){
			$('#cfg_quick_login').prop("checked", !checked);
			layer.msg(rdata.msg || '设置失败', {icon: 2});
			return;
		}
		layer.msg(rdata.msg || '设置成功', {icon: 1});
	}, 'json');
}

// 单点登录开关(默认开启)
function setSingleLogin(){
	var checked = $('#cfg_single_login').prop("checked");
	$.post('/setting/set_single_login', {}, function(rdata){
		if(!rdata.status){
			$('#cfg_single_login').prop("checked", !checked);
			layer.msg(rdata.msg || '设置失败', {icon: 2});
			return;
		}
		layer.msg(rdata.msg || '设置成功', {icon: 1});
	}, 'json');
}

// 登录有效期(单位秒, 默认7天, 最低2小时)
function setLoginExpire(){
	var value = $('#login_expire').val();
	$.post('/setting/set_login_expire', {login_expire: value}, function(rdata){
		if(!rdata.status){
			layer.msg(rdata.msg || '设置失败', {icon: 2});
			return;
		}
		layer.msg(rdata.msg || '设置成功', {icon: 1});
	}, 'json');
}

// 强制安全路径开关(默认关闭)
function setForceSafePath(){
	var checked = $('#cfg_force_safe_path').prop("checked");
	$.post('/setting/set_force_safe_path', {}, function(rdata){
		if(!rdata.status){
			$('#cfg_force_safe_path').prop("checked", !checked);
			layer.msg(rdata.msg || '设置失败', {icon: 2});
			return;
		}
		layer.msg(rdata.msg || '设置成功', {icon: 1});
		var prefix = (rdata.data && rdata.data.prefix) ? rdata.data.prefix : '';
		setTimeout(function(){
			window.location.href = prefix ? (prefix + '/') : '/';
		}, 800);
	}, 'json');
}

// 快捷登录密钥: 显示/复制/重置
var quickLoginKey = '';
function getQuickLoginKeyInfo(){
	$.post('/setting/get_quick_login_key', {}, function(rdata){
		if(!rdata.status){
			layer.msg(rdata.msg || '获取失败', {icon: 2});
			return;
		}
		quickLoginKey = rdata.data || '';
		$('#quick_login_key').val(quickLoginKey);
	}, 'json');
}
function copyQuickLoginKey(){
	if(quickLoginKey == ''){
		layer.msg('请先点击显示', {icon: 8});
		return;
	}
	var input = document.getElementById('quick_login_key');
	input.select();
	try {
		document.execCommand('copy');
		layer.msg('已复制', {icon: 1});
	} catch(e) {
		layer.msg('复制失败, 请手动复制', {icon: 2});
	}
}
function resetQuickLoginKey(){
	layer.confirm('重置后, 其它面板中已配置的登录密钥将失效, 确定继续?', function(idx){
		layer.close(idx);
		$.post('/setting/reset_quick_login_key', {}, function(rdata){
			if(!rdata.status){
				layer.msg(rdata.msg || '重置失败', {icon: 2});
				return;
			}
			quickLoginKey = rdata.data || '';
			$('#quick_login_key').val(quickLoginKey);
			layer.msg('重置成功', {icon: 1});
		}, 'json');
	});
}

function getSpeed(sele){
	if(!$(sele)) {
		return;
	}
	$.get('/files/get_speed',function(data){
		var speed = data['data'];
		if(speed.title === null){
			return;
		}
		var mspeed = '';
		if(speed.speed > 0){
			mspeed = '<span class="pull-right">'+toSize(speed.speed)+'/s</span>';
		}
		var body = '<p>'+htmlEncode(speed.title)+' <img src="'+(window.MW_BASE || '')+'/static/img/ing.gif"></p>\
		<div class="bt-progress"><div class="bt-progress-bar" style="width:'+speed.progress+'%"><span class="bt-progress-text">'+speed.progress+'%</span></div></div>\
		<p class="f12 c9"><span class="pull-left">'+speed.used+'/'+speed.total+'</span>'+mspeed+'</p>';
		$(sele).prev().hide();
		$(sele).css({"margin-left":"-37px","width":"380px"});
		$(sele).parents(".layui-layer").css({"margin-left":"-100px"});
		
		$(sele).html(body);
		setTimeout(function(){
			getSpeed(sele);
		},1000);
	},'json');
}

function tasklist(){
	var con='<ul class="cmdlist"></ul>\
		<span style="position:  fixed;bottom: 13px;">若任务长时间未执行，请尝试在首页点【重启面板】来重置任务队列</span>';
	$("#msg_box .taskcon").html(con);
	$.post("/task/list", "tojs=getTaskList&table=tasks&limit=10&p=1", function(g) {
		$('#msg_box .msg_count').html(g.count);
	},'json');

	setTimeout(function(){
		getReloads();
	},100);
}

//消息盒子
function messageBox() {
	layer.open({
		type: 1,
		title: '消息盒子',
		area: "670px",
		closeBtn: 1,
		shadeClose: false,
		content: '<div class="bt-form">\
			<div class="bt-w-main" id="msg_box">\
				<div class="bt-w-menu">\
					<p class="bgw" id="taskList" onclick="tasklist()">任务列表(<span class="task_count">0</span>)</p>\
					<p onclick="remind()">消息列表(<span class="msg_count">0</span>)</p>\
					<p onclick="execLog()">执行日志</p>\
				</div>\
				<div class="bt-w-con pd15">\
					<div class="taskcon"></div>\
				</div>\
			</div>\
		</div>',
		success:function(){
			$(".bt-w-menu p").click(function(){
				$(this).addClass("bgw").siblings().removeClass("bgw");
			});
			tasklist();
		}
	});
}

//取执行日志
function execLog(){
	$.post('/task/get_exec_log',{},function(logs){
		var lbody = '<textarea readonly="" style="margin: 0px;width: 530px;height: 520px;background-color: #333;color:#fff; padding:0 5px" id="exec_log">'+logs+'</textarea>';
		$(".taskcon").html(lbody);
		var ob = document.getElementById('exec_log');
		ob.scrollTop = ob.scrollHeight;
	});
}

/**
 * 获取时分秒
 * @param {Number} seconds 总秒数
 * @param {String} dateFormat 返回的日期格式，默认为'H:i:s'
 */
function getSFM(seconds, dateFormat = 'H:i:s') {

	var obj = {};
 	obj.H = Number.parseInt(seconds / 3600);
 	obj.i = Number.parseInt((seconds - obj.H * 3600) / 60);
 	obj.s = Number.parseInt(seconds - obj.H * 3600 - obj.i * 60);
 	if (obj.H < 10) {
    	obj.H = '0' + obj.H;
  	}
  	if (obj.i < 10) {
    	obj.i = '0' + obj.i;
  	}
  	if (obj.s < 10) {
    	obj.s = '0' + obj.s;
  	}
 
  	// 3.解析
  	var rs = dateFormat.replace('H', obj.H).replace('i', obj.i).replace('s', obj.s);
  	return rs;
}

function remind(a){
	a = a == undefined ? 1 : a;
	$(".taskcon").html('');
	$.post("/task/list", "table=tasks&result=2,4,6,8&limit=10&p=" + a, function(g) {
		var e = '';
		var f = false;
		for(var d = 0; d < g.data.length; d++) {
			var status = g.data[d].status;
			var status_text = '已经完成';
			var cos_text = '';
			if (status == '1'){
				status_text = '完成';
				cos_text = '耗时['+getSFM(g.data[d].end - g.data[d].start)+']'
			} else if (status == '0'){
				status_text = '正在处理';
				cos_text = '等待中..';
			} else if (status == '-1'){
				status_text = '安装中';
				cos_text = '..';
			}

			e += '<tr>\
				<td><input type="checkbox"></td>\
				<td>\
					<div class="titlename c3">'+htmlEncode(g.data[d].name)+'</span>\
						<span class="rs-status">【'+status_text+'】<span>\
						<span class="rs-time">'+cos_text+'</span>\
					</div>\
				</td>\
				<td class="text-right c3">'+htmlEncode(g.data[d].add_time)+'</td>\
			</tr>';
		}
		var con = '<div class="divtable"><table class="table table-hover">\
					<thead>\
						<tr>\
							<th width="20"><input id="Rs-checkAll" type="checkbox" onclick="RscheckSelect()"></th>\
							<th>'+lan.bt.task_name+'</th><th class="text-right">'+lan.bt.task_time+'</th>\
						</tr>\
					</thead>\
					<tbody id="remind">'+e+'</tbody>\
					</table>\
				</div>\
				<div class="mtb15" style="height:32px">\
					<div class="pull-left buttongroup" style="display:none;">\
						<button class="btn btn-default btn-sm mr5 rs-del" disabled="disabled">'+lan.public.del+'</button>\
						<button class="btn btn-default btn-sm mr5 rs-read" disabled="disabled">'+lan.bt.task_tip_read+'</button>\
						<button class="btn btn-default btn-sm">'+lan.bt.task_tip_all+'</button>\
					</div>\
					<div id="taskPage" class="page"></div>\
				</div>';
		$(".taskcon").html(con);

		$(".msg_count").text(g.count);
		$("#taskPage").html(g.page);
		$("#Rs-checkAll").click(function(){
			if($(this).prop("checked")){
				$("#remind").find("input").prop("checked",true);
			} else {
				$("#remind").find("input").prop("checked",false);
			}
		});
	},'json');
}

function getReloads() {
	var mm = $("#msg_box .bt-w-menu .bgw").html();
	if(mm == undefined || mm.indexOf('任务列表') == -1) {
		clearInterval(speed);
		speed = null;
		return
	}
	if(speed) {return;}

	function renderRunTask(){
		var mm = $("#msg_box .bt-w-menu .bgw").html();
		if(mm == undefined || mm.indexOf('任务列表') == -1) {
			clearInterval(speed);
			speed = null;
			a = 0;
			return
		}
		$.post('/task/get_task_speed', '', function(h) {
			if(h.task == undefined) {
				$(".task_count").text(0);
				$(".cmdlist").html('当前没有任务!');
				return;
			}
			var b = '';
			var d = '';
			for(var g = 0; g < h.task.length; g++) {
				if(h.task[g].status == "-1") {
					if(h.task[g].type != "download") {
						var c = "";
						var f = h.msg.split("\n");
						for(var e = 0; e < f.length; e++) {
							c += f[e] + "<br>";
						}
						if(h.task[g].name.indexOf("扫描") != -1) {
							b = "<li>\
								<span class='titlename'>" + htmlEncode(h.task[g].name) + "</span>\
								<span class='state'>正在扫描<img src='"+(window.MW_BASE || '')+"/static/img/ing.gif'> | <a href=\"javascript:removeTask(" + h.task[g].id + ")\">关闭</a></span>\
								<span class='opencmd'></span>\
								<div class='cmd'>" + c + "</div>\
							</li>";
						} else {
							b = "<li>\
								<span class='titlename'>" + htmlEncode(h.task[g].name) + "</span>\
								<span class='state'>正在安装<img src='"+(window.MW_BASE || '')+"/static/img/ing.gif'> | <a href=\"javascript:removeTask(" + h.task[g].id + ")\">关闭</a></span>\
								<div class='cmd'>" + c + "</div>\
							</li>";
						}
					} else {
						b = "<li>\
								<div class='line-progress' style='width:" + h.msg.pre + "%'></div>\
								<span class='titlename'>" + htmlEncode(h.task[g].name) + "<a style='margin-left:130px;'>" + (toSize(h.msg.used) + "/" + toSize(h.msg.total)) + "</a></span>\
								<span class='com-progress'>" + h.msg.pre + "%</span>\
								<span class='state'>下载中<img src='"+(window.MW_BASE || '')+"/static/img/ing.gif'> | <a href=\"javascript:removeTask(" + h.task[g].id + ")\">"+lan.public.close+"</a></span>\
							</li>"
					}
				} else {
					d += "<li><span class='titlename'>" + htmlEncode(h.task[g].name) + "</span><span class='state'>等待 | <a style='color:green' href=\"javascript:removeTask(" + h.task[g].id + ')">删除</a></span></li>'
				}
			}
			$("#task").text(h.count);
			$(".task_count").text(h.count);
			$(".cmdlist").html(b + d);
			$(".cmd").html(c);
			try{
				if($(".cmd")[0].scrollHeight) $(".cmd").scrollTop($(".cmd")[0].scrollHeight);
			}catch(e){
				return;
			}
		},'json').error(function(){});
	}

	renderRunTask();
	speed = setInterval(function() {
		renderRunTask();
	}, 2000);
}

//检查选中项
function RscheckSelect(){
	setTimeout(function(){
		var checkList = $("#remind").find("input");
		var count = 0;
		for(var i=0;i<checkList.length;i++){
			if(checkList[i].checked) count++;
		}
		if(count > 0){
			$(".buttongroup .btn").removeAttr("disabled");
		}else{
			$(".rs-del,.rs-read").attr("disabled","disabled");
		}
	},5);
}

function activeDisk() {
	var a = $("#PathPlace").find("span").text().substring(0, 1);
	switch(a) {
		case "C":
			$(".path-con-left dd:nth-of-type(1)").css("background", "#eee").siblings().removeAttr("style");
			break;
		case "D":
			$(".path-con-left dd:nth-of-type(2)").css("background", "#eee").siblings().removeAttr("style");
			break;
		case "E":
			$(".path-con-left dd:nth-of-type(3)").css("background", "#eee").siblings().removeAttr("style");
			break;
		case "F":
			$(".path-con-left dd:nth-of-type(4)").css("background", "#eee").siblings().removeAttr("style");
			break;
		case "G":
			$(".path-con-left dd:nth-of-type(5)").css("background", "#eee").siblings().removeAttr("style");
			break;
		case "H":
			$(".path-con-left dd:nth-of-type(6)").css("background", "#eee").siblings().removeAttr("style");
			break;
		default:
			$(".path-con-left dd").removeAttr("style");
	}
}


//检查登陆状态
function check_login(){
	$.post('/check_login',{},function(rdata){
		if(!rdata.status){
			location.reload();
		}
	},'json');
}

//登陆跳转
function to_login(){
	layer.confirm('您的登陆状态已过期，请重新登陆!',{title:'会话已过期',icon:2,closeBtn: 1,shift: 5},function(){
		location.reload();
	});
}
//表格头固定
function table_fixed(name){
	var tableName = document.querySelector('#'+name);
	tableName.addEventListener('scroll',scroll_handle);
}
function scroll_handle(e){
	var scrollTop = this.scrollTop;
	$(this).find("thead").css({"transform":"translateY("+scrollTop+"px)","position":"relative","z-index":"1"});
}

function asyncLoadImage(obj, url){
	
	if (typeof(url) == 'undefined'){
		return;
	}

	function loadImage(obj,url,callback){
	    var img = new Image();
	    img.src = url;
	    
	    if(img.complete){
	        callback.call(img,obj);
	        return;
	    }
	    img.onload = function(){
	        callback.call(img,obj);
	    }
	}

	function showImage(obj){
	    obj.src = this.src;
	}
	loadImage(obj, url, showImage);
}

function loadImage(){
	$('img').each(function(i){
		// console.log($(this).attr('data-src'));
		if ($(this).attr('data-src') != ''){
			asyncLoadImage(this, $(this).attr('data-src'));
		} 
    });
}

var socket, gterm;
function webShell() {
    var termCols = 83;
    var termRows = 21;
    var sendTotal = 0;
    if(!socket)socket = io.connect({path: (window.MW_BASE || '') + '/socket.io'});
    var term = new Terminal({ cols: termCols, rows: termRows, screenKeys: true, useStyle: true});

    term.open();
    term.setOption('cursorBlink', true);
    term.setOption('fontSize', 14);
    gterm = term;

    socket.on('server_response', function (data) {
        term.write(data.data);
        if (data.data == '\r\n登出\r\n' || 
            data.data == '登出\r\n' || 
            data.data == '\r\nlogout\r\n' || 
            data.data == 'logout\r\n') {
            setTimeout(function () {
                layer.closeAll();
                term.destroy();
                clearInterval(interval);
            }, 500);
        }
    });

    $(window).unload(function(){
  　     term.destroy();
        clearInterval(interval);
    });

    if (socket) {
        socket.emit('webssh', '');
        interval = setInterval(function () {
            socket.emit('webssh', '');
        }, 500);
    }
    
    term.on('data', function (data) {
        socket.emit('webssh', data);
    });


    var term_box = layer.open({
        type: 1,
        title: "本地终端",
        area: ['685px','463px'],
        closeBtn: 1,
        shadeClose: false,
        content: '<div class="term-box"><div id="term"></div></div>\
					<div class="shell-text-input">\
                    <textarea type="text" class="bt-input-text-shell" placeholder="请将命令粘贴到此处.." value="" name="ssh_copy" />\
					<div class="shell-btn-group">\
                    <button class="shellbutton btn btn-success btn-sm pull-right shell_btn_1">发送(Ctrl+Enter)</button>\
					<button class="shellbutton btn btn-default btn-sm pull-right shell_btn_close">关闭</button>\
					</div>\
                </div>',
        success:function(){
        	$(".shell_btn_close").click(function(){
				layer.close(term_box);
				term.destroy();
		        clearInterval(interval);
			});
        },
        cancel: function () {
            term.destroy();
            clearInterval(interval);
        }
    });
	
	
    setTimeout(function () {

        $('.terminal').detach().appendTo('#term');
        $("#term").show();
        socket.emit('webssh', "\n");
        term.focus();

        // 鼠标右键事件
        var can = $("#term");
        can.contextmenu(function (e) {
            var winWidth = can.width();
            var winHeight = can.height();
            var mouseX = e.pageX;
            var mouseY = e.pageY;
            var menuWidth = $(".contextmenu").width();
            var menuHeight = $(".contextmenu").height();
            var minEdgeMargin = 10;
            if (mouseX + menuWidth + minEdgeMargin >= winWidth &&
                mouseY + menuHeight + minEdgeMargin >= winHeight) {
                menuLeft = mouseX - menuWidth - minEdgeMargin + "px";
                menuTop = mouseY - menuHeight - minEdgeMargin + "px";
            }
            else if (mouseX + menuWidth + minEdgeMargin >= winWidth) {
                menuLeft = mouseX - menuWidth - minEdgeMargin + "px";
                menuTop = mouseY + minEdgeMargin + "px";
            }
            else if (mouseY + menuHeight + minEdgeMargin >= winHeight) {
                menuLeft = mouseX + minEdgeMargin + "px";
                menuTop = mouseY - menuHeight - minEdgeMargin + "px";
            }
            else {
                menuLeft = mouseX + minEdgeMargin + "px";
                menuTop = mouseY + minEdgeMargin + "px";
            };

            var selectText = term.getSelection()
            var style_str = '';
            var paste_str = '';
            if (!selectText) {
                if (!getCookie('shell_copy_body')) {
                    paste_str = 'style="color: #bbb;" disable';
                }
                style_str = 'style="color: #bbb;" disable';
            } else {
                setCookie('ssh_selection', selectText);
            }


            var menudiv = '<ul class="contextmenu">\
                        <li><a class="shell_copy_btn menu_ssh" data-clipboard-text="'+ htmlEncode(selectText) + '" ' + style_str + '>复制到剪切板</a></li>\
                        <li><a  onclick="shell_paste_text()" '+ paste_str+'>粘贴选中项</a></li>\
                        <li><a onclick="shell_to_baidu()" ' + style_str + '>百度搜索</a></li>\
                    </ul>';
            $("body").append(menudiv);
            $(".contextmenu").css({
                "left": menuLeft,
                "top": menuTop
            });
            return false;
        });
        can.click(function () {
            remove_ssh_menu();
        });

        clipboard = new ClipboardJS('.shell_copy_btn');
        clipboard.on('success', function (e) {
            layer.msg('复制成功!');
            setCookie('shell_copy_body', e.text)
            remove_ssh_menu();
            term.focus();
        });

        clipboard.on('error', function (e) {
            layer.msg('复制失败，浏览器不兼容!');
            setCookie('shell_copy_body', e.text)
            remove_ssh_menu();
            term.focus();
        });

        $(".shellbutton").click(function () {
            var tobj = $("textarea[name='ssh_copy']");
            var ptext = tobj.val();
            tobj.val('');
            if ($(this).text().indexOf('Alt') != -1) {
                ptext +="\n";
            }
            socket.emit('webssh', ptext);
            term.focus();
        });
        $("textarea[name='ssh_copy']").keydown(function (e) {
            if (e.ctrlKey && e.keyCode == 13) {
                $(".shell_btn_1").click();
            } else if (e.altKey && e.keyCode == 13) {
                $(".shell_btn_1").click();
            }
        });
    }, 100);
}

function shell_to_baidu() {
    var selectText = getCookie('ssh_selection');
    remove_ssh_menu();
    window.open('https://www.baidu.com/s?wd=' + selectText)
    gterm.focus();
}

function shell_paste_text(){
    socket.emit('webssh', getCookie('ssh_selection'));
    remove_ssh_menu();
    gterm.focus();
}

function remove_ssh_menu() {
    $(".contextmenu").remove();
}

//显示进度
function showSpeed(filename) {
    $.post('/files/get_last_body', { num: 10,path: filename}, function (rdata) {
    	if ($("#speed_log_lst").length < 1){
    		return;
    	}
		if (rdata.status) {
			$("#speed_log_lst").html(rdata.data);
			$("#speed_log_lst").scrollTop($("#speed_log_lst")[0].scrollHeight);
		}
		setTimeout(function () { showSpeed(filename); }, 1000);
    },'json');
}
/**
 * 显示进度窗口
 */
function showSpeedWindow(msg, speed_log_func_name, callback){
	var speed_msg = "<pre style='margin-bottom: 0px;height:250px;text-align: left;background-color: #000;\
		color: #fff;white-space: pre-wrap;' id='speed_log_lst'>[MSG]</pre>";
	var showSpeedKey = layer.open({
		title: false,
		type: 1,
		closeBtn: 2,
		shade: 0.3,
		area: "700px",
		offset: "30%",
		content: speed_msg.replace('[MSG]', msg),
		success: function (layers, index) {
			var url = speed_log_func_name.replace('.','/');
			$.post('/'+url, {}, function(rdata){
				if (rdata.status){
					setTimeout(function () {
						showSpeed(rdata.data);
					}, 1000);
				} else {
					layer.msg("缺少指定文件!");
				}
			},'json');
			if (callback) {callback(layers,index,showSpeedKey);}
		}
    });
}


/*** 其中功能,针对插件通过库使用 start ***/

function toUrlParam(json) {
    return Object.keys(json).map(key => key + '=' + json[key]).join('&');
}

//字符串转数组对象
function toArrayObject(str){
	var data = {};
    kv = str.split('&');
    for(i in kv){
        v = kv[i].split('=');
        data[v[0]] = v[1];
    }
    return data;
}

/**
* 实体字符编码
* @param {*} text 待编码的文本
* @returns
*/
function entitiesEncode(text) {
    text = text.replace(/&/g, "&amp;");
    text = text.replace(/</g, "&lt;");
    text = text.replace(/>/g, "&gt;");
    text = text.replace(/ /g, "&nbsp;");
    text = text.replace(/"/g, "&quot;");
    return text;
}
/**
* 实体字符解码
* @param {*} text 待解码的文本
* @returns
*/
function entitiesDecode(text) {
    text = text.replace(/&amp;/g, "&");
    text = text.replace(/&lt;/g, "<");
    text = text.replace(/&gt;/g, ">");
    text = text.replace(/&nbsp;/g, " ");
    text = text.replace(/&quot;/g, "'");
    return text;
}

// base64.js
// base64加密
function base64_encode(str) {
    var base64EncodeChars = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
    var out, i, len;
    var c1, c2, c3;

    len = str.length;
    i = 0;
    out = "";
    while(i < len) {
        c1 = str.charCodeAt(i++) & 0xff;
        if(i == len)
        {
            out += base64EncodeChars.charAt(c1 >> 2);
            out += base64EncodeChars.charAt((c1 & 0x3) << 4);
            out += "==";
            break;
        }
        c2 = str.charCodeAt(i++);
        if(i == len)
        {
            out += base64EncodeChars.charAt(c1 >> 2);
            out += base64EncodeChars.charAt(((c1 & 0x3)<< 4) | ((c2 & 0xF0) >> 4));
            out += base64EncodeChars.charAt((c2 & 0xF) << 2);
            out += "=";
            break;
        }
        c3 = str.charCodeAt(i++);
        out += base64EncodeChars.charAt(c1 >> 2);
        out += base64EncodeChars.charAt(((c1 & 0x3)<< 4) | ((c2 & 0xF0) >> 4));
        out += base64EncodeChars.charAt(((c2 & 0xF) << 2) | ((c3 & 0xC0) >>6));
        out += base64EncodeChars.charAt(c3 & 0x3F);
    }
    return out;
}


// base64解密
function base64_decode(str) {
    var base64DecodeChars = new Array(
        -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1,
        -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1,
        -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, 62, -1, -1, -1, 63,
        52, 53, 54, 55, 56, 57, 58, 59, 60, 61, -1, -1, -1, -1, -1, -1,
        -1, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14,
        15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, -1, -1, -1, -1, -1,
        -1, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40,
        41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, -1, -1, -1, -1, -1);
    var c1, c2, c3, c4;
    var i, len, out;

    len = str.length;
    i = 0;
    out = "";
    while(i < len) {
        /* c1 */
        do {
            c1 = base64DecodeChars[str.charCodeAt(i++) & 0xff];
        } while(i < len && c1 == -1);
        if(c1 == -1)
            break;

        /* c2 */
        do {
            c2 = base64DecodeChars[str.charCodeAt(i++) & 0xff];
        } while(i < len && c2 == -1);
        if(c2 == -1)
            break;

        out += String.fromCharCode((c1 << 2) | ((c2 & 0x30) >> 4));

        /* c3 */
        do {
            c3 = str.charCodeAt(i++) & 0xff;
            if(c3 == 61)
                return out;
            c3 = base64DecodeChars[c3];
        } while(i < len && c3 == -1);
        if(c3 == -1)
            break;

        out += String.fromCharCode(((c2 & 0XF) << 4) | ((c3 & 0x3C) >> 2));

        /* c4 */
        do {
            c4 = str.charCodeAt(i++) & 0xff;
            if(c4 == 61)
                return out;
            c4 = base64DecodeChars[c4];
        } while(i < len && c4 == -1);
        if(c4 == -1)
            break;
        out += String.fromCharCode(((c3 & 0x03) << 6) | c4);
    }
    return out;
}

function utf16to8(str) {
    var out, i, len, c;

    out = "";
    len = str.length;
    for(i = 0; i < len; i++) {
        c = str.charCodeAt(i);
        if ((c >= 0x0001) && (c <= 0x007F)) {
            out += str.charAt(i);
        } else if (c > 0x07FF) {
            out += String.fromCharCode(0xE0 | ((c >> 12) & 0x0F));
            out += String.fromCharCode(0x80 | ((c >> 6) & 0x3F));
            out += String.fromCharCode(0x80 | ((c >> 0) & 0x3F));
        } else {
            out += String.fromCharCode(0xC0 | ((c >> 6) & 0x1F));
            out += String.fromCharCode(0x80 | ((c >> 0) & 0x3F));
        }
    }
    return out;
}

function utf8to16(str) {
    var out, i, len, c;
    var char2, char3;

    out = "";
    len = str.length;
    i = 0;
    while(i < len) {
        c = str.charCodeAt(i++);
        switch(c >> 4)
        {
            case 0: case 1: case 2: case 3: case 4: case 5: case 6: case 7:
            // 0xxxxxxx
            out += str.charAt(i-1);
            break;
            case 12: case 13:
            // 110x xxxx 10xx xxxx
            char2 = str.charCodeAt(i++);
            out += String.fromCharCode(((c & 0x1F) << 6) | (char2 & 0x3F));
            break;
            case 14:
                // 1110 xxxx 10xx xxxx 10xx xxxx
                char2 = str.charCodeAt(i++);
                char3 = str.charCodeAt(i++);
                out += String.fromCharCode(((c & 0x0F) << 12) |
                    ((char2 & 0x3F) << 6) |
                    ((char3 & 0x3F) << 0));
                break;
        }
    }

    return out;
}


function pluginService(_name, version, _suffix_name=''){

	var default_name = 'status';
	if ( _suffix_name != '' ){
		default_name = 'status_'+_suffix_name;
	}

	var data = {name:_name, func:default_name};
	if ( typeof(version) != 'undefined' ){
		data['version'] = version;
	} else {
		version = '';
	}

	var loadT = layer.msg('正在获取...', { icon: 16, time: 0, shade: 0.3 });
	$.post('/plugins/run', data, function(data) {
		layer.close(loadT);
        if(!data.status){
            layer.msg(data.msg,{icon:0,time:3000,shade: [0.3, '#000']});
            return;
        }
        if (data.data == 'start'){
            pluginSetService(_name, true, version, _suffix_name);
        } else {
            pluginSetService(_name, false, version, _suffix_name);
        }
    },'json');
}

function pluginSetService(_name ,status, version, _suffix_name=''){

	var default_name = 'status';
	var restart_name = 'restart';
	var reload_name = 'reload';
	var status_ss = (status?'stop':'start');
	if ( _suffix_name != '' ){
		default_name = 'status_'+_suffix_name;
		restart_name = 'restart_'+_suffix_name;
		reload_name = 'reload_'+_suffix_name;
		status_ss = status_ss+'_'+_suffix_name;
	}

	var serviceCon ='<p class="status">当前状态：<span>'+(status ? '开启' : '关闭' )+
        '</span><span style="color: '+
        (status?'#20a53a;':'red;')+
        ' margin-left: 3px;" class="glyphicon ' + (status?'glyphicon glyphicon-play':'glyphicon-pause')+'"></span></p><div class="sfm-opt">\
            <button class="btn btn-default btn-sm" onclick="pluginOpService(\''+jsEncode(_name)+'\',\''+jsEncode(status_ss)+'\',\''+jsEncode(version)+'\',\''+jsEncode(_suffix_name)+'\')">'+(status?'停止':'启动')+'</button>\
            <button class="btn btn-default btn-sm" onclick="pluginOpService(\''+jsEncode(_name)+'\',\''+jsEncode(restart_name)+'\',\''+jsEncode(version)+'\',\''+jsEncode(_suffix_name)+'\')">重启</button>\
            <button class="btn btn-default btn-sm" onclick="pluginOpService(\''+jsEncode(_name)+'\',\''+jsEncode(reload_name)+'\',\''+jsEncode(version)+'\',\''+jsEncode(_suffix_name)+'\')">重载配置</button>\
        </div>'; 
    $(".soft-man-con").html(serviceCon);
}


function pluginOpService(a, b, v, _suffix_name='') {

    var c = "name=" + a + "&func=" + b;
    if(v != ''){
    	c = c + '&version='+v;
    }

    var d = "";

    b = b.split('_')[0];
    switch(b) {
        case "stop":d = '停止';break;
        case "start":d = '启动';break;
        case "restart":d = '重启';break;
        case "reload":d = '重载';break;
    }

    _ver = v;
    if(v != ''){
    	_ver = '【' + v + '】';
    }

    layer.confirm( msgTpl('您真的要{1}{2}{3}服务吗？', [d,a,_ver]), {
    	area: ['400px','auto'],
    	icon: 3, 
    	closeBtn: 1
    }, function() {
        var e = layer.msg(msgTpl('正在{1}{2}{3}服务,请稍候...',[d,a,_ver]), {area: ['400px','auto'],icon: 16,time: 0});
        $.post("/plugins/run", c, function(g) {
            layer.close(e);
            
            var f = g.data == 'ok' ? msgTpl('{1}{2}服务已{3}',[a,_ver,d],{area: ['400px','auto'],time: 0}) : msgTpl('{1}{2}服务{3}失败!',[a,_ver,d],{area: ['400px','auto'],time: 0});
            layer.msg(f, {icon: g.data == 'ok' ? 1 : 2});
            
            if( b != "reload" && g.data == 'ok' ) {
                if ( b == 'start' ) {
                    pluginSetService(a, true, v, _suffix_name);
                } else if ( b == 'stop' ){
                    pluginSetService(a, false, v, _suffix_name);
                }
            }

            if( g.status && g.data != 'ok' ) {
                layer.msg(g.data, {icon: 2,time: 6000,shade: 0.3,shadeClose: true});
            }

            setTimeout(function(){
            	// location.reload();
            	getSList();
            },2000);
        },'json').error(function() {
            layer.close(e);
            layer.msg('操作异常!', {icon: 1});
        });
    });
}

//配置修改 --- start
function pluginConfig(_name, version, func){
	if ( typeof(version) == 'undefined' ){
		version = '';
	}

	var func_name = 'conf';
    if ( typeof(func) != 'undefined' ){
        func_name = func;
    }

    var con = '<p style="color: #666; margin-bottom: 7px">提示：Ctrl+F 搜索关键字，Ctrl+G 查找下一个，Ctrl+S 保存，Ctrl+Shift+R 查找替换!</p>\
    			<textarea class="bt-input-text" style="height: 320px; line-height:18px;" id="textBody"></textarea>\
                <button id="onlineEditFileBtn" class="btn btn-success btn-sm" style="margin-top:10px;">保存</button>\
                <ul class="help-info-text c7 ptb15">\
                    <li>此处为'+ _name + version +'主配置文件,若您不了解配置规则,请勿随意修改。</li>\
                </ul>';


    var loadT = layer.msg('配置文件路径获取中...',{icon:16,time:0,shade: [0.3, '#000']});
    var editor;
    $.post('/plugins/run', {name:_name, func:func_name,version:version},function (data) {
        layer.close(loadT);

        try{
        	var jdata = $.parseJSON(data.data);
        	if (!jdata['status']){
        		layer.msg(jdata.msg,{icon:0,time:2000,shade: [0.3, '#000']});
                return;
        	}
		}catch(err){/*console.log(err);*/}

		$(".soft-man-con").html(con);
		
        var loadT2 = layer.msg('文件内容获取中...',{icon:16,time:0,shade: [0.3, '#000']});
        var fileName = data.data;
        $.post('/files/get_body', 'path=' + fileName, function(rdata) {
            layer.close(loadT2);
            if (!rdata.status){
                layer.msg(rdata.msg,{icon:0,time:2000,shade: [0.3, '#000']});
                return;
            }
            $("#textBody").empty().text(rdata.data.data);
            $(".CodeMirror").remove();

            function saveDataFunc(){
		    	$("#textBody").text(editor.getValue());
		        pluginConfigSave(fileName);
		    }
            
            editor = CodeMirror.fromTextArea(document.getElementById("textBody"), {
            	lineNumbers: true,
                matchBrackets:true,
                extraKeys: {
                    "Ctrl-Space": "autocomplete",
                    "Ctrl-F": "findPersistent",
                    "Ctrl-H": "replaceAll",
                    "Ctrl-S": function() {
                    	saveDataFunc();
                    },
                    "Cmd-S":function() {
						saveDataFunc();
					}
                }
            });
            editor.focus();
            $(".CodeMirror-scroll").css({"height":"300px","margin":0,"padding":0});
            $("#onlineEditFileBtn").click(function(){
                saveDataFunc();
            });
        },'json');
    },'json');
}


//配置修改模版 --- start
function pluginConfigTpl(_name, version, func, config_tpl_func, read_config_tpl_func, save_callback_func){
	if ( typeof(version) == 'undefined' ){
		version = '';
	}

	var func_name = 'conf';
    if ( typeof(func) != 'undefined' ){
        func_name = func;
    }

    var _config_tpl_func = 'config_tpl';
    if ( typeof(config_tpl_func) != 'undefined' ){
        _config_tpl_func = config_tpl_func;
    }

    var _read_config_tpl_func = 'read_config_tpl';
    if ( typeof(read_config_tpl_func) != 'undefined' ){
        _read_config_tpl_func = read_config_tpl_func;
    }


    var con = '<p style="color: #666; margin-bottom: 7px">提示：Ctrl+F 搜索关键字，Ctrl+G 查找下一个，Ctrl+S 保存，Ctrl+Shift+R 查找替换!</p>\
    			<select id="config_tpl" class="bt-input-text mr20" style="width:30%;margin-bottom: 3px;"><option value="0">请选择</option></select>\
    			<textarea class="bt-input-text" style="height: 320px; line-height:18px;" id="textBody"></textarea>\
                <button id="onlineEditFileBtn" class="btn btn-success btn-sm" style="margin-top:10px;">保存</button>\
                <ul class="help-info-text c7 ptb15">\
                    <li>此处为【'+ _name + version +'】主配置文件,若您不了解配置规则,请勿随意修改。</li>\
                </ul>';
    $(".soft-man-con").html(con);

    function getFileName(file){
    	var list = file.split('/');
    	var f = list[list.length-1];
    	return f 
    }

    var editor;
    function saveDataFunc(){
    	$("#textBody").text(editor.getValue());
        pluginConfigSave(fileName,save_callback_func);
    }


    var fileName = '';
    $.post('/plugins/run',{name:_name, func:_config_tpl_func,version:version}, function(data){
    	var rdata = $.parseJSON(data.data);
    	for (var i = 0; i < rdata.length; i++) {
    		$('#config_tpl').append('<option value="'+rdata[i]+'"">'+getFileName(rdata[i])+'</option>');
    	}

    	$('#config_tpl').change(function(){
    		var selected = $(this).val();
    		if (selected != '0'){
    			var loadT = layer.msg('配置模版获取中...',{icon:16,time:0,shade: [0.3, '#000']});

    			var _args = JSON.stringify({file:selected});

    			
    			$.post('/plugins/run', {name:_name, func:_read_config_tpl_func,version:version,args:_args}, function(data){
    				layer.close(loadT);
    				var rdata = $.parseJSON(data.data);
    				if (!rdata.status){
		                layer.msg(rdata.msg,{icon:0,time:2000,shade: [0.3, '#000']});
		                return;
		            }

		            

    				$("#textBody").empty().text(rdata.data);
    				$(".CodeMirror").remove();
		            editor = CodeMirror.fromTextArea(document.getElementById("textBody"), {
		            	lineNumbers: true,
		                matchBrackets:true,
		                extraKeys: {
		                    "Ctrl-Space": "autocomplete",
		                    "Ctrl-F": "findPersistent",
		                    "Ctrl-H": "replaceAll",
		                    "Ctrl-S": function() {
		                    	saveDataFunc();
		                    },
		                    "Cmd-S":function() {
								saveDataFunc();
							}
		                }
		            });
		            editor.focus();
		            $(".CodeMirror-scroll").css({"height":"300px","margin":0,"padding":0});
		            $("#onlineEditFileBtn").unbind('click').click(function(){
		                saveDataFunc();
		            });
    			},'json');
    		}
    	});

    },'json');

    var loadT = layer.msg('配置文件路径获取中...',{icon:16,time:0,shade: [0.3, '#000']});
    $.post('/plugins/run', {name:_name, func:func_name,version:version}, function (data) {
        layer.close(loadT);

        var loadT2 = layer.msg('文件内容获取中...',{icon:16,time:0,shade: [0.3, '#000']});
        fileName = data.data;
        $.post('/files/get_body', 'path=' + fileName, function(rdata) {
            layer.close(loadT2);
            if (!rdata.status){
                layer.msg(rdata.msg,{icon:0,time:2000,shade: [0.3, '#000']});
                return;
            }
            $("#textBody").empty().text(rdata.data.data);
            $(".CodeMirror").remove();
            editor = CodeMirror.fromTextArea(document.getElementById("textBody"), {
                extraKeys: {
                    "Ctrl-Space": "autocomplete",
                    "Ctrl-F": "findPersistent",
                    "Ctrl-H": "replaceAll",
                    "Ctrl-S": function() {
                    	saveDataFunc();
                    },
                    "Cmd-S":function() {
						saveDataFunc();
					}
                },
                lineNumbers: true,
                matchBrackets:true,
            });
            editor.focus();
            $(".CodeMirror-scroll").css({"height":"300px","margin":0,"padding":0});
            $("#onlineEditFileBtn").click(function(){
                saveDataFunc();
            });
        },'json');
    },'json');
}

//配置模版列表 --- start
function pluginConfigListTpl(_name, version, config_tpl_func, read_config_tpl_func){
	if ( typeof(version) == 'undefined' ){
		version = '';
	}

    var _config_tpl_func = 'config_tpl';
    if ( typeof(config_tpl_func) != 'undefined' ){
        _config_tpl_func = config_tpl_func;
    }

    var _read_config_tpl_func = 'read_config_tpl';
    if ( typeof(read_config_tpl_func) != 'undefined' ){
        _read_config_tpl_func = read_config_tpl_func;
    }


    var con = '<p style="color: #666; margin-bottom: 7px">提示：Ctrl+F 搜索关键字，Ctrl+G 查找下一个，Ctrl+S 保存，Ctrl+Shift+R 查找替换!</p>\
    			<select id="config_tpl" class="bt-input-text mr20" style="width:30%;margin-bottom: 3px;"></select>\
    			<textarea class="bt-input-text" style="height: 320px; line-height:18px;" id="textBody"></textarea>\
                <button id="onlineEditFileBtn" class="btn btn-success btn-sm" style="margin-top:10px;">保存</button>\
                <ul class="help-info-text c7 ptb15">\
                    <li>此处为'+ _name + version +'主配置文件,若您不了解配置规则,请勿随意修改。</li>\
                </ul>';
    $(".soft-man-con").html(con);

    function getFileName(file){
    	var list = file.split('/');
    	var f = list[list.length-1];
    	return f 
    }

    var editor;
    function saveDataFunc(){
    	$("#textBody").text(editor.getValue());
        pluginConfigSave(fileName);
    }

    function loadTextBody(fileName){
        $.post('/files/get_body', 'path=' + fileName, function(rdata) {
            if (!rdata.status){
                layer.msg(rdata.msg,{icon:0,time:2000,shade: [0.3, '#000']});
                return;
            }
            $("#textBody").empty().text(rdata.data.data);
            $(".CodeMirror").remove();
            editor = CodeMirror.fromTextArea(document.getElementById("textBody"), {
                extraKeys: {
                    "Ctrl-Space": "autocomplete",
                    "Ctrl-F": "findPersistent",
                    "Ctrl-H": "replaceAll",
                    "Ctrl-S": function() {
                    	saveDataFunc();
                    },
                    "Cmd-S": function() {
                    	saveDataFunc();
                    }
                },
                lineNumbers: true,
                matchBrackets:true,
            });
            editor.focus();
            $(".CodeMirror-scroll").css({"height":"300px","margin":0,"padding":0});
            $("#onlineEditFileBtn").click(function(){
                saveDataFunc();
            });
        },'json');
    }



    var fileName = '';
    $.post('/plugins/run',{name:_name, func:_config_tpl_func,version:version}, function(data){
    	var rdata = $.parseJSON(data.data);
    	for (var i = 0; i < rdata.length; i++) {
    		$('#config_tpl').append('<option value="'+rdata[i]+'">'+getFileName(rdata[i])+'</option>');
    	}

    	if (rdata.length>0){
    		loadTextBody(rdata[0]);
    	}

    	$('#config_tpl').change(function(){
    		var selected = $(this).val();
    		fileName = selected;
    
			var loadT = layer.msg('配置模版获取中...',{icon:16,time:0,shade: [0.3, '#000']});

			var _args = JSON.stringify({file:selected});
			$.post('/plugins/run', {name:_name, func:_read_config_tpl_func,version:version,args:_args}, function(data){
				layer.close(loadT);
				var rdata = $.parseJSON(data.data);
				if (!rdata.status){
	                layer.msg(rdata.msg,{icon:0,time:2000,shade: [0.3, '#000']});
	                return;
	            }

				$("#textBody").empty().text(rdata.data);
				$(".CodeMirror").remove();
	            editor = CodeMirror.fromTextArea(document.getElementById("textBody"), {
	                extraKeys: {
	                    "Ctrl-Space": "autocomplete",
	                    "Ctrl-F": "findPersistent",
	                    "Ctrl-H": "replaceAll",
	                    "Ctrl-S": function() {
	                    	saveDataFunc();
	                    },
		                "Cmd-S":function() {
							saveDataFunc();
						}
	                },
	                lineNumbers: true,
	                matchBrackets:true,
	            });
	            editor.focus();
	            $(".CodeMirror-scroll").css({"height":"300px","margin":0,"padding":0});
	            $("#onlineEditFileBtn").unbind('click').click(function(){
	                saveDataFunc();
	            });
			},'json');
    		
    	});

    },'json');
}


//配置保存
function pluginConfigSave(fileName, callback) {
    var data = encodeURIComponent($("#textBody").val());
    var encoding = 'utf-8';
    var loadT = layer.msg('保存中...', {icon: 16,time: 0});
    $.post('/files/save_body', 'data=' + data + '&path=' + fileName + '&encoding=' + encoding, function(rdata) {
        layer.close(loadT);

        showMsg(rdata.msg, function(){
        	if ( rdata.status && typeof(callback) == 'function'){
	        	callback();
	        }
        },{icon: rdata.status ? 1 : 2});
     
    },'json');
}

function pluginInitD(_name, _version, _suffix_name=''){
	if (typeof _version == 'undefined'){
    	_version = '';
    }

    var default_name = 'initd_status';
	if ( _suffix_name != '' ){
		default_name = 'initd_status_'+_suffix_name;
	}

	var loadT = layer.msg('正在获取...', { icon: 16, time: 0, shade: 0.3 });
	$.post('/plugins/run', {name:_name, func:default_name, version : _version}, function(data) {
		layer.close(loadT);
        if( !data.status ){
            layer.msg(data.msg,{icon:0,time:3000,shade: [0.3, '#000']});
            return;
        }
        if( data.data!='ok' && data.data!='fail' ){
            layer.msg(data.data,{icon:0,time:3000,shade: [0.3, '#000']});
            return;
        }
        if (data.data == 'ok'){
            pluginSetInitD(_name, _version, true, _suffix_name);
        } else {
            pluginSetInitD(_name, _version, false, _suffix_name);
        }
    },'json');
}

function pluginSetInitD(_name, _version, status,_suffix_name=''){

	var default_name = (status?'initd_uninstall':'initd_install');
	if ( _suffix_name != '' ){
		default_name = default_name + '_' + _suffix_name;
	}

	var serviceCon ='<p class="status">当前状态：<span>'+(status ? '已加载' : '未加载' )+
        '</span><span style="color: '+
        (status?'#20a53a;':'red;')+
        ' margin-left: 3px;" class="glyphicon ' + (status?'glyphicon glyphicon-play':'glyphicon-pause')+'"></span></p><div class="sfm-opt">\
            <button class="btn btn-default btn-sm" onclick="pluginOpInitD(\''+jsEncode(_name)+'\',\''+jsEncode(_version)+'\',\''+jsEncode(default_name)+'\',\''+jsEncode(_suffix_name)+'\')">'+(status?'卸载':'加载')+'</button>\
        </div>'; 
    $(".soft-man-con").html(serviceCon);
}

function pluginOpInitD(a, _version, b, _suffix_name='') {
    var c = "name=" + a + "&func=" + b + "&version="+_version;
    var d = "";
    b = b.split('_'+_suffix_name)[0];
    switch(b) {
        case "initd_install":d = '加载';break;
        case "initd_uninstall":d = '卸载';break;
    }

    _ver = _version;
    if(_version != ''){
    	_ver = '【' + _version + '】';
    }

    layer.confirm( msgTpl('您真的要{1}{2}{3}服务吗？', [d,a,_ver]), {icon:3,closeBtn: 1}, function() {
        var e = layer.msg(msgTpl('正在{1}{2}{3}服务,请稍候...',[d,a,_ver]), {icon: 16,time: 0});
        $.post("/plugins/run", c, function(g) {
            layer.close(e);
            var f = g.data == 'ok' ? msgTpl('{1}{3}服务已{2}',[a,d,_ver]) : msgTpl('{1}{3}服务{2}失败!',[a,d,_ver]);
            layer.msg(f, {icon: g.data == 'ok' ? 1 : 2});
            
            if ( b == 'initd_install' && g.data == 'ok' ) {
                pluginSetInitD(a, _version, true);
            }else{
                pluginSetInitD(a, _version, false);
            }
            if(g.data != 'ok') {
                layer.msg(g.data, {icon: 2,time: 0,shade: 0.3,shadeClose: true});
            }
        },'json').error(function() {
            layer.close(e);
            layer.msg('系统异常!', {icon: 0});
        });
    })
}


function pluginLogsContent(_name, version, func, line){

	var _this = this;
    if ( typeof(version) == 'undefined' ){
        version = '';
    }

    var func_name = 'error_log';
    if ( typeof(func) != 'undefined' ){
        func_name = func;
    }

    var file_line = 100;
    if ( typeof(line) != 'undefined' ){
        file_line = line;
    }


    var loadT = layer.msg('日志路径获取中...',{icon:16,time:0,shade: [0.3, '#000']});
    $.post('/plugins/run', {name:_name, func:func_name, version:version},function (data) {
        layer.close(loadT);

        try{
        	var jdata = $.parseJSON(data.data);
        	if (!jdata['status']){
        		layer.msg(jdata.msg,{icon:0,time:2000,shade: [0.3, '#000']});
                return;
        	}
		}catch(err){/*console.log(err);*/}
        var content = data.data;
        var h =  parseInt($('.bt-w-menu').css('height')) - 40;
            var ebody = '<textarea readonly="" style="margin: 0px;height: '+h+'px;width: 100%;background-color: #333;color:#fff; padding:0 5px" id="info_log">'+htmlEncode(content)+'</textarea>';
            $(".soft-man-con").html(ebody);
            var ob = document.getElementById('info_log');
            ob.scrollTop = ob.scrollHeight; 
    },'json');
}

function pluginLogs(_name, version, func, line){

	var _this = this;
    if ( typeof(version) == 'undefined' ){
        version = '';
    }

    var func_name = 'error_log';
    if ( typeof(func) != 'undefined' ){
        func_name = func;
    }

    var file_line = 100;
    if ( typeof(line) != 'undefined' ){
        file_line = line;
    }


    var loadT = layer.msg('日志路径获取中...',{icon:16,time:0,shade: [0.3, '#000']});
    $.post('/plugins/run', {name:_name, func:func_name, version:version},function (data) {
        layer.close(loadT);

        try{
        	var jdata = $.parseJSON(data.data);
        	if (!jdata['status']){
        		layer.msg(jdata.msg,{icon:0,time:2000,shade: [0.3, '#000']});
                return;
        	}
		}catch(err){/*console.log(err);*/}


        var loadT2 = layer.msg('文件内容获取中...',{icon:16,time:0,shade: [0.3, '#000']});
        var fileName = data.data;
        $.post('/files/get_last_body', 'path=' + fileName+'&line='+file_line, function(rdata) {
            layer.close(loadT2);
            if (!rdata.status){
                layer.msg(rdata.msg,{icon:0,time:2000,shade: [0.3, '#000']});
                return;
            }
            
            if(rdata.data == '') {
            	rdata.data = '当前没有日志!';
            }

     
            var h =  parseInt($('.bt-w-menu').css('height')) - 40;
            var ebody = '<textarea readonly="" style="margin: 0px;height: '+h+'px;width: 100%;background-color: #333;color:#fff; padding:0 5px" id="info_log">'+rdata.data+'</textarea>';
            $(".soft-man-con").html(ebody);
            var ob = document.getElementById('info_log');
            ob.scrollTop = ob.scrollHeight; 
        },'json');
    },'json');
}


function pluginRollingLogs(_name, version, func, _args, line){
	if ( typeof(version) == 'undefined' ){
        version = '';
    }

    var func_name = 'error_log';
    if ( typeof(func) != 'undefined' ){
        func_name = func;
    }

    var file_line = 100;
    if ( typeof(line) != 'undefined' ){
        file_line = line;
    }

    var reqTimer = null;

    function requestLogs(fileName){
    	$.post('/files/get_last_body', 'path=' + fileName+'&line='+file_line, function(rdata) {
            if (!rdata.status){   
                return;
            }
            
            if(rdata.data == '') {
            	rdata.data = '当前没有日志!';
            }
            var ebody = '<textarea readonly="readonly" style="margin: 0px;width: 100%;height: 360px;background-color: #333;color:#fff; padding:0 5px" id="roll_info_log">'+rdata.data+'</textarea>';
            $("#plugins_rolling_logs").html(ebody);
            var ob = document.getElementById('roll_info_log');
            ob.scrollTop = ob.scrollHeight; 
        },'json');
    }


    layer.open({
        type: 1,
        title: _name + '日志',
        area: '640px',
        end: function(){
        	if (reqTimer){
        		clearInterval(reqTimer);
        	}
        },
        content:'<div class="change-default pd20" id="plugins_rolling_logs">\
        	<textarea readonly="readonly" style="margin: 0px;width: 100%;height: 360px;background-color: #333;color:#fff; padding:0 5px" id="roll_info_log"></textarea>\
        </div>',
        success:function(){
        	$.post('/plugins/run', {name:_name, func:func_name, version:version, args:_args},function (data) {
		    	var fileName = data.data;
		    	requestLogs(fileName);
		    	reqTimer = setInterval(function(){
		    		requestLogs(fileName);
		    	},1000);
		    },'json');
        }
    });
}


function pluginStandAloneLogs(_name, version, func, _args, line){
	if ( typeof(version) == 'undefined' ){
        version = '';
    }

    var func_name = 'error_log';
    if ( typeof(func) != 'undefined' ){
        func_name = func;
    }

    var file_line = 100;
    if ( typeof(line) != 'undefined' ){
        file_line = line;
    }


    layer.open({
        type: 1,
        title: _name + '日志',
        area: '640px',
        content:'<div class="change-default pd20" id="plugins_stand_alone_logs">\
        	<textarea readonly="readonly" style="margin: 0px;width: 100%;height: 360px;background-color: #333;color:#fff; padding:0 5px"></textarea>\
        	</div>'
    });

    $.post('/plugins/run', {name:_name, func:func_name, version:version,args:_args},function (data) {
    	var fileName = data.data;
		$.post('/files/get_last_body', 'path=' + fileName+'&line='+file_line, function(rdata) {
            if (!rdata.status){   
                return;
            }
            
            if(rdata.data == '') {
            	rdata.data = '当前没有日志!';
            }
            var ebody = '<textarea readonly="" style="margin: 0px;width: 100%;height: 360px;background-color: #333;color:#fff; padding:0 5px">'+rdata.data+'</textarea>';
            $("#plugins_stand_alone_logs").html(ebody);
            var ob = document.getElementById('plugins_stand_alone_logs');
            ob.scrollTop = ob.scrollHeight; 
        },'json');
    },'json');
}
/*** 其中功能,针对插件通过库使用 end ***/

$(function() {
	// 登录态轮询: 用 setTimeout 链 + 完成回调替代 setInterval, 防堆积; 页面隐藏时跳过
	(function checkLoginPoll(){
		if (!document.hidden) {
			$.post('/check_login', {}, function(rdata){
				if(!rdata.status){
					location.reload();
				}
			},'json').always(function(){
				setTimeout(checkLoginPoll, 15000);
			});
		} else {
			setTimeout(checkLoginPoll, 15000);
		}
	})();
	autoHeight();
});
$(window).resize(function() {
	autoHeight();
});

/**
 * 统一收敛 layer.msg / layer.confirm 的消息渲染。
 * 面板中大量直接调用 layer.msg(rdata.msg) / layer.confirm(msg), 内容可能包含
 * 用户可控数据(任务名、库名、站点名等), 而 layui 默认按 HTML 渲染, 存在存储型 XSS。
 * 这里在全局入口做一次白名单净化: 保留常用排版标签, 移除事件属性、javascript:
 * 链接和危险样式, 其余标签降级为纯文本。需要完全跳过净化时传 { allowHtml: true }。
 */
function sanitizeMsgHtml(msg){
	if (typeof msg === 'number'){
		msg = String(msg);
	}
	if (typeof msg !== 'string'){
		return msg;
	}

	// 不支持 DOMParser 时退化为纯文本转义, 仅保留换行
	var fallback = htmlEncode(msg).replace(/&lt;br\s*\/?&gt;/gi, '<br>');
	if (typeof DOMParser === 'undefined'){
		return fallback;
	}

	var allowTags = {
		BR: 1, P: 1, SPAN: 1, DIV: 1, A: 1, IMG: 1, HR: 1, B: 1, STRONG: 1,
		I: 1, EM: 1, FONT: 1, PRE: 1, CODE: 1, UL: 1, OL: 1, LI: 1,
		TABLE: 1, THEAD: 1, TBODY: 1, TR: 1, TD: 1, TH: 1
	};
	var allowAttrs = {
		id: 1, style: 1, class: 1, src: 1, width: 1, height: 1,
		align: 1, color: 1, size: 1, target: 1, href: 1
	};

	try {
		var doc = new DOMParser().parseFromString('<div id="__mw_msg_root__">' + msg + '</div>', 'text/html');
		var root = doc.getElementById('__mw_msg_root__');
		if (!root){
			return fallback;
		}

		var nodes = root.querySelectorAll('*');
		for (var i = 0; i < nodes.length; i++){
			var el = nodes[i];
			if (!allowTags[el.tagName]){
				// 非白名单标签整体降级为文本, 避免 script/iframe/svg 等被执行
				if (el.parentNode){
					el.parentNode.replaceChild(doc.createTextNode(el.textContent || ''), el);
				}
				continue;
			}
			for (var j = el.attributes.length - 1; j >= 0; j--){
				var attr = el.attributes[j];
				var name = attr.name.toLowerCase();
				var val = attr.value || '';
				var bad = !allowAttrs[name] || name.indexOf('on') === 0;
				if (!bad && (name === 'href' || name === 'src')){
					// 去掉空白/控制字符后再判断, 防止 java\tscript: 之类绕过
					var norm = val.replace(/[\u0000-\u0020\u00a0]+/g, '').toLowerCase();
					if (norm.indexOf('javascript:') === 0 || norm.indexOf('vbscript:') === 0 || norm.indexOf('data:') === 0){
						bad = true;
					}
				}
				if (!bad && name === 'style' && /url\s*\(|expression\s*\(|javascript\s*:|@import|\\/i.test(val)){
					bad = true;
				}
				if (bad){
					el.removeAttribute(attr.name);
				}
			}
		}
		return root.innerHTML;
	} catch (e) {
		return fallback;
	}
}

(function(){
	if (typeof layer === 'undefined' || layer.__mwMsgPatched){
		return;
	}
	layer.__mwMsgPatched = true;

	var _msg = layer.msg;
	var _confirm = layer.confirm;

	function prepare(content, options){
		if (options && options.allowHtml){
			try {
				delete options.allowHtml;
			} catch (e) {}
			return content;
		}
		return sanitizeMsgHtml(content);
	}

	layer.msg = function(content, options, end){
		return _msg.call(layer, prepare(content, options), options, end);
	};

	layer.confirm = function(content, options, yes, cancel){
		return _confirm.call(layer, prepare(content, options), options, yes, cancel);
	};
})();