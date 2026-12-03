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
    # 走 thisdb 缓存(5 秒): loginBind 里 setOption 会主动失效该 key,
    # 单 worker 下缓存为进程内共享, 新登录仍能立即挤掉旧会话。
    # 原先每次直查库, 一个请求内 isLogined 多次调用会产生 3~4 次重复 SQL。
    token = thisdb.getOption(TOKEN_OPTION, default='')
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
