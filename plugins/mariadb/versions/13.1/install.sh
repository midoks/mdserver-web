#!/bin/bash
PATH=/bin:/sbin:/usr/bin:/usr/sbin:/usr/local/bin:/usr/local/sbin:~/bin:/opt/homebrew/bin
export PATH

#https://dev.mysql.com/downloads/mysql/5.5.html#downloads
#https://dev.mysql.com/downloads/file/?id=480541

curPath=`pwd`
rootPath=$(dirname "$curPath")
rootPath=$(dirname "$rootPath")
serverPath=$(dirname "$rootPath")
# 自动版本探测 + 安全下载（GitHub/官方源优先，失败自动降级镜像）
[ -f ${rootPath}/scripts/lib_download.sh ] && source ${rootPath}/scripts/lib_download.sh 2>/dev/null
[ -f ${rootPath}/scripts/lib_version.sh ] && source ${rootPath}/scripts/lib_version.sh 2>/dev/null

sysName=`uname`

mariadbDir=${serverPath}/source/mariadb

BRANCH="13.1"
MY_VER=$(mw_ver_mariadb "$BRANCH" 2>/dev/null) || { echo "MariaDB 官方版本探测失败，终止安装"; exit 1; }

Install_app()
{
	mkdir -p ${mariadbDir}
	echo '正在安装脚本文件...'

	if [ "$sysName" != "Darwin" ];then
		mkdir -p /var/log/mariadb
		touch /var/log/mariadb/mariadb.log
	fi

	# ----- cpu start ------
	if [ -z "${cpuCore}" ]; then
    	cpuCore="1"
	fi

	if [ -f /proc/cpuinfo ];then
		cpuCore=`cat /proc/cpuinfo | grep "processor" | wc -l`
	fi

	if [ "$sysName" == "Darwin" ];then
		MEM_INFO=`sysctl -n hw.memsize | awk '{printf "%.f", $1/1024/1024/1024}'`
	else
		MEM_INFO=$(free -m|grep Mem|awk '{printf("%.f",($2)/1024)}')
	fi

	if [ "${cpuCore}" != "1" ] && [ "${MEM_INFO}" != "0" ];then
	    if [ "${cpuCore}" -gt "${MEM_INFO}" ];then
	        cpuCore="${MEM_INFO}"
	    fi
	else
	    cpuCore="1"
	fi

	if [ "$cpuCore" -gt "2" ];then
		cpuCore=`echo "$cpuCore" | awk '{printf("%.f",($1)*0.8)}'`
	else
		cpuCore="1"
	fi
	# ----- cpu end ------

	if ! mw_valid_file "${mariadbDir}/mariadb-${MY_VER}.tar.gz" 2048 gz 2>/dev/null; then
		mw_download "https://archive.mariadb.org/mariadb-${MY_VER}/source/mariadb-${MY_VER}.tar.gz" \
			"${mariadbDir}/mariadb-${MY_VER}.tar.gz" 2048 gz \
			"https://mirrors.aliyun.com/mariadb/mariadb-${MY_VER}/source/mariadb-${MY_VER}.tar.gz" || exit 1
	fi

	if [ ! -d ${mariadbDir}/mariadb-${MY_VER} ];then
		 cd ${mariadbDir} && tar -zxvf  ${mariadbDir}/mariadb-${MY_VER}.tar.gz
	fi
	
	INSTALL_CMD=cmake
	# check cmake version
	CMAKE_VERSION=`cmake -version | grep version | awk '{print $3}' | awk -F '.' '{print $1}'`
	if [ "$CMAKE_VERSION" -eq "2" ];then
		mkdir -p /var/log/mariadb
		touch /var/log/mariadb/mariadb.log
		INSTALL_CMD=cmake3
	fi

	WHERE_DIR_GCC=/usr/bin/gcc
	WHERE_DIR_GPP=/usr/bin/g++

	if [ "$sysName" == "Darwin" ];then
		LLVM_DIR=`brew --prefix llvm`
		WHERE_DIR_GCC=${LLVM_DIR}/bin/clang
		WHERE_DIR_GPP=${LLVM_DIR}/bin/clang++
		# export CFLAGS="-Wno-nullability-completeness"
		# export CXXFLAGS="-Wno-nullability-completeness"
		# export CXXFLAGS="-isystem $(xcrun --show-sdk-path)/usr/include/c++/v1"
		# xcode-select -s /Library/Developer/CommandLineTools
	fi

	if [ ! -d $serverPath/mariadb ];then
		cd ${mariadbDir}/mariadb-${MY_VER} && ${INSTALL_CMD} \
		-DCMAKE_INSTALL_PREFIX=$serverPath/mariadb \
		-DMYSQL_DATADIR=$serverPath/mariadb/data/ \
		-DMYSQL_USER=mysql \
		-DMYSQL_UNIX_ADDR=$serverPath/mariadb/mysql.sock \
		-DWITH_MYISAM_STORAGE_ENGINE=1 \
		-DWITH_INNOBASE_STORAGE_ENGINE=1 \
		-DWITH_MEMORY_STORAGE_ENGINE=1 \
		-DENABLED_LOCAL_INFILE=1 \
		-DWITH_PARTITION_STORAGE_ENGINE=1 \
		-DEXTRA_CHARSETS=all \
		-DDEFAULT_CHARSET=utf8mb4 \
		-DDEFAULT_COLLATION=utf8mb4_general_ci \
		-DCMAKE_CXX_COMPILER=${WHERE_DIR_GPP}
		make -j${cpuCore} && make install && make clean

		if [ -d $serverPath/mariadb ];then
			echo '13.1' > $serverPath/mariadb/version.pl
			echo '安装完成'
		else
			echo '安装失败'
			echo 'install fail'>&2
			exit 1
		fi
	fi

	if [ -d ${mariadbDir}/mariadb-${MY_VER} ];then
		rm -rf ${mariadbDir}/mariadb-${MY_VER}
	fi

}

Uninstall_app()
{
	rm -rf $serverPath/mariadb
	echo '卸载完成'
}

action=$1
if [ "${1}" = 'install' ];then
	Install_app
else
	Uninstall_app
fi
