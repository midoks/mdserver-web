# coding:utf-8

# ---------------------------------------------------------------------------------
# MW-Linux面板
# ---------------------------------------------------------------------------------
# copyright (c) 2018-∞(https://github.com/midoks/mdserver-web) All rights reserved.
# ---------------------------------------------------------------------------------
# Author: midoks <midoks@163.com>
# ---------------------------------------------------------------------------------

import json
import secrets

import core.mw as mw
import thisdb


def init_option():
    thisdb.setOption('title', '夸父面板')
    thisdb.setOption('recycle_bin', 'open')
    thisdb.setOption('template', 'default')

    # SSL邮件地址
    thisdb.setOption('ssl_email', '')

    # 后台面板是否关闭
    thisdb.setOption('admin_close', 'no')

    # 未认证状态码
    thisdb.setOption('unauthorized_status', '0')

    # 调式模式,默认关闭
    thisdb.setOption('debug', 'close')

    # basic auth 配置
    thisdb.setOption('basic_auth', json.dumps({'open':False}))

    # 二步验证|默认关闭
    thisdb.setOption('two_step_verification', json.dumps({'open':False}))

    # 单点登录|默认开启
    thisdb.setOption('single_login', json.dumps({'open':True}))

    # 强制安全路径|默认关闭
    thisdb.setOption('force_safe_path', json.dumps({'open':False}))

    # 登录有效期|默认7天, 单位秒
    thisdb.setOption('login_expire', str(7 * 24 * 60 * 60))

    # 开启后台任务
    # thisdb.setOption('run_bg_task', 'close')

    # 首页展示初始化
    thisdb.setOption('display_index', '[]')

    # 监控默认配置
    thisdb.setOption('monitor_status', 'open', type='monitor')
    thisdb.setOption('monitor_day', '30', type='monitor')
    thisdb.setOption('monitor_only_netio', 'open', type='monitor')

    # 初始化安全路径
    thisdb.setOption('admin_path', mw.getRandomString(8))

    # API是否开启|默认关闭
    thisdb.setOption('panel_api', json.dumps({'open':False}))

    # 获取服务器IP
    ip = mw.getLocalIp()
    thisdb.setOption('server_ip', ip)

    # 默认备份目录
    thisdb.setOption('backup_path', mw.getFatherDir()+'/backup')
    # 默认站点目录
    thisdb.setOption('site_path', mw.getFatherDir()+'/wwwroot')

    # SECRET_KEY
    thisdb.setOption('secret_key', secrets.token_hex(24))

    # 异步邮件通知
    thisdb.setOption('notify_email', json.dumps({'open':False}), type='notify')
    # 异步Telegram Bot 通知
    thisdb.setOption('notify_tgbot', json.dumps({'open':False}), type='notify')
    
    return True