#!/bin/bash
# -*- coding: utf-8 -*-
#
# mdserver-web 软件版本自动探测库
#
# 目标：官方发布新版本后，无需手动修改脚本或 info.json。
#       安装脚本在运行时调用本库，自动取对应系列的最新稳定版本。
#
# 提供函数：
#   mw_ver_mariadb <分支>        如 13.1 -> 13.1.2   （官方 archive 优先，阿里云兜底）
#   mw_ver_mariadb_all           输出所有稳定分支
#   mw_ver_mysql <系列>          如 8.4 -> 8.4.13   （MySQL 官网）
#   mw_ver_mysql_all             输出所有可用系列
#   mw_ver_php <主版本>          如 8.6 -> 8.6.0    （php.net 官方 JSON）
#   mw_ver_openresty             如 1.31.9.1        （openresty.org）
#   mw_ver_refresh               清空探测缓存，强制重新获取
#
# 下载顺序统一为：官方源 -> 代理 -> 国内镜像；本库只负责探测官方版本号。
#
# 探测结果缓存 6 小时，避免每次安装都联网。
#

MW_VER_CACHE_DIR=${MW_VER_CACHE_DIR:-/tmp/mw-version-cache}
MW_VER_CACHE_TTL=${MW_VER_CACHE_TTL:-21600}   # 6 小时

# MariaDB 稳定分支（新分支出现频率远低于补丁版；可用环境变量覆盖）
MW_MARIADB_STABLE_BRANCHES=${MW_MARIADB_STABLE_BRANCHES:-"10.11 11.4 11.8 12.3 13.0 13.1 13.2"}
MW_MYSQL_SERIES=${MW_MYSQL_SERIES:-"8.0 8.4 9.7 26.7 26.10"}

mkdir -p "$MW_VER_CACHE_DIR" 2>/dev/null

mw_ver_refresh() { rm -rf "$MW_VER_CACHE_DIR" 2>/dev/null; mkdir -p "$MW_VER_CACHE_DIR"; }

# 带缓存的取远程内容；第一个 URL 是官方源，其余为备用镜像
_mw_ver_fetch() {
    local key="$1" cache="$MW_VER_CACHE_DIR/$1.cache" age=0 mt body u
    shift 2
    if [ -f "$cache" ]; then
        mt=$(stat -c %Y "$cache" 2>/dev/null || stat -f %m "$cache" 2>/dev/null || echo 0)
        age=$(( $(date +%s) - mt ))
        [ "$age" -lt "$MW_VER_CACHE_TTL" ] && { cat "$cache"; return 0; }
    fi
    for u in "$@"; do
        [ -z "$u" ] && continue
        body=$(curl -fsSL --connect-timeout 20 --max-time 45 "$u" 2>/dev/null) || continue
        [ -n "$body" ] || continue
        printf '%s' "$body" > "$cache"
        printf '%s' "$body"
        return 0
    done
    return 1
}

# MariaDB：官方 archive 目录优先，阿里云镜像兜底，取指定分支最新补丁版
mw_ver_mariadb() {
    local branch="$1" body vers
    body=$(_mw_ver_fetch "mariadb" \
        "https://archive.mariadb.org/" \
        "https://mirrors.aliyun.com/mariadb/") || return 1
    vers=$(printf '%s' "$body" | grep -oE 'mariadb-[0-9]+\.[0-9]+\.[0-9]+' \
           | sed 's|mariadb-||' | grep -E "^${branch//./\\.}\\." | sort -uV | tail -1)
    [ -n "$vers" ] || return 1
    echo "$vers"
}

mw_ver_mariadb_all() {
    local b v
    for b in $MW_MARIADB_STABLE_BRANCHES; do
        v=$(mw_ver_mariadb "$b") && echo "$v"
    done
}

# MySQL：从官网下载页解析指定系列的最新版本
mw_ver_mysql() {
    local series="$1" body ver
    body=$(_mw_ver_fetch "mysql" "https://dev.mysql.com/downloads/mysql/") || return 1
    # 支持 8.0.46 / 9.7.4 / 26.10.0.1 这类三段四段版本号
    ver=$(printf '%s' "$body" | grep -oE "${series//./\\.}\\.[0-9]+(\\.[0-9]+)?" \
          | sort -uV | tail -1)
    [ -n "$ver" ] || return 1
    echo "$ver"
}

mw_ver_mysql_all() {
    local s v
    for s in $MW_MYSQL_SERIES; do
        v=$(mw_ver_mysql "$s") && echo "$v"
    done
}

# PHP：官方 releases JSON
mw_ver_php() {
    local major="$1" body ver
    body=$(_mw_ver_fetch "php" "https://www.php.net/releases/?json") || return 1
    ver=$(printf '%s' "$body" | grep -oE "php-${major//./\\.}\\.[0-9]+\\.tar\\.(gz|xz)" \
          | head -1 | sed -E 's/^php-//; s/\.tar\.(gz|xz)$//')
    [ -n "$ver" ] || return 1
    echo "$ver"
}

# OpenSSL：官网 source 目录（OpenResty 编译依赖）
mw_ver_openssl() {
    local body ver
    body=$(_mw_ver_fetch "openssl" "https://www.openssl.org/source/") || return 1
    ver=$(printf '%s' "$body" | grep -oE 'openssl-[0-9]+\.[0-9]+\.[0-9]+\.tar\.gz' \
          | sed 's/^openssl-//; s/\.tar\.gz$//' | sort -uV | tail -1)
    [ -n "$ver" ] || return 1
    echo "$ver"
}

# OpenResty：官网下载目录
mw_ver_openresty() {
    local body ver
    body=$(_mw_ver_fetch "openresty" "https://openresty.org/download/") || return 1
    ver=$(printf '%s' "$body" | grep -oE 'openresty-[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+' \
          | sed 's/openresty-//' | sort -uV | tail -1)
    [ -n "$ver" ] || return 1
    echo "$ver"
}
