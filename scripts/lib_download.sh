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
# 进度：下载时显示 curl 原生进度条（百分比/已下载/速度/剩余时间）。
# 续传：遇到不支持 Range 的服务器（curl 18/22/33）自动删除分片改为完整下载，
#       避免 GitHub archive 重定向到 codeload 后 -C - 反复失败卡死。
#

# ---------------- 可调参数（可用环境变量覆盖） ----------------
MW_RETRY=${MW_RETRY:-5}                       # 单个地址重试次数
MW_RETRY_DELAY=${MW_RETRY_DELAY:-3}           # 每次重试间隔秒
MW_CONNECT_TIMEOUT=${MW_CONNECT_TIMEOUT:-30}  # 连接超时
MW_MAX_TIME=${MW_MAX_TIME:-3600}              # 单次下载最长 1 小时（适配 GB 级包）
MW_TOTAL_TIMEOUT=${MW_TOTAL_TIMEOUT:-900}     # 单个地址总体 deadline，防止多源重试无限挂起
MW_MIN_KB=${MW_MIN_KB:-1024}                  # 默认最小体积 1MB

# GitHub 代理链（直连失败后依次尝试）
# 所有前缀必须同时包含协议与 /https://，拼接时保留 github.com/ 部分
MW_GH_PROXIES=(
    "https://ghfast.top/https://"
    "https://gh-proxy.com/https://"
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
# mw_verify_sha256 <file> <expected>
# 期望值来自官方发布的 .sha256/.md5 文件时做严格比对。
# expected 为空表示官方未提供校验和，直接返回 0。
# ---------------------------------------------------------------
mw_verify_sha256() {
    local file="$1" expected="$2" actual
    [ -f "$file" ] || return 1
    [ -n "$expected" ] || return 0
    actual=$(sha256sum "$file" 2>/dev/null | awk '{print $1}')
    [ -n "$actual" ] || actual=$(shasum -a 256 "$file" 2>/dev/null | awk '{print $1}')
    expected=$(printf '%s' "$expected" | tr 'A-Z' 'a-z' | tr -d ' \n')
    if [ "$actual" != "$expected" ]; then
        mw_log "校验失败：SHA256 不匹配（期望 $expected，实际 $actual）"
        return 1
    fi
    return 0
}

# ---------------------------------------------------------------
# mw_fetch_once <url> <out> <min_kb> <type> [expected_sha256]
# 对单个 URL 做带重试的下载；支持断点续传，失败即删除残包重下。
# ---------------------------------------------------------------
mw_fetch_once() {
    local url="$1" out="$2" min_kb="${3:-$MW_MIN_KB}" type="${4:-any}" sha="${5:-}"
    local tmp="${out}.part" i remain mt rc

    # 复用上次留下的完整分片（固定文件名，跨进程可用）
    if mw_verify_file "$tmp" "$min_kb" "$type" >/dev/null 2>&1 && \
       mw_verify_sha256 "$tmp" "$sha" >/dev/null 2>&1; then
        mv -f "$tmp" "$out"
        mw_log "复用上次下载的完整分片 -> $out"
        return 0
    fi

    local deadline=$((SECONDS + MW_TOTAL_TIMEOUT))
    for i in $(seq 1 "$MW_RETRY"); do
        [ "$SECONDS" -ge "$deadline" ] && { mw_log "总体超时（${MW_TOTAL_TIMEOUT}s）-> $url"; return 1; }
        remain=$((deadline - SECONDS))
        mt=$MW_MAX_TIME
        [ "$remain" -lt "$mt" ] && mt=$remain

        mw_log "下载 [$i/$MW_RETRY] $url"
        # 分片存在时尝试断点续传；curl 18/22/33/34 表示服务器不支持 Range 或远端已变，
        # 此时必须删除分片从头下载，否则会一直卡在 Range 错误（典型：GitHub archive）
        if [ -s "$tmp" ]; then
            curl -fL --progress-bar -C - --retry 2 --retry-delay "$MW_RETRY_DELAY" \
                 --connect-timeout "$MW_CONNECT_TIMEOUT" --max-time "$mt" \
                 -o "$tmp" "$url"
            rc=$?
            case "$rc" in
                18|22|33|34)
                    mw_log "服务器不支持断点续传或远端已变化（curl=$rc），删除分片改为完整下载"
                    rm -f "$tmp"
                    curl -fL --progress-bar --retry 2 --retry-delay "$MW_RETRY_DELAY" \
                         --connect-timeout "$MW_CONNECT_TIMEOUT" --max-time "$mt" \
                         -o "$tmp" "$url"
                    rc=$?
                    ;;
            esac
        else
            rm -f "$tmp"
            curl -fL --progress-bar --retry 2 --retry-delay "$MW_RETRY_DELAY" \
                 --connect-timeout "$MW_CONNECT_TIMEOUT" --max-time "$mt" \
                 -o "$tmp" "$url"
            rc=$?
        fi
        echo ""  # 进度条结束后换行，避免后续日志与进度条同一行
        if [ "$rc" -eq 0 ] && mw_verify_file "$tmp" "$min_kb" "$type" && \
           mw_verify_sha256 "$tmp" "$sha"; then
            mv -f "$tmp" "$out"
            mw_log "下载成功并校验通过：$(du -h "$out" 2>/dev/null | cut -f1) -> $out"
            return 0
        fi
        # 校验失败说明内容已损坏，必须删除残包；仅网络失败时保留分片供续传
        if [ "$rc" -eq 0 ]; then
            mw_log "第 $i 次校验失败，删除损坏文件后重试"
            rm -f "$tmp"
        else
            mw_log "第 $i 次网络失败（curl=$rc），保留分片用于断点续传"
        fi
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
        if mw_fetch_once "$u" "$out" "$min_kb" "$type" "${MW_EXPECT_SHA256:-}"; then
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
    if mw_fetch_once "$url" "$out" "$min_kb" "$type" "${MW_EXPECT_SHA256:-}"; then
        return 0
    fi

    # 2) GitHub 代理链
    # 保留 github.com/ 部分，代理前缀自带 /https://
    if [[ "$url" == *"github.com/"* ]]; then
        prefix="${url#https://}"
        for p in "${MW_GH_PROXIES[@]}"; do
            mw_log "直连失败，尝试代理：${p}"
            if mw_fetch_once "${p}${prefix}" "$out" "$min_kb" "$type" "${MW_EXPECT_SHA256:-}"; then
                return 0
            fi
        done
    fi

    # 3) 国内镜像
    for p in "${mirrors[@]}"; do
        [ -z "$p" ] && continue
        mw_log "代理失败，尝试国内镜像：$p"
        if mw_fetch_once "$p" "$out" "$min_kb" "$type" "${MW_EXPECT_SHA256:-}"; then
            return 0
        fi
    done

    mw_log "错误：GitHub 直连、代理、镜像全部失败 -> $out"
    return 1
}
