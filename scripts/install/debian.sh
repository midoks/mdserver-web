#!/bin/bash
PATH=/bin:/sbin:/usr/bin:/usr/sbin:/usr/local/bin:/usr/local/sbin:~/bin:/opt/homebrew/bin
export PATH
export LANG=en_US.UTF-8
export DEBIAN_FRONTEND=noninteractive

function version_gt() { test "$(echo "$@" | tr " " "\n" | sort -V | head -n 1)" != "$1"; }
function version_le() { test "$(echo "$@" | tr " " "\n" | sort -V | head -n 1)" = "$1"; }
function version_lt() { test "$(echo "$@" | tr " " "\n" | sort -rV | head -n 1)" != "$1"; }
function version_ge() { test "$(echo "$@" | tr " " "\n" | sort -rV | head -n 1)" = "$1"; }

VERSION_ID=`cat /etc/*-release | grep VERSION_ID | awk -F = '{print $2}' | awk -F "\"" '{print $2}'`

cn=$(curl -fsSL -m 10 http://ipinfo.io/json | grep "\"country\": \"CN\"")

ln -sf /bin/bash /bin/sh

__GET_BIT=`getconf LONG_BIT`
if [ "$__GET_BIT" = "32" ];then
	# install rust | 32bit need
	# curl https://sh.rustup.rs -sSf | sh
	apt-get install -y rustc
fi

if [ "$VERSION_ID" = "10" ];then
	apt-get install -y rustc
fi


# synchronize server
apt-get install chrony -y

# synchronize time first
apt-get install ntpdate -y
# NTPHOST='time.nist.gov'
# if [ ! -z "$cn" ];then
#     NTPHOST='ntp1.aliyun.com'
# fi
# ntpdate ntp1.aliyun.com | logger -t NTP
# ntpdate $NTPHOST | logger -t NTP

apt-get install -y net-tools

SSH_PORT=`netstat -ntpl|grep sshd|grep -v grep | sed -n "1,1p" | awk '{print $4}' | awk -F : '{print $2}'`
if [ "$SSH_PORT" = "" ];then
	SSH_PORT_LINE=`cat /etc/ssh/sshd_config | grep "Port \d*" | tail -1`
	SSH_PORT=${SSH_PORT_LINE/"Port "/""}
fi
echo "SSH PORT:${SSH_PORT}"



# choose lang cmd
# dpkg-reconfigure --frontend=noninteractive locales
# dpkg-reconfigure locales
if [ ! -f /usr/sbin/locale-gen ];then
	apt-get install -y locales
	sed -i '/en_US.UTF-8/s/^# //g' /etc/locale.gen
	locale-gen en_US.UTF-8
	locale-gen zh_CN.UTF-8
	localedef -v -c -i en_US -f UTF-8 en_US.UTF-8 > /dev/null 2>&1
	update-locale LANG=en_US.UTF-8
else
	locale-gen en_US.UTF-8
	locale-gen zh_CN.UTF-8
	localedef -v -c -i en_US -f UTF-8 en_US.UTF-8 > /dev/null 2>&1
fi

apt-get update -y
apt-get autoremove -y

apt-get install -y wget curl lsof unzip tar cron expect locate lrzsz
apt-get install -y xz-utils
apt-get install -y rar 
apt-get install -y unrar
apt-get install -y pv
apt-get install -y bc
apt-get install -y python3-pip 
apt-get install -y python3-dev 
apt-get install -y python3-venv
# Debian 12+ 已完成 t64 迁移，libncurses5* 已被移除，统一用 libncurses-dev
apt-get install -y libncurses-dev || apt-get install -y libncurses5-dev
apt-get install -y bzip2
apt-get install -y p7zip-full

apt-get install -y libnuma1
# Debian 13 中 libaio1 已重命名为 libaio1t64
apt-get install -y libaio1t64 2>/dev/null || apt-get install -y libaio1
apt-get install -y libaio-dev
apt-get install -y libmecab2
apt-get install -y libmm-dev
apt-get install -y libudev-dev

apt-get install -y dnsutils
apt-get install -y apache2-utils
apt-get install -y numactl
apt-get install -y xxd
apt-get install -y sshpass
apt-get install -y libbrotli-dev

P_VER=`python3 -V | awk '{print $2}'`
if version_ge "$P_VER" "3.11.0" ;then
    # 跟随系统默认 Python 版本安装 venv；不写死 3.12
    PY_MINOR=`echo "$P_VER" | awk -F. '{print $2}'`
    apt-get install -y "python3.${PY_MINOR}-venv" 2>/dev/null || apt-get install -y python3-venv
fi


if [ -f /usr/sbin/ufw ];then
	# look
	# ufw status
	ufw enable
	if [ "$SSH_PORT" != "" ];then
		ufw allow $SSH_PORT/tcp
	else
		ufw allow 22/tcp
	fi

	ufw allow 80/tcp
	ufw allow 443/tcp
	ufw allow 443/udp
	# ufw allow 888/tcp
fi

if [ ! -f /usr/sbin/ufw ];then
	# look
    # firewall-cmd --list-all
    # apt-get remove -y firewalld

	apt-get install -y firewalld
	systemctl enable firewalld
	#取消服务锁定
    systemctl unmask firewalld
	

	if [ "$SSH_PORT" != "" ];then
		firewall-cmd --permanent --zone=public --add-port=${SSH_PORT}/tcp
	else
		firewall-cmd --permanent --zone=public --add-port=22/tcp
	fi
	firewall-cmd --permanent --zone=public --add-port=80/tcp
	firewall-cmd --permanent --zone=public --add-port=443/tcp
	firewall-cmd --permanent --zone=public --add-port=443/udp
	# firewall-cmd --permanent --zone=public --add-port=888/tcp

	systemctl start firewalld

	# fix:debian10 firewalld faq
	# https://kawsing.gitbook.io/opensystem/andoid-shou-ji/untitled/fang-huo-qiang#debian-10-firewalld-0.6.3-error-commandfailed-usrsbinip6tablesrestorewn-failed-ip6tablesrestore-v1.8
	sed -i 's#IndividualCalls=no#IndividualCalls=yes#g' /etc/firewalld/firewalld.conf

	firewall-cmd --reload
fi

#fix zlib1g-dev fail
echo -e "\e[0;32mfix zlib1g-dev install question start\e[0m"
Install_TmpFile=/tmp/debian-fix-zlib1g-dev.txt
apt-get install -y zlib1g-dev > ${Install_TmpFile}
if [ "$?" != "0" ];then
	ZLIB1G_BASE_VER=$(cat ${Install_TmpFile} | grep zlib1g | awk -F "=" '{print $2}' | awk -F ")" '{print $1}')
	ZLIB1G_BASE_VER=`echo ${ZLIB1G_BASE_VER} | sed "s/^[ \s]\{1,\}//g;s/[ \s]\{1,\}$//g"`
	# echo "1${ZLIB1G_BASE_VER}1"
	echo -e "\e[1;31mapt install zlib1g=${ZLIB1G_BASE_VER} zlib1g-dev\e[0m"
	echo "Y" | apt-get install zlib1g=${ZLIB1G_BASE_VER}  zlib1g-dev
fi
rm -rf ${Install_TmpFile}
echo -e "\e[0;32mfix zlib1g-dev install question end\e[0m"


#fix libunwind-dev fail
echo -e "\e[0;32mfix libunwind-dev install question start\e[0m"
Install_TmpFile=/tmp/debian-fix-libunwind-dev.txt
apt-get install -y libunwind-dev > ${Install_TmpFile}
if [ "$?" != "0" ];then
	liblzma5_BASE_VER=$(cat ${Install_TmpFile} | grep liblzma-dev | awk -F "=" '{print $2}' | awk -F ")" '{print $1}')
	liblzma5_BASE_VER=`echo ${liblzma5_BASE_VER} | sed "s/^[ \s]\{1,\}//g;s/[ \s]\{1,\}$//g"`
	echo -e "\e[1;31mapt install liblzma5=${liblzma5_BASE_VER} libunwind-dev\e[0m"
	echo "Y" | apt-get install liblzma5=${liblzma5_BASE_VER} libunwind-dev
fi
rm -rf ${Install_TmpFile}
echo -e "\e[0;32mfix libunwind-dev install question end\e[0m"


apt-get install -y libvpx-dev
apt-get install -y libxpm-dev
apt-get install -y libwebp-dev
apt-get install -y libfreetype6
apt-get install -y libfreetype6-dev
apt-get install -y libjpeg-dev 
apt-get install -y libpng-dev

localedef -i en_US -f UTF-8 en_US.UTF-8

# 已移除 Debian 9 的运行时降级 sed 逻辑：目标字符串在 requirements.txt
# 中均已不存在，且降级到旧版本违反"依赖必须最新稳定版"的约束。

apt-get install -y git
apt-get install -y build-essential
apt-get install -y devscripts

apt-get install -y autoconf
apt-get install -y gcc
apt-get install -y patchelf

apt-get install -y libffi-dev
apt-get install -y cmake 
apt-get install -y automake make 

apt-get install -y webp scons
apt-get install -y libwebp-dev
apt-get install -y xz-utils liblzma-dev
apt-get install -y libunwind-dev

apt-get install -y libpcre2
apt-get install -y libpcre2-dev
apt-get install -y openssl
apt-get install -y libssl-dev
apt-get install -y libargon2-dev
apt-get install -y libnuma-dev
apt-get install -y libpam0g-dev

apt-get install -y libmemcached-dev
apt-get install -y libsasl2-dev
apt-get install -y imagemagick
apt-get install -y libmagickcore-dev
apt-get install -y libmagickwand-dev

apt-get install -y libxml2 libxml2-dev libbz2-dev libmcrypt-dev libpspell-dev librecode-dev
apt-get install -y libgmp-dev libgmp3-dev libreadline-dev libxpm-dev
apt-get install -y libpq-dev
apt-get install -y dia

apt-get install -y pkg-config
apt-get install -y zlib1g-dev

apt-get install -y libevent-dev libldap2-dev
apt-get install -y libzip-dev
apt-get install -y libicu-dev
apt-get install -y libyaml-dev 

apt-get install -y xsltproc

apt-get install -y libcurl4-openssl-dev
apt-get install -y curl libcurl4-gnutls-dev

# https://www.php.net/manual/zh/mysql-xdevapi.installation.php
apt-get install -y libprotobuf-dev
apt-get install -y protobuf-compiler
apt-get install -y libboost-dev
apt-get install -y liblz4-tool
apt-get install -y zstd
apt-get install -y libzstd-dev

# Disabled due to dependency issues
#apt-get install --ignore-missing -y autoconf automake cmake curl dia gcc imagemagick libbz2-dev libcurl4-gnutls-dev\
#    libcurl4-openssl-dev libevent-dev libffi-dev libfreetype6 libfreetype6-dev libgmp-dev libgmp3-dev libicu-dev \
#	libjpeg-dev libldap2-dev libmagickwand-dev libmcrypt-dev libmemcached-dev libncurses5-dev \
#	libpcre3 libpcre3-dev libpng-dev libpspell-dev libreadline-dev librecode-dev libsasl2-dev libssl-dev \
#	libunwind-dev libwebp-dev libxml2 libxml2-dev libxpm-dev libzip-dev lzma lzma-dev make net-tools openssl \
#	pkg-config python3-dev scons webp zlib1g-dev

if [ "$VERSION_ID" != "9" ]; then
	apt-get install -y libjpeg62-turbo-dev
fi

#https://blog.csdn.net/qq_36228377/article/details/123154344
# ln -s  /usr/include/x86_64-linux-gnu/curl  /usr/include/curl
if [ ! -d /usr/include/curl ];then
	SYS_ARCH=`arch`
	if [ -f /usr/include/x86_64-linux-gnu/curl ];then
		ln -s /usr/include/x86_64-linux-gnu/curl /usr/include/curl
	else
		ln -s /usr/include/${SYS_ARCH}-linux-gnu/curl /usr/include/curl
	fi 
fi

apt-get install -y graphviz bison re2c flex libsqlite3-dev libonig-dev perl g++ libtool libxslt1-dev
apt-get install -y libmariadb-dev libmariadb-dev-compat

#apt-get install -y libmysqlclient-dev
#apt-get install -y libmariadbclient-dev


# find /usr/lib -name "*libaio*" 2>/dev/null
if [ ! -f /usr/lib/libaio.so.1 ];then
	if [ -f /usr/lib/x86_64-linux-gnu/libaio.so.1t64 ];then
		ln -s /usr/lib/x86_64-linux-gnu/libaio.so.1t64 /usr/lib/libaio.so.1
	fi
fi

cd /www/server/mdserver-web/scripts && bash lib.sh
chmod 755 /www/server/mdserver-web/data