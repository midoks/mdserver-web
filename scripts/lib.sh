#!/bin/bash
PATH=/bin:/sbin:/usr/bin:/usr/sbin:/usr/local/bin:/usr/local/sbin:~/bin:/opt/homebrew/bin

function version_gt() { test "$(echo "$@" | tr " " "\n" | sort -V | head -n 1)" != "$1"; }
function version_le() { test "$(echo "$@" | tr " " "\n" | sort -V | head -n 1)" = "$1"; }
function version_lt() { test "$(echo "$@" | tr " " "\n" | sort -rV | head -n 1)" != "$1"; }
function version_ge() { test "$(echo "$@" | tr " " "\n" | sort -rV | head -n 1)" = "$1"; }

P_VER=`python3 -V | awk '{print $2}'`
echo "python:$P_VER"
sleep 1

curPath=`pwd`
rootPath=$(dirname "$curPath")
serverPath=$(dirname "$rootPath")
sourcePath=$serverPath/source/lib
libPath=$serverPath/lib

mkdir -p $sourcePath
mkdir -p $libPath
rm -rf ${libPath}/lib.pl


bash ${rootPath}/scripts/getos.sh
OSNAME=`cat ${rootPath}/data/osname.pl`
VERSION_ID=`cat /etc/*-release | grep VERSION_ID | awk -F = '{print $2}' | awk -F "\"" '{print $2}'`

# system judge
if [ "$OSNAME" = "macos" ]; then
    brew install libmemcached
    brew install curl
    brew install zlib
    brew install freetype
    brew install openssl
    brew install libzip
elif [ "$OSNAME" = "opensuse" ];then
    echo "opensuse lib"
elif [ "$OSNAME" = "arch" ];then
    echo "arch lib"
elif [ "$OSNAME" = "freebsd" ];then
    echo "freebsd lib"
elif [ "$OSNAME" = "centos" ];then
    echo "centos lib"
elif [ "$OSNAME" = "rocky" ]; then
    echo "rocky lib"
elif [ "$OSNAME" = "fedora" ];then
    echo "fedora lib"
elif [ "$OSNAME" = "alma" ];then
    echo "alma lib"
elif [ "$OSNAME" = "ubuntu" ];then
    echo "ubuntu lib"
elif [ "$OSNAME" = "debian" ]; then
    echo "debian lib"
else
    echo "OK"
fi
echo "system:${OSNAME}:${VERSION_ID}"


HTTP_PREFIX="https://"
LOCAL_ADDR=common
cn=$(curl -fsSL -m 10 http://ipinfo.io/json 2>/dev/null | grep '"country": "CN"')
[ -n "$cn" ] && LOCAL_ADDR=cn

# 依赖安装失败必须中止安装，不能吞错后继续启动 gunicorn
install_reqs(){
    local f="$1" pkg failed=0
    [ -f "$f" ] || return 0
    while IFS= read -r pkg || [ -n "$pkg" ]; do
        pkg=$(echo "$pkg" | sed 's/[[:space:]]//g')
        [ -z "$pkg" ] && continue
        case "$pkg" in \#*) continue;; esac
        echo "安装依赖: $pkg"
        pip3 install "$pkg" -i "$PIPSRC" || failed=1
    done < "$f"
    if [ "$failed" -ne 0 ]; then
        echo "错误：依赖安装失败，请检查 $f 后重新安装"; exit 1
    fi
    return 0
}

PIPSRC="https://pypi.python.org/simple"
if [ "$LOCAL_ADDR" != "common" ];then
    PIPSRC="https://pypi.tuna.tsinghua.edu.cn/simple"
fi

echo "local:${LOCAL_ADDR}"
echo "pypi source:$PIPSRC"

#面板需要的库
if [ ! -f /usr/local/bin/pip3 ] && [ ! -f /usr/bin/pip3 ];then
    python3 -m pip install --upgrade pip setuptools wheel -i $PIPSRC

    which pip3 && pip3 install --upgrade pip -i $PIPSRC
    pip3 install --upgrade pip setuptools wheel -i $PIPSRC
fi

if [ ! -f /www/server/mdserver-web/bin/activate ];then
    if version_ge "$P_VER" "3.11.0" ;then
        echo "python3 > 3.11"
        cd /www/server/mdserver-web && python3 -m venv /www/server/mdserver-web
    else
        echo "python3 < 3.10"
        cd /www/server/mdserver-web && python3 -m venv .
        echo "cd /www/server/mdserver-web && pip3 install -r /www/server/mdserver-web/requirements.txt -i $PIPSRC"
        install_reqs /www/server/mdserver-web/requirements.txt
    fi
    cd /www/server/mdserver-web && . ./bin/activate
else
    cd /www/server/mdserver-web && . ./bin/activate
fi

pip3 install --upgrade pip -i $PIPSRC
pip3 install --upgrade setuptools -i $PIPSRC


# repeated attempts
if [ "$LOCAL_ADDR" != "common" ];then
    cd /www/server/mdserver-web && pip3 install -r /www/server/mdserver-web/requirements.txt
fi

echo "cd /www/server/mdserver-web && pip3 install -r /www/server/mdserver-web/requirements.txt -i $PIPSRC"
# -i $PIPSRC
install_reqs /www/server/mdserver-web/requirements.txt


# Different versions use different python lib
P_VER_D=`echo "$P_VER"|awk -F '.' '{print $1}'`
P_VER_M=`echo "$P_VER"|awk -F '.' '{print $2}'`
NEW_P_VER=${P_VER_D}.${P_VER_M}

if [ -f /www/server/mdserver-web/version/r${NEW_P_VER}.txt ];then
    echo "cd /www/server/mdserver-web && pip3 install -r /www/server/mdserver-web/version/r${NEW_P_VER}.txt"
    install_reqs /www/server/mdserver-web/version/r${NEW_P_VER}.txt
fi

echo "lib ok!"