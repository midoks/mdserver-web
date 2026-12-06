#!/bin/bash
# -*- coding: utf-8 -*-
#
# mdserver-web 统一安全下载库
#
# 设计目标：
#   1. 优先从源地址（GitHub / 官方源）下载
#   2. 重试次数与超时时间加长，适应国内网络
#   3. 下载后做格式 + 最小体积 + 完整性校验，残缺文件绝不视为成功
#   4. 校验失败自动删除并重新下载（解决"下载几KB被误判已完成"的问题）
#   5. 全部重试失败后，自动降级到代理 / 国内镜像
#
# 用法：
#   source /www/server/mdserver-web/scripts/lib_download.sh
#   mw_download <主URL> <输出文件> <最小KB> <格式> [镜像URL...]
#   mw_download_github <GitHub URL> <输出文件> <最小KB> <格式> [镜像URL...]
#   mw_valid_file <文件> <最小KB> <格式>
#
# 格式 type 取值： gz | xz | zip | tar | any
#   gz  : gzip 魔数 1f8b + gzip -t 完整性测试
#   xz  : xz 魔数 fd377a585a00 + xz -t 完整性测试
#   zip : zip 魔数 504b0304 + unzip -t 完整性测试
#   tar : 仅检查体积（tar 无魔数）
#   any : 仅检查体积与非空
#

# ---------------- 可调参数（可用环境变量覆盖） ----------------
MW_RETRY=${MW_RETRY:-5}                       # 单个地址重试次数
MW_RETRY_DELAY=${MW_RETRY_DELAY:-3}           # 每次重试间隔秒
MW_CONNECT_TIMEOUT=${MW_CONNECT_TIMEOUT:-30}  # 连接超时
MW_MAX_TIME=${MW_MAX_TIME:-3600}              # 单次下载最长 1 小时（适配 GB 级包）
MW_MIN_KB=${MW_MIN_KB:-1024}                  # 默认最小体积 1MB

# GitHub 代理链（直连失败后依次尝试）
MW_GH_PROXIES=(
    "https://ghfast.top/https://"
    "https://gh-proxy.com/"
    "https://ghproxy.net/https://"
    "https://github.do/https://"
    "https://gh.llkk.cc/https://"
    "https://gh.felicity.ac.cn/https://"
)

MW_LOG_PREFIX="[mw-download]"

mw_log() { echo -e "${MW_LOG_PREFIX} $*"; }

# ---------------------------------------------------------------
# mw_verify_file <file> <min_kb> <type>
# 校验文件是否完整可用。成功返回 0，失败返回 1。
# ---------------------------------------------------------------
mw_verify_file() {
    local file="$1" min_kb="${2:-$MW_MIN_KB}" type="${3:-any}"
    [ -f "$file" ] || return 1
    [ -s "$file" ] || return 1

    local size
    size=$(wc -c < "$file" 2>/dev/null | tr -d ' ')
    [ -n "$size" ] || return 1
    if [ "$size" -lt "$((min_kb * 1024))" ]; then
        mw_log "校验失败：文件仅 ${size} 字节（期望至少 $((min_kb * 1024)) 字节）-> $file"
        return 1
    fi

    local magic
    case "$type" in
        gz|tgz)
            magic=$(od -An -tx1 -N2 "$file" 2>/dev/null | tr -d ' \n')
            if [ "$magic" != "1f8b" ]; then
                mw_log "校验失败：不是 gzip 格式（magic=$magic）-> $file"
                return 1
            fi
            if ! gzip -t "$file" >/dev/null 2>&1; then
                mw_log "校验失败：gzip 完整性测试未通过 -> $file"
                return 1
            fi
            ;;
        xz|txz)
            magic=$(od -An -tx1 -N6 "$file" 2>/dev/null | tr -d ' \n')
            if [ "$magic" != "fd377a585a00" ]; then
                mw_log "校验失败：不是 xz 格式（magic=$magic）-> $file"
                return 1
            fi
            if ! xz -t "$file" >/dev/null 2>&1; then
                mw_log "校验失败：xz 完整性测试未通过 -> $file"
                return 1
            fi
            ;;
        zip)
            magic=$(od -An -tx1 -N4 "$file" 2>/dev/null | tr -d ' \n')
            if [ "$magic" != "504b0304" ]; then
                mw_log "校验失败：不是 zip 格式（magic=$magic）-> $file"
                return 1
            fi
            if command -v unzip >/dev/null 2>&1 && ! unzip -t "$file" >/dev/null 2>&1; then
                mw_log "校验失败：zip 完整性测试未通过 -> $file"
                return 1
            fi
            ;;
        tar|any)
            : # 仅体积校验
            ;;
        *)
            mw_log "校验失败：未知格式类型 $type"
            return 1
            ;;
    esac
    return 0
}

