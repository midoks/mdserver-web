#!/bin/bash
PATH=/bin:/sbin:/usr/bin:/usr/sbin:/usr/local/bin:/usr/local/sbin:~/bin:/opt/homebrew/bin
export PATH
export LANG=en_US.UTF-8
export DEBIAN_FRONTEND=noninteractive

function version_gt() { test "$(echo "$@" | tr " " "\n" | sort -V | head -n 1)" != "$1"; }
function version_le() { test "$(echo "$@" | tr " " "\n" | sort -V | head -n 1)" = "$1"; }
function version_lt() { test "$(echo "$@" | tr " " "\n" | sort -rV | head -n 1)" != "$1"; }
function version_ge() { test "$(echo "$@" | tr " " "\n" | sort -rV | head -n 1)" = "$1"; }


if grep -Eq "Ubuntu" /etc/*-release; then
    sudo ln -sf /bin/bash /bin/sh
    #sudo dpkg-reconfigure dash
fi

# synchronize server
# systemctl status chronyd -l
apt-get install chrony -y
apt-get install ntpdate -y

apt-get update -y
apt-get autoremove -y

apt-get install -y wget curl unzip
apt-get install -y lsof
apt-get install -y rar unrar
apt-get install -y xz-utils
apt-get install -y python3-pip
apt-get install -y python3-venv
apt-get install -y python3-dev
apt-get install -y expect
apt-get install -y pv
apt-get install -y bc
apt-get install -y cron
apt-get install -y net-tools
apt-get install -y libncurses5
apt-get install -y libncurses5-dev
apt-get install -y software-properties-common
apt-get install -y bzip2
apt-get install -y p7zip-full

apt-get install -y libnuma1
apt-get install -y libaio1
apt-get install -y libaio-dev
apt-get install -y libmecab2
apt-get install -y numactl
apt-get install -y libaio1t64
apt-get install -y libmm-dev
apt-get install -y libudev-dev

apt-get install -y dnsutils
apt-get install -y numactl
apt-get install -y xxd

# https://www.php.net/manual/zh/mysql-xdevapi.installation.php
apt-get install -y libprotobuf-dev
apt-get install -y protobuf-compiler
apt-get install -y libboost-dev
apt-get install -y liblz4-tool
apt-get install -y zstd
apt-get install -y sshpass
apt-get install -y libzstd-dev
apt-get install -y libbrotli

P_VER=`python3 -V | awk '{print $2}'`
if version_ge "$P_VER" "3.11.0" ;then
    echo -e "\e[1;31mapt install python3.12-venv\e[0m"
    apt-get install -y python3.12-venv
fi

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

SSH_PORT=`netstat -ntpl|grep sshd|grep -v grep | sed -n "1,1p" | awk '{print $4}' | awk -F : '{print $2}'`
if [ "$SSH_PORT" = "" ];then
	SSH_PORT_LINE=`cat /etc/ssh/sshd_config | grep "Port \d*" | tail -1`
	SSH_PORT=${SSH_PORT_LINE/"Port "/""}
fi
echo "SSH PORT:${SSH_PORT}"

if [ -f /usr/sbin/ufw ];then
	# look
	# ufw status
	echo 'y' | ufw enable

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
	apt-get install -y firewalld
	systemctl enable firewalld
	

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
	
	# #安装时不开启
	# systemctl stop firewalld
fi

apt-get install -y git
apt-get install -y devscripts
apt-get install -y python3-dev
apt-get install -y autoconf
apt-get install -y gcc
apt-get install -y lrzsz

apt-get install -y libffi-dev
apt-get install -y cmake automake make

apt-get install -y webp scons
apt-get install -y libwebp-dev
apt-get install -y lzma lzma-dev
apt-get install -y libunwind-dev

apt-get install -y libpcre2
apt-get install -y libpcre2-dev
apt-get install -y libpcre3
apt-get install -y libpcre3-dev 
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

apt-get install -y libjpeg-dev libpng-dev
apt-get install -y libfreetype6
apt-get install -y libjpeg62-turbo-dev
apt-get install -y libfreetype6-dev
apt-get install -y libevent-dev libldap2-dev

apt-get install -y libzip-dev
apt-get install -y libicu-dev
apt-get install -y libyaml-dev 

# mqtt
apt-get install -y xsltproc

apt-get install -y build-essential

apt-get install -y libcurl4-openssl-dev
apt-get install -y libcurl4-nss-dev
apt-get install -y curl libcurl4-gnutls-dev
#https://blog.csdn.net/qq_36228377/article/details/123154344
# ln -s  /usr/include/x86_64-linux-gnu/curl  /usr/include/curl
if [ ! -d /usr/include/curl ];then
	SYS_ARCH=`arch`
	if [ -f /usr/include/x86_64-linux-gnu/curl ];then
		ln -s /usr/include/x86_64-linux-gnu/curl /usr/include/curl
	else
		# ln -s /usr/include/aarch64-linux-gnu/curl /usr/include/curl
		ln -s /usr/include/${SYS_ARCH}-linux-gnu/curl /usr/include/curl
	fi 
fi


apt-get install -y graphviz bison re2c flex
apt-get install -y libsqlite3-dev
apt-get install -y libonig-dev

apt-get install -y perl g++ libtool    
apt-get install -y libxslt1-dev

apt-get install -y libmariadb-dev
#apt-get install -y libmysqlclient-dev   
apt-get install -y libmariadb-dev-compat
#apt-get install -y libmariadbclient-dev


# mysql8.0 在ubuntu22需要的库
apt-get install -y patchelf

VERSION_ID=`cat /etc/*-release | grep VERSION_ID | awk -F = '{print $2}' | awk -F "\"" '{print $2}'`
if [ "${VERSION_ID}" = "22.04" ];then
	apt-get install -y python3-cffi
    pip3 install -U --force-reinstall --no-binary :all: gevent
fi

# find /usr/lib -name "*libaio*" 2>/dev/null
if [ ! -f /usr/lib/libaio.so.1 ];then
	if [ -f /usr/lib/x86_64-linux-gnu/libaio.so.1t64 ];then
		ln -s /usr/lib/x86_64-linux-gnu/libaio.so.1t64 /usr/lib/libaio.so.1
	fi
fi

cd /www/server/mdserver-web/scripts && bash lib.sh
chmod 755 /www/server/mdserver-web/data


if [ "${VERSION_ID}" = "22.04" ];then
	apt-get install -y python3-cffi
    pip3 install -U --force-reinstall --no-binary :all: gevent
fi

