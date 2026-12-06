# coding:utf-8

# ---------------------------------------------------------------------------------
# MW-Linux面板
# ---------------------------------------------------------------------------------
# copyright (c) 2018-∞(https://github.com/midoks/mdserver-web) All rights reserved.
# ---------------------------------------------------------------------------------
# Author: midoks <midoks@163.com>
# ---------------------------------------------------------------------------------

import re
import json
import os
import time
import urllib.parse

from flask import Blueprint, render_template
from flask import request

from admin import session
from admin.user_login_check import panel_login_required

import core.mw as mw
import utils.config as utils_config

from utils.setting import setting as MwSetting

from .setting import blueprint
import thisdb

# 添加面板书签
@blueprint.route('/add_panel_info', endpoint='add_panel_info', methods=['POST'])
@panel_login_required
def add_panel_info():
    title = request.form.get('title', '')
    url = request.form.get('url', '')
    username = request.form.get('username', '')
    password = request.form.get('password', '')

    # 校验是还是重复
    isAdd = mw.M('panel').where('title=? OR url=?', (title, url)).count()
    if isAdd:
        return mw.returnData(False, '备注或面板地址重复!')
    isRe = mw.M('panel').add('title,url,username,password,click,add_time',
            (title, url, username, password, 0, int(time.time())))
    if isRe:
        return mw.returnData(True, '添加成功!')
    return mw.returnData(False, '添加失败!')

# 取面板书签列表
@blueprint.route('/get_panel_list', endpoint='get_panel_list', methods=['GET','POST'])
@panel_login_required
def get_panel_list():
    data = mw.M('panel').field('id,title,url,username,password,click,add_time').order('click desc').select()
    return mw.returnData(True, 'ok!', data)


# 取本面板快捷登录密钥(用于填写到其它面板的关联面板配置)
@blueprint.route('/get_quick_login_key', endpoint='get_quick_login_key', methods=['GET','POST'])
@panel_login_required
def get_quick_login_key():
    from admin.dashboard.login import getQuickLoginKey
    return mw.returnData(True, 'ok', getQuickLoginKey())


# 重置本面板快捷登录密钥
@blueprint.route('/reset_quick_login_key', endpoint='reset_quick_login_key', methods=['POST'])
@panel_login_required
def reset_quick_login_key():
    from admin.dashboard.login import resetQuickLoginKey
    return mw.returnData(True, '重置成功!', resetQuickLoginKey())


# 开关本面板快捷登录(默认关闭)
@blueprint.route('/set_quick_login', endpoint='set_quick_login', methods=['POST'])
@panel_login_required
def set_quick_login():
    data = thisdb.getOptionByJson('quick_login', default={'open': False})
    data['open'] = not data.get('open', False)
    thisdb.setOption('quick_login', json.dumps(data))
    if data['open']:
        return mw.returnData(True, '开启快捷登录成功!')
    return mw.returnData(True, '关闭快捷登录成功!')


# 一键登录: 用登录密钥向目标面板换取一次性票据, 再让浏览器跳转
@blueprint.route('/panel_quick_login', endpoint='panel_quick_login', methods=['POST'])
@panel_login_required
def panel_quick_login():
    panel_id = request.form.get('id', '').strip()
    info = mw.M('panel').field('id,url,password').where('id=?', (panel_id,)).find()
    if info is None:
        return mw.returnData(False, '指定面板资料不存在!')

    url = (info.get('url') or '').strip().rstrip('/')
    key = (info.get('password') or '').strip()

    from urllib.parse import urlparse
    import ipaddress
    parsed = urlparse(url)
    if parsed.scheme not in ('http', 'https') or not parsed.hostname:
        return mw.returnData(False, '面板地址格式不正确!')
    # 阻断环回地址与云主机元数据服务，防止 SSRF
    try:
        ip = ipaddress.ip_address(parsed.hostname)
        if ip.is_loopback or ip.is_link_local or ip.is_multicast or ip.is_reserved:
            return mw.returnData(False, '不允许连接该地址!')
    except ValueError:
        if parsed.hostname.lower() in ('localhost', 'metadata.google.internal'):
            return mw.returnData(False, '不允许连接该地址!')
    if key == '':
        return mw.returnData(False, '登录密钥不能为空!')

    try:
        import requests
        r = requests.post(url + '/quick_login/ticket',
                          data={'key': key}, timeout=5, verify=True)
        ret = r.json()
    except Exception as e:
        return mw.returnData(False, '连接目标面板失败: ' + str(e))

    if not isinstance(ret, dict) or not ret.get('status'):
        msg = '获取登录票据失败!'
        if isinstance(ret, dict) and ret.get('msg'):
            msg = ret['msg']
        return mw.returnData(False, msg)

    ticket = (ret.get('data') or {}).get('ticket', '')
    if ticket == '':
        return mw.returnData(False, '获取登录票据失败!')

    entry = url + '/quick_login/entry?ticket=' + urllib.parse.quote(ticket)
    return mw.returnData(True, 'ok', {'url': entry})


# 删除面板书签
@blueprint.route('/del_panel_info', endpoint='del_panel_info', methods=['GET','POST'])
@panel_login_required
def del_panel_info():
    panel_id = request.form.get('id', '')
    isExists = mw.M('panel').where('id=?', (panel_id,)).count()
    if not isExists:
        return mw.returnData(False, '指定面板资料不存在!')
    mw.M('panel').where('id=?', (panel_id,)).delete()
    return mw.returnData(True, '删除成功!')


# 设置面板域名
@blueprint.route('/set_panel_info', endpoint='set_panel_info', methods=['POST'])
@panel_login_required
def set_panel_info():
    title = request.form.get('title', '')
    url = request.form.get('url', '')
    username = request.form.get('username', '')
    password = request.form.get('password', '')
    panel_id = request.form.get('id', '')
    # 校验是还是重复
    isSave = mw.M('panel').where('(title=? OR url=?) AND id!=?', (title, url, panel_id)).count()
    if isSave:
        return mw.returnData(False, '备注或面板地址重复!')

    # 更新到数据库
    isRe = mw.M('panel').where('id=?', (panel_id,)).save('title,url,username,password', (title, url, username, password))
    if isRe:
        return mw.returnData(True, '修改成功!')
    return mw.returnData(False, '修改失败!')

