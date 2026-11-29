# coding:utf-8

# ---------------------------------------------------------------------------------
# MW-Linux面板
# ---------------------------------------------------------------------------------
# copyright (c) 2018-∞(https://github.com/midoks/mdserver-web) All rights reserved.
# ---------------------------------------------------------------------------------
# Author: midoks <midoks@163.com>
# ---------------------------------------------------------------------------------

# ---------------------------------------------------------------------------------
# 核心方法库 - shell 执行与参数校验
# 说明: 由原 core/mw.py 拆分, 统一通过 core.mw 聚合导出, 使用方式保持不变
# ---------------------------------------------------------------------------------


import shlex
import subprocess
import re

def quote(value):
    """shell 参数转义, 插件统一使用, 避免拼接命令时被注入"""
    return shlex.quote(str(value))


# 权限位与属主参数校验: 只允许合法值, 防止参数被拼进 shell 命令


def isValidAccessMode(access):
    return re.fullmatch(r'[0-7]{3,4}', access or '') is not None


def isValidUserName(user):
    # 允许 Debian-exim、user.name 等真实系统用户名, 但禁止空白与 shell 元字符
    return re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9_.-]{0,63}', user or '') is not None


def sqlValue(value):
    """生成 SQL 字符串字面量(含单引号), 用于无法参数化的标识符/账号等位置"""
    return "'" + str(value).replace('\\', '\\\\').replace("'", "''") + "'"


def sqlIdent(value):
    """生成 MySQL 反引号标识符, 内部反引号加倍转义"""
    return "`" + str(value).replace("`", "``") + "`"


def execShell(cmdstring, cwd=None, timeout=None, shell=True):

    if shell:
        cmdstring_list = cmdstring
    else:
        cmdstring_list = shlex.split(cmdstring)

    sub = subprocess.Popen(cmdstring_list, cwd=cwd, stdin=subprocess.PIPE,
                           shell=shell, bufsize=4096, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    # 用 communicate(timeout) 替代 poll+sleep 忙等:
    # 子进程一结束 OS 立即唤醒, 去掉最多 100ms 的轮询延迟; 超时由 OS 精确控制
    try:
        data = sub.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        sub.kill()
        sub.communicate()  # 收割子进程, 避免僵尸
        raise Exception("Timeout：%s" % cmdstring)

    success = data[0]
    error = data[1]
    # python3 fix 返回byte数据
    if isinstance(success, bytes):
        # success = str(success, encoding='utf-8')
        try:
            success = success.decode('utf-8')
        except Exception as e:
            success = str(e)

    if isinstance(error, bytes):
        # error = str(error, encoding='utf-8')
        try:
            error = error.decode('utf-8')
        except Exception as e:
            error = str(e)
    return (success, error)


def checkBinExist(name):
    d = execShell('command -v ' + name)
    if d[0] != '':
        return True
    return False
