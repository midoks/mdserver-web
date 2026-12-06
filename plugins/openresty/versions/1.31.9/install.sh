#!/bin/bash
PATH=/bin:/sbin:/usr/bin:/usr/sbin:/usr/local/bin:/usr/local/sbin:~/bin:/opt/homebrew/bin
export PATH

# cd /Users/midoks/Desktop/mwdev/server/mdserver-web/plugins/openresty && bash install.sh install 1.31.1
# cd /www/server/mdserver-web/plugins/openresty && bash install.sh install 1.31.1

curPath=`pwd`
rootPath=$(dirname "$curPath")
rootPath=$(dirname "$rootPath")
serverPath=$(dirname "$rootPath")

sysName=`uname`
action=$1
type=$2

VERSION=1.31.9.1

# 版本自适应：优先从官方目录探测最新版，失败时沿用本目录的稳定版本
if [ -f ${rootPath}/scripts/lib_download.sh ];then
	. ${rootPath}/scripts/lib_download.sh 2>/dev/null
fi
if [ -f ${rootPath}/scripts/lib_version.sh ];then
	. ${rootPath}/scripts/lib_version.sh 2>/dev/null
	DETECTED_VER=$(mw_ver_openresty 2>/dev/null || true)
	[ -n "${DETECTED_VER}" ] && VERSION="${DETECTED_VER}"
fi

openrestyDir=${serverPath}/source/openresty