# 对已有文件做校验，有效返回 0（可用于替换 if [ ! -f xxx ]）
mw_valid_file() {
    mw_verify_file "$@"
}

# ---------------------------------------------------------------
# mw_fetch_once <url> <out> <min_kb> <type>
# 对单个 URL 做带重试的下载；每次下载后立即校验，失败即删除重来。
# ---------------------------------------------------------------
mw_fetch_once() {
    local url="$1" out="$2" min_kb="${3:-$MW_MIN_KB}" type="${4:-any}"
    local tmp="${out}.part.$$"
    local i

    # 支持断点续传：若上次留下 .part 且通过校验，直接采用
    if mw_verify_file "$tmp" "$min_kb" "$type" >/dev/null 2>&1; then
        mv -f "$tmp" "$out"
        mw_log "复用上次下载的完整分片 -> $out"
        return 0
    fi
    rm -f "$tmp"

    for i in $(seq 1 "$MW_RETRY"); do
        mw_log "下载 [$i/$MW_RETRY] $url"
        curl -fL --retry 2 --retry-delay "$MW_RETRY_DELAY" \
             --connect-timeout "$MW_CONNECT_TIMEOUT" \
             --max-time "$MW_MAX_TIME" \
             -o "$tmp" "$url" 2>/dev/null
        local rc=$?
        if [ "$rc" -eq 0 ] && mw_verify_file "$tmp" "$min_kb" "$type"; then
            mv -f "$tmp" "$out"
            mw_log "下载成功并校验通过：$(du -h "$out" 2>/dev/null | cut -f1) -> $out"
            return 0
        fi
        mw_log "第 $i 次失败（curl=$rc），删除残缺文件后重试"
        rm -f "$tmp"
        [ "$i" -lt "$MW_RETRY" ] && sleep "$MW_RETRY_DELAY"
    done
    rm -f "$tmp"
    return 1
}

# ---------------------------------------------------------------
# mw_download <主URL> <输出文件> <最小KB> <格式> [备用URL...]
# 依次尝试主 URL 与所有备用 URL，任一成功即返回。
# 若输出文件已存在且校验通过，直接跳过。
# ---------------------------------------------------------------
mw_download() {
    local url="$1" out="$2" min_kb="${3:-$MW_MIN_KB}" type="${4:-any}"
    shift 4
    local backups=("$@")
    local u

    if mw_verify_file "$out" "$min_kb" "$type" >/dev/null 2>&1; then
        mw_log "文件已存在且校验通过，跳过下载 -> $out"
        return 0
    fi
    if [ -f "$out" ]; then
        mw_log "已有文件校验失败，删除后重新下载 -> $out"
        rm -f "$out"
    fi

    mkdir -p "$(dirname "$out")" 2>/dev/null

    for u in "$url" "${backups[@]}"; do
        [ -z "$u" ] && continue
        if mw_fetch_once "$u" "$out" "$min_kb" "$type"; then
            return 0
        fi
        mw_log "该地址全部重试失败，尝试下一个源"
    done

    mw_log "错误：所有下载源均失败 -> $out"
    return 1
}

# ---------------------------------------------------------------
# mw_download_github <GitHub URL> <输出文件> <最小KB> <格式> [镜像URL...]
# GitHub 直连优先；失败后自动轮换代理；最后尝试传入的国内镜像。
# ---------------------------------------------------------------
mw_download_github() {
    local url="$1" out="$2" min_kb="${3:-$MW_MIN_KB}" type="${4:-any}"
    shift 4
    local mirrors=("$@")
    local proxy prefix p

    if mw_verify_file "$out" "$min_kb" "$type" >/dev/null 2>&1; then
        mw_log "文件已存在且校验通过，跳过下载 -> $out"
        return 0
    fi

    # 1) GitHub 直连（优先）
    if mw_fetch_once "$url" "$out" "$min_kb" "$type"; then
        return 0
    fi

    # 2) GitHub 代理链
    if [[ "$url" == *"github.com/"* ]]; then
        prefix="${url#https://github.com/}"
        for p in "${MW_GH_PROXIES[@]}"; do
            mw_log "直连失败，尝试代理：${p}"
            if mw_fetch_once "${p}${prefix}" "$out" "$min_kb" "$type"; then
                return 0
            fi
        done
    fi

    # 3) 国内镜像
    for p in "${mirrors[@]}"; do
        [ -z "$p" ] && continue
        mw_log "代理失败，尝试国内镜像：$p"
        if mw_fetch_once "$p" "$out" "$min_kb" "$type"; then
            return 0
        fi
    done

    mw_log "错误：GitHub 直连、代理、镜像全部失败 -> $out"
    return 1
}
