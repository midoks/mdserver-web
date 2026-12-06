#!/bin/bash
PATH=/bin:/sbin:/usr/bin:/usr/sbin:/usr/local/bin:/usr/local/sbin:~/bin
export PATH

# cd /www/server/mdserver-web/plugins/rsyncd && bash install.sh install 2.0

curPath=`pwd`
rootPath=$(dirname "$curPath")
rootPath=$(dirname "$rootPath")
serverPath=$(dirname "$rootPath")
sysName=`uname`


#获取信息和版本
# bash /www/server/mdsever-web/scripts/getos.sh
bash ${rootPath}/scripts/getos.sh
OSNAME=`cat ${rootPath}/data/osname.pl`


if [ -f ${rootPath}/bin/activate ];then
	. ${rootPath}/bin/activate
fi

if id www &> /dev/null ;then 
    echo "www uid is `id -u www`"
    echo "www shell is `grep "^www:" /etc/passwd |cut -d':' -f7 `"
else
    groupadd www
	useradd -g www -s /bin/bash www
fi

# echo $OSNAME

Install_rsyncd()
{
	echo '正在安装脚本文件...'
	

	if [ "$OSNAME" = "debian" ] || [ "$OSNAME" = "ubuntu" ];then
		apt-get install -y rsync
		apt-get install -y lsyncd
	elif [[ "$OSNAME" = "arch" ]]; then
		echo y | pacman -Sy rsync
		echo y | pacman -Sy lsyncd
	elif [[ "$OSNAME" = "macos" ]]; then
		# brew install rsync
		# brew install lsyncd
		echo "ok"
	elif [[ "$OSNAME" = "opensuse" ]]; then
		zypper install -y rsync
		zypper install -y lsyncd
		echo "ok"
	else
		yum install -y rsync
		yum install -y lsyncd
	fi

	mkdir -p $serverPath/rsyncd
	mkdir -p $serverPath/rsyncd/receive
	mkdir -p $serverPath/rsyncd/send
	
	echo '2.0' > $serverPath/rsyncd/version.pl
	echo '安装完成'
	cd ${rootPath} && python3 ${rootPath}/plugins/rsyncd/index.py start
	cd ${rootPath} && python3 ${rootPath}/plugins/rsyncd/index.py initd_install
}

Uninstall_rsyncd()
{
	if [ -f /usr/lib/systemd/system/rsyncd.service ] || [ -f /lib/systemd/system/rsyncd.service ];then
		systemctl stop rsyncd
		systemctl disable rsyncd
		rm -rf /usr/lib/systemd/system/rsyncd.service
		rm -rf /lib/systemd/system/rsyncd.service
		systemctl daemon-reload
	fi

	if [ -f /usr/lib/systemd/system/lsyncd.service ] || [ -f /lib/systemd/system/lsyncd.service ];then
		systemctl stop lsyncd
		systemctl disable lsyncd
		rm -rf /usr/lib/systemd/system/lsyncd.service
		rm -rf /lib/systemd/system/lsyncd.service
		systemctl daemon-reload
	fi

	if [ -f $serverPath/rsyncd/initd/rsyncd ];then
		$serverPath/rsyncd/initd/rsyncd stop
	fi
	
	rm -rf $serverPath/rsyncd
	echo "卸载完成"
}

action=$1
if [ "${1}" = 'install' ];then
	Install_rsyncd
else
	Uninstall_rsyncd
fi
