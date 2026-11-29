# coding:utf-8

# ---------------------------------------------------------------------------------
# MW-Linux面板
# ---------------------------------------------------------------------------------
# copyright (c) 2018-∞(https://github.com/midoks/mdserver-web) All rights reserved.
# ---------------------------------------------------------------------------------
# Author: midoks <midoks@163.com>
# ---------------------------------------------------------------------------------

# ---------------------------------------------------------------------------------
# 核心方法库 - 插件参数处理
# 说明: 由原 core/mw.py 拆分, 统一通过 core.mw 聚合导出, 使用方式保持不变
# ---------------------------------------------------------------------------------


import os
import json
import re
import shutil

def getPluginArgs():
    """
    统一插件参数解析入口, 替换插件本地 getArgs()
    返回 dict: {key: value, ...}
    """
    import sys
    argv = sys.argv[2:]

    # 自动跳过 version 占位:
    # 插件约定 sys.argv[1]=func, sys.argv[2]=version (可能为空) 或 args 起点
    # 若 argv[0] 没有冒号且不是 JSON 对象开头, 视为 version, 跳过
    if argv and ':' not in argv[0] and not argv[0].lstrip().startswith('{'):
        argv = argv[1:]

    if not argv:
        return {}

    # 场景 1: 整个 JSON dict 作为单个 argv 传入 (老 plugin.py 行为)
    if len(argv) == 1:
        s = argv[0].strip()
        if s.startswith('{'):
            try:
                obj = json.loads(s)
                if isinstance(obj, dict):
                    return obj
            except (ValueError, TypeError):
                pass
        # 老格式 'key:value' 单参数, 或空对象 '{}' (strip 后为空则视为无参)
        stripped = s.strip('{').strip('}')
        if stripped == '':
            return {}

    # 场景 2: key:value argv 列表 (新 plugin.py 拆开后的形态, 或老插件直接传)
    tmp = {}
    for arg in argv:
        if ':' not in arg:
            continue
        k, v = arg.split(':', 1)  # maxsplit=1 保留 value 内的冒号
        tmp[k] = v
    return tmp


def checkPluginArgs(data, ck=[]):
    """
    统一插件参数必填校验, 替换插件本地 checkArgs()
    返回 (True, ok_json) 或 (False, missing_msg_json)
    """
    for i in range(len(ck)):
        if ck[i] not in data:
            return (False, returnJson(False, '参数:(' + ck[i] + ')没有!'))
    return (True, returnJson(True, 'ok'))


# ---------------------------------------------------------------------------------
# 插件 (systemd/init.d) 通用辅助方法
# 说明: 各插件中完全一致的实现收敛于此, 插件保留同名函数做薄封装
# ---------------------------------------------------------------------------------


def getPluginInitdFile(plugin_name):
    """插件的 init.d 文件路径: darwin 用 /tmp, freebsd 用 /etc/rc.d, 其余 /etc/init.d"""
    current_os = getOs()
    if current_os == 'darwin':
        return '/tmp/' + plugin_name
    if current_os.startswith('freebsd'):
        return '/etc/rc.d/' + plugin_name
    return '/etc/init.d/' + plugin_name


def getPluginInitdSysFile(plugin_name):
    """插件 init.d 文件路径(仅区分 Apple 系统)"""
    if isAppleSystem():
        return '/tmp/' + plugin_name
    return '/etc/init.d/' + plugin_name


def getPluginInitdVersionFile(plugin_name, version):
    """带版本号的插件 init.d 文件路径(如 php74)"""
    current_os = getOs()
    if current_os == 'darwin':
        return '/tmp/' + plugin_name
    if current_os.startswith('freebsd'):
        return '/etc/rc.d/' + plugin_name
    return '/etc/init.d/' + plugin_name + version


def getPluginInitdTpl(plugin_name):
    """插件 init.d 模板文件路径"""
    return getPluginDir() + '/' + plugin_name + '/init.d/' + plugin_name + '.tpl'


def getPluginConfigTpl(plugin_name):
    """插件 tpl 目录下的配置模板列表"""
    path = getPluginDir() + '/' + plugin_name + '/tpl'
    path_file = os.listdir(path)
    tmp = []
    for one in path_file:
        tmp.append(path + '/' + one)
    return getJson(tmp)


def getPluginInitdStatus(plugin_name):
    """插件开机自启状态(兼容 freebsd init.d)"""
    current_os = getOs()
    if current_os == 'darwin':
        return 'Apple Computer does not support'

    if current_os.startswith('freebsd'):
        initd_bin = getPluginInitdFile(plugin_name)
        if os.path.exists(initd_bin):
            return 'ok'

    shell_cmd = 'systemctl status ' + plugin_name + ' | grep loaded | grep "enabled;"'
    data = execShell(shell_cmd)
    if data[0] == '':
        return 'fail'
    return 'ok'


def getPluginInitdStatusSimple(plugin_name):
    """插件开机自启状态(仅 systemctl)"""
    if isAppleSystem():
        return 'Apple Computer does not support'

    shell_cmd = 'systemctl status ' + plugin_name + ' | grep loaded | grep "enabled;"'
    data = execShell(shell_cmd)
    if data[0] == '':
        return 'fail'
    return 'ok'


def installPluginInitd(plugin_name, initd_replace=None):
    """插件开机自启安装(兼容 freebsd 模板拷贝)"""
    current_os = getOs()
    if current_os == 'darwin':
        return 'Apple Computer does not support'

    if current_os.startswith('freebsd'):
        source_bin = initd_replace() if callable(initd_replace) else initd_replace
        initd_bin = getPluginInitdFile(plugin_name)
        shutil.copyfile(source_bin, initd_bin)
        execShell('chmod +x ' + initd_bin)
        execShell('sysrc ' + plugin_name + '_enable="YES"')
        return 'ok'

    execShell('systemctl enable ' + plugin_name)
    return 'ok'


def installPluginInitdSimple(plugin_name):
    """插件开机自启安装(仅 systemctl)"""
    if isAppleSystem():
        return 'Apple Computer does not support'

    execShell('systemctl enable ' + plugin_name)
    return 'ok'


def uninstallPluginInitd(plugin_name):
    """插件开机自启卸载(兼容 freebsd init.d)"""
    current_os = getOs()
    if current_os == 'darwin':
        return 'Apple Computer does not support'

    if current_os.startswith('freebsd'):
        initd_bin = getPluginInitdFile(plugin_name)
        os.remove(initd_bin)
        execShell('sysrc ' + plugin_name + '_enable="NO"')
        return 'ok'

    execShell('systemctl disable ' + plugin_name)
    return 'ok'


def uninstallPluginInitdSimple(plugin_name):
    """插件开机自启卸载(仅 systemctl)"""
    if isAppleSystem():
        return 'Apple Computer does not support'

    execShell('systemctl disable ' + plugin_name)
    return 'ok'


def getPidFileFromConf(conf_path):
    """从配置文件读取 pidfile 路径"""
    content = readFile(conf_path)
    rep = r'pidfile\s*(.*)'
    tmp = re.search(rep, content)
    return tmp.groups()[0].strip()