Install_openresty()
{
	if [ "${action}" = "install" ];then
		if [ -d $serverPath/openresty ];then
			exit 0
		fi
	fi
	
	# ----- cpu start ------
	if [ -z "${cpuCore}" ]; then
    	cpuCore="1"
	fi

	if [ -f /proc/cpuinfo ];then
		cpuCore=`cat /proc/cpuinfo | grep "processor" | wc -l`
	fi

	MEM_INFO=$(free -m|grep Mem|awk '{printf("%.f",($2)/1024)}')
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

	mkdir -p ${openrestyDir}
	echo '正在安装脚本文件...'

	# 统一安全下载：官方源优先，GitHub tag 归档备用，带格式/体积/完整性校验与断点续传
	if ! mw_valid_file ${openrestyDir}/openresty-${VERSION}.tar.gz 2048 gz;then
		mw_download "https://openresty.org/download/openresty-${VERSION}.tar.gz" \
			${openrestyDir}/openresty-${VERSION}.tar.gz 2048 gz \
			"https://github.com/openresty/openresty/archive/refs/tags/v${VERSION}.tar.gz" || {
			echo "OpenResty 源码下载失败，安装终止"; exit 1; }
	fi

	cd ${openrestyDir} && tar -zxvf openresty-${VERSION}.tar.gz

	OPTIONS=''

	opensslVersion="4.0.2"
	DETECTED_OSSL=$(mw_ver_openssl 2>/dev/null || true)
	[ -n "${DETECTED_OSSL}" ] && opensslVersion="${DETECTED_OSSL}"
	libresslVersion="3.9.1"
	pcreVersion='8.45'
	if [ "$sysName" = "Darwin" ];then

		if [ ! -f ${openrestyDir}/pcre-${pcreVersion}.tar.gz ];then
			wget -O ${openrestyDir}/pcre-${pcreVersion}.tar.gz https://netix.dl.sourceforge.net/project/pcre/pcre/${pcreVersion}/pcre-${pcreVersion}.tar.gz
		fi

		if [ ! -d ${openrestyDir}/pcre-${pcreVersion} ];then
			cd ${openrestyDir} &&  tar -zxvf pcre-${pcreVersion}.tar.gz
		fi
		OPTIONS="${OPTIONS} --with-pcre=${openrestyDir}/pcre-${pcreVersion}"


		if ! mw_valid_file ${openrestyDir}/openssl-${opensslVersion}.tar.gz 2048 gz;then
	        mw_download "https://www.openssl.org/source/openssl-${opensslVersion}.tar.gz" \
	            ${openrestyDir}/openssl-${opensslVersion}.tar.gz 2048 gz \
	            "https://mirrors.huaweicloud.com/openssl/source/openssl-${opensslVersion}.tar.gz" || {
	            echo "OpenSSL 源码下载失败，安装终止"; exit 1; }
	    fi

	    if [ ! -d ${openrestyDir}/openssl-${opensslVersion} ];then
			cd ${openrestyDir} &&  tar -zxvf openssl-${opensslVersion}.tar.gz
		fi
	    OPTIONS="${OPTIONS} --with-openssl=${openrestyDir}/openssl-${opensslVersion}"

		# BREW_DIR=`which brew`
		# BREW_DIR=${BREW_DIR/\/bin\/brew/}

		# brew info openssl@1.1 | grep /opt/homebrew/Cellar/openssl@1.1 | cut -d \  -f 1 | awk 'END {print}'
		# OPENSSL_LIB_DEPEND_DIR=`brew info openssl@1.1 | grep ${BREW_DIR}/Cellar/openssl@1.1 | cut -d \  -f 1 | awk 'END {print}'`
		# OPTIONS="${OPTIONS} --with-openssl=${OPENSSL_LIB_DEPEND_DIR}"
	else
		if ! mw_valid_file ${openrestyDir}/openssl-${opensslVersion}.tar.gz 2048 gz;then
	        mw_download "https://www.openssl.org/source/openssl-${opensslVersion}.tar.gz" \
	            ${openrestyDir}/openssl-${opensslVersion}.tar.gz 2048 gz \
	            "https://mirrors.huaweicloud.com/openssl/source/openssl-${opensslVersion}.tar.gz" || {
	            echo "OpenSSL 源码下载失败，安装终止"; exit 1; }
	    fi

	    if [ ! -d ${openrestyDir}/openssl-${opensslVersion} ];then
			cd ${openrestyDir} &&  tar -zxvf openssl-${opensslVersion}.tar.gz
		fi
		OPTIONS="${OPTIONS} --with-openssl=${openrestyDir}/openssl-${opensslVersion}"

	fi

	if [[ "$VERSION" =~ "1.31.1" ]];then
		OPTIONS="${OPTIONS} --with-http_v3_module"

		# if [ ! -f ${openrestyDir}/libressl-${libresslVersion}.tar.gz ];then
	    #     wget -O ${openrestyDir}/libressl-${libresslVersion}.tar.gz https://ftp.openbsd.org/pub/OpenBSD/LibreSSL/libressl-${libresslVersion}.tar.gz
	    # fi

	    # if [ ! -d ${openrestyDir}/libressl-${libresslVersion} ];then
		# 	cd ${openrestyDir} &&  tar -zxvf libressl-${libresslVersion}.tar.gz
		# fi
	    
	    # OPTIONS="${OPTIONS} --with-cc-opt=-I${openrestyDir}/libressl-${libresslVersion}/libressl/build/include"
	    # OPTIONS="${OPTIONS} --with-cc-opt=-I${openrestyDir}/libressl-${libresslVersion}/libressl/build/lib"
	fi

	# br
	if [ ! -d ${openrestyDir}/ngx_brotli ];then
		cd ${openrestyDir} && git clone https://github.com/wxx9248/ngx_brotli.git
		cd ${openrestyDir}/ngx_brotli && git submodule update --init

		OPTIONS="${OPTIONS} --add-module=${openrestyDir}/ngx_brotli"
	fi

	OPTIONS="${OPTIONS} --with-threads"
	OPTIONS="${OPTIONS} --with-pcre-jit"
	OPTIONS="${OPTIONS} --with-http_gzip_static_module"

	if [ "$sysName" != "Darwin" ];then
		OPTIONS="${OPTIONS} --with-file-aio"
	fi

	#zstd
	if [ ! -d ${openrestyDir}/zstd-nginx-module-master ];then
		cd ${openrestyDir} && wget -O $openrestyDir/zstd-nginx-module.tar.gz https://github.com/tokers/zstd-nginx-module/archive/refs/heads/master.tar.gz
		cd ${openrestyDir} && tar -zxvf zstd-nginx-module.tar.gz

		if [ "$sysName" = "Darwin" ];then
			export ZSTD_INC=/opt/homebrew/include
			export ZSTD_LIB=/opt/homebrew/lib
		fi

		pkg-config --exists --print-errors libzstd
		if [ "$?" = "0" ];then
			OPTIONS="${OPTIONS} --add-module=${openrestyDir}/zstd-nginx-module-master"
		fi
	fi
	
	

	cd ${openrestyDir}/openresty-${VERSION} && ./configure \
	--prefix=$serverPath/openresty \
	$OPTIONS \
	--with-stream \
	--with-http_v2_module \
	--with-http_ssl_module  \
	--with-http_slice_module \
	--with-http_stub_status_module \
	--with-http_sub_module \
	--with-http_realip_module
	# --without-luajit-gc64
	# --with-debug
	# 用于调式

	CMD_MAKE=`which gmake`
	if [ "$?" = "0" ];then
		gmake -j${cpuCore} && gmake install && gmake clean
	else
		make -j${cpuCore} && make install && make clean
	fi


    if [ -d ${openrestyDir}/pcre-${pcreVersion} ];then
    	rm -rf ${openrestyDir}/pcre-${pcreVersion}
    fi

    if [ -d ${openrestyDir}/openssl-${opensslVersion} ];then
    	rm -rf ${openrestyDir}/openssl-${opensslVersion}
    fi

    if [ -d ${openrestyDir}/libressl-${libresslVersion} ];then
    	rm -rf ${openrestyDir}/libressl-${libresslVersion}
    fi

    if [ -d $openrestyDir/openresty-${VERSION} ];then
		rm -rf $openrestyDir/openresty-${VERSION}
	fi

	# if [ -d $openrestyDir/zstd-nginx-module-master ];then
	# 	rm -rf $openrestyDir/zstd-nginx-module-master
	# fi

	# if [ -d $openrestyDir/ngx_brotli ];then
	# 	rm -rf $openrestyDir/ngx_brotli
	# fi
	echo 'Installation of Openresty completed'
}

Uninstall_openresty()
{
	echo 'Uninstalling Openresty completed'
}

action=$1
if [ "${1}" = "install" ];then
	Install_openresty
elif [ "${1}" = "upgrade" ];then
	Install_openresty
else
	Uninstall_openresty
fi
