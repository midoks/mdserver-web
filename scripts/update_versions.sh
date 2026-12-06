#!/bin/bash
# -*- coding: utf-8 -*-
#
# 一键同步面板软件商店的软件版本到官方最新版本。
# 官方发布新版本后，运行本脚本即可，无需手工修改 info.json 或安装脚本。
#
# 用法： bash /www/server/mdserver-web/scripts/update_versions.sh
#

cd "$(dirname "$0")/.." || exit 1
ROOT=$(pwd)
source "${ROOT}/scripts/lib_version.sh" 2>/dev/null || {
    echo "版本探测库加载失败"; exit 1; }

# 强制刷新官方探测缓存
mw_ver_refresh

MARIADB_ALL=$(mw_ver_mariadb_all 2>/dev/null | tr '\n' ',' | sed 's/,$//')
MYSQL_ALL=$(mw_ver_mysql_all 2>/dev/null | tr '\n' ',' | sed 's/,$//')
PHP_ALL=""
for m in 8.0 8.1 8.2 8.3 8.4 8.5 8.6; do
    v=$(mw_ver_php "$m" 2>/dev/null) && PHP_ALL="${PHP_ALL}${PHP_ALL:+,}$v"
done
OPENRESTY_VER=$(mw_ver_openresty 2>/dev/null || true)

echo "探测结果："
echo "  MariaDB: ${MARIADB_ALL:-探测失败}"
echo "  MySQL:   ${MYSQL_ALL:-探测失败}"
echo "  PHP:     ${PHP_ALL:-探测失败}"
echo "  OpenResty: ${OPENRESTY_VER:-探测失败}"

[ -z "$MARIADB_ALL" ] && [ -z "$MYSQL_ALL" ] && [ -z "$PHP_ALL" ] && [ -z "$OPENRESTY_VER" ] && {
    echo "官方版本探测全部失败（网络问题），保留现有配置"; exit 1; }

python3 - "$MARIADB_ALL" "$MYSQL_ALL" "$PHP_ALL" "$OPENRESTY_VER" <<'PY' || exit 1
import json, sys, os

mariadb_all = [x for x in sys.argv[1].split(',') if x]
mysql_all   = [x for x in sys.argv[2].split(',') if x]
php_all     = [x for x in sys.argv[3].split(',') if x]
openresty   = sys.argv[4].strip()

def load(path):
    try:
        with open(path, encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        print('  跳过 %s: %s' % (path, e))
        return None

def save(path, data):
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(data, f, ensure_ascii=False, indent='\t')
    print('  已更新 %s' % path)

def update_db(path, versions, dir_names):
    """数据库类：只接受有对应安装脚本的版本，合并而非清空，避免探测失败导致入口消失。"""
    if not versions:
        return
    data = load(path)
    if data is None:
        return
    valid = []
    for v in versions:
        series = '.'.join(v.split('.')[:2])
        if any(os.path.isdir(os.path.join(base, series)) for base in dir_names):
            valid.append(v)
        else:
            print('  跳过无安装脚本的版本: %s' % v)
    if not valid:
        return
    old = data.get('updates', [])
    data['updates'] = list(dict.fromkeys(old + valid))
    data['versions'] = sorted(set('.'.join(v.split('.')[:2]) for v in data['updates']),
                              key=lambda x: tuple(int(i) for i in x.split('.')))
    save(path, data)

def merge_updates(path, versions):
    """通用：合并探测到的新版本到 updates，不删除已有条目。"""
    if not versions:
        return
    data = load(path)
    if data is None:
        return
    data['updates'] = list(dict.fromkeys(data.get('updates', []) + versions))
    save(path, data)

db_dirs = ('plugins/mysql/versions', 'plugins/mysql-community/versions')
update_db('plugins/mariadb/info.json', mariadb_all, ('plugins/mariadb/versions',))
update_db('plugins/mysql/info.json', mysql_all, db_dirs)
update_db('plugins/mysql-community/info.json', mysql_all, db_dirs)
merge_updates('plugins/php/info.json', php_all)
if openresty:
    merge_updates('plugins/openresty/info.json', [openresty])
PY

echo "=== 同步完成 ==="
echo "安装脚本会在运行时再次自动探测最新版本，无需手动改版本号。"
[ -f /etc/rc.d/init.d/mw ] && /etc/rc.d/init.d/mw restart >/dev/null 2>&1 && echo "面板已重启"
