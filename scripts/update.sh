#!/bin/bash
PATH=/bin:/sbin:/usr/bin:/usr/sbin:/usr/local/bin:/usr/local/sbin:~/bin:/opt/homebrew/bin
export PATH

RED='\033[31m'
GREEN='\033[32m'
YELLOW='\033[33m'
BLUE='\033[34m'
PLAIN='\033[0m'
BOLD='\033[1m'
SUCCESS='[\033[32mOK\033[0m]'
COMPLETE='[\033[32mDONE\033[0m]'
WARN='[\033[33mWARN\033[0m]'
ERROR='[\033[31mERROR\033[0m]'
WORKING='[\033[34m*\033[0m]'

# LANG=en_US.UTF-8
is64bit=`getconf LONG_BIT`
startTime=`date +%s`

if [ -f /www/server/mdserver-web/tools.py ];then
    echo -e "存在旧版代码,不能安装!,已知风险的情况下" 
    echo -e "rm -rf /www/server/mdserver-web"
    echo -e "可安装!" 
    exit 0
fi

# panel 没有启动后,更新也不启动
PANEL_IS_RUN=no
if [ -f /www/server/mdserver-web/logs/panel.pid ];then
    old_pid=$(cat /www/server/mdserver-web/logs/panel.pid 2>/dev/null)
    [ -n "$old_pid" ] && kill -0 "$old_pid" 2>/dev/null && PANEL_IS_RUN=yes
fi

_os=`uname`
echo "use system: ${_os}"

if [ "$EUID" -ne 0 ]
  then echo "Please run as root!"
  exit
fi

if [ ${_os} != "Darwin" ] && [ ! -d /www/server/mdserver-web/logs ]; then
    mkdir -p /www/server/mdserver-web/logs
fi

