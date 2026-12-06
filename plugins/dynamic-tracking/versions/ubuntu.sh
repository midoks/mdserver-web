#!/bin/bash
PATH=/bin:/sbin:/usr/bin:/usr/sbin:/usr/local/bin:/usr/local/sbin:~/bin
export PATH

curPath=`pwd`
rootPath=$(dirname "$curPath")
rootPath=$(dirname "$rootPath")
serverPath=$(dirname "$rootPath")

SYS_ARCH=`arch`

# export GOPROXY=https://goproxy.io
# export GO111MODULE=on


apt-get -y install build-essential git make libelf-dev strace tar bpfcc-tools libbpf-dev

# clang -v
apt-get -y install clang llvm

apt-get -y install golang
