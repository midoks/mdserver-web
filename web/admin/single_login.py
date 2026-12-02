# coding:utf-8

# ---------------------------------------------------------------------------------
# MW-Linux面板
# ---------------------------------------------------------------------------------
# copyright (c) 2018-∞(https://github.com/midoks/mdserver-web) All rights reserved.
# ---------------------------------------------------------------------------------
# Author: midoks <midoks@163.com>
# ---------------------------------------------------------------------------------

# 单点登录: 开启后同一时间只允许一个面板会话, 新登录会让其它会话失效

import hmac
import secrets

from admin import session

import core.mw as mw
import thisdb

OPTION_NAME = 'single_login'
TOKEN_OPTION = 'single_login_token'


def isEnabled():
    """单点登录总开关, 默认开启"""
    data = thisdb.getOptionByJson(OPTION_NAME, default={'open': True})
    if not data:
        return True
    return bool(data.get('open', True))


def getCurrentToken():
    # 直接查库, 不用 thisdb 的 5 秒缓存, 保证新登录能立即挤掉旧会话
    token = mw.M('option').field('name').where(
        'name=? and type=?', (TOKEN_OPTION, 'common')).getField('value')
    return token or ''


def loginBind():
    """登录成功后调用: 轮换 token, 当前会话成为唯一有效会话"""
    if not isEnabled():
        return ''
    token = secrets.token_hex(16)
    thisdb.setOption(TOKEN_OPTION, token)
    session['sso'] = token
    return token


def verifySession():
    """校验当前会话是否仍然有效(未被新登录挤下线)"""
    if not isEnabled():
        return True

    sid = session.get('sso', '')
    if sid == '':
        return False

    token = getCurrentToken()
    if token == '':
        return False
    return hmac.compare_digest(str(sid), str(token))