LOG_FILE=/var/log/mw-update.log
# 用子 shell + 进程替换写日志：主 shell 不等待 tee 收到 EOF。
# 面板后台进程若继承管道写端，普通 `cmd | tee` 会永远等不到 EOF 而卡住不退出。
(

HTTP_PREFIX="https://"
# 源码仓库所有者：默认上游 midoks；用自己的 fork 时设为 MW_REPO_OWNER=你的用户名
MW_REPO_OWNER=${MW_REPO_OWNER:-midoks}
LOCAL_ADDR=common
cn=$(curl -fsSL -m 10 http://ipinfo.io/json 2>/dev/null | grep '"country": "CN"')
[ -n "$cn" ] && LOCAL_ADDR=cn

# 只有上游仓库才降级到 Gitee 镜像；自定义 fork 绝不静默装成上游代码
if [ "$MW_REPO_OWNER" = "midoks" ];then
    MW_GITEE_MIRROR="https://gitee.com/midoks/mdserver-web/repository/archive/master.tar.gz"
else
    MW_GITEE_MIRROR=""
fi

if [ "$LOCAL_ADDR" != "common" ];then
    declare -A PROXY_URL
    PROXY_URL["gh_llkk_cc"]="https://gh.llkk.cc/https://"
    PROXY_URL["gh_felicity_ac_cn"]="https://gh.felicity.ac.cn/https://"
    PROXY_URL["ghfast_top"]="https://ghfast.top/"
    PROXY_URL["ghproxy_net"]="https://ghproxy.net/"
    PROXY_URL["gh_927223_xyz"]="https://gh.927223.xyz/https://"
    PROXY_URL["gh_proxy_net"]="https://gh-proxy.net/"
    
    PROXY_URL["source"]="https://"


    SOURCE_LIST_KEY_SORT_TMP=$(echo ${!PROXY_URL[@]} | tr ' ' '\n' | sort -n)
    SOURCE_LIST_KEY=(${SOURCE_LIST_KEY_SORT_TMP//'\n'/})
    SOURCE_LIST_LEN=${#PROXY_URL[*]}
fi


function AutoSizeStr(){
    NAME_STR=$1
    NAME_NUM=$2

    NAME_STR_LEN=`echo "$NAME_STR" | wc -L`
    NAME_NUM_LEN=`echo "$NAME_NUM" | wc -L`

    fix_len=35
    remaining_len=`expr $fix_len - $NAME_STR_LEN - $NAME_NUM_LEN`
    FIX_SPACE=' '
    for ((ass_i=1;ass_i<=$remaining_len;ass_i++))
    do 
        FIX_SPACE="$FIX_SPACE "
    done
    echo -e " ❖   ${1}${FIX_SPACE}${2})"
}

function ChooseProxyURL(){
    clear
    echo -e '+---------------------------------------------------+'
    echo -e '|                                                   |'
    echo -e '|   =============================================   |'
    echo -e '|                                                   |'
    echo -e '|     欢迎使用 Linux 一键安装mdserver-web面板源码   |'
    echo -e '|                                                   |'
    echo -e '|   =============================================   |'
    echo -e '|                                                   |'
    echo -e '+---------------------------------------------------+'
    echo -e ''
    echo -e '#####################################################'
    echo -e ''
    echo -e '            提供以下国内代理地址可供选择:                  '
    echo -e ''
    echo -e '#####################################################'
    echo -e ''
    cm_i=0
    for V in ${SOURCE_LIST_KEY[@]}; do
    num=`expr $cm_i + 1`
    AutoSizeStr "${V}" "$num"
    cm_i=`expr $cm_i + 1`
    done
    echo -e ''
    echo -e '#####################################################'
    echo -e ''
    echo -e "        系统时间  ${BLUE}$(date "+%Y-%m-%d %H:%M:%S")${PLAIN}"
    echo -e ''
    echo -e '#####################################################'
    CHOICE_A=$(echo -e "\n${BOLD}└─ 请选择并输入你想使用的代理地址 [ 1-${SOURCE_LIST_LEN} ]：${PLAIN}")

    read -p "${CHOICE_A}" INPUT
    # echo $INPUT
    if [ "$INPUT" = "" ];then
        INPUT=1
        TMP_INPUT=`expr $INPUT - 1`
        INPUT_KEY=${SOURCE_LIST_KEY[$TMP_INPUT]}
        echo -e "\n默认选择[${BLUE}${INPUT_KEY}${PLAIN}]安装！"
    fi

    if [ "$INPUT" -lt "0" ];then
        INPUT=1
        TMP_INPUT=`expr $INPUT - 1`
        INPUT_KEY=${SOURCE_LIST_KEY[$TMP_INPUT]}
        echo -e "\n低于边界错误!选择[${BLUE}${INPUT_KEY}${PLAIN}]安装！"
        sleep 2s
    fi

    if [ "$INPUT" -gt "${SOURCE_LIST_LEN}" ];then
        INPUT=${SOURCE_LIST_LEN}
        TMP_INPUT=`expr $INPUT - 1`
        INPUT_KEY=${SOURCE_LIST_KEY[$TMP_INPUT]}
        echo -e "\n超出边界错误!选择[${BLUE}${INPUT_KEY}${PLAIN}]安装！"
        sleep 2s
    fi

    INPUT=`expr $INPUT - 1`
    INPUT_KEY=${SOURCE_LIST_KEY[$INPUT]}
    HTTP_PREFIX=${PROXY_URL[$INPUT_KEY]}
}


# 更新一律优先 GitHub 直连，失败后自动轮换代理，最后降级到 Gitee 国内镜像。
HTTP_PREFIX="https://"

# ============ 自包含的安全下载函数（更新脚本运行时不能依赖新代码） ============
MW_DL_RETRY=5
MW_DL_DELAY=3
MW_DL_CONN=30
MW_DL_MAX=3600
MW_DL_TOTAL=${MW_DL_TOTAL:-900}
MW_GH_PROXY_LIST=(
    "https://ghfast.top/https://"
    "https://gh-proxy.com/https://"
    "https://ghproxy.net/https://"
)

mw_dl_verify(){
    local f="$1" min="$2" type="$3"
    [ -f "$f" ] && [ -s "$f" ] || return 1
    local sz=$(wc -c < "$f" 2>/dev/null | tr -d ' ')
    [ -n "$sz" ] && [ "$sz" -ge "$((min*1024))" ] || { echo "校验失败：仅 ${sz:-0} 字节，期望至少 $((min*1024))"; return 1; }
    local m
    case "$type" in
        gz)
            m=$(od -An -tx1 -N2 "$f" 2>/dev/null | tr -d ' \n')
            [ "$m" = "1f8b" ] || { echo "校验失败：非 gzip 格式(magic=$m)"; return 1; }
            gzip -t "$f" >/dev/null 2>&1 || { echo "校验失败：gzip 完整性测试未通过"; return 1; }
            ;;
        xz)
            m=$(od -An -tx1 -N6 "$f" 2>/dev/null | tr -d ' \n')
            [ "$m" = "fd377a585a00" ] || { echo "校验失败：非 xz 格式(magic=$m)"; return 1; }
            xz -t "$f" >/dev/null 2>&1 || { echo "校验失败：xz 完整性测试未通过"; return 1; }
            ;;
        *) : ;;
    esac
    return 0
}

mw_dl_fetch(){
    local url="$1" out="$2" min="$3" type="$4" tmp="$2.part" i rc remain mt
    local deadline=$((SECONDS + MW_DL_TOTAL))
    for i in $(seq 1 $MW_DL_RETRY); do
        [ "$SECONDS" -ge "$deadline" ] && { echo "  总体超时(${MW_DL_TOTAL}s): $url"; return 1; }
        remain=$((deadline - SECONDS)); mt=$MW_DL_MAX
        [ "$remain" -lt "$mt" ] && mt=$remain
        echo "  下载 [$i/$MW_DL_RETRY] $url"
        if [ -s "$tmp" ]; then
            curl -fL --progress-bar -C - --retry 2 --retry-delay 2 --connect-timeout $MW_DL_CONN \
                --max-time $mt -o "$tmp" "$url"
            rc=$?
            case "$rc" in
                18|22|33|34)
                    echo "  服务器不支持断点续传或远端已变化(curl=$rc)，删除分片改为完整下载"
                    rm -f "$tmp"
                    curl -fL --progress-bar --retry 2 --retry-delay 2 --connect-timeout $MW_DL_CONN \
                        --max-time $mt -o "$tmp" "$url"
                    rc=$?
                    ;;
            esac
        else
            rm -f "$tmp"
            curl -fL --progress-bar --retry 2 --retry-delay 2 --connect-timeout $MW_DL_CONN \
                --max-time $mt -o "$tmp" "$url"
            rc=$?
        fi
        echo ""
        if [ "$rc" -eq 0 ] && mw_dl_verify "$tmp" "$min" "$type" >/dev/null 2>&1; then
            mv -f "$tmp" "$out"
            echo "  下载成功并通过校验: $(du -h "$out" | cut -f1)"
            return 0
        fi
        if [ "$rc" -eq 0 ]; then
            echo "  第 $i 次校验失败，删除损坏文件后重试"; rm -f "$tmp"
        else
            echo "  第 $i 次网络失败(curl=$rc)，保留分片用于断点续传"
        fi
        [ "$i" -lt "$MW_DL_RETRY" ] && sleep $MW_DL_DELAY
    done
    rm -f "$tmp"
    return 1
}

mw_dl_github(){
    local url="$1" out="$2" min="$3" type="$4"
    shift 4
    if mw_dl_verify "$out" "$min" "$type" >/dev/null 2>&1; then
        echo "已存在且校验通过，跳过下载: $out"
        return 0
    fi
    rm -f "$out"
    echo "=== 优先 GitHub 直连 ==="
    mw_dl_fetch "$url" "$out" "$min" "$type" && return 0
    local tail="${url#https://}" p
    for p in "${MW_GH_PROXY_LIST[@]}"; do
        echo "=== 直连失败，尝试代理: $p ==="
        mw_dl_fetch "${p}${tail}" "$out" "$min" "$type" && return 0
    done
    for p in "$@"; do
        [ -z "$p" ] && continue
        echo "=== 代理失败，尝试国内镜像: $p ==="
        mw_dl_fetch "$p" "$out" "$min" "$type" && return 0
    done
    echo "错误：GitHub 直连、代理、国内镜像全部失败"
    return 1
}
# ========================================================================

if [ ${_os} = "Darwin" ]; then
    OSNAME='macos'
elif grep -Eqi "openSUSE" /etc/*-release; then
    OSNAME='opensuse'
    zypper refresh
elif grep -Eqi "EulerOS" /etc/*-release || grep -Eqi "openEuler" /etc/*-release; then
    OSNAME='euler'
elif grep -Eqi "FreeBSD" /etc/*-release; then
    OSNAME='freebsd'
elif grep -Eqi "CentOS" /etc/issue || grep -Eqi "CentOS" /etc/*-release; then
    OSNAME='rhel'
    yum install -y wget zip unzip
elif grep -Eqi "Fedora" /etc/issue || grep -Eqi "Fedora" /etc/*-release; then
    OSNAME='rhel'
    yum install -y wget zip unzip
elif grep -Eqi "Rocky" /etc/issue || grep -Eqi "Rocky" /etc/*-release; then
    OSNAME='rhel'
    yum install -y wget zip unzip
elif grep -Eqi "AlmaLinux" /etc/issue || grep -Eqi "AlmaLinux" /etc/*-release; then
    OSNAME='rhel'
    yum install -y wget zip unzip
elif grep -Eqi "Anolis" /etc/issue || grep -Eqi "Anolis" /etc/*-release; then
    OSNAME='rhel'
    yum install -y wget curl zip unzip tar crontabs
elif grep -Eqi "Amazon Linux" /etc/issue || grep -Eqi "Amazon Linux" /etc/*-release; then
    OSNAME='amazon'
    yum install -y wget zip unzip
elif grep -Eqi "Debian" /etc/issue || grep -Eqi "Debian" /etc/*-release; then
    OSNAME='debian'
    apt-get install -y wget zip unzip
elif grep -Eqi "Ubuntu" /etc/issue || grep -Eqi "Ubuntu" /etc/*-release; then
    OSNAME='ubuntu'
    apt-get install -y wget zip unzip
elif grep -Eqi "Raspbian" /etc/issue || grep -Eqi "Raspbian" /etc/*-release; then
    OSNAME='raspbian'
elif grep -Eqi "Alpine" /etc/issue || grep -Eqi "Alpine" /etc/*-release; then
    OSNAME='alpine'
    apk update
    apk add devscripts -force-broken-world
    apk add wget zip unzip tar -force-broken-world
else
    OSNAME='unknow'
fi

echo "LOCAL:${LOCAL_ADDR}"

CP_CMD=/usr/bin/cp
if [ -f /bin/cp ];then
        CP_CMD=/bin/cp
fi

echo "update mdserver-web code start"

# 更新前备份现有代码（排除虚拟环境与缓存），便于找回手工修复过的文件
BACKUP_DIR=/www/backup/mdserver-web-$(date +%Y%m%d-%H%M%S)
mkdir -p "$BACKUP_DIR" || { echo "创建备份目录失败，终止更新"; exit 1; }
echo "备份现有代码到: ${BACKUP_DIR}/code-backup.tar.gz"
tar -czf "${BACKUP_DIR}/code-backup.tar.gz" -C /www/server/mdserver-web \
    --exclude='./bin' --exclude='./lib' --exclude='./lib64' --exclude='./.git' \
    --exclude='__pycache__' --exclude='*.pyc' . 2>/dev/null || {
    echo "备份失败，终止更新（未改动任何代码）"; exit 1; }

# 失败回滚：恢复更新前的完整代码快照
restore_code(){
    echo "执行回滚 -> ${BACKUP_DIR}/code-backup.tar.gz"
    rm -rf /www/server/mdserver-web
    mkdir -p /www/server/mdserver-web
    tar -xzf "${BACKUP_DIR}/code-backup.tar.gz" -C /www/server/mdserver-web || {
        echo "回滚失败，请手工从 ${BACKUP_DIR} 恢复"; exit 1; }
}

rm -rf /tmp/mdserver-web-master
mw_dl_github "https://github.com/${MW_REPO_OWNER}/mdserver-web/archive/refs/heads/master.tar.gz" \
    /tmp/master.tar.gz 2048 gz "$MW_GITEE_MIRROR" || {
    echo "更新包下载失败，已保留原有代码，更新终止"; exit 1; }
cd /tmp && tar -zxvf /tmp/master.tar.gz || { echo "更新包解压失败，更新终止"; exit 1; }
[ -d /tmp/mdserver-web-master ] || { echo "解压后目录不存在，更新终止"; exit 1; }
# 使用 /. 复制，确保 .env、.github 等隐藏文件一并更新
$CP_CMD -rf /tmp/mdserver-web-master/. /www/server/mdserver-web/ || {
    restore_code; echo "代码覆盖失败，已回滚，更新终止"; exit 1; }
rm -rf /tmp/master.tar.gz
rm -rf /tmp/mdserver-web-master

echo "update mdserver-web code end"


#pip uninstall public
echo "use system version: ${OSNAME}"
cd /www/server/mdserver-web && bash scripts/update/${OSNAME}.sh || {
    restore_code; echo "依赖更新失败，已回滚代码，更新终止"; exit 1; }


# 服务重启彻底脱离当前 stdio，避免守护进程继承 tee 管道写端
bash /etc/rc.d/init.d/mw restart < /dev/null >> "$LOG_FILE" 2>&1
if [ "$PANEL_IS_RUN" == "no" ];then
    cd /www/server/mdserver-web && bash /etc/rc.d/init.d/mw stop < /dev/null >> "$LOG_FILE" 2>&1
fi
# default 只打印面板信息，保留在终端展示给用户
bash /etc/rc.d/init.d/mw default

if [ -f /usr/bin/mw ];then
    rm -rf /usr/bin/mw
fi

if [ ! -e /usr/bin/mw ]; then
    if [ ! -f /usr/bin/mw ];then
        ln -s /etc/rc.d/init.d/mw /usr/bin/mw
    fi
fi

endTime=`date +%s`
((outTime=($endTime-$startTime)/60))
echo -e "Time consumed:\033[32m $outTime \033[0mMinute!"

# 进程替换写日志：主 shell 不等 tee；显式关闭 stdout/stderr 让 tee 收到 EOF 后自行退出
) > >(tee "$LOG_FILE") 2>&1
UPDATE_RC=$?
sleep 0.3
if [ "$UPDATE_RC" -ne 0 ]; then
    echo -e "\n更新失败（退出码 ${UPDATE_RC}），请查看日志: ${LOG_FILE}"
    exit "$UPDATE_RC"
fi
echo -e "\n更新完成。"
exit 0