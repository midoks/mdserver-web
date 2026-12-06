#!/bin/bash
PATH=/bin:/sbin:/usr/bin:/usr/sbin:/usr/local/bin:/usr/local/sbin:~/bin:/opt/homebrew/bin
export PATH
export LANG=en_US.UTF-8
export DEBIAN_FRONTEND=noninteractive

curPath=`pwd`
rootPath=$(dirname "$curPath")
rootPath=$(dirname "$rootPath")
serverPath=$(dirname "$rootPath")
sysName=`uname`
sysArch=`arch`

if [ -f ${rootPath}/bin/activate ];then
	. ${rootPath}/bin/activate
fi

VERSION=$2
action=$1
VERSION=29.9

Install_App()
{
	echo '正在安装manticoresearch...'
	mkdir -p $serverPath/manticoresearch
	echo "${VERSION}" > $serverPath/manticoresearch/version.pl

	if grep -qi '^ID=ubuntu' /etc/os-release; then
	    sh -x $curPath/versions/${VERSION}/ubuntu.sh $action $VERSION
	elif grep -qi '^ID=debian' /etc/os-release; then
	    sh -x $curPath/versions/${VERSION}/debian.sh $action $VERSION
	else
		echo "not support!!"
		exit 1
	fi

	# apt-get -y update
	apt-get -y install manticore
	# apt-get -y install manticore-extra
	# apt-get -y upgrade manticore

	searchd_bin=`which searchd`
	if [ "$searchd_bin" == "" ];then
		echo "install manticoresearch fail!"
		exit 0
	fi

	# 动态连接库的问题。
	# ls -l /usr/lib/x86_64-linux-gnu/libmysqlclient*
	# 建软链（假设你的是 .so.24）
	# if [ -f /usr/lib/x86_64-linux-gnu/libmysqlclient.so.24 ];then
	# 	ln -sf /usr/lib/x86_64-linux-gnu/libmysqlclient.so.24 /usr/lib/x86_64-linux-gnu/libmysqlclient.so.21
	# fi

	cd ${rootPath} && python3 plugins/manticoresearch/index.py start ${VERSION}
	cd ${rootPath} && python3 plugins/manticoresearch/index.py initd_install ${VERSION}

	echo "install manticoresearch successful!"
}

Uninstall_App()
{
	cd ${rootPath} && python3 plugins/manticoresearch/index.py stop ${VERSION}
	cd ${rootPath} && python3 plugins/manticoresearch/index.py initd_uninstall ${VERSION}

	apt-get -y remove manticore
	apt-get -y remove manticore-extra
	apt-get -y autoremove

	if [ -d $serverPath/manticoresearch ];then
		rm -rf $serverPath/manticoresearch
	fi
	
	if [ -f /usr/lib/systemd/system/manticore.service ] || [ -f /lib/systemd/system/manticore.service ];then
		systemctl stop manticore
		systemctl disable manticore
		rm -rf /usr/lib/systemd/system/manticore.service
		rm -rf /lib/systemd/system/manticore.service
		systemctl daemon-reload
	fi

	echo "uninstall manticoresearch successful!"
}

if [ "${1}" = 'install' ] || [ "$action" = "upgrade" ];then
	Install_App
elif [ "${1}" = 'uninstall' ];then
	Uninstall_App
else
	echo "OPTIONS ERROR"
fi