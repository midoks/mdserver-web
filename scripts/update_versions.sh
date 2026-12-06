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

echo "探测结果："
echo "  MariaDB: ${MARIADB_ALL:-探测失败}"
echo "  MySQL:   ${MYSQL_ALL:-探测失败}"

[ -z "$MARIADB_ALL" ] && [ -z "$MYSQL_ALL" ] && {
    echo "官方版本探测全部失败（网络问题），保留现有配置"; exit 1; }

python3 - "$MARIADB_ALL" "$MYSQL_ALL" <<'PY'
import json, sys, re, os

mariadb_all = [x for x in sys.argv[1].split(',') if x]
mysql_all   = [x for x in sys.argv[2].split(',') if x]

def update(path, versions):
    if not versions:
        return
    try:
        data = json.load(open(path, encoding='utf-8'))
    except Exception as e:
        print('  跳过 %s: %s' % (path, e))
        return
    old = data.get('updates', [])
    data['updates'] = versions
    # versions 列表保留官方仍在维护的系列（取版本号前两段）
    data['versions'] = sorted(set('.'.join(v.split('.')[:2]) for v in versions),
                              key=lambda x: tuple(int(i) for i in x.split('.')))
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(data, f, ensure_ascii=False, indent='\t')
    print('  已更新 %s: %s' % (path, ', '.join(versions)))
    print('    旧版本 %s -> 新版本 %s' % (', '.join(old), ', '.join(versions)))

update('plugins/mariadb/info.json', mariadb_all)
update('plugins/mysql/info.json', mysql_all)
update('plugins/mysql-community/info.json', mysql_all)
PY

echo "=== 同步完成 ==="
echo "安装脚本会在运行时再次自动探测最新版本，无需手动改版本号。"
[ -f /etc/rc.d/init.d/mw ] && /etc/rc.d/init.d/mw restart >/dev/null 2>&1 && echo "面板已重启"
