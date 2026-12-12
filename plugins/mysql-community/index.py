# coding=utf-8

import sys
import io
import os
import time
import subprocess
import re
import json
import tempfile
import gzip

from packaging import version as pk_version

web_dir = os.getcwd() + "/web"
if os.path.exists(web_dir):
    sys.path.append(web_dir)
    os.chdir(web_dir)

import core.mw as mw


app_debug = False
if mw.isAppleSystem():
    app_debug = True


def getPluginName():
    return 'mysql-community'


def getPluginDir():
    return mw.getPluginDir() + '/' + getPluginName()


def getSPluginDir():
    return '/www/server/mdserver-web/plugins/' + getPluginName()


def getServerDir():
    return mw.getServerDir() + '/' + getPluginName()


def is_number(s):
    try:
        float(s)
        return True
    except ValueError:
        pass

    try:
        import unicodedata
        unicodedata.numeric(s)
        return True
    except (TypeError, ValueError):
        pass

    return False


def getBackupDir():
    bk_path = mw.getBackupDir() + "/database/mysql-community"
    if not os.path.isdir(bk_path):
        mw.execShell("mkdir -p {}".format(bk_path))
    return bk_path

def getImportDir():
    import_path = mw.getBackupDir() + "/import"
    if not os.path.isdir(import_path):
        mw.execShell("mkdir -p {}".format(import_path))
    return import_path

def getConf():
    path = getServerDir() + '/etc/my.cnf'
    return path


def getDbPort():
    file = getConf()
    content = mw.readFile(file)
    rep = r'port\s*=\s*(.*)'
    tmp = re.search(rep, content)
    return tmp.groups()[0].strip()

def getDbServerId():
    file = getConf()
    content = mw.readFile(file)
    rep = r'server-id\s*=\s*(.*)'
    tmp = re.search(rep, content)
    return tmp.groups()[0].strip()

def getSocketFile():
    file = getConf()
    content = mw.readFile(file)
    rep = r'socket\s*=\s*(.*)'
    tmp = re.search(rep, content)

    socket = tmp.groups()[0].strip()
    return socket


def getErrorLogsFile():
    file = getConf()
    content = mw.readFile(file)
    rep = r'log-error\s*=\s*(.*)'
    tmp = re.search(rep, content)
    return tmp.groups()[0].strip()

def getAuthPolicy():
    file = getConf()
    content = mw.readFile(file)
    rep = r'authentication_policy\s*=\s*(.*)'
    tmp = re.search(rep, content)
    if tmp:
        return tmp.groups()[0].strip()

    rep2 = r'default-authentication-plugin\s*=\s*(.*)'
    tmp2 = re.search(rep, content)
    if tmp2:
        return tmp2.groups()[0].strip()
    # caching_sha2_password
    return 'mysql_native_password'
    
def getInitdTpl(version=''):
    path = getPluginDir() + '/init.d/mysql' + version + '.tpl'
    if not os.path.exists(path):
        path = getPluginDir() + '/init.d/mysql.tpl'
    return path

def contentReplace(content):
    service_path = mw.getServerDir()
    content = content.replace('{$ROOT_PATH}', mw.getFatherDir())
    content = content.replace('{$SERVER_PATH}', service_path)
    content = content.replace('{$SERVER_APP_PATH}',service_path + '/' + getPluginName())

    server_id = int(time.time())
    content = content.replace('{$SERVER_ID}', str(server_id))
    return content


def pSqliteDb(dbname='databases'):
    file = getServerDir() + '/mysql.db'
    name = 'mysql'

    import_sql = mw.readFile(getPluginDir() + '/conf/mysql.sql')
    md5_sql = mw.md5(import_sql)

    import_sign = False
    save_md5_file = getServerDir() + '/import_sql.md5'
    if os.path.exists(save_md5_file):
        save_md5_sql = mw.readFile(save_md5_file)
        if save_md5_sql != md5_sql:
            import_sign = True
            mw.writeFile(save_md5_file, md5_sql)
    else:
        mw.writeFile(save_md5_file, md5_sql)

    if not os.path.exists(file) or import_sql:
        conn = mw.M(dbname).dbPos(getServerDir(), name)
        csql_list = import_sql.split(';')
        for index in range(len(csql_list)):
            conn.execute(csql_list[index], ())

    conn = mw.M(dbname).dbPos(getServerDir(), name)
    return conn


def pMysqlDb():
    # pymysql
    db = mw.getMyORM()
    # MySQLdb |
    # db = mw.getMyORMDb()

    db.setPort(getDbPort())
    db.setSocket(getSocketFile())
    # db.setCharset("utf8")
    db.setPwd(pSqliteDb('config').where('id=?', (1,)).getField('mysql_root'))
    return db


def initDreplace(version=''):

    t = getServerDir()
    if not os.path.exists(t):
        return

    conf_dir = getServerDir() + '/etc'
    mode_dir = conf_dir + '/mode'

    conf_list = [
        conf_dir,
        mode_dir,
    ]
    for conf in conf_list:
        if not os.path.exists(conf):
            os.mkdir(conf)

    tmp_dir = getServerDir() + '/tmp'
    if not os.path.exists(tmp_dir):
        os.mkdir(tmp_dir)
        mw.execShell("chown -R mysql:mysql " + tmp_dir)
        mw.execShell("chmod 750 " + tmp_dir)

    my_conf = conf_dir + '/my.cnf'
    if not os.path.exists(my_conf):
        tpl = getPluginDir() + '/conf/my' + version + '.cnf'
        content = mw.readFile(tpl)
        content = contentReplace(content)
        mw.writeFile(my_conf, content)

    classic_conf = mode_dir + '/classic.cnf'
    if not os.path.exists(classic_conf):
        tpl = getPluginDir() + '/conf/classic.cnf'
        content = mw.readFile(tpl)
        content = contentReplace(content)
        mw.writeFile(classic_conf, content)

    gtid_conf = mode_dir + '/gtid.cnf'
    if not os.path.exists(gtid_conf):
        tpl = getPluginDir() + '/conf/gtid.cnf'
        content = mw.readFile(tpl)
        content = contentReplace(content)
        mw.writeFile(gtid_conf, content)

    # systemd
    systemDir = mw.systemdCfgDir()
    systemService = systemDir + '/mysql-community.service'
    systemServiceTpl = getPluginDir() + '/init.d/mysql' + version + '.service.tpl'
    if os.path.exists(systemDir) and not os.path.exists(systemService):
        service_path = mw.getServerDir()
        content = mw.readFile(systemServiceTpl)
        content = content.replace('{$SERVER_PATH}', service_path)
        mw.writeFile(systemService, content)
        mw.execShell('systemctl daemon-reload')

    if mw.getOs() != 'darwin':
        mw.execShell('chown -R mysql mysql ' + getServerDir())

    if mw.isAppleSystem():
        initd_path = getServerDir() + '/init.d'
        if not os.path.exists(initd_path):
            os.mkdir(initd_path)

        file_bin = initd_path + '/' + getPluginName()
        if not os.path.exists(file_bin):
            initd_tpl = getInitdTpl(version)
            content = mw.readFile(initd_tpl)
            content = contentReplace(content)
            mw.writeFile(file_bin, content)
            mw.execShell('chmod +x ' + file_bin)
    return 'ok'

def process_status():
    cmd = "ps -ef|grep mysql-community|grep mysql |grep -v grep | grep -v python | awk '{print $2}'"
    data = mw.execShell(cmd)
    if data[0] == '':
        return 'stop'
    return 'start'

def status(version=''):
    pid = getPidFile()
    if not os.path.exists(pid):
        return 'stop'
    return 'start'


def getDataDir():
    file = getConf()
    content = mw.readFile(file)
    rep = r'datadir\s*=\s*(.*)'
    tmp = re.search(rep, content)
    return tmp.groups()[0].strip()

def getLogBinName():
    file = getConf()
    content = mw.readFile(file)
    rep = r'log-bin\s*=\s*(.*)'
    tmp = re.search(rep, content)
    return tmp.groups()[0].strip()

def getPidFile():
    file = getConf()
    content = mw.readFile(file)
    rep = r'pid-file\s*=\s*(.*)'
    tmp = re.search(rep, content)
    return tmp.groups()[0].strip()


def binLog(version=''):
    args = mw.getPluginArgs()
    conf = getConf()
    con = mw.readFile(conf)
    
    if con.find('#log-bin=mysql-bin') != -1:
        if 'status' in args:
            return mw.returnJson(False, '0')
        con = con.replace('#log-bin=mysql-bin', 'log-bin=mysql-bin')
        con = con.replace('#binlog_format=mixed', 'binlog_format=mixed')

        con = con.replace('skip-log-bin', '#skip-log-bin')
        con = con.replace('disable-log-bin', '#disable-log-bin')
        con = con.replace('skip-slave-start', '#skip-slave-start')

        mw.writeFile(conf, con)
        mw.execShell('sync')
        restart(version)
    else:
        path = getDataDir()
        if 'status' in args:
            dsize = 0
            for n in os.listdir(path):
                if len(n) < 9:
                    continue
                if n[0:9] == 'mysql-bin':
                    dsize += os.path.getsize(path + '/' + n)
            return mw.returnJson(True, dsize)
        con = con.replace('log-bin=mysql-bin', '#log-bin=mysql-bin')
        con = con.replace('binlog_format=mixed', '#binlog_format=mixed')

        con = con.replace('#skip-log-bin', 'skip-log-bin')
        con = con.replace('#disable-log-bin', 'disable-log-bin')
        con = con.replace('#skip-slave-start', 'skip-slave-start')
        
        mw.writeFile(conf, con)
        mw.execShell('sync')
        restart(version)
        mw.execShell('rm -f ' + path + '/mysql-bin.*')
        mw.execShell('rm -f ' + path + '/binlog.*')
    return mw.returnJson(True, '设置成功!')


def setSkipGrantTables(v):
    '''
    设置是否密码验证
    '''
    conf = getConf()
    con = mw.readFile(conf)
    if v:
        if con.find('#skip-grant-tables') != -1:
            con = con.replace('#skip-grant-tables', 'skip-grant-tables')
    else:
        con = con.replace('skip-grant-tables', '#skip-grant-tables')
    mw.writeFile(conf, con)
    return True

def binLogList():
    args = mw.getPluginArgs()
    data = mw.checkPluginArgs(args, ['page', 'page_size', 'tojs'])
    if not data[0]:
        return data[1]

    page = int(args['page'])
    page_size = int(args['page_size'])

    data_dir = getDataDir()
    log_bin_name = getLogBinName()

    alist = os.listdir(data_dir)
    log_bin_l = []
    for x in range(len(alist)):
        f = alist[x]
        t = {}
        if f.startswith(log_bin_name) and not f.endswith('.index'):
            abspath = data_dir + '/' + f
            t['name'] = f
            t['size'] = os.path.getsize(abspath)
            t['time'] = mw.getDataFromInt(os.path.getctime(abspath))
            log_bin_l.append(t)

    log_bin_l = sorted(log_bin_l, key=lambda x: x['time'], reverse=True)

    # print(log_bin_l)
    # print(data_dir, log_bin_name)

    count = len(log_bin_l)

    page_start = (page - 1) * page_size
    page_end = page_start + page_size
    if page_end > count:
        page_end = count

    data = {}
    page_args = {}
    page_args['count'] = count
    page_args['p'] = page
    page_args['row'] = page_size
    page_args['tojs'] = args['tojs']
    data['page'] = mw.getPage(page_args)
    data['data'] = log_bin_l[page_start:page_end]

    return mw.getJson(data)

def cleanBinLog():
    db = pMysqlDb()
    cleanTime = time.strftime('%Y-%m-%d %H:%i:%s', time.localtime())
    db.execute("PURGE MASTER LOGS BEFORE '" + cleanTime + "';")
    return mw.returnJson(True, '清理BINLOG成功!')

def getErrorLog():
    args = mw.getPluginArgs()
    filename = getErrorLogsFile()
    if not os.path.exists(filename):
        return mw.returnJson(False, '指定文件不存在!')
    if 'close' in args:
        mw.writeFile(filename, '')
        return mw.returnJson(False, '日志已清空')
    info = mw.getLastLine(filename, 18)
    return mw.returnJson(True, 'OK', info)


def getShowLogFile():
    file = getConf()
    content = mw.readFile(file)
    rep = r'slow-query-log-file\s*=\s*(.*)'
    tmp = re.search(rep, content)
    return tmp.groups()[0].strip()

def getMdb8Ver():
    return ['8.0','8.1','8.2','8.3','8.4','9.0','9.1', '9.2', '9.3', '9.4','9.7','26.7','26.10']

def getSlaveName():
    mdb8 = getMdb8Ver()

    version = "5.6"
    version_pl = getServerDir() + "/version.pl"
    if os.path.exists(version_pl):
        version = mw.readFile(version_pl).strip()
        
    if mw.inArray(mdb8, version):
        return 'replica'
    return 'slave'


def getSlaveNameByVer(version=''):
    # 与 getSlaveName 相同, 但使用显式传入的版本, 避免依赖全局 version
    # MySQL 8.4 起 SLAVE 相关语句已移除, 只能用 REPLICA
    if mw.inArray(getMdb8Ver(), version):
        return 'replica'
    return 'slave'

def pGetDbUser():
    if mw.isAppleSystem():
        user = mw.execShell("who | sed -n '2, 1p' |awk '{print $1}'")[0].strip()
        return user
    return 'mysql'


def initMysql57Data():
    datadir = getDataDir()
    if not os.path.exists(datadir + '/mysql'):
        serverdir = getServerDir()
        myconf = serverdir + "/etc/my.cnf"
        user = pGetDbUser()

        cmd = serverdir + '/bin/mysqld --basedir=' + serverdir + ' --datadir=' + \
            datadir + ' --initialize-insecure --explicit_defaults_for_timestamp'
        # print(cmd)
        data = mw.execShell(cmd)
        # print(data)
        if data[1].lower().find('error') != -1:
            exit("Init MySQL5.7 Data Error:"+data[1])

        if not mw.isAppleSystem():
            mw.execShell('chown -R mysql:mysql ' + datadir)
            mw.execShell('chmod -R 755 ' + datadir)
        return False
    return True


def initMysql8Data():
    '''
    chmod 644 /www/server/mysql-community/etc/my.cnf
    try:
    mysqld --basedir=/usr  --datadir=/www/server/mysql-community/data --initialize-insecure
    mysqld --defaults-file=/www/server/mysql-community/etc/my.cnf --initialize-insecure
    mysqld --initialize-insecure
    select user, plugin from user;
    update user set authentication_string=password("123123"),plugin='mysql_native_password' where user='root';
    '''
    datadir = getDataDir()
    if not os.path.exists(datadir + '/mysql'):
        serverdir = getServerDir()
        user = pGetDbUser()

        cmd = serverdir + '/bin/mysqld --basedir=' + serverdir + ' --datadir=' + datadir + \
            ' --initialize-insecure --lower-case-table-names=1'
        # print(cmd)
        data = mw.execShell(cmd)
        # print(data)
        if data[1].lower().find('error') != -1:
            exit("Init MySQL8+ Data Error:"+data[1])
        if data[1].lower().find('not found') != -1:
            exit("Init MySQL8+ Data Error:"+data[1])

        if not mw.isAppleSystem():
            mw.execShell('chown -R mysql:mysql ' + datadir)
            mw.execShell('chmod -R 755 ' + datadir)
        return False
    return True


def initMysql8Pwd():
    '''
    /usr/bin/mysql --defaults-file=/www/server/mysql-apt/etc/my.cnf -uroot -e"UPDATE mysql.user SET password=PASSWORD('BhIroUczczNVaKvw') WHERE user='root';flush privileges;"
    /usr/bin/mysql --defaults-file=/www/server/mysql-apt/etc/my.cnf -uroot -e"alter user 'root'@'localhost' identified by '123456';"
    '''
    time.sleep(5)

    serverdir = getServerDir()
    myconf = serverdir + "/etc/my.cnf"
    pwd = mw.getRandomString(16)

    cmd_my = serverdir + '/bin/mysql'

    cmd_pass = cmd_my + ' --defaults-file=' + myconf + ' -uroot -e'
    cmd_pass = cmd_pass + '"alter user \'root\'@\'localhost\' identified by \'' + pwd + '\';'
    cmd_pass = cmd_pass + 'flush privileges;"'
    # print(cmd_pass)
    data = mw.execShell(cmd_pass)
    # print(data)

    # 删除空账户
    drop_empty_user = cmd_my + ' --defaults-file=' + myconf + ' -uroot -p' + \
        pwd + ' -e "use mysql;delete from user where USER=\'\'"'
    mw.execShell(drop_empty_user)

    # 删除测试数据库
    drop_test_db = cmd_my + ' --defaults-file=' + myconf + ' -uroot -p' + \
        pwd + ' -e "drop database test";'
    mw.execShell(drop_test_db)

    pSqliteDb('config').where('id=?', (1,)).save('mysql_root', (pwd,))

    # 删除冗余账户
    hostname = mw.execShell('hostname')[0].strip()
    if hostname != 'localhost':
        drop_hostname =  cmd_my + ' --defaults-file=' + myconf + ' -uroot -p' + pwd + ' -e "drop user \'\'@\'' + hostname + '\'";'
        mw.execShell(drop_hostname)

        drop_root_hostname =  cmd_my + ' --defaults-file=' + myconf + ' -uroot -p' + pwd + ' -e "drop user \'root\'@\'' + hostname + '\'";'
        mw.execShell(drop_root_hostname)

    return True


def my8cmd(version, method):
    initDreplace(version)
    # mysql 8.0  and 5.7
    mdb8 = getMdb8Ver()

    init_file = ""
    if mw.isAppleSystem():
        initd_path = getServerDir() + '/init.d'
        init_file = initd_path + '/' + getPluginName()

    try:

        isInited = True
        if mw.inArray(mdb8, version):
            isInited = initMysql8Data()
        else:
            isInited = initMysql57Data()

        if not isInited:
            if not mw.isSupportSystemctl():
                cmd_init_start = init_file + ' start'
                subprocess.Popen(cmd_init_start, stdout=subprocess.PIPE, shell=True,
                                 bufsize=4096, stderr=subprocess.PIPE)

                time.sleep(6)
            else:
                mw.execShell('systemctl start '+getPluginName())

            for x in range(10):
                mydb_status = process_status()
                if mydb_status == 'start':
                    initMysql8Pwd()
                    break
                time.sleep(1)

            if not mw.isSupportSystemctl():
                cmd_init_stop = init_file + ' stop'
                subprocess.Popen(cmd_init_stop, stdout=subprocess.PIPE, shell=True,
                                 bufsize=4096, stderr=subprocess.PIPE)
                time.sleep(3)
            else:
                mw.execShell('systemctl stop ' + getPluginName())

        if not mw.isSupportSystemctl():
            cmd = init_file + ' ' + method
            sub = subprocess.Popen(cmd, stdout=subprocess.PIPE, shell=True,
                                   bufsize=4096, stderr=subprocess.PIPE)
            sub.wait(5)
        else:
            mw.execShell('systemctl ' + method + ' '+getPluginName())
        return 'ok'
    except Exception as e:
        return str(e)


def appCMD(version, action):
    return my8cmd(version, action)


def start(version=''):
    return appCMD(version, 'start')


def stop(version=''):
    return appCMD(version, 'stop')


def restart(version=''):
    slow_log = getShowLogFile()
    if os.path.exists(slow_log):
        mw.writeFile(slow_log, '')

    error_log = getErrorLogsFile()
    if os.path.exists(error_log):
        mw.writeFile(error_log, '')
    return appCMD(version, 'restart')


def reload(version=''):
    return appCMD(version, 'reload')


def initdStatus():
    return mw.getPluginInitdStatusSimple(getPluginName())


def initdInstall():
    return mw.installPluginInitdSimple(getPluginName())


def initdUinstall():
    return mw.uninstallPluginInitdSimple(getPluginName())


def getMyDbPos():
    file = getConf()
    content = mw.readFile(file)
    rep = r'datadir\s*=\s*(.*)'
    tmp = re.search(rep, content)
    return tmp.groups()[0].strip()


def setMyDbPos(version=''):
    args = mw.getPluginArgs()
    data = mw.checkPluginArgs(args, ['datadir'])
    if not data[0]:
        return data[1]

    s_datadir = getMyDbPos()
    t_datadir = args['datadir']
    if t_datadir == s_datadir:
        return mw.returnJson(False, '与当前存储目录相同，无法迁移文件!')

    if not os.path.exists(t_datadir):
        mw.execShell('mkdir -p ' + mw.quote(t_datadir))

    # mw.execShell('/etc/init.d/mysqld stop')
    stop(version)
    mw.execShell('cp -rf ' + mw.quote(s_datadir) + '/* ' + mw.quote(t_datadir) + '/')
    mw.execShell('chown -R mysql mysql ' + mw.quote(t_datadir))
    mw.execShell('chmod -R 755 ' + mw.quote(t_datadir))
    mw.execShell('rm -f ' + mw.quote(t_datadir) + '/*.pid')
    mw.execShell('rm -f ' + mw.quote(t_datadir) + '/*.err')

    path = getServerDir()
    myfile = path + '/etc/my.cnf'
    mycnf = mw.readFile(myfile)
    mw.writeFile(path + '/etc/my_backup.cnf', mycnf)

    mycnf = mycnf.replace(s_datadir, t_datadir)
    mw.writeFile(myfile, mycnf)
    restart(version)

    result = mw.execShell('ps -ef|grep mysqld| grep -v grep|grep -v python')
    if len(result[0]) > 10:
        mw.writeFile('data/datadir.pl', t_datadir)
        return mw.returnJson(True, '存储目录迁移成功!')
    else:
        mw.execShell('pkill -9 mysqld')
        mw.writeFile(myfile, mw.readFile(path + '/etc/my_backup.cnf'))
        start()
        return mw.returnJson(False, '文件迁移失败!')


def getMyPort():
    file = getConf()
    content = mw.readFile(file)
    rep = r'port\s*=\s*(.*)'
    tmp = re.search(rep, content)
    return tmp.groups()[0].strip()


def setMyPort():
    args = mw.getPluginArgs()
    data = mw.checkPluginArgs(args, ['port'])
    if not data[0]:
        return data[1]

    port = args['port']
    file = getConf()
    content = mw.readFile(file)
    rep = r"port\s*=\s*([0-9]+)\s*\n"
    content = re.sub(rep, 'port = ' + port + '\n', content)
    mw.writeFile(file, content)
    restart()
    return mw.returnJson(True, '编辑成功!')


def runInfo(version):

    if status(version) == 'stop':
        return mw.returnJson(False, 'MySQL未启动', [])

    db = pMysqlDb()
    try:
        data = db.query('show global status')
    except Exception as e:
        data = e
    isError = isSqlError(data)
    if isError != None:
        return isError

    gets = ['Max_used_connections', 'Com_commit', 'Com_select', 'Com_rollback', 'Questions', 'Innodb_buffer_pool_reads', 'Innodb_buffer_pool_read_requests', 'Key_reads', 'Key_read_requests', 'Key_writes',
            'Key_write_requests', 'Qcache_hits', 'Qcache_inserts', 'Bytes_received', 'Bytes_sent', 'Aborted_clients', 'Aborted_connects',
            'Created_tmp_disk_tables', 'Created_tmp_tables', 'Innodb_buffer_pool_pages_dirty', 'Opened_files', 'Open_tables', 'Opened_tables', 'Select_full_join',
            'Select_range_check', 'Sort_merge_passes', 'Table_locks_waited', 'Threads_cached', 'Threads_connected', 'Threads_created', 'Threads_running', 'Connections', 'Uptime']

    result = {}
    # print(data)
    for d in data:
        vname = d["Variable_name"]
        for g in gets:
            if vname == g:
                result[g] = d["Value"]

    # print(result, int(result['Uptime']))
    result['Run'] = int(time.time()) - int(result['Uptime'])
    cmd_status = 'show master status'
    if pk_version.parse(version) > pk_version.parse("8.0"):
        cmd_status = 'SHOW BINARY LOG STATUS'
    try:
        tmp = db.query(cmd_status)
        result['File'] = tmp[0]["File"]
        result['Position'] = tmp[0]["Position"]
    except:
        result['File'] = 'OFF'
        result['Position'] = 'OFF'
    return mw.getJson(result)


def myDbStatus(version):
    result = {}
    db = pMysqlDb()
    try:
        data = db.query('show variables')
    except Exception as e:
        data = e
    isError = isSqlError(data)
    if isError != None:
        return isError

    gets = ['table_open_cache', 'thread_cache_size', 'key_buffer_size', 'tmp_table_size', 'max_heap_table_size', 'innodb_buffer_pool_size',
            'innodb_additional_mem_pool_size', 'innodb_log_buffer_size', 'max_connections', 'sort_buffer_size', 'read_buffer_size', 'read_rnd_buffer_size', 'join_buffer_size', 'thread_stack', 'binlog_cache_size']

    if pk_version.parse(version) < pk_version.parse("8.0"):
        gets.append('query_cache_size')

    result['mem'] = {}
    for d in data:
        vname = d['Variable_name']
        for g in gets:
            # print(g)
            if vname == g:
                result['mem'][g] = d["Value"]
    return mw.getJson(result)


def setDbStatus(version):
    gets = ['key_buffer_size', 'tmp_table_size', 'max_heap_table_size', 'innodb_buffer_pool_size', 'innodb_log_buffer_size', 'max_connections',
            'table_open_cache', 'thread_cache_size', 'sort_buffer_size', 'read_buffer_size', 'read_rnd_buffer_size', 'join_buffer_size', 'thread_stack', 'binlog_cache_size']

    if pk_version.parse(version) < pk_version.parse("8.0"):
        gets = ['key_buffer_size', 'query_cache_size', 'tmp_table_size', 'max_heap_table_size', 'innodb_buffer_pool_size', 'innodb_log_buffer_size', 'max_connections',
                'table_open_cache', 'thread_cache_size', 'sort_buffer_size', 'read_buffer_size', 'read_rnd_buffer_size', 'join_buffer_size', 'thread_stack', 'binlog_cache_size']

    # print(gets)
    emptys = ['max_connections', 'thread_cache_size', 'table_open_cache']
    args = mw.getPluginArgs()
    conFile = getConf()
    content = mw.readFile(conFile)
    n = 0
    for g in gets:
        s = 'M'
        if n > 5:
            s = 'K'
        if g in emptys:
            s = ''
        rep = r'\s*' + g + r'\s*=\s*\d+(M|K|k|m|G)?\n'
        c = g + ' = ' + args[g] + s + '\n'
        if content.find(g) != -1:
            content = re.sub(rep, '\n' + c, content, 1)
        else:
            content = content.replace('[mysqld]\n', '[mysqld]\n' + c)
        n += 1
    mw.writeFile(conFile, content)
    return mw.returnJson(True, '设置成功!')


def isSqlError(mysqlMsg):
    # 检测数据库执行错误
    mysqlMsg = str(mysqlMsg)
    if "MySQLdb" in mysqlMsg:
        return mw.returnJson(False, 'err:' + str(mysqlMsg) + "\n" + 'MySQLdb组件缺失! <br>进入SSH命令行输入: pip install mysql-python | pip install mysqlclient==2.0.3')
    if "2002," in mysqlMsg:
        return mw.returnJson(False, '数据库连接失败,请检查数据库服务是否启动!')
    if "2003," in mysqlMsg:
        return mw.returnJson(False, "Can't connect to MySQL server on '127.0.0.1' (61)")
    if "using password:" in mysqlMsg:
        return mw.returnJson(False, '数据库密码错误,在管理列表-点击【修复】!')
    if "1045," in mysqlMsg:
        return mw.returnJson(False, '连接错误!')
    if "SQL syntax" in mysqlMsg:
        return mw.returnJson(False, 'SQL语法错误!')
    if "Connection refused" in mysqlMsg:
        return mw.returnJson(False, '数据库连接失败,请检查数据库服务是否启动!')
    if "1133," in mysqlMsg:
        return mw.returnJson(False, '数据库用户不存在!')
    if "1007," in mysqlMsg:
        return mw.returnJson(False, '数据库已经存在!')
    return None


def getMysqlServerVersion(pdb):
    # 获取服务端版本号, 如 8.0.36 / 8.4.2 / 10.6.16-MariaDB
    try:
        rows = pdb.query('select version() as v')
        if rows:
            return str(rows[0].get('v') or '')
    except Exception:
        pass
    return ''


def executeResetMaster(pdb, version=''):
    # 重置 binlog 与 GTID
    # MySQL 8.4 起移除了 RESET MASTER, 改用 RESET BINARY LOGS AND GTIDS
    # 返回 None 表示成功, 否则返回错误信息字符串
    ver = version or getMysqlServerVersion(pdb)
    major = 0
    minor = 0
    m = re.search(r'(\d+)\.(\d+)', ver)
    if m:
        major, minor = int(m.group(1)), int(m.group(2))

    is_mariadb = 'mariadb' in ver.lower()
    if is_mariadb or major < 8 or (major == 8 and minor < 4):
        # MySQL 5.x / 8.0 / MariaDB
        sql_list = ['reset master', 'reset binary logs and gtids']
    else:
        # MySQL 8.4+ / 9.x
        sql_list = ['reset binary logs and gtids', 'reset master']

    last_err = ''
    for sql in sql_list:
        try:
            pdb.execute(sql)
            return None
        except Exception as e:
            last_err = str(e)
            # 仅语法错误(1064)或未知语句(1065)时才尝试另一种写法
            if '1064' not in last_err and '1065' not in last_err:
                break
    return last_err


def setGtidModeStepwise(db, target):
    # GTID_MODE 只能逐级切换: OFF <-> OFF_PERMISSIVE <-> ON_PERMISSIVE <-> ON
    # 先读当前实际值, 再从当前状态逐级走到目标值, 避免 1788 错误
    order = ['OFF', 'OFF_PERMISSIVE', 'ON_PERMISSIVE', 'ON']
    try:
        rows = db.query('select @@global.gtid_mode as v')
        cur = str(rows[0].get('v') or 'OFF').upper() if rows else 'OFF'
    except Exception:
        cur = 'OFF'
    if cur not in order:
        cur = 'OFF'

    if target == 'ON':
        # 开启前必须先打开 enforce_gtid_consistency
        db.query('set global enforce_gtid_consistency=on')

    i = order.index(cur)
    t = order.index(target)
    step = 1 if t > i else -1
    while i != t:
        i += step
        db.query('set global gtid_mode=' + order[i].lower())

    if target == 'OFF':
        # 到达 OFF 后才能关闭 enforce_gtid_consistency
        db.query('set global enforce_gtid_consistency=off')


def __createUser(dbname, username, password, address):
    pdb = pMysqlDb()

    try:
        pdb.execute("CREATE USER %s@'localhost' IDENTIFIED BY %s", (username, password))
    except Exception as e:
        pass

    try:
        pdb.execute("grant all privileges on " + mw.sqlIdent(dbname) + ".* to %s@'localhost'", (username,))
    except Exception as e:
        pass
    
    for a in address.split(','):

        try:
            pdb.execute("CREATE USER %s@%s IDENTIFIED BY %s", (username, a, password))
        except Exception as e:
            pass

        try:
            pdb.execute("grant all privileges on " + mw.sqlIdent(dbname) + ".* to %s@%s", (username, a))
        except Exception as e:
            pass
    try:
        pdb.execute("flush privileges")
    except Exception as e:
        pass


def getDbBackupTaskDir():
    d = mw.getPanelDir() + '/logs/db_backup'
    if not os.path.isdir(d):
        try:
            os.makedirs(d)
        except OSError:
            pass
    return d


def getDbBackupLogFile(name):
    return getDbBackupTaskDir() + '/' + name + '.log'


def getDbBackupMetaFile(name):
    return getDbBackupTaskDir() + '/' + name + '.json'


def getDbBackupProgressFile(name):
    return getDbBackupTaskDir() + '/' + name + '.progress'


def getDbBackupFileName(name, start):
    # 取本次任务开始后生成的备份文件, 用于计算写入进度
    bk_dir = getBackupDir()
    try:
        names = sorted(os.listdir(bk_dir), reverse=True)
    except OSError:
        return ''
    for f in names:
        if not f.startswith('db_' + name + '_'):
            continue
        try:
            if os.path.getmtime(bk_dir + '/' + f) >= start - 2:
                return f
        except OSError:
            pass
    return ''


def getDbSize(name):
    # 优先通过 information_schema 精确统计(不依赖数据目录位置)
    try:
        pwd = rootPwd() or ''
        sock = getSocketFile()
        sql = "SELECT IFNULL(SUM(data_length+index_length),0) FROM information_schema.tables " \
              "WHERE table_schema='%s'" % name.replace("'", "")
        cmd = '%s/bin/mysql -S %s -uroot -p%s -N -e "%s"' % (
            getServerDir(), mw.quote(sock), mw.quote(pwd), sql)
        r = mw.execShell(cmd)
        out = (r[0] or '').strip().split('\n')[-1].strip()
        if out.isdigit() and int(out) > 0:
            return int(out)
    except Exception:
        pass

    # 回退: 统计数据目录大小(优先 my.cnf 中配置的 datadir)
    bases = []
    try:
        data_dir = getDataDir()
        if data_dir:
            bases.append(data_dir.rstrip('/'))
    except Exception:
        pass
    bases.append(getServerDir() + '/data')

    for base in bases:
        d = base + '/' + name
        if not os.path.isdir(d):
            continue
        total = 0
        for root, dirs, files in os.walk(d):
            for f in files:
                try:
                    total += os.path.getsize(os.path.join(root, f))
                except OSError:
                    pass
        if total > 0:
            return total
    return 0


def getDbImportLogFile(name):
    return getDbBackupTaskDir() + '/' + name + '.import.log'


def getDbImportMetaFile(name):
    return getDbBackupTaskDir() + '/' + name + '.import.json'


def getDbImportProgressFile(name):
    return getDbBackupTaskDir() + '/' + name + '.import.progress'


# ---------- 全量同步: 与备份共用 logs/db_backup 任务目录 ----------
def getFullSyncLogFile():
    return getDbBackupTaskDir() + '/full_sync.log'


def getFullSyncProgressFile():
    return getDbBackupTaskDir() + '/full_sync.progress'


def getFullSyncMetaFile():
    return getDbBackupTaskDir() + '/full_sync.json'


def getDbBackupListFunc(dbname=''):
    bkDir = getBackupDir()
    if not os.path.exists(bkDir):
        os.mkdir(bkDir)

    blist = os.listdir(bkDir)
    r = []

    bname = 'db_' + dbname
    blen = len(bname)
    for x in blist:
        fbstr = x[0:blen]
        if fbstr == bname:
            r.append(x)
    return r


def setDbBackup():
    # 请求模式: 校验后启动后台进程并立即返回
    # 后台模式(worker:1): 在当前进程执行备份
    args = mw.getPluginArgs()
    data = mw.checkPluginArgs(args, ['name'])
    if not data[0]:
        return data[1]

    name = args['name']
    is_worker = args.get('worker') == '1'

    backup_path = getBackupDir()
    log_file = getDbBackupLogFile(name)
    progress_file = getDbBackupProgressFile(name)

    if not is_worker:
        find_name = pSqliteDb('databases').where('name=?', (name,)).getField('name')
        if not find_name:
            return mw.returnJson(False, '数据库[' + name + ']不存在!')

        # 已有任务在执行(10分钟内仍有日志写入)时不重复启动
        if os.path.exists(log_file):
            content = mw.readFile(log_file) or ''
            if '__MW_BACKUP_DONE__' not in content and \
                    os.path.getmtime(log_file) > time.time() - 600:
                return mw.returnJson(False, '数据库[' + name + ']正在备份中, 请稍候!')

        start = int(time.time())
        head = 'Starting to backup the database!\n'
        head += '=' * 60 + '\n'
        head += '|--backup database name: ' + name + '\n'
        head += '|--start backup: ' + time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(start)) + '\n'
        head += '|--backup path: ' + backup_path + '\n'
        mw.writeFile(log_file, head)

        # 记录开始时间与数据库大小, 供进度接口直接读取
        mw.writeFile(getDbBackupMetaFile(name),
                     json.dumps({'start': start, 'size': getDbSize(name)}))
        mw.writeFile(progress_file, '0')

        # 后台执行: 输出重定向到日志文件, 结束时写入标记
        cmd = 'cd %s && . bin/activate && python3 -u plugins/mysql-community/index.py set_db_backup name:%s worker:1; echo "__MW_BACKUP_DONE__$?"' % (
            mw.getPanelDir(), mw.quote(name))
        log_fd = open(log_file, 'ab')
        try:
            subprocess.Popen(['/bin/bash', '-c', cmd], cwd=mw.getPanelDir(),
                             stdout=log_fd, stderr=subprocess.STDOUT,
                             start_new_session=True)
        except Exception as e:
            log_fd.close()
            return mw.returnJson(False, '启动备份任务失败: ' + str(e))
        log_fd.close()

        return mw.returnJson(True, 'ok', {'start': start})

    # ---------- 以下为后台进程执行 ----------
    start_time = time.time()
    filename = backup_path + '/db_' + name + '_' + \
        time.strftime('%Y%m%d_%H%M%S', time.localtime()) + '.sql.gz'

    total = getDbSize(name)
    mw.writeFile(progress_file, '0')

    # 临时配置: 避免密码出现在进程参数中
    cnf = tempfile.NamedTemporaryFile(mode='w+', suffix='.cnf', delete=False)
    cnf.write('[client]\nuser=root\npassword="%s"\nsocket=%s\n' % (rootPwd(), getSocketFile()))
    cnf.close()

    dump_argv = [getServerDir() + '/bin/mysqldump',
                 '--defaults-file=' + cnf.name,
                 '--single-transaction', '-q',
                 '--default-character-set=utf8mb4', name]

    err_file = tempfile.NamedTemporaryFile(delete=False)
    err_file.close()
    try:
        proc = subprocess.Popen(dump_argv, stdout=subprocess.PIPE,
                                stderr=open(err_file.name, 'wb'))
    except Exception as e:
        print('启动 mysqldump 失败: ' + str(e))
        mw.deleteFile(cnf.name)
        mw.deleteFile(err_file.name)
        sys.exit(1)

    written = 0
    last_percent = -1
    with gzip.open(filename, 'wb') as gz:
        while True:
            chunk = proc.stdout.read(256 * 1024)
            if not chunk:
                break
            gz.write(chunk)
            written += len(chunk)
            if total > 0:
                percent = int(written * 100 / total)
                if percent > 99:
                    percent = 99
                if percent != last_percent:
                    last_percent = percent
                    mw.writeFile(progress_file, str(percent))

    exit_code = proc.wait()
    err_text = mw.readFile(err_file.name) or ''
    mw.deleteFile(err_file.name)
    mw.deleteFile(cnf.name)

    if exit_code != 0:
        print('mysqldump 错误(退出码 %d): %s' % (exit_code, err_text.strip()))
        mw.deleteFile(filename)
        sys.exit(1)

    out_time = time.time() - start_time
    log = ' database[' + name + ']ok,use[' + str(round(out_time, 2)) + ']s'
    print('★[' + time.strftime('%Y/%m/%d %X', time.localtime()) + '] ' + log)
    print('|---name: ' + filename)

    mw.writeFile(progress_file, '100')
    print('backup done')
    return ''


def getDbBackupProgress():
    args = mw.getPluginArgs()
    data = mw.checkPluginArgs(args, ['name'])
    if not data[0]:
        return data[1]

    name = args['name']
    content = mw.readFile(getDbBackupLogFile(name))
    if content is None:
        content = ''

    state = 'running'
    exit_code = -1
    done_mark = '__MW_BACKUP_DONE__'
    pos = content.rfind(done_mark)
    if pos >= 0:
        tail = content[pos + len(done_mark):]
        content = content[:pos]
        try:
            exit_code = int(tail.strip().split('\n')[0])
        except ValueError:
            exit_code = 1
        state = 'done' if exit_code == 0 else 'failed'

    start = 0
    size = 0
    meta = mw.readFile(getDbBackupMetaFile(name))
    if meta:
        try:
            mdata = json.loads(meta)
            start = int(mdata.get('start', 0))
            size = int(mdata.get('size', 0))
        except (ValueError, TypeError):
            start = 0
            size = 0

    file_name = getDbBackupFileName(name, start) if start else ''
    done_size = 0
    if file_name:
        try:
            done_size = os.path.getsize(getBackupDir() + '/' + file_name)
        except OSError:
            done_size = 0

    elapsed = max(1, int(time.time()) - start) if start else 1
    speed = done_size / elapsed
    if state != 'running':
        speed = 0

    percent = 0
    try:
        pv = mw.readFile(getDbBackupProgressFile(name))
        if pv:
            percent = int(str(pv).strip())
    except (ValueError, TypeError):
        percent = 0
    if state == 'done':
        percent = 100
    percent = max(0, min(100, percent))

    return mw.returnJson(True, 'ok', {
        'state': state,
        'exit': exit_code,
        'log': content,
        'size': size,
        'done_size': done_size,
        'speed': speed,
        'elapsed': elapsed,
        'file': file_name,
        'percent': percent,
    })


def rootPwd():
    return pSqliteDb('config').where('id=?', (1,)).getField('mysql_root')


def importDbExternal():
    args = mw.getPluginArgs()
    data = mw.checkPluginArgs(args, ['file', 'name'])
    if not data[0]:
        return data[1]

    file = args['file']
    name = args['name']

    import_dir = mw.getBackupDir() + '/import/'

    file_path = import_dir + file
    if not os.path.exists(file_path):
        return mw.returnJson(False, '文件突然消失?')

    exts = ['sql', 'gz', 'zip']
    ext = mw.getFileSuffix(file)
    if ext not in exts:
        return mw.returnJson(False, '导入数据库格式不对!')

    tmp = file.split('/')
    tmpFile = tmp[len(tmp) - 1]
    tmpFile = tmpFile.replace('.sql.' + ext, '.sql')
    tmpFile = tmpFile.replace('.' + ext, '.sql')
    tmpFile = tmpFile.replace('tar.', '')

    # print(tmpFile)
    import_sql = ""
    if file.find("sql.gz") > -1:
        cmd = 'cd ' + import_dir + ' && gzip -dc ' + \
            mw.quote(file) + " > " + mw.quote(import_dir + tmpFile)
        info = mw.execShell(cmd)
        if info[1] == "":
            import_sql = import_dir + tmpFile

    if file.find(".zip") > -1:
        cmd = 'cd ' + import_dir + ' && unzip -o ' + mw.quote(file)
        mw.execShell(cmd)
        import_sql = import_dir + tmpFile

    if file.find("tar.gz") > -1:
        cmd = 'cd ' + import_dir + ' && tar -zxvf ' + mw.quote(file)
        mw.execShell(cmd)
        import_sql = import_dir + tmpFile

    if file.find(".sql") > -1 and file.find(".sql.gz") == -1:
        import_sql = import_dir + file

    if import_sql == "":
        return mw.returnJson(False, '未找SQL文件')

    pwd = pSqliteDb('config').where('id=?', (1,)).getField('mysql_root')
    sock = getSocketFile()

    os.environ["MYSQL_PWD"] = pwd
    mysql_cmd = getServerDir() + '/bin/mysql -S ' + sock + ' -uroot -p' + \
        mw.quote(pwd) + ' ' + mw.quote(name) + ' < ' + mw.quote(import_sql)

    # print(mysql_cmd)
    rdata = mw.execShell(mysql_cmd)
    if ext != 'sql':
        os.remove(import_sql)

    if rdata[1].lower().find('error') > -1:
        return mw.returnJson(False, rdata[1])

    return mw.returnJson(True, 'ok')

def importDbExternalProgress():
    args = mw.getPluginArgs()
    data = mw.checkPluginArgs(args, ['file', 'name'])
    if not data[0]:
        return data[1]

    file = args['file']
    name = args['name']

    cmd = 'cd '+mw.getServerDir()+'/mdserver-web && . bin/activate && '
    cmd += 'python3 plugins/mysql-community/index.py import_db_external_progress_bar  ' + mw.quote('{"file":"' + file + '","name":"' + name + '"}')
    return mw.returnJson(True, 'ok',cmd)

def importDbExternalProgressBar():
    args = mw.getPluginArgs()
    data = mw.checkPluginArgs(args, ['file', 'name'])
    if not data[0]:
        return data[1]

    file = args['file']
    name = args['name']

    import_dir = mw.getFatherDir() + '/backup/import/'

    file_path = import_dir + file
    if not os.path.exists(file_path):
        return mw.returnJson(False, '文件突然消失?')

    exts = ['sql', 'gz', 'zip']
    ext = mw.getFileSuffix(file)
    if ext not in exts:
        return mw.returnJson(False, '导入数据库格式不对!')

    tmp = file.split('/')
    tmpFile = tmp[len(tmp) - 1]
    tmpFile = tmpFile.replace('.sql.' + ext, '.sql')
    tmpFile = tmpFile.replace('.' + ext, '.sql')
    tmpFile = tmpFile.replace('tar.', '')

    # print(tmpFile)
    import_sql = ""
    if file.find("sql.gz") > -1:
        cmd = 'cd ' + import_dir + ' && gzip -dc ' + \
            mw.quote(file) + " > " + mw.quote(import_dir + tmpFile)
        info = mw.execShell(cmd)
        if info[1] == "":
            import_sql = import_dir + tmpFile

    if file.find(".zip") > -1:
        cmd = 'cd ' + import_dir + ' && unzip -o ' + mw.quote(file)
        mw.execShell(cmd)
        import_sql = import_dir + tmpFile

    if file.find("tar.gz") > -1:
        cmd = 'cd ' + import_dir + ' && tar -zxvf ' + mw.quote(file)
        mw.execShell(cmd)
        import_sql = import_dir + tmpFile

    if file.find(".sql") > -1 and file.find(".sql.gz") == -1:
        import_sql = import_dir + file

    if import_sql == "":
        return mw.returnJson(False, '未找SQL文件')

    pwd = pSqliteDb('config').where('id=?', (1,)).getField('mysql_root')
    sock = getSocketFile()

    # option = ''
    # mode = recognizeDbMode()
    # if mode == 'gtid':
    #     option = ' --set-gtid-purged=off '

    my_cnf = getConf()
    mysql_cmd = getServerDir() + '/bin/mysql --defaults-file=' + my_cnf + ' -uroot -p' + mw.quote(pwd) + ' -f ' + mw.quote(name)
    mysql_cmd_progress_bar = "pv -t -p " + mw.quote(import_sql) + '|'+ mysql_cmd
    print(mysql_cmd_progress_bar)
    rdata = os.system(mysql_cmd_progress_bar)
    return ""

def importDbBackupCmd():
    # 返回恢复手动命令(供前端展示与复制执行)
    args = mw.getPluginArgs()
    data = mw.checkPluginArgs(args, ['file', 'name'])
    if not data[0]:
        return data[1]

    file = args['file']
    name = args['name']
    # 支持完整路径或仅文件名(备份目录)
    file_path = file
    if not os.path.exists(file_path):
        cand = getBackupDir() + '/' + file
        if os.path.exists(cand):
            file_path = cand
    if file_path.endswith('.gz'):
        file_path_sql = file_path[:-3]
    else:
        file_path_sql = file_path
    if not os.path.exists(file_path_sql):
        if os.path.exists(file_path):
            root_dir = os.path.dirname(file_path)
            base = os.path.basename(file_path)
            mw.execShell('cd ' + root_dir + ' && gzip -dk ' + mw.quote(base))
            if os.path.exists(file_path_sql):
                file_path = file_path_sql
    else:
        file_path = file_path_sql

    pwd = rootPwd() or ''
    sock = getSocketFile()
    mysql_cmd = getServerDir() + '/bin/mysql -S ' + mw.quote(sock) + \
        ' -uroot -p' + mw.quote(pwd) + ' ' + mw.quote(name)
    cmd = mysql_cmd + ' < ' + mw.quote(file_path)
    return mw.returnJson(True, 'ok', cmd)


def importDbBackupProgress():
    # 兼容旧入口: 返回后台恢复命令
    args = mw.getPluginArgs()
    data = mw.checkPluginArgs(args, ['file', 'name'])
    if not data[0]:
        return data[1]

    file = args['file']
    name = args['name']

    cmd = 'cd ' + mw.getPanelDir() + ' && . bin/activate && '
    cmd += 'python3 plugins/mysql-community/index.py import_db_backup_progress_bar {"file":' + \
        mw.quote(file) + ',"name":' + mw.quote(name) + '}'
    return mw.returnJson(True, 'ok', cmd)


def setDbImport():
    # 启动恢复任务: 写日志/元数据/进度, 后台执行 import_db_backup_progress_bar
    args = mw.getPluginArgs()
    data = mw.checkPluginArgs(args, ['file', 'name'])
    if not data[0]:
        return data[1]

    file = args['file']
    name = args['name']

    # file 支持完整路径(外部导入目录)或仅文件名(备份目录)
    file_path = file
    if not os.path.exists(file_path):
        cand = getBackupDir() + '/' + file
        if os.path.exists(cand):
            file_path = cand
    if not os.path.exists(file_path):
        return mw.returnJson(False, '备份文件不存在: ' + file)

    # 若为 .gz, 解压得到 .sql 以统计真实大小用于进度
    file_path_sql = file_path[:-3] if file_path.endswith('.gz') else file_path
    if not os.path.exists(file_path_sql) and os.path.exists(file_path):
        root_dir = os.path.dirname(file_path)
        base = os.path.basename(file_path)
        mw.execShell('cd ' + root_dir + ' && gzip -dk ' + mw.quote(base))

    total = 0
    size_target = file_path_sql if os.path.exists(file_path_sql) else file_path
    try:
        total = os.path.getsize(size_target)
    except OSError:
        total = 0

    start = int(time.time())
    log_file = getDbImportLogFile(name)
    progress_file = getDbImportProgressFile(name)

    # 若已有在跑任务(10分钟内)则不重复启动
    if os.path.exists(log_file):
        content = mw.readFile(log_file) or ''
        if '__MW_IMPORT_DONE__' not in content and \
                os.path.getmtime(log_file) > time.time() - 600:
            return mw.returnJson(False, '数据库[' + name + ']正在恢复中, 请稍候!')

    head = 'Starting to restore the database!\n'
    head += '=' * 60 + '\n'
    head += '|--restore database: ' + name + '\n'
    head += '|--source file: ' + file + '\n'
    head += '|--start time: ' + time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(start)) + '\n'
    mw.writeFile(log_file, head)
    mw.writeFile(getDbImportMetaFile(name),
                 json.dumps({'start': start, 'size': total, 'file': file}))
    mw.writeFile(progress_file, '0')

    cmd = 'cd %s && . bin/activate && python3 -u plugins/mysql-community/index.py import_db_backup_progress_bar {"file":%s,"name":%s}; echo "__MW_IMPORT_DONE__$?"' % (
        mw.getPanelDir(), mw.quote(file), mw.quote(name))
    log_fd = open(log_file, 'ab')
    try:
        subprocess.Popen(['/bin/bash', '-c', cmd], cwd=mw.getPanelDir(),
                         stdout=log_fd, stderr=subprocess.STDOUT,
                         start_new_session=True)
    except Exception as e:
        log_fd.close()
        return mw.returnJson(False, '启动恢复任务失败: ' + str(e))
    log_fd.close()

    return mw.returnJson(True, 'ok', {'start': start})


def getDbImportProgress():
    args = mw.getPluginArgs()
    data = mw.checkPluginArgs(args, ['name'])
    if not data[0]:
        return data[1]

    name = args['name']
    content = mw.readFile(getDbImportLogFile(name))
    if content is None:
        content = ''

    state = 'running'
    exit_code = -1
    done_mark = '__MW_IMPORT_DONE__'
    pos = content.rfind(done_mark)
    if pos >= 0:
        tail = content[pos + len(done_mark):]
        content = content[:pos]
        try:
            exit_code = int(tail.strip().split('\n')[0])
        except ValueError:
            exit_code = 1
        state = 'done' if exit_code == 0 else 'failed'

    start = 0
    size = 0
    file_name = ''
    meta = mw.readFile(getDbImportMetaFile(name))
    if meta:
        try:
            mdata = json.loads(meta)
            start = int(mdata.get('start', 0))
            size = int(mdata.get('size', 0))
            file_name = str(mdata.get('file', ''))
        except (ValueError, TypeError):
            start = 0
            size = 0

    done_size = 0
    elapsed = max(1, int(time.time()) - start) if start else 1
    percent = 0
    try:
        pv = mw.readFile(getDbImportProgressFile(name))
        if pv:
            txt = str(pv).strip()
            if '|' in txt:
                parts = txt.split('|')
                done_size = int(parts[0]) if parts[0].isdigit() else 0
                percent = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 0
            elif txt.isdigit():
                percent = int(txt)
    except (ValueError, TypeError):
        percent = 0

    speed = done_size / elapsed if state == 'running' else 0
    if state == 'done':
        percent = 100
        done_size = size
    percent = max(0, min(100, percent))

    return mw.returnJson(True, 'ok', {
        'state': state,
        'exit': exit_code,
        'log': content,
        'size': size,
        'done_size': done_size,
        'speed': speed,
        'elapsed': elapsed,
        'file': file_name,
        'percent': percent,
    })


def importDbBackupProgressBar():
    # 恢复执行体: 分块写入 mysql stdin, 实时写 .import.progress
    args = mw.getPluginArgs()
    data = mw.checkPluginArgs(args, ['file', 'name'])
    if not data[0]:
        return data[1]

    file = args['file']
    name = args['name']

    file_path = file
    file_path_sql = file_path.replace('.gz', '')

    if not os.path.exists(file_path_sql):
        root_dir = os.path.dirname(file_path)
        base = os.path.basename(file_path)
        mw.execShell('cd ' + root_dir + ' && gzip -dk ' + mw.quote(base))

    if not os.path.exists(file_path_sql):
        print('恢复失败: 找不到解压后的 SQL 文件 ' + file_path_sql)
        sys.exit(1)

    try:
        total = os.path.getsize(file_path_sql)
    except OSError:
        total = 0

    local_mode = recognizeDbMode()
    if local_mode == 'gtid':
        pdb = pMysqlDb()
        reset_err = executeResetMaster(pdb)
        if reset_err:
            print('重置master失败: ' + reset_err)

    # 临时配置: 避免密码出现在进程参数中
    cnf = tempfile.NamedTemporaryFile(mode='w+', suffix='.cnf', delete=False)
    cnf.write('[client]\nuser=root\npassword="%s"\nsocket=%s\n' % (rootPwd(), getSocketFile()))
    cnf.close()

    mysql_cmd_list = [getServerDir() + '/bin/mysql',
                      '--defaults-file=' + cnf.name, name]

    err_file = tempfile.NamedTemporaryFile(delete=False)
    err_file.close()
    try:
        proc = subprocess.Popen(mysql_cmd_list, stdin=subprocess.PIPE,
                                stderr=open(err_file.name, 'wb'))
    except Exception as e:
        print('启动 mysql 失败: ' + str(e))
        mw.deleteFile(cnf.name)
        mw.deleteFile(err_file.name)
        sys.exit(1)

    progress_file = getDbImportProgressFile(name)
    mw.writeFile(progress_file, '0|0')
    read = 0
    last_percent = -1
    try:
        with open(file_path_sql, 'rb') as f:
            while True:
                chunk = f.read(512 * 1024)
                if not chunk:
                    break
                proc.stdin.write(chunk)
                read += len(chunk)
                if total > 0:
                    percent = int(read * 100 / total)
                    if percent > 99:
                        percent = 99
                    if percent != last_percent:
                        last_percent = percent
                        mw.writeFile(progress_file, str(read) + '|' + str(percent))
        proc.stdin.close()
    except BrokenPipeError:
        print('mysql 进程提前关闭, 导入中断')
    except Exception as e:
        print('写入 SQL 失败: ' + str(e))

    exit_code = proc.wait()
    err_text = mw.readFile(err_file.name) or ''
    mw.deleteFile(err_file.name)
    mw.deleteFile(cnf.name)

    if exit_code != 0:
        print('mysql 导入错误(退出码 %d): %s' % (exit_code, err_text.strip()))
        sys.exit(1)

    mw.writeFile(progress_file, str(total) + '|100')
    print('|---restore database[' + name + '] from ' + file + ' success')
    print('import done')
    return ''


def deleteDbBackup():
    args = mw.getPluginArgs()
    data = mw.checkPluginArgs(args, ['filename', 'path'])
    if not data[0]:
        return data[1]

    path = args['path']
    full_file = ""
    bkDir = getBackupDir()
    full_file = bkDir + '/' + args['filename']
    if path != "":
        full_file = path + "/" + args['filename']
    os.remove(full_file)
    return mw.returnJson(True, '删除成功!')


def getDbBackupList():
    args = mw.getPluginArgs()
    data = mw.checkPluginArgs(args, ['name'])
    if not data[0]:
        return data[1]

    r = getDbBackupListFunc(args['name'])
    bkDir = getBackupDir()
    rr = []
    for x in range(0, len(r)):
        p = bkDir + '/' + r[x]
        data = {}
        data['name'] = r[x]

        rsize = os.path.getsize(p)
        data['size'] = mw.toSize(rsize)

        t = os.path.getctime(p)
        t = time.localtime(t)

        data['time'] = time.strftime('%Y-%m-%d %H:%M:%S', t)
        rr.append(data)

        data['file'] = p

    rr.sort(key=lambda x: x['time'], reverse=True)
    return mw.returnJson(True, 'ok', rr)


def getDbBackupImportList():
    bkImportDir = mw.getBackupDir() + '/import'
    if not os.path.exists(bkImportDir):
        os.mkdir(bkImportDir)

    blist = os.listdir(bkImportDir)

    rr = []
    for x in range(0, len(blist)):
        name = blist[x]
        p = bkImportDir + '/' + name
        data = {}
        data['name'] = name

        rsize = os.path.getsize(p)
        data['size'] = mw.toSize(rsize)

        t = os.path.getctime(p)
        t = time.localtime(t)

        data['time'] = time.strftime('%Y-%m-%d %H:%M:%S', t)
        rr.append(data)

        data['file'] = p

    rdata = {
        "list": rr,
        "upload_dir": bkImportDir,
    }
    return mw.returnJson(True, 'ok', rdata)


def getDbList():
    args = mw.getPluginArgs()
    page = 1
    page_size = 10
    search = ''
    data = {}
    if 'page' in args:
        page = int(args['page'])

    if 'page_size' in args:
        page_size = int(args['page_size'])

    if 'search' in args:
        search = args['search']

    conn = pSqliteDb('databases')
    limit = str((page - 1) * page_size) + ',' + str(page_size)
    condition = ''
    if not search == '':
        condition = "name like '%" + search + "%'"
    field = 'id,pid,name,username,password,accept,rw,ps,addtime'
    clist = conn.where(condition, ()).field(
        field).limit(limit).order('id desc').select()

    for x in range(0, len(clist)):
        dbname = clist[x]['name']
        blist = getDbBackupListFunc(dbname)
        # print(blist)
        clist[x]['is_backup'] = False
        if len(blist) > 0:
            clist[x]['is_backup'] = True

    count = conn.where(condition, ()).count()
    _page = {}
    _page['count'] = count
    _page['p'] = page
    _page['row'] = page_size
    _page['tojs'] = 'dbList'
    data['page'] = mw.getPage(_page)
    data['data'] = clist

    info = {}
    info['root_pwd'] = pSqliteDb('config').where(
        'id=?', (1,)).getField('mysql_root')
    data['info'] = info

    return mw.getJson(data)

def getTableList():
    args = mw.getPluginArgs()
    db_name = ""
    if 'dbname' in args:
        db_name = args['dbname']
    if db_name == "":
        return mw.returnJson(-1,"table表不能为空")

    pdb = pMysqlDb()
    sql = 'show tables from `%s`' % db_name
    try:
        data = pdb.query(sql)
    except Exception as e:
        return mw.returnJson(-1, str(e))

    table_list = []
    key = "Tables_in_%s" % db_name
    for i in data:
        table_list.append(i[key])

    return mw.returnJson(0,"ok", table_list)


def syncGetDatabases():
    pdb = pMysqlDb()
    psdb = pSqliteDb('databases')
    try:
        data = pdb.query('show databases')
    except Exception as e:
        return mw.returnJson(-1, str(e))
    isError = isSqlError(data)
    if isError != None:
        return isError
    try:
        users = pdb.query(
            "select User,Host from mysql.user where User!='root' AND Host!='localhost' AND Host!=''")
    except Exception:
        users = []
    nameArr = ['information_schema', 'performance_schema', 'mysql', 'sys']
    n = 0

    # print(users)
    for value in data:
        vdb_name = value["Database"]
        b = False
        for key in nameArr:
            if vdb_name == key:
                b = True
                break
        if b:
            continue
        if psdb.where("name=?", (vdb_name,)).count() > 0:
            continue
        host = '127.0.0.1'
        for user in users:
            if vdb_name == user["User"]:
                host = user["Host"]
                break

        ps = mw.getMsg('INPUT_PS')
        if vdb_name == 'test':
            ps = mw.getMsg('DATABASE_TEST')
        addTime = time.strftime('%Y-%m-%d %X', time.localtime())
        if psdb.add('name,username,password,accept,ps,addtime', (vdb_name, vdb_name, '', host, ps, addTime)):
            n += 1

    msg = mw.getInfo('本次共从服务器获取了{1}个数据库!', (str(n),))
    return mw.returnJson(True, msg)


def toDbBase(find):
    pdb = pMysqlDb()
    psdb = pSqliteDb('databases')
    if len(find['password']) < 3:
        find['username'] = find['name']
        find['password'] = mw.md5(str(time.time()) + find['name'])[0:10]
        psdb.where("id=?", (find['id'],)).save('password,username', (find['password'], find['username']))

    result = pdb.query("show databases")
    db_name = []
    for db_info in result:
        db_name.append(db_info['Database'])

    if not mw.inArray(db_name, find['name']):
        try:
            result = pdb.execute("create database " + mw.sqlIdent(find['name']))
        except Exception as e:
            pass

    access_list = getDbUserAccess(find['name'])
    if len(access_list) < 1:
        __createUser(find['name'], find['username'], find['password'], find['accept'])
        return 1
    return 0


def syncToDatabases():
    args = mw.getPluginArgs()
    data = mw.checkPluginArgs(args, ['type', 'ids'])
    if not data[0]:
        return data[1]

    pdb = pMysqlDb()
    try:
        result = pdb.execute("show databases")
    except Exception as e:
        result = e
    isError = isSqlError(result)
    if isError:
        return isError

    stype = int(args['type'])
    psdb = pSqliteDb('databases')
    n = 0

    if stype == 0:
        data = psdb.field('id,name,username,password,accept').select()
        for value in data:
            result = toDbBase(value)
            if result == 1:
                n += 1
    else:
        data = json.loads(args['ids'])
        for value in data:
            find = psdb.where("id=?", (value,)).field('id,name,username,password,accept').find()
            result = toDbBase(find)
            if result == 1:
                n += 1
    msg = mw.getInfo('本次共同步了{1}个数据库!', (str(n),))
    return mw.returnJson(True, msg)


def setRootPwd(version=''):
    args = mw.getPluginArgs()
    data = mw.checkPluginArgs(args, ['password'])
    if not data[0]:
        return data[1]

    password = args['password']

    #强制修改
    force = 0
    if 'force' in args and args['force'] == '1':
        pSqliteDb('config').where('id=?', (1,)).save('mysql_root', (password,))
        return mw.returnJson(True, '【强制本地记录】数据库root密码修改成功(立马检查)!')

    if 'force' in args and args['force'] == '2':
        force = 2
        ok = setRootPwdForce(password,version)
        if not ok:
            return mw.returnJson(False, '【强制】修改失败,请检查MySQL运行状态!')

        pSqliteDb('config').where('id=?', (1,)).save('mysql_root', (password,))
        if ok and version.startswith("8"):
            pdb = pMysqlDb()
            try:
                pdb.query("SET GLOBAL validate_password.policy=MEDIUM;")
            except Exception:
                pass
        return mw.returnJson(True, '【强制】数据库root密码修改成功!')

    try:
        pdb = pMysqlDb()
        result = pdb.query("show databases")
        isError = isSqlError(result)
        if isError != None:
            return isError

        if version.find('5.7') > -1 or mw.inArray(getMdb8Ver(), version):
            try:
                rows = pdb.query("select host from mysql.user where user='root'")
                hosts = [str(r['host']) for r in rows if 'host' in r]
            except Exception:
                hosts = []
            if len(hosts) == 0:
                hosts = ['localhost', '127.0.0.1']
            for h in hosts:
                try:
                    pdb.execute("ALTER USER 'root'@%s IDENTIFIED BY %s", (h, password))
                except Exception as e:
                    pass
        else:
            try:
                pdb.execute("update mysql.user set Password=password(%s) where User='root'", (password,))
            except Exception as e:
                pass

        pSqliteDb('config').where('id=?', (1,)).save('mysql_root', (password,))
        
        return mw.returnJson(True, '数据库root密码修改成功!')
    except Exception as ex:
        return mw.returnJson(False, '修改错误:' + str(ex))

def setUserPwd(version=''):
    args = mw.getPluginArgs()
    data = mw.checkPluginArgs(args, ['password', 'name'])
    if not data[0]:
        return data[1]

    newpassword = args['password']
    username = args['name']
    uid = args['id']
    try:
        pdb = pMysqlDb()
        psdb = pSqliteDb('databases')
        name = psdb.where('id=?', (uid,)).getField('name')

        if version.find('5.7') > -1 or mw.inArray(getMdb8Ver(), version):
            accept = pdb.query(
                "select Host from mysql.user where User=" + mw.sqlValue(name) + " AND Host!='localhost'")
            t1 = pdb.execute(
                "update mysql.user set authentication_string='' where User=%s", (username,))
            # print(t1)
            result = pdb.execute(
                "ALTER USER %s@'localhost' IDENTIFIED BY %s", (username, newpassword))
            # print(result)
            for my_host in accept:
                t2 = pdb.execute("ALTER USER %s@%s IDENTIFIED BY %s", (
                    username, my_host["Host"], newpassword))
                # print(t2)
        else:
            result = pdb.execute("update mysql.user set Password=password(%s) where User=%s",
                                 (newpassword, username))

        pdb.execute("flush privileges")
        psdb.where("id=?", (uid,)).setField('password', newpassword)
        return mw.returnJson(True, mw.getInfo('修改数据库[{1}]密码成功!', (name,)))
    except Exception as ex:
        return mw.returnJson(False, mw.getInfo('修改数据库[{1}]密码失败[{2}]!', (name, str(ex),)))


def setDbPs():
    args = mw.getPluginArgs()
    data = mw.checkPluginArgs(args, ['id', 'name', 'ps'])
    if not data[0]:
        return data[1]

    ps = args['ps']
    sid = args['id']
    name = args['name']
    try:
        psdb = pSqliteDb('databases')
        psdb.where("id=?", (sid,)).setField('ps', ps)
        return mw.returnJson(True, mw.getInfo('修改数据库[{1}]备注成功!', (name,)))
    except Exception as e:
        return mw.returnJson(True, mw.getInfo('修改数据库[{1}]备注失败!', (name,)))


def addDb():
    args = mw.getPluginArgs()
    data = mw.checkPluginArgs(args,
                     ['password', 'name', 'codeing', 'db_user', 'dataAccess', 'ps'])
    if not data[0]:
        return data[1]

    if not 'address' in args:
        address = ''
    else:
        address = args['address'].strip()

    dbname = args['name'].strip()
    dbuser = args['db_user'].strip()
    codeing = args['codeing'].strip()
    password = args['password'].strip()
    dataAccess = args['dataAccess'].strip()
    ps = args['ps'].strip()

    reg = r"^[\w-]+$"
    if not re.match(reg, args['name']):
        return mw.returnJson(False, '数据库名称不能带有特殊符号!')
    checks = ['root', 'mysql', 'test', 'sys', 'performance_schema','information_schema']
    if dbuser in checks or len(dbuser) < 1:
        return mw.returnJson(False, '数据库用户名不合法!')
    if dbname in checks or len(dbname) < 1:
        return mw.returnJson(False, '数据库名称不合法!')

    if len(password) < 1:
        password = mw.md5(time.time())[0:8]

    wheres = {
        'utf8':   'utf8_general_ci',
        'utf8mb4': 'utf8mb4_general_ci',
        'gbk':    'gbk_chinese_ci',
        'big5':   'big5_chinese_ci'
    }
    codeStr = wheres[codeing]

    pdb = pMysqlDb()
    psdb = pSqliteDb('databases')

    if psdb.where("name=? or username=?", (dbname, dbuser)).count():
        return mw.returnJson(False, '数据库已存在!')

    try:
        result = pdb.execute("create database " + mw.sqlIdent(dbname) +
                             " DEFAULT CHARACTER SET " + mw.sqlIdent(codeing) + " COLLATE " + mw.sqlIdent(codeStr))
    except Exception as e:
        result = e
    # print result
    isError = isSqlError(result)
    if isError != None:
        return isError

    db_users_access = getDbUserAccess(dbuser)
    for user_access in db_users_access:
        try:
            pdb.execute("drop user %s@%s", (db_user, user_access))
        except Exception:
            pass

    __createUser(dbname, dbuser, password, address)

    addTime = time.strftime('%Y-%m-%d %X', time.localtime())
    psdb.add('pid,name,username,password,accept,ps,addtime',
             (0, dbname, dbuser, password, address, ps, addTime))
    return mw.returnJson(True, '添加成功!')


def delDb():
    args = mw.getPluginArgs()
    data = mw.checkPluginArgs(args, ['id', 'name'])
    if not data[0]:
        return data[1]
    try:
        sid = args['id']
        name = args['name']
        psdb = pSqliteDb('databases')
        pdb = pMysqlDb()
        find = psdb.where("id=?", (sid,)).field(
            'id,pid,name,username,password,accept,ps,addtime').find()
        accept = find['accept']
        username = find['username']

        # 删除MYSQL(库或用户可能已不存在,失败忽略,保证面板记录可删除)
        try:
            pdb.execute("drop database " + mw.sqlIdent(name))
        except Exception:
            pass

        db_users_access = getDbUserAccess(username)
        for user_access in db_users_access:
            try:
                pdb.execute("drop user %s@%s", (username, user_access))
            except Exception:
                pass
        pdb.execute("flush privileges")

        # 删除SQLITE
        psdb.where("id=?", (sid,)).delete()
        return mw.returnJson(True, '删除成功!')
    except Exception as ex:
        return mw.returnJson(False, '删除失败!' + str(ex))


def getDbUserAccess(username):
    pdb = pMysqlDb()
    accs = []
    try:
        users = pdb.query("select Host from mysql.user where User=" + mw.sqlValue(username))
    except Exception as e:
        return accs
    for c in users:
        accs.append(c["Host"])
    return accs

def getDbUserAccessDiff(db_access, input_access):
    add = []
    delete = []

    host_var = 'localhost'
    local_ipvar = '127.0.0.1'
    local_ip6var = '::1'

    for ac in input_access:
        if ac == host_var:
            continue
        if ac == local_ipvar:
            continue
        if ac == local_ip6var:
            continue
        if mw.inArray(db_access,ac):
            continue
        add.append(ac)

    if not mw.inArray(db_access, local_ipvar) and not mw.inArray(add, local_ipvar):
        add.append(local_ipvar)

    if not mw.inArray(db_access, local_ip6var) and not mw.inArray(add, local_ip6var):
        add.append(local_ip6var)

    for ac in db_access:
        if ac == host_var:
            continue
        if ac == local_ipvar:
            continue
        if ac == local_ip6var:
            continue
        if mw.inArray(input_access,ac):
            continue
        delete.append(ac)

    if mw.inArray(delete, local_ipvar):
        delete.remove(local_ipvar)
    if mw.inArray(delete, local_ip6var):
        delete.remove(local_ip6var)

    return {"add":add,"delete":delete}

def getDbAccess():
    args = mw.getPluginArgs()
    data = mw.checkPluginArgs(args, ['username'])
    if not data[0]:
        return data[1]
    username = args['username']

    users = getDbUserAccess(username)
    if len(users) == 1:
        return mw.returnJson(True, "localhost")
    userStr = ','.join(users)
    if userStr == '127.0.0.1,localhost':
        return mw.returnJson(True, 'localhost')
    if userStr == '127.0.0.1,::1,localhost':
        return mw.returnJson(True, 'localhost')

    return mw.returnJson(True, userStr)

def setDbAccessByArgs(username,access):
    pdb = pMysqlDb()
    psdb = pSqliteDb('databases')

    dbname = psdb.where('username=?', (username,)).getField('name')
    password = psdb.where("username=?", (username,)).getField('password')
    if username == 'root':
        dbname = '*'
        password = pSqliteDb('config').where('id=?', (1,)).getField('mysql_root')

    db_users_access = getDbUserAccess(username)
    diff_access = getDbUserAccessDiff(db_users_access,access.split(','))
    # print(diff_access)

    add_access_list = diff_access["add"]

    pdb.execute("flush privileges")
    grant_db = dbname if dbname == '*' else mw.sqlIdent(dbname)
    for add_access in add_access_list:
        pdb.execute("CREATE USER %s@%s IDENTIFIED BY %s", (username, add_access, password))
        pdb.execute("grant all privileges on " + grant_db + ".* to %s@%s", (username, add_access))
    pdb.execute("flush privileges")
   

    delete_access_list = diff_access["delete"]
    for del_access in delete_access_list:
        try:
            pdb.execute("drop user %s@%s", (username, del_access))
        except Exception:
            pass
    
    psdb.where('username=?', (username,)).save('accept,rw', (access, 'rw',))
    return True


def setDbAccess():
    args = mw.getPluginArgs()
    data = mw.checkPluginArgs(args, ['username', 'access'])
    if not data[0]:
        return data[1]
    username = args['username']
    access = args['access']
    
    setDbAccessByArgs(username, access)
    return mw.returnJson(True, '设置成功!')



def openSkipGrantTables():
    mycnf = getConf()
    content = mw.readFile(mycnf)
    content = content.replace('#skip-grant-tables','skip-grant-tables')
    mw.writeFile(mycnf, content)
    return True

def closeSkipGrantTables():
    mycnf = getConf()
    content = mw.readFile(mycnf)
    content = content.replace('skip-grant-tables','#skip-grant-tables')
    mw.writeFile(mycnf, content)
    return True


def resetDbRootPwd(version, newpwd=''):
    serverdir = getServerDir()
    myconf = serverdir + "/etc/my.cnf"
    # newpwd 为空时生成随机密码, 强制修改时传入用户指定的密码
    pwd = newpwd if newpwd != '' else mw.getRandomString(16)

    pSqliteDb('config').where('id=?', (1,)).save('mysql_root', (pwd,))
    # 5.5/5.6 的 mysql.user 使用 password 列; 5.7 起已改为 authentication_string
    m = re.search(r'(\d+)\.(\d+)', version)
    major = int(m.group(1)) if m else 0
    minor = int(m.group(2)) if m else 0

    if major < 5 or (major == 5 and minor < 7):
        reset_sql = "UPDATE mysql.user SET password=PASSWORD(" + mw.sqlValue(pwd) + ") WHERE user='root';"
        reset_sql = reset_sql + 'flush privileges;'
        cmd_pass = serverdir + '/bin/mysql --defaults-file=' + myconf + ' -uroot -e' + mw.quote(reset_sql)
        data = mw.execShell(cmd_pass)
    elif major == 5:
        # 5.7: 预清空 authentication_string 后再 ALTER USER 会报 ERROR 1396, 改为直接 UPDATE + PASSWORD()
        reset_pwd = "UPDATE mysql.user SET plugin='mysql_native_password',authentication_string=PASSWORD(" + mw.sqlValue(pwd) + ") WHERE user='root';"
        reset_pwd = reset_pwd + "flush privileges;"

        tmp_file = "/tmp/mysql_init_tmp.log"
        mw.writeFile(tmp_file, reset_pwd)
        cmd_pass = serverdir + '/bin/mysql --defaults-file=' + myconf + ' -uroot < ' + tmp_file
        data = mw.execShell(cmd_pass)
        os.remove(tmp_file)
    else:
        # 8.x+: skip-grant-tables 下 FLUSH 后 ALTER USER 即可, 不要预清空 authentication_string
        # 遍历所有 root 账号的 host, 避免只改 localhost 导致其它 host 仍是旧密码
        cmd_hosts = serverdir + '/bin/mysql --defaults-file=' + myconf + \
            ' -uroot -N -s -e "select host from mysql.user where user=\'root\'"'
        hosts_data = mw.execShell(cmd_hosts)
        hosts = []
        for h in hosts_data[0].split('\n'):
            h = h.strip()
            if h != '':
                hosts.append(h)
        if len(hosts) == 0:
            hosts = ['localhost']

        reset_pwd = 'flush privileges;'
        for h in hosts:
            reset_pwd = reset_pwd + \
                "alter user 'root'@" + mw.sqlValue(h) + " IDENTIFIED by " + mw.sqlValue(pwd) + ";"
        reset_pwd = reset_pwd + "flush privileges;"

        tmp_file = "/tmp/mysql_init_tmp.log"
        mw.writeFile(tmp_file, reset_pwd)
        cmd_pass = serverdir + '/bin/mysql --defaults-file=' + myconf + ' -uroot < ' + tmp_file
        data = mw.execShell(cmd_pass)
        os.remove(tmp_file)

    # 重置语句执行出错时返回失败, 避免上层把失败误判为成功
    if data[1].find('ERROR') != -1:
        return False
    return True


def setRootPwdForce(new_password, version=''):
    '''
    当前root密码不可用(忘记密码/连接被拒)时, 通过跳过权限校验的方式真正重置密码
    '''
    changed = False
    try:
        appCMD(version, 'stop')
        openSkipGrantTables()
        appCMD(version, 'start')
        time.sleep(3)
        changed = resetDbRootPwd(version, new_password)
    except Exception:
        changed = False
    finally:
        # 无论成败都恢复密码校验, 避免数据库长期处于无校验状态
        appCMD(version, 'stop')
        closeSkipGrantTables()
        appCMD(version, 'start')
        time.sleep(2)

    if not changed:
        return False

    # 用新密码验证是否真的可以连接(启动可能较慢, 重试几次)
    for i in range(10):
        try:
            pdb = pMysqlDb()
            result = pdb.query('show databases')
            if isSqlError(result) == None:
                return True
        except Exception:
            pass
        time.sleep(2)

    return False

# def fixDbAccess2(version):
#     try:
#         pdb = pMysqlDb()
#         data = pdb.query('show databases')
#         isError = isSqlError(data)
#         if isError != None:
#             appCMD(version, 'stop')
#             mw.execShell("rm -rf " + getServerDir() + "/data")
#             appCMD(version, 'start')
#             return mw.returnJson(True, '修复成功!')
#         return mw.returnJson(True, '正常无需修复!')
#     except Exception as e:
#         return mw.returnJson(False, '修复失败请重试!')
        
def fixDbAccess(version):

    mdb_ddir = getDataDir()
    # 1) 数据目录不存在或未初始化(缺少 mysql 系统库): 删除后重建, 启动时会自动 initialize-insecure
    if not os.path.exists(mdb_ddir + '/mysql'):
        try:
            appCMD(version, 'stop')
            if os.path.exists(mdb_ddir):
                mw.execShell('rm -rf ' + mdb_ddir)
            appCMD(version, 'start')
            return mw.returnJson(True, '数据目录不存在,已重建并初始化!')
        except Exception as e:
            return mw.returnJson(False, '重建失败:' + str(e))

    try:
        pdb = pMysqlDb()
        data = pdb.query('show databases')
        isError = isSqlError(data)
        if isError == None:
            return mw.returnJson(True, '正常无需修复!')

        # 2) 密码错误 -> 跳过权限校验重置密码, 并用新密码验证连接
        if not setRootPwdForce(mw.getRandomString(16), version):
            return mw.returnJson(False, '密码重置失败,请检查数据库运行状态!')
        return mw.returnJson(True, '修复成功,root密码已重置!')
    except Exception as e:
        # 连接阶段抛异常一般是密码不可用, 仍尝试重置
        if setRootPwdForce(mw.getRandomString(16), version):
            return mw.returnJson(True, '修复成功,root密码已重置!')
        return mw.returnJson(False, '修复失败:' + str(e))



def setDbRw(version=''):
    args = mw.getPluginArgs()
    data = mw.checkPluginArgs(args, ['username', 'id', 'rw'])
    if not data[0]:
        return data[1]

    username = args['username']
    uid = args['id']
    rw = args['rw']

    pdb = pMysqlDb()
    psdb = pSqliteDb('databases')
    dbname = psdb.where("id=?", (uid,)).getField('name')
    try:
        users = pdb.query(
            "select Host from mysql.user where User=" + mw.sqlValue(username))
    except Exception as e:
        return mw.returnJson(-1, str(e))

    # show grants for demo@"127.0.0.1";
    for x in users:
        # REVOKE ALL PRIVILEGES ON `imail`.* FROM 'imail'@'127.0.0.1';

        sql = "REVOKE ALL PRIVILEGES ON " + mw.sqlIdent(dbname) + \
            ".* FROM %s@%s"
        try:
            pdb.execute(sql, (username, x["Host"]))
        except Exception:
            pass
        # print(sql, r)

        if rw == 'rw':
            sql = "GRANT SELECT, INSERT, UPDATE, DELETE ON " + mw.sqlIdent(dbname) + ".* TO %s@%s"
        elif rw == 'r':
            sql = "GRANT SELECT ON " + mw.sqlIdent(dbname) + ".* TO %s@%s"
        else:
            sql = "GRANT all privileges ON " + mw.sqlIdent(dbname) + ".* TO %s@%s"
        try:
            pdb.execute(sql, (username, x["Host"]))
        except Exception as e:
            return mw.returnJson(False, '切换失败!' + str(e))
    pdb.execute("flush privileges")
    r = psdb.where("id=?", (uid,)).setField('rw', rw)
    # print(r)
    return mw.returnJson(True, '切换成功!')


def getDbInfo():
    args = mw.getPluginArgs()
    data = mw.checkPluginArgs(args, ['name'])
    if not data[0]:
        return data[1]

    db_name = args['name']
    pdb = pMysqlDb()
    # print 'show tables from `%s`' % db_name
    tables = pdb.query('show tables from `%s`' % db_name)

    ret = {}
    sql = "select sum(DATA_LENGTH)+sum(INDEX_LENGTH) as sum_size from information_schema.tables  where table_schema='%s'" % db_name
    try:
        data_sum = pdb.query(sql)
    except Exception as e:
        return mw.returnJson(-1, str(e))

    data = 0
    if data_sum[0]['sum_size'] != None:
        data = data_sum[0]['sum_size']

    ret['data_size'] = mw.toSize(data)
    ret['database'] = db_name

    ret3 = []
    table_key = "Tables_in_" + db_name
    for i in tables:
        tb_sql = "show table status from `%s` where name = '%s'" % (db_name, i[
                                                                    table_key])
        try:
            table = pdb.query(tb_sql)
        except Exception:
            continue
        if len(table) < 1:
            continue

        tmp = {}
        tmp['type'] = table[0]["Engine"]
        tmp['rows_count'] = table[0]["Rows"]
        tmp['collation'] = table[0]["Collation"]

        data_size = 0
        if table[0]['Avg_row_length'] != None:
            data_size = table[0]['Avg_row_length']

        if table[0]['Data_length'] != None:
            data_size = table[0]['Data_length']

        tmp['data_byte'] = data_size
        tmp['data_size'] = mw.toSize(data_size)
        tmp['table_name'] = table[0]["Name"]
        ret3.append(tmp)

    ret['tables'] = (ret3)

    return mw.getJson(ret)


def repairTable():
    args = mw.getPluginArgs()
    data = mw.checkPluginArgs(args, ['db_name', 'tables'])
    if not data[0]:
        return data[1]

    db_name = args['db_name']
    tables = json.loads(args['tables'])
    pdb = pMysqlDb()
    try:
        mtable = pdb.query('show tables from `%s`' % db_name)
    except Exception as e:
        return mw.returnJson(-1, str(e))

    ret = []
    key = "Tables_in_" + db_name
    for i in mtable:
        for tn in tables:
            if tn == i[key]:
                ret.append(tn)

    if len(ret) > 0:
        for i in ret:
            pdb.execute('REPAIR TABLE `%s`.`%s`' % (db_name, i))
        return mw.returnJson(True, "修复完成!")
    return mw.returnJson(False, "修复失败!")


def optTable():
    args = mw.getPluginArgs()
    data = mw.checkPluginArgs(args, ['db_name', 'tables'])
    if not data[0]:
        return data[1]

    db_name = args['db_name']
    tables = json.loads(args['tables'])
    pdb = pMysqlDb()
    try:
        mtable = pdb.query('show tables from `%s`' % db_name)
    except Exception as e:
        return mw.returnJson(-1, str(e))
    ret = []
    key = "Tables_in_" + db_name
    for i in mtable:
        for tn in tables:
            if tn == i[key]:
                ret.append(tn)

    if len(ret) > 0:
        for i in ret:
            pdb.execute('OPTIMIZE TABLE `%s`.`%s`' % (db_name, i))
        return mw.returnJson(True, "优化成功!")
    return mw.returnJson(False, "优化失败或者已经优化过了!")


def alterTable():
    args = mw.getPluginArgs()
    data = mw.checkPluginArgs(args, ['db_name', 'tables'])
    if not data[0]:
        return data[1]

    db_name = args['db_name']
    tables = json.loads(args['tables'])
    table_type = args['table_type']
    pdb = pMysqlDb()
    try:
        mtable = pdb.query('show tables from `%s`' % db_name)
    except Exception as e:
        return mw.returnJson(-1, str(e))

    ret = []
    key = "Tables_in_" + db_name
    for i in mtable:
        for tn in tables:
            if tn == i[key]:
                ret.append(tn)

    if len(ret) > 0:
        for i in ret:
            pdb.execute('alter table `%s`.`%s` ENGINE=`%s`' %
                        (db_name, i, table_type))
        return mw.returnJson(True, "更改成功!")
    return mw.returnJson(False, "更改失败!")


def getTotalStatistics():
    st = status()
    data = {}

    isInstall = os.path.exists(getServerDir() + '/version.pl')

    if st == 'start' and isInstall:
        data['status'] = True
        data['count'] = pSqliteDb('databases').count()
        data['ver'] = mw.readFile(getServerDir() + '/version.pl').strip()
        return mw.returnJson(True, 'ok', data)
    else:
        data['status'] = False
        data['count'] = 0
        return mw.returnJson(False, 'fail', data)


def recognizeDbMode():
    conf = getConf()
    con = mw.readFile(conf)
    rep = r"!include %s/(.*)?\.cnf" % (getServerDir() + "/etc/mode",)
    mode = 'none'
    try:
        data = re.findall(rep, con, re.M)
        mode = data[0]
    except Exception as e:
        pass
    return mode


def getDbrunMode(version=''):
    mode = recognizeDbMode()
    return mw.returnJson(True, "ok", {'mode': mode})


def setDbrunMode(version=''):
    if version == '5.5':
        return mw.returnJson(False, "不支持切换")

    args = mw.getPluginArgs()
    data = mw.checkPluginArgs(args, ['mode', 'reload'])
    if not data[0]:
        return data[1]

    mode = args['mode']
    dbreload = args['reload']

    if not mode in ['classic', 'gtid']:
        return mw.returnJson(False, "mode的值无效:" + mode)

    if version == '5.6':
        dbreload = 'yes'
    else:
        db = pMysqlDb()
        # GTID_MODE 需逐级切换, 先改运行时再写配置, 失败时不改配置文件
        try:
            if mode == 'classic':
                setGtidModeStepwise(db, 'OFF')
            elif mode == 'gtid':
                setGtidModeStepwise(db, 'ON')
        except Exception as e:
            return mw.returnJson(False, 'GTID模式切换失败: ' + str(e))

    origin_mode = recognizeDbMode()
    path = getConf()
    con = mw.readFile(path)
    rep = r"!include %s/%s\.cnf" % (getServerDir() + "/etc/mode", origin_mode)
    rep_after = "!include %s/%s.cnf" % (getServerDir() + "/etc/mode", mode)
    con = re.sub(rep, rep_after, con)
    mw.writeFile(path, con)

    if dbreload == "yes":
        restart(version)

    return mw.returnJson(True, "切换成功!")


def findBinlogDoDb():
    conf = getConf()
    con = mw.readFile(conf)
    rep = r"binlog-do-db\s*?=\s*?(.*)"
    dodb = re.findall(rep, con, re.M)
    return dodb


def findBinlogSlaveDoDb():
    conf = getConf()
    con = mw.readFile(conf)
    rep = r"replicate-do-db\s*?=\s*?(.*)"
    dodb = re.findall(rep, con, re.M)
    return dodb


def setDbMasterAccess():
    args = mw.getPluginArgs()
    data = mw.checkPluginArgs(args, ['username', 'access'])
    if not data[0]:
        return data[1]
    username = args['username']
    access = args['access']
    pdb = pMysqlDb()
    psdb = pSqliteDb('master_replication_user')
    password = psdb.where("username=?", (username,)).getField('password')

    db_users_access = getDbUserAccess(username)
    for user_access in db_users_access:
        try:
            pdb.execute("drop user %s@%s", (username, user_access))
        except Exception:
            pass

    dbname = '*'
    for a in access.split(','):
        pdb.execute("CREATE USER %s@%s IDENTIFIED BY %s", (username, a, password))
        pdb.execute("grant all privileges on " + dbname + ".* to %s@%s", (username, a))

    pdb.execute("flush privileges")
    psdb.where('username=?', (username,)).save('accept', (access,))
    return mw.returnJson(True, '设置成功!')


def resetMaster(version=''):
    pdb = pMysqlDb()
    try:
        err = executeResetMaster(pdb, version)
    except Exception as e:
        err = str(e)
    if err:
        isError = isSqlError(err)
        if isError is not None:
            return isError
        return mw.returnJson(False, '重置失败: ' + err)
    return mw.returnJson(True, '重置成功!')


def getMasterDbList(version=''):
    try:
        args = mw.getPluginArgs()
        page = 1
        page_size = 10
        search = ''
        data = {}
        if 'page' in args:
            page = int(args['page'])

        if 'page_size' in args:
            page_size = int(args['page_size'])

        if 'search' in args:
            search = args['search']

        conn = pSqliteDb('databases')
        limit = str((page - 1) * page_size) + ',' + str(page_size)
        condition = ''
        dodb = findBinlogDoDb()
        data['dodb'] = dodb

        slave_dodb = findBinlogSlaveDoDb()

        if not search == '':
            condition = "name like '%" + search + "%'"
        field = 'id,pid,name,username,password,accept,ps,addtime'
        clist = conn.where(condition, ()).field(
            field).limit(limit).order('id desc').select()
        count = conn.where(condition, ()).count()

        for x in range(0, len(clist)):
            if clist[x]['name'] in dodb:
                clist[x]['master'] = 1
            else:
                clist[x]['master'] = 0

            if clist[x]['name'] in slave_dodb:
                clist[x]['slave'] = 1
            else:
                clist[x]['slave'] = 0

        _page = {}
        _page['count'] = count
        _page['p'] = page
        _page['row'] = page_size
        _page['tojs'] = 'dbList'
        data['page'] = mw.getPage(_page)
        data['data'] = clist
        return mw.getJson(data)
    except Exception as e:
        return mw.returnJson(False, "数据库密码错误,在管理列表-点击【修复】!")


def setDbMaster(version):
    args = mw.getPluginArgs()
    data = mw.checkPluginArgs(args, ['name'])
    if not data[0]:
        return data[1]

    conf = getConf()
    con = mw.readFile(conf)
    rep = r"(binlog-do-db\s*?=\s*?(.*))"
    dodb = re.findall(rep, con, re.M)

    isHas = False
    for x in range(0, len(dodb)):

        if dodb[x][1] == args['name']:
            isHas = True

            con = con.replace(dodb[x][0] + "\n", '')
            mw.writeFile(conf, con)

    if not isHas:
        prefix = '#binlog-do-db'
        con = con.replace(
            prefix, prefix + "\nbinlog-do-db=" + args['name'])
        mw.writeFile(conf, con)

    restart(version)
    time.sleep(4)
    return mw.returnJson(True, '设置成功', [args, dodb])


def setDbSlave(version):
    args = mw.getPluginArgs()
    data = mw.checkPluginArgs(args, ['name'])
    if not data[0]:
        return data[1]

    conf = getConf()
    con = mw.readFile(conf)
    rep = r"(replicate-do-db\s*?=\s*?(.*))"
    dodb = re.findall(rep, con, re.M)

    isHas = False
    for x in range(0, len(dodb)):
        if dodb[x][1] == args['name']:
            isHas = True

            con = con.replace(dodb[x][0] + "\n", '')
            mw.writeFile(conf, con)

    if not isHas:
        prefix = '#replicate-do-db'
        con = con.replace(
            prefix, prefix + "\nreplicate-do-db=" + args['name'])
        mw.writeFile(conf, con)

    restart(version)
    time.sleep(4)
    return mw.returnJson(True, '设置成功', [args, dodb])


def getMasterStatus(version=''):

    if status(version) == 'stop':
        return mw.returnJson(False, 'MySQL未启动,或正在启动中...!', [])

    query_status_cmd = 'show slave status'
    mdb8 = getMdb8Ver()
    is_mdb8 = False
    if mw.inArray(mdb8, version):
        is_mdb8 = True
        query_status_cmd = 'show replica status'

    try:
        conf = getConf()
        content = mw.readFile(conf)
        master_status = False
        if content.find('#log-bin') == -1 and content.find('log-bin') > 1:
            dodb = findBinlogDoDb()
            if len(dodb) > 0:
                master_status = True

        data = {}
        data['mode'] = recognizeDbMode()
        data['status'] = master_status

        db = pMysqlDb()
        dlist = db.query(query_status_cmd)

        # print(dlist[0])
        if is_mdb8:
            if len(dlist) > 0 and (dlist[0]["Replica_IO_Running"] == 'Yes' or dlist[0]["Replica_SQL_Running"] == 'Yes'):
                data['slave_status'] = True
        else:
            if len(dlist) > 0 and (dlist[0]["Slave_IO_Running"] == 'Yes' or dlist[0]["Slave_SQL_Running"] == 'Yes'):
                data['slave_status'] = True

        return mw.returnJson(master_status, '设置成功', data)
    except Exception as e:
        return mw.returnJson(False, "数据库密码错误,在管理列表-点击【修复】!" + str(e) , 'pwd')


def setMasterStatus(version=''):

    conf = getConf()
    con = mw.readFile(conf)

    if con.find('#log-bin') != -1:
        return mw.returnJson(False, '必须开启二进制日志')

    sign = 'mdserver_ms_open'

    dodb = findBinlogDoDb()
    if not sign in dodb:
        prefix = '#binlog-do-db'
        con = con.replace(prefix, prefix + "\nbinlog-do-db=" + sign)
        mw.writeFile(conf, con)
    else:
        con = con.replace("binlog-do-db=" + sign + "\n", '')
        rep = r"(binlog-do-db\s*?=\s*?(.*))"
        dodb = re.findall(rep, con, re.M)
        for x in range(0, len(dodb)):
            con = con.replace(dodb[x][0] + "\n", '')
        mw.writeFile(conf, con)

    restart(version)
    return mw.returnJson(True, '设置成功')


def getMasterRepSlaveList(version=''):
    args = mw.getPluginArgs()
    page = 1
    page_size = 10
    search = ''
    data = {}
    if 'page' in args:
        page = int(args['page'])

    if 'page_size' in args:
        page_size = int(args['page_size'])

    if 'search' in args:
        search = args['search']

    conn = pSqliteDb('master_replication_user')
    limit = str((page - 1) * page_size) + ',' + str(page_size)
    condition = ''

    if not search == '':
        condition = "name like '%" + search + "%'"
    field = 'id,username,password,accept,ps,addtime'
    clist = conn.where(condition, ()).field(
        field).limit(limit).order('id desc').select()
    count = conn.where(condition, ()).count()

    _page = {}
    _page['count'] = count
    _page['p'] = page
    _page['row'] = page_size
    _page['tojs'] = 'getMasterRepSlaveList'
    data['page'] = mw.getPage(_page)
    data['data'] = clist

    return mw.getJson(data)


def addMasterRepSlaveUser(version=''):
    args = mw.getPluginArgs()
    data = mw.checkPluginArgs(args, ['username', 'password'])
    if not data[0]:
        return data[1]

    address = ''
    if 'address' in args:
        address = args['address'].strip()

    username = args['username'].strip()
    password = args['password'].strip()
    # ps = args['ps'].strip()
    # address = args['address'].strip()
    # dataAccess = args['dataAccess'].strip()

    reg = r"^[\w-]+$"
    if not re.match(reg, username):
        return mw.returnJson(False, '用户名不能带有特殊符号!')
    checks = ['root', 'mysql', 'test', 'sys', 'performance_schema','information_schema']
    if username in checks or len(username) < 1:
        return mw.returnJson(False, '用户名不合法!')
    if password in checks or len(password) < 1:
        return mw.returnJson(False, '密码不合法!')

    if len(password) < 1:
        password = mw.md5(time.time())[0:8]

    pdb = pMysqlDb()
    psdb = pSqliteDb('master_replication_user')

    if psdb.where("username=?", (username)).count() > 0:
        return mw.returnJson(False, '用户已存在!')

    mdb8 = getMdb8Ver()
    if mw.inArray(mdb8,version):
        m = re.search(r'(\d+)\.(\d+)', version)
        major = int(m.group(1)) if m else 0
        minor = int(m.group(2)) if m else 0
        if major >= 9 or (major == 8 and minor >= 4):
            # 8.4 起默认禁用 mysql_native_password, 9.x 已移除该插件, 用默认认证插件
            sql = "CREATE USER %s@'%%' IDENTIFIED BY %s;"
            pdb.execute(sql, (username, password))
        else:
            auth_policy = getAuthPolicy()
            sql = "CREATE USER %s@'%%' IDENTIFIED WITH " + auth_policy + " BY %s;"
            pdb.execute(sql, (username, password))
        sql = "grant replication slave on *.* to %s@'%%';"
        result = pdb.execute(sql, (username,))
        isError = isSqlError(result)
        if isError != None:
            return isError

    else:
        sql = "GRANT REPLICATION SLAVE ON *.* TO  %s@'%%' identified by %s;"
        result = pdb.execute(sql, (username, password))
        isError = isSqlError(result)
        if isError != None:
            return isError

    sql_select = "grant select,reload,REPLICATION CLIENT,PROCESS on *.* to %s@'%%';"
    pdb.execute(sql_select, (username,))
    pdb.execute('FLUSH PRIVILEGES;')

    addTime = time.strftime('%Y-%m-%d %X', time.localtime())
    psdb.add('username,password,accept,ps,addtime',(username, password, '%', '', addTime))
    return mw.returnJson(True, '添加成功!')


def getMasterRepSlaveUserCmd(version):
    args = mw.getPluginArgs()
    data = mw.checkPluginArgs(args, ['username', 'db'])
    if not data[0]:
        return data[1]

    psdb = pSqliteDb('master_replication_user')
    f = 'username,password'
    username = args['username']
    if username == '':
        count = psdb.count()
        if count == 0:
            return mw.returnJson(False, '请添加同步账户!')

        clist = psdb.field(f).limit('1').order('id desc').select()
    else:
        clist = psdb.field(f).where("username=?", (username,)).limit(
            '1').order('id desc').select()

    ip = mw.getLocalIp()
    port = getMyPort()
    db = pMysqlDb()

    cmd_status = "show master status"
    if pk_version.parse(version) > pk_version.parse("8.0"):
        cmd_status = "SHOW BINARY LOG STATUS"
    mstatus = db.query(cmd_status)
    
    if len(mstatus) == 0:
        return mw.returnJson(False, '未开启!')

    mode = recognizeDbMode()

    sid = getDbServerId()
    channel_name = ""
    if sid != '':
        channel_name = " for channel 'r{}'".format(sid)

    mdb8 = getMdb8Ver()
    sql = ''
    if not mw.inArray(mdb8,version):
        base_sql = "CHANGE MASTER TO MASTER_HOST=" + mw.sqlValue(ip) + ", MASTER_PORT=" + re.sub(r'\D', '', str(port)) + ", MASTER_USER=" + \
                mw.sqlValue(clist[0]['username']) + ", MASTER_PASSWORD=" + mw.sqlValue(clist[0]['password'])

        sql += base_sql;
        sql += "<br/><hr/>";
        # sql += base_sql + ", MASTER_AUTO_POSITION=1" + channel_name
        sql += base_sql + channel_name
        sql += "<br/><hr/>";

        sql += base_sql + ", MASTER_LOG_FILE='" + mstatus[0]["File"] + "',MASTER_LOG_POS=" + str(mstatus[0]["Position"]) + channel_name
    else:
        base_sql = "CHANGE REPLICATION SOURCE TO SOURCE_HOST=" + mw.sqlValue(ip) + ", SOURCE_PORT=" + re.sub(r'\D', '', str(port)) + ", SOURCE_USER=" + \
                mw.sqlValue(clist[0]['username']) + ", SOURCE_PASSWORD=" + mw.sqlValue(clist[0]['password'])
        sql += base_sql;
        sql += "<br/><hr/>";
        # sql += base_sql + ", MASTER_AUTO_POSITION=1" + channel_name
        sql += base_sql + channel_name
        sql += "<br/><hr/>";
        sql += base_sql + ", SOURCE_LOG_FILE='" + mstatus[0]["File"] + "',SOURCE_LOG_POS=" + str(mstatus[0]["Position"]) + channel_name


    data = {}
    data['cmd'] = sql
    data["info"] = clist[0]
    data['mode'] = mode

    return mw.returnJson(True, 'ok!', data)


def delMasterRepSlaveUser(version=''):
    args = mw.getPluginArgs()
    data = mw.checkPluginArgs(args, ['username'])
    if not data[0]:
        return data[1]

    name = args['username']

    pdb = pMysqlDb()
    psdb = pSqliteDb('master_replication_user')
    try:
        pdb.execute("drop user %s@'%%'", (name,))
    except Exception:
        pass
    try:
        pdb.execute("drop user %s@'localhost'", (name,))
    except Exception:
        pass

    try:
        users = pdb.query("select Host from mysql.user where User=" +
                          mw.sqlValue(name) + " AND Host!='localhost'")
    except Exception:
        users = []
    for us in users:
        try:
            pdb.execute("drop user %s@%s", (name, us["Host"]))
        except Exception:
            pass

    psdb.where("username=?", (args['username'],)).delete()

    return mw.returnJson(True, '删除成功!')


def updateMasterRepSlaveUser(version=''):
    args = mw.getPluginArgs()
    data = mw.checkPluginArgs(args, ['username', 'password'])
    if not data[0]:
        return data[1]

    pdb = pMysqlDb()
    psdb = pSqliteDb('master_replication_user')
    try:
        pdb.execute("drop user %s@'%%'", (args['username'],))
    except Exception:
        pass

    pdb.execute("GRANT REPLICATION SLAVE ON *.* TO  %s@'%%' identified by %s",
                (args['username'], args['password']))

    psdb.where("username=?", (args['username'],)).save(
        'password', args['password'])

    return mw.returnJson(True, '更新成功!')


def getSlaveSSHList(version=''):
    args = mw.getPluginArgs()
    data = mw.checkPluginArgs(args, ['page', 'page_size'])
    if not data[0]:
        return data[1]

    page = int(args['page'])
    page_size = int(args['page_size'])

    conn = pSqliteDb('slave_id_rsa')
    limit = str((page - 1) * page_size) + ',' + str(page_size)

    field = 'id,ip,port,db_user,id_rsa,ps,addtime'
    clist = conn.field(field).limit(limit).order('id desc').select()
    count = conn.count()

    data = {}
    _page = {}
    _page['count'] = count
    _page['p'] = page
    _page['row'] = page_size
    _page['tojs'] = args['tojs']
    data['page'] = mw.getPage(_page)
    data['data'] = clist

    return mw.getJson(data)


def getSlaveSyncUserByIp(version=''):
    args = mw.getPluginArgs()
    data = mw.checkPluginArgs(args, ['ip'])
    if not data[0]:
        return data[1]

    ip = args['ip']

    conn = pSqliteDb('slave_sync_user')
    data = conn.field('ip,port,user,pass,mode,cmd').where(
        "ip=?", (ip,)).select()
    return mw.returnJson(True, 'ok', data)


def addSlaveSyncUser(version=''):
    import base64

    args = mw.getPluginArgs()
    data = mw.checkPluginArgs(args, ['ip'])
    if not data[0]:
        return data[1]

    ip = args['ip']
    if ip == "":
        return mw.returnJson(True, 'ok')

    data = mw.checkPluginArgs(args, ['port', 'user', 'pass', 'mode'])
    if not data[0]:
        return data[1]

    cmd = args['cmd']
    port = args['port']
    user = args['user']
    apass = args['pass']
    mode = args['mode']
    addTime = time.strftime('%Y-%m-%d %X', time.localtime())

    conn = pSqliteDb('slave_sync_user')
    data = conn.field('ip').where("ip=?", (ip,)).select()
    if len(data) > 0:
        res = conn.where("ip=?", (ip,)).save(
            'port,user,pass,mode,cmd', (port, user, apass, mode, cmd))
    else:
        conn.add('ip,port,user,cmd,user,pass,mode,addtime',
                 (ip, port, user, cmd, user, apass, mode, addTime))

    return mw.returnJson(True, '设置成功!')


def delSlaveSyncUser(version=''):
    args = mw.getPluginArgs()
    data = mw.checkPluginArgs(args, ['ip'])
    if not data[0]:
        return data[1]

    ip = args['ip']

    conn = pSqliteDb('slave_sync_user')
    conn.where("ip=?", (ip,)).delete()
    return mw.returnJson(True, '删除成功!')


def getSlaveSyncUserList(version=''):
    args = mw.getPluginArgs()
    data = mw.checkPluginArgs(args, ['page', 'page_size'])
    if not data[0]:
        return data[1]

    page = int(args['page'])
    page_size = int(args['page_size'])

    conn = pSqliteDb('slave_sync_user')
    limit = str((page - 1) * page_size) + ',' + str(page_size)

    field = 'id,ip,port,user,pass,cmd,addtime'
    clist = conn.field(field).limit(limit).order('id desc').select()
    count = conn.count()

    data = {}
    _page = {}
    _page['count'] = count
    _page['p'] = page
    _page['row'] = page_size
    _page['tojs'] = args['tojs']
    data['page'] = mw.getPage(_page)
    data['data'] = clist

    return mw.getJson(data)


def getSyncModeFile():
    return getServerDir() + "/sync.mode"


def getSlaveSyncMode(version):
    sync_mode = getSyncModeFile()
    if os.path.exists(sync_mode):
        mode = mw.readFile(sync_mode).strip()
        return mw.returnJson(True, 'ok', mode)
    return mw.returnJson(False, 'fail')


def setSlaveSyncMode(version):
    args = mw.getPluginArgs()
    data = mw.checkPluginArgs(args, ['mode'])
    if not data[0]:
        return data[1]
    mode = args['mode']
    sync_mode = getSyncModeFile()

    if mode == 'none':
        os.remove(sync_mode)
    else:
        mw.writeFile(sync_mode, mode)
    return mw.returnJson(True, '设置成功', mode)


def getSlaveSSHByIp(version=''):
    args = mw.getPluginArgs()
    data = mw.checkPluginArgs(args, ['ip'])
    if not data[0]:
        return data[1]

    ip = args['ip']

    conn = pSqliteDb('slave_id_rsa')
    data = conn.field('ip,port,db_user,id_rsa').where("ip=?", (ip,)).select()
    return mw.returnJson(True, 'ok', data)


def addSlaveSSH(version=''):
    import base64

    args = mw.getPluginArgs()
    data = mw.checkPluginArgs(args, ['ip'])
    if not data[0]:
        return data[1]

    ip = args['ip']
    if ip == "":
        return mw.returnJson(True, 'ok')

    data = mw.checkPluginArgs(args, ['port', 'id_rsa', 'db_user'])
    if not data[0]:
        return data[1]

    id_rsa = args['id_rsa']
    port = args['port']
    db_user = args['db_user']
    user = 'root'
    addTime = time.strftime('%Y-%m-%d %X', time.localtime())

    conn = pSqliteDb('slave_id_rsa')
    data = conn.field('ip,id_rsa').where("ip=?", (ip,)).select()
    if len(data) > 0:
        res = conn.where("ip=?", (ip,)).save(
            'port,id_rsa,db_user', (port, id_rsa, db_user))
    else:
        conn.add('ip,port,user,id_rsa,db_user,ps,addtime',
                 (ip, port, user, id_rsa, db_user, '', addTime))

    return mw.returnJson(True, '设置成功!')


def delSlaveSSH(version=''):
    args = mw.getPluginArgs()
    data = mw.checkPluginArgs(args, ['ip'])
    if not data[0]:
        return data[1]

    ip = args['ip']

    conn = pSqliteDb('slave_id_rsa')
    conn.where("ip=?", (ip,)).delete()
    return mw.returnJson(True, 'ok')


def updateSlaveSSH(version=''):
    args = mw.getPluginArgs()
    data = mw.checkPluginArgs(args, ['ip', 'id_rsa'])
    if not data[0]:
        return data[1]

    ip = args['ip']
    id_rsa = args['id_rsa']
    conn = pSqliteDb('slave_id_rsa')
    conn.where("ip=?", (ip,)).save('id_rsa', (id_rsa,))
    return mw.returnJson(True, 'ok')


def getSlaveList(version=''):

    query_status_cmd = 'show slave status'
    mdb8 = getMdb8Ver()
    if mw.inArray(mdb8, version):
        query_status_cmd = 'show replica status'

    if status(version) == 'stop':
        return mw.returnJson(False, 'MySQL未启动', [])

    db = pMysqlDb()
    dlist = db.query(query_status_cmd)

    # print(dlist)
    data = {}
    data['data'] = dlist
    return mw.getJson(data)

def trySlaveSyncBugfix(version=''):
    if status(version) == 'stop':
        return mw.returnJson(False, 'MySQL未启动', [])

    mode_file = getSyncModeFile()
    if not os.path.exists(mode_file):
        return mw.returnJson(False, '需要先设置同步配置')

    mode = mw.readFile(mode_file)
    if mode != 'sync-user':
        return mw.returnJson(False, '仅支持【同步账户】模式')

    conn = pSqliteDb('slave_sync_user')
    slave_sync_data = conn.field('ip,port,user,pass,mode,cmd').select()
    if len(slave_sync_data) < 1:
        return mw.returnJson(False, '需要先添加【同步用户】配置!')

    # print(slave_sync_data)
    # 本地从库
    sdb = pMysqlDb()

    gtid_purged = ''

    for i in range(len(slave_sync_data)):
        port = slave_sync_data[i]['port']
        password = slave_sync_data[i]['pass']
        host = slave_sync_data[i]['ip']
        user = slave_sync_data[i]['user']

        # print(port, password, host)

        mdb = mw.getMyORM()
        mdb.setHost(host)
        mdb.setPort(port)
        mdb.setUser(user)
        mdb.setPwd(password)
        mdb.setSocket('')

        var_gtid = mdb.query('show VARIABLES like "%gtid_purged%"')
        if len(var_gtid) > 0:
            gtid_purged += var_gtid[0]['Value'] + ','

    gtid_purged = gtid_purged.strip(',')
    sql = "set @@global.gtid_purged='" + gtid_purged + "'"

    sdb.query('stop ' + getSlaveNameByVer(version))
    # print(sql)
    sdb.query(sql)
    sdb.query('start ' + getSlaveNameByVer(version))
    return mw.returnJson(True, '修复成功!')

def getSlaveSyncCmd(version=''):

    root = mw.getPanelDir()
    cmd = 'cd ' + root + ' && python3 ' + root + \
        '/plugins/mysql/index.py do_full_sync {"db":"all","sign":""}'
    return mw.returnJson(True, 'ok', cmd)


def initSlaveStatus(version=''):
    mode_file = getSyncModeFile()
    if not os.path.exists(mode_file):
        return mw.returnJson(False, '需要先设置同步配置')

    mode = mw.readFile(mode_file)
    try:
        if mode == 'ssh':
            return initSlaveStatusSSH(version)
        if mode == 'sync-user':
            return initSlaveStatusSyncUser(version)
    except Exception as e:
        estr = str(e)
        if '1045' in estr or 'Access denied' in estr:
            return mw.returnJson(False, 'root密码错误,请先在面板[修改root密码]或点[一键修复]重置密码!')
        if '2003' in estr or 'Can\'t connect' in estr or '2006' in estr:
            return mw.returnJson(False, 'MySQL连接失败: ' + estr)
        return mw.returnJson(False, '初始化同步状态失败: ' + estr)


def parseSlaveSyncCmd(cmd):
    a = {}
    if cmd.lower().find('for') > 0:
        cmd_tmp = cmd.split('for')
        cmd = cmd_tmp[0].strip()

        pattern_c = r"channel \'(.*)\';"
        match_val = re.match(pattern_c, cmd_tmp[1].strip(), re.I)
        if match_val:
            m_groups = match_val.groups()
            a['channel'] = m_groups[0]
    vlist = cmd.split(',')
    for i in vlist:
        tmp = i.strip()
        tmp_a = tmp.split(" ")
        real_tmp = tmp_a[len(tmp_a) - 1]
        kv = real_tmp.split("=")
        a[kv[0]] = kv[1].replace("'", '').replace("'", '').replace(";", '')
    return a


def initSlaveStatusSyncUser(version=''):
    conn = pSqliteDb('slave_sync_user')
    slave_data = conn.field('ip,port,user,pass,mode,cmd').select()
    if len(slave_data) < 1:
        return mw.returnJson(False, '需要先添加同步用户配置!')

    slave_name = getSlaveName()
    # print(data)
    try:
        pdb = pMysqlDb()
    except Exception as e:
        return mw.returnJson(False, '数据库连接失败: ' + str(e))

    try:
        if len(slave_data) == 1:
            dlist = pdb.query('show '+slave_name+' status')
            if len(dlist) > 0:
                return mw.returnJson(False, '已经初始化好了zz...')
    except Exception as e:
        estr = str(e)
        if '1045' in estr or 'Access denied' in estr:
            return mw.returnJson(False, 'root密码错误,请先在面板[修改root密码]或点[一键修复]重置密码!')
        return mw.returnJson(False, '检查同步状态失败: ' + estr)

    msg = ''
    local_mode = recognizeDbMode()
    for x in range(len(slave_data)):
        slave_t = slave_data[x]
        mode_name = 'classic'
        base_t = 'IP:' + slave_t['ip'] + ",PORT:" + \
            slave_t['port'] + ",USER:" + slave_t['user']

        if slave_t['mode'] == '1':
            mode_name = 'gtid'

        if local_mode != mode_name:
            msg += base_t + '->同步模式不一致'
            continue

        cmd_sql = slave_t['cmd']
        if cmd_sql == '':
            msg += base_t + '->同步命令不能为空'
            continue

        try:
            pinfo = parseSlaveSyncCmd(cmd_sql)
        except Exception as e:
            return mw.returnJson(False, base_t + '->CMD同步命令不合规范!')
        t = pdb.query(cmd_sql)
        isError = isSqlError(t)
        if isError:
            return isError

        # pdb.query("start slave user='{}' password='{}';".format(
        #     u['user'], u['pass']))

    # msg 非空说明没有可用通道(模式不一致/命令为空), 此时不能 START, 否则报 1200
    if msg != '':
        return mw.returnJson(False, msg)

    try:
        pdb.query("start "+slave_name)
    except Exception as e:
        isError = isSqlError(str(e))
        if isError:
            return isError
        return mw.returnJson(False, '启动同步失败: ' + str(e))

    if len(slave_data) > 1:
        # 多通道场景: 部分版本不支持 start all, 失败不影响已启动的通道
        try:
            pdb.query("start all "+slave_name)
        except Exception:
            pass

    return mw.returnJson(True, '初始化成功!')


def initSlaveStatusSSH(version=''):
    slave_name = getSlaveName()
    try:
        db = pMysqlDb()
        dlist = db.query('show '+slave_name+' status')
    except Exception as e:
        estr = str(e)
        if '1045' in estr or 'Access denied' in estr:
            return mw.returnJson(False, 'root密码错误,请先在面板[修改root密码]或点[一键修复]重置密码!')
        return mw.returnJson(False, '数据库连接失败: ' + estr)

    conn = pSqliteDb('slave_id_rsa')
    ssh_list = conn.field('ip,port,id_rsa,db_user').select()

    if len(ssh_list) < 1:
        return mw.returnJson(False, '需要先配置【[主]SSH配置】!')

    local_mode = recognizeDbMode()

    import paramiko
    paramiko.util.log_to_file('paramiko.log')
    ssh = paramiko.SSHClient()

    db.query('stop '+slave_name)
    db.query('reset '+slave_name+' all')
    for data in ssh_list:
        ip = data['ip']
        SSH_PRIVATE_KEY = "/tmp/t_ssh_" + ip + ".txt"
        master_port = data['port']
        mw.writeFile(SSH_PRIVATE_KEY, data['id_rsa'].replace('\\n', '\n'))
        mw.execShell("chmod 600 " + mw.quote(SSH_PRIVATE_KEY))
        try:
            key = paramiko.RSAKey.from_private_key_file(SSH_PRIVATE_KEY)
            ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
            ssh.connect(hostname=ip, port=int(master_port),
                        username='root', pkey=key)

            db_user = data['db_user']
            cmd = 'cd /www/server/mdserver-web && . bin/activate && python3 ' + \
                getSPluginDir() + \
                '/index.py get_master_rep_slave_user_cmd {"username":' + \
                mw.quote(db_user) + ',"db":""}'
            stdin, stdout, stderr = ssh.exec_command(cmd)
            result = stdout.read()
            result = result.decode('utf-8')
            if result.strip() == "":
                return mw.returnJson(False, '[主][' + ip + ']:获取同步命令失败!')

            cmd_data = json.loads(result)
            if not cmd_data['status']:
                return mw.returnJson(False, '[主][' + ip + ']:' + cmd_data['msg'])

            if local_mode != cmd_data['data']['mode']:
                return mw.returnJson(False, '[主][' + ip + ']:【{}】从【{}】,运行模式不一致!'.format(cmd_data['data']['mode'], local_mode))

            u = cmd_data['data']['info']

            ps = u['username'] + "|" + u['password']
            print(ps)
            conn.where('ip=?', (ip,)).setField('ps', ps)
            db.query('stop ' + getSlaveNameByVer(version))

            # 保证同步IP一致
            cmd = cmd_data['data']['cmd']
            if cmd.find('SOURCE_HOST') > -1:
                cmd = re.sub(r"SOURCE_HOST='(.*?)'",
                             "SOURCE_HOST='" + ip + "'", cmd, 1)

            if cmd.find('MASTER_HOST') > -1:
                cmd = re.sub(r"MASTER_HOST='(.*?)'",
                             "MASTER_HOST='" + ip + "'", cmd, 1)
            db.query(cmd)
            ssh.close()
            if os.path.exists(SSH_PRIVATE_KEY):
                mw.deleteFile(SSH_PRIVATE_KEY)
        except Exception as e:
            return mw.returnJson(False, '[主][' + ip + ']:SSH认证配置连接失败!' + str(e))
    db.query('start '+slave_name)
    return mw.returnJson(True, '初始化成功!')


def setSlaveStatus(version=''):
    mode_file = getSyncModeFile()
    if not os.path.exists(mode_file):
        return mw.returnJson(False, '需要先设置同步配置')

    mode = mw.readFile(mode_file)
    pdb = pMysqlDb()
    slave_name = getSlaveName()
    cmd = 'show '+slave_name+' status'

    dlist = pdb.query(cmd)
    if len(dlist) == 0:
        return mw.returnJson(False, '需要手动添加同步账户或者执行初始化!')

    for v in dlist:
        connection_name = ''
        cmd = slave_name
        if 'Channel_Name' in v:
            ch_name = v['Channel_Name']
            cmd = slave_name + " for channel '{}'".format(ch_name)

        if (( 'Slave_IO_Running' in v and v["Slave_IO_Running"] == 'Yes') or ('Slave_SQL_Running' in v and v["Slave_SQL_Running"] == 'Yes')):
            pdb.query("stop {}".format(cmd))
        elif (( 'Replica_IO_Running' in v and v["Replica_IO_Running"] == 'Yes') or ( 'Replica_SQL_Running' in v and v["Replica_SQL_Running"] == 'Yes') ):
            pdb.query("stop {}".format(cmd))
        else:
            pdb.query("start {}".format(cmd))

    return mw.returnJson(True, '设置成功!')


def deleteSlave(version=''):
    args = mw.getPluginArgs()
    db = pMysqlDb()
    slave_name = 'slave'
    mdb8 = getMdb8Ver()
    if mw.inArray(mdb8, version):
        slave_name = 'replica'
    if 'sign' in args:
        sign = args['sign']
        db.query("stop {} for channel '{}'".format(slave_name,sign))
        db.query("reset {} all for channel '{}'".format(slave_name, sign))
    else:
        db.query('stop '+slave_name)
        db.query('reset '+slave_name+' all')

    return mw.returnJson(True, '删除成功!')


def dumpMysqlData(version=''):
    args = mw.getPluginArgs()
    data = mw.checkPluginArgs(args, ['db'])
    if not data[0]:
        return data[1]

    pwd = pSqliteDb('config').where('id=?', (1,)).getField('mysql_root')
    mysql_dir = getServerDir()
    myconf = mysql_dir + "/etc/my.cnf"

    option = ''
    mode = recognizeDbMode()
    if mode == 'gtid':
        option = ' --set-gtid-purged=off '

    if args['db'].lower() == 'all':
        dlist = findBinlogDoDb()
        cmd = mysql_dir + "/bin/mysqldump --defaults-file=" + myconf + " " + option + " -uroot -p" + \
            mw.quote(pwd) + " --databases " + \
            ' '.join([mw.quote(x) for x in dlist]) + " | gzip > /tmp/dump.sql.gz"
    else:
        cmd = mysql_dir + "/bin/mysqldump --defaults-file=" + myconf + " " + option + " -uroot -p" + \
            mw.quote(pwd) + " --databases " + mw.quote(args['db']) + " | gzip > /tmp/dump.sql.gz"

    ret = mw.execShell(cmd)
    if ret[0] == '':
        return 'ok'
    return 'fail'

############### --- 重要 数据补足同步 ---- ###########

def getSyncMysqlDB(dbname,sign = ''):
    conn = pSqliteDb('slave_sync_user')
    if sign != '':
        data = conn.field('ip,port,user,pass,mode,cmd').where('ip=?', (sign,)).find()
    else:
        data = conn.field('ip,port,user,pass,mode,cmd').find()
    user = data['user']
    apass = data['pass']
    port = data['port']
    ip = data['ip']
    # 远程数据
    sync_db = mw.getMyORM()
    # MySQLdb |
    sync_db.setPort(port)
    sync_db.setHost(ip)
    sync_db.setUser(user)
    sync_db.setPwd(apass)
    sync_db.setDbName(dbname)
    sync_db.setTimeout(60)
    return sync_db

def syncDatabaseRepairTempFile():
    tmp_log = mw.getMWLogs()+ '/mysql-check.log'
    return tmp_log

def syncDatabaseRepairLog(version=''):
    import subprocess
    args = mw.getPluginArgs()
    data = mw.checkPluginArgs(args, ['db','sign','op'])
    if not data[0]:
        return data[1]

    sync_args_db = args['db']
    sync_args_sign = args['sign']
    op = args['op']
    tmp_log = syncDatabaseRepairTempFile()
    cmd = 'cd '+mw.getServerDir()+'/mdserver-web && . bin/activate && python3 plugins/mysql-community/index.py sync_database_repair  ' + mw.quote('{"db":"' + sync_args_db + '","sign":"' + sync_args_sign + '"}')
    # print(cmd)

    if op == 'get':
        log = mw.getLastLine(tmp_log, 15)
        return mw.returnJson(True, log)

    if op == 'cmd':
        return mw.returnJson(True, 'ok', cmd)

    if op == 'do':
        os.system(' echo "开始执行" > '+ mw.quote(tmp_log))
        os.system(cmd +' >> '+ mw.quote(tmp_log) +' &')
        return mw.returnJson(True, 'ok')

    return mw.returnJson(False, '无效请求!')


def syncDatabaseRepair(version=''):
    time_stats_s = time.time()
    tmp_log = syncDatabaseRepairTempFile()

    from pymysql.converters import escape_string
    args = mw.getPluginArgs()
    data = mw.checkPluginArgs(args, ['db','sign'])
    if not data[0]:
        return data[1]

    sync_args_db = args['db']
    sync_args_sign = args['sign']
    
    # 本地数据
    local_db = pMysqlDb()
    # 远程数据
    sync_db = getSyncMysqlDB(sync_args_db,sync_args_sign)

    tables = local_db.query('show tables from `%s`' % sync_args_db)
    table_key = "Tables_in_" + sync_args_db
    inconsistent_table = []

    tmp_dir = '/tmp/sync_db_repair'
    mw.execShell('mkdir -p '+tmp_dir)

    for tb in tables:

        table_name = sync_args_db+'.'+tb[table_key]
        table_check_file = tmp_dir+'/'+table_name+'.txt'

        if os.path.exists(table_check_file):
            # print(table_name+', 已检查OK')
            continue

        primary_key_sql = "SHOW INDEX FROM "+table_name+" WHERE Key_name = 'PRIMARY';";
        primary_key_data = local_db.query(primary_key_sql)
        # print(primary_key_sql,primary_key_data)
        pkey_name = '*'
        if len(primary_key_data) == 1:
            pkey_name = primary_key_data[0]['Column_name']
        # print(pkey_name)
        if pkey_name != '*' :
            # 智能校验(由于服务器同步可能会慢,比较总数总是对不上)
            cmd_local_newpk_sql = 'select ' + pkey_name + ' from ' + table_name + " order by " + pkey_name + " desc limit 1"
            cmd_local_newpk_data = local_db.query(cmd_local_newpk_sql)
            # print(cmd_local_newpk_data)
            if len(cmd_local_newpk_data) == 1:
                # 比较总数
                cmd_count_sql = 'select count('+pkey_name+') as num from '+table_name + ' where '+pkey_name + ' <= '+ str(cmd_local_newpk_data[0][pkey_name])
                local_count_data = local_db.query(cmd_count_sql)
                sync_count_data = sync_db.query(cmd_count_sql)

                if local_count_data != sync_count_data:
                    print(cmd_count_sql)
                    print("all data compare: ",local_count_data, sync_count_data)
                else:
                    print(table_name+' smart compare check ok.')
                    mw.writeFile(tmp_log, table_name+' smart compare check ok.\n','a+')
                    mw.execShell("echo 'ok' > "+mw.quote(table_check_file))
                    continue



        # 比较总数
        cmd_count_sql = 'select count('+pkey_name+') as num from '+table_name
        local_count_data = local_db.query(cmd_count_sql)
        sync_count_data = sync_db.query(cmd_count_sql)

        if local_count_data != sync_count_data:
            print("all data compare: ",local_count_data, sync_count_data)
            inconsistent_table.append(table_name)
            diff = sync_count_data[0]['num'] - local_count_data[0]['num']
            print(table_name+', need sync. diff,'+str(diff))
            mw.writeFile(tmp_log, table_name+', need sync. diff,'+str(diff)+'\n','a+')
        else:
            print(table_name+' check ok.')
            mw.writeFile(tmp_log, table_name+' check ok.\n','a+')
            mw.execShell("echo 'ok' > "+mw.quote(table_check_file))


    # inconsistent_table = ['xx.xx']
    # 数据对齐
    for table_name in inconsistent_table:
        is_break = False
        while not is_break:
            local_db.ping()
            # 远程数据
            sync_db.ping()

            print("check table:"+table_name)
            mw.writeFile(tmp_log, "check table:"+table_name+'\n','a+')
            table_name_pos = 0
            table_name_pos_file = tmp_dir+'/'+table_name+'.pos.txt'
            primary_key_sql = "SHOW INDEX FROM "+table_name+" WHERE Key_name = 'PRIMARY';";
            primary_key_data = local_db.query(primary_key_sql)
            pkey_name = primary_key_data[0]['Column_name']

            if os.path.exists(table_name_pos_file):
                table_name_pos = mw.readFile(table_name_pos_file)
            

            data_select_sql = 'select * from '+table_name + ' where '+pkey_name+' > '+str(table_name_pos)+' limit 10000'
            print(data_select_sql)
            local_select_data = local_db.query(data_select_sql)

            time_s = time.time()
            sync_select_data = sync_db.query(data_select_sql)
            print(f'sync query cos:{time.time() - time_s:.4f}s')
            mw.writeFile(tmp_log, f'sync query cos:{time.time() - time_s:.4f}s\n','a+')

            # print(local_select_data)
            # print(sync_select_data)
            
            # print(len(local_select_data))
            # print(len(sync_select_data))
            print('pos:',str(table_name_pos),'local compare sync,',local_select_data == sync_select_data)
                

            cmd_count_sql = 'select count('+pkey_name+') as num from '+table_name
            local_count_data = local_db.query(cmd_count_sql)
            time_s = time.time()
            sync_count_data = sync_db.query(cmd_count_sql)
            print(f'sync count data cos:{time.time() - time_s:.4f}s')
            print(local_count_data,sync_count_data)
            # 数据同步有延迟，相等即任务数据补足完成
            if local_count_data[0]['num'] == sync_count_data[0]['num']:
                is_break = True
                break

            diff = sync_count_data[0]['num'] - local_count_data[0]['num']
            print("diff," + str(diff)+' line data!')

            if local_select_data == sync_select_data:
                data_count = len(local_select_data)
                if data_count == 0:
                    # mw.writeFile(table_name_pos_file, '0')
                    print(table_name+",data is equal ok..")
                    is_break = True
                    break

                # print(table_name,data_count)
                pos = local_select_data[data_count-1][pkey_name]
                print('pos',pos)
                progress = pos/sync_count_data[0]['num']
                print('progress,%.2f' % progress+'%')
                mw.writeFile(table_name_pos_file, str(pos))
            else:
                sync_select_data_len = len(sync_select_data)
                skip_idx = 0
                # 主库PK -> 查询本地 | 保证一致
                if sync_select_data_len > 0:
                    for idx in range(sync_select_data_len):
                        sync_idx_data = sync_select_data[idx]
                        local_idx_data = None
                        if idx in local_select_data:
                            local_idx_data = local_select_data[idx]
                        if sync_select_data[idx] == local_idx_data:
                            skip_idx = idx
                            pos = local_select_data[idx][pkey_name]
                            mw.writeFile(table_name_pos_file, str(pos))

                        # print(insert_data)
                        local_inquery_sql = 'select * from ' + table_name+ ' where ' +pkey_name+' = '+ str(sync_idx_data[pkey_name])
                        # print(local_inquery_sql)
                        ldata = local_db.query(local_inquery_sql)
                        # print('ldata:',ldata)
                        if len(ldata) == 0:
                            print("id:"+ str(sync_idx_data[pkey_name])+ " no exists, insert")
                            insert_sql = 'insert into ' + table_name
                            field_str = ''
                            value_str = ''
                            for field in sync_idx_data:
                                field_str += '`'+field+'`,'
                                value_str += '\''+escape_string(str(sync_idx_data[field]))+'\','
                            field_str = '(' +field_str.strip(',')+')'
                            value_str = '(' +value_str.strip(',')+')'
                            insert_sql = insert_sql+' '+field_str+' values'+value_str+';'
                            print(insert_sql)
                            r = local_db.execute(insert_sql)
                            print(r)
                        else:
                            # print('compare sync->local:',sync_idx_data ==  ldata[0] )
                            if ldata[0] == sync_idx_data:
                                continue

                            print("id:"+ str(sync_idx_data[pkey_name])+ " data is not equal, update")
                            update_sql = 'update ' + table_name
                            field_str = ''
                            value_str = ''
                            for field in sync_idx_data:
                                if field == pkey_name:
                                    continue
                                field_str += '`'+field+'`=\''+escape_string(str(sync_idx_data[field]))+'\','
                            field_str = field_str.strip(',')
                            update_sql = update_sql+' set '+field_str+' where '+pkey_name+'=\''+str(sync_idx_data[pkey_name])+'\';'
                            print(update_sql)
                            r = local_db.execute(update_sql)
                            print(r)

                # 本地PK -> 查询主库 | 保证一致
                # local_select_data_len = len(local_select_data)
                # if local_select_data_len > 0:
                #     for idx in range(local_select_data_len):
                #         if idx < skip_idx:
                #             continue
                #         local_idx_data = local_select_data[idx]
                #         print('local idx check', idx, skip_idx)
                #         local_inquery_sql = 'select * from ' + table_name+ ' where ' +pkey_name+' = '+ str(local_idx_data[pkey_name])
                #         print(local_inquery_sql)
                #         sdata = sync_db.query(local_inquery_sql)
                #         sdata_len = len(sdata)
                #         print('sdata:',sdata,sdata_len)
                #         if sdata_len == 0:
                #             delete_sql = 'delete from ' + table_name + ' where ' +pkey_name+' = '+ str(local_idx_data[pkey_name])
                #             print(delete_sql)
                #             r = local_db.execute(delete_sql)
                #             print(r)
                #             break
                    

            if is_break:
                print("break all")
                break
            time.sleep(3)
    print(f'data check cos:{time.time() - time_stats_s:.4f}s')
    print("data supplementation completed")
    mw.execShell('rm -rf  '+tmp_dir)
    return 'ok'

############### --- 重要 同步---- ###########

def asyncTmpfile():
    path = '/tmp/mysql_community_async_status.txt'
    return path


def writeDbSyncStatus(data):
    path = asyncTmpfile()
    mw.writeFile(path, json.dumps(data))
    # 同步写入百分比文件, 供前端进度对话框轮询
    try:
        p = int(data.get('progress', 0))
    except (ValueError, TypeError):
        p = 0
    mw.writeFile(getFullSyncProgressFile(), str(p))


def launchFullSyncWorker(db, sign=''):
    # 启动后台全量同步: 输出重定向到日志, 结束写标记
    start = int(time.time())
    log_file = getFullSyncLogFile()
    head = 'Starting full sync!\n'
    head += '=' * 60 + '\n'
    head += '|--sync database: ' + db + '\n'
    head += '|--sign: ' + sign + '\n'
    head += '|--start: ' + time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(start)) + '\n'
    mw.writeFile(log_file, head)
    mw.writeFile(getFullSyncMetaFile(),
                 json.dumps({'start': start, 'db': db, 'sign': sign}))
    mw.writeFile(getFullSyncProgressFile(), '0')
    writeDbSyncStatus({'code': 0, 'msg': '同步数据中!', 'progress': 0})

    payload = json.dumps({'db': db, 'sign': sign}, separators=(',', ':'))
    cmd = 'cd %s && . bin/activate && python3 -u plugins/mysql-community/index.py do_full_sync %s; echo "__MW_FULL_SYNC_DONE__$?"' % (
        mw.getPanelDir(), mw.quote(payload))
    log_fd = open(log_file, 'ab')
    try:
        subprocess.Popen(['/bin/bash', '-c', cmd], cwd=mw.getPanelDir(),
                         stdout=log_fd, stderr=subprocess.STDOUT,
                         start_new_session=True)
    except Exception as e:
        log_fd.close()
        return mw.returnJson(False, '启动同步任务失败: ' + str(e))
    log_fd.close()
    return mw.returnJson(True, 'ok', {'start': start})


def getFullSyncProgress():
    # 返回同步进度/日志/状态, 供前端进度对话框轮询
    log_file = getFullSyncLogFile()
    content = mw.readFile(log_file)
    if content is None:
        content = ''

    state = 'running'
    exit_code = -1
    mark = '__MW_FULL_SYNC_DONE__'
    pos = content.rfind(mark)
    if pos >= 0:
        tail = content[pos + len(mark):]
        content = content[:pos]
        try:
            exit_code = int(tail.strip().split('\n')[0])
        except ValueError:
            exit_code = 1
        state = 'done' if exit_code == 0 else 'failed'

    db = ''
    sign = ''
    start = 0
    meta = mw.readFile(getFullSyncMetaFile())
    if meta:
        try:
            m = json.loads(meta)
            db = str(m.get('db', ''))
            sign = str(m.get('sign', ''))
            start = int(m.get('start', 0))
        except (ValueError, TypeError):
            pass

    percent = 0
    try:
        pv = mw.readFile(getFullSyncProgressFile())
        if pv and str(pv).strip().isdigit():
            percent = int(str(pv).strip())
    except (ValueError, TypeError):
        pass

    msg = ''
    code = 0
    done_size = 0
    status_file = asyncTmpfile()
    if os.path.exists(status_file):
        try:
            tmp = json.loads(mw.readFile(status_file))
            code = tmp.get('code', 0)
            msg = tmp.get('msg', '')
            if code == 1:
                dump = '/tmp/dump.sql'
                if os.path.exists(dump):
                    done_size = os.path.getsize(dump)
        except (ValueError, TypeError):
            pass

    if state == 'done':
        percent = 100
    elapsed = max(1, int(time.time()) - start) if start else 1
    speed = done_size / elapsed if state == 'running' else 0
    percent = max(0, min(100, percent))

    return mw.returnJson(True, 'ok', {
        'state': state,
        'log': content,
        'percent': percent,
        'msg': msg,
        'code': code,
        'db': db,
        'sign': sign,
        'done_size': done_size,
        'speed': speed,
    })


def execFullSync():
    # 前端"执行手动命令"入口: 与"开始同步"同流程, 后台运行 do_full_sync
    args = mw.getPluginArgs()
    data = mw.checkPluginArgs(args, ['db', 'sign'])
    if not data[0]:
        return data[1]
    db = args['db']
    sign = args.get('sign', '')
    return launchFullSyncWorker(db, sign)


def fullSyncCmd():
    time_all_s = time.time()
    args = mw.getPluginArgs()
    data = mw.checkPluginArgs(args, ['db', 'sign'])
    if not data[0]:
        return data[1]

    db = args['db']
    sign = args['sign']

    cmd = 'cd '+mw.getServerDir()+'/mdserver-web && . bin/activate && python3 plugins/mysql-community/index.py do_full_sync  {"db":"'+db+'","sign":"'+sign+'"}'
    return mw.returnJson(True,'ok',cmd)

def doFullSync(version=''):
    mode_file = getSyncModeFile()
    if not os.path.exists(mode_file):
        return mw.returnJson(False, '需要先设置同步配置')

    mode = mw.readFile(mode_file)
    if mode == 'ssh':
        return doFullSyncSSH(version)
    if mode == 'sync-user':
        return doFullSyncUser(version)

def isSimpleSyncCmd(sql):
    new_sql = sql.lower()
    if new_sql.find('master_auto_position') > 0:
        return False
    return True

def getChannelNameForCmd(cmd):
    cmd = cmd.lower()
    cmd_arr = cmd.split('channel')
    if len(cmd_arr) == 2:
        cmd_channel_info = cmd_arr[1]
        channel_name = cmd_channel_info.strip()
        channel_name = channel_name.strip(';')
        channel_name = channel_name.strip("'")
        return channel_name
    return ''

def doFullSyncUserImportContentForChannel(file, channel_name):
    # print(file, channel_name)
    content = mw.readFile(file)

    slave_name = getSlaveName()
    slave_name = slave_name.upper()

    content = content.replace('STOP '+slave_name+';', "STOP {} for channel '{}';".format(slave_name,channel_name))
    content = content.replace('START '+slave_name+';', "START {} for channel '{}';".format(slave_name,channel_name))

    find_head = "CHANGE MASTER TO "
    find_re = find_head+"(.*?);"
    find_r = re.search(find_re, content, re.I|re.M)
    if find_r:
        find_rg = find_r.groups()
        if len(find_rg)>0:
            find_str = find_head+find_rg[0]
            if find_str.lower().find('channel')==-1:
                content = content.replace(find_str+';', find_str+" for channel '{}';".format(channel_name))

    mw.writeFile(file,content)
    return True

def doFullSyncUser(version=''):
    which_pv = mw.execShell('which pv')
    is_exist_pv = False
    pv_path = which_pv[0].strip()
    if os.path.exists(pv_path):
        is_exist_pv = True

    time_all_s = time.time()

    args = mw.getPluginArgs()
    data = mw.checkPluginArgs(args, ['db', 'sign'])
    if not data[0]:
        return data[1]

    sync_db = args['db']
    sync_db_import = args['db']

    if sync_db.lower() == 'all':
        sync_db_import = ''
        dbs = findBinlogSlaveDoDb()
        dbs_str = ''
        for x in dbs:
            dbs_str += ' ' + x
        sync_db = "--databases " + dbs_str.strip()

    sync_sign = args['sign']

    db = pMysqlDb()

    conn = pSqliteDb('slave_sync_user')
    if sync_sign != '':
        data = conn.field('ip,port,user,pass,mode,cmd').where(
            'ip=?', (sync_sign,)).find()
    else:
        data = conn.field('ip,port,user,pass,mode,cmd').find()

    user = data['user']
    apass = data['pass']
    port = data['port']
    ip = data['ip']
    cmd = data['cmd']

    channel_name = getChannelNameForCmd(cmd)
    sync_mdb = getSyncMysqlDB(sync_db,sync_sign)

    bak_file = '/tmp/tmp.sql'
    if os.path.exists(bak_file):
        mw.deleteFile(bak_file)

    writeDbSyncStatus({'code': 0, 'msg': '开始同步...', 'progress': 0})
    dmp_option = ''
    mode = recognizeDbMode()
    if mode == 'gtid':
        dmp_option = ' --set-gtid-purged=off '

    time.sleep(1)
    writeDbSyncStatus({'code': 1, 'msg': '正在停止从库...', 'progress': 15})

    mdb8 = getMdb8Ver()
    slave_name = getSlaveNameByVer(version)
    # 8.x 起 STOP SLAVE 的 user/password 参数已移除, 凭据由 CHANGE REPLICATION SOURCE TO 保存
    db.query("stop " + slave_name)
        
    time.sleep(1)
    writeDbSyncStatus({'code': 2, 'msg': '远程导出数据...', 'progress': 20})

    find_run_dump = mw.execShell('ps -ef | grep mysqldump | grep -v grep')
    if find_run_dump[0] != "":
        print("正在远程导出数据中,别着急...")
        writeDbSyncStatus({'code': 3.1, 'msg': '正在远程导出数据中,别着急...', 'progress': 19})
        return False

    time_s = time.time()
    if not os.path.exists(bak_file):
        dmp_option += ' '
        if isSimpleSyncCmd(cmd):
            if mw.inArray(mdb8,version):
                # --compression-algorithms
                dmp_option += " --source-data=1 --apply-replica-statements --include-source-host-port "
            else:
                dmp_option += " --master-data=1 --apply-slave-statements --include-master-host-port --compress "
            

        if sync_db_import == '':
            sync_db_arg = '--databases ' + ' '.join([mw.quote(x) for x in dbs])
        else:
            sync_db_arg = mw.quote(sync_db)

        dump_sql_data = getServerDir() + "/bin/mysqldump --single-transaction --default-character-set=utf8mb4  -q " + dmp_option + " -h" + \
            mw.quote(ip) + " -P" + mw.quote(port) + " -u" + mw.quote(user) + ' -p' + mw.quote(apass) + ' --ssl-mode=DISABLED ' + sync_db_arg + " > " + mw.quote(bak_file)
        print(dump_sql_data)
        time_s = time.time()
        r = mw.execShell(dump_sql_data)
        print(r)
    time_e = time.time()
    export_cos = time_e - time_s
    print("export cos:", export_cos)

    writeDbSyncStatus({'code': 3, 'msg': '导出耗时:'+str(int(export_cos))+'秒,正在到本地导入数据中...', 'progress': 40})

    find_run_import = mw.execShell('ps -ef | grep mysql| grep '+ mw.quote(bak_file) +' | grep -v grep')
    if find_run_import[0] != "":
        print("正在导入数据中,别着急...")
        writeDbSyncStatus({'code': 4.1, 'msg': '正在导入数据中,别着急...', 'progress': 39})
        return False


    time_s = time.time()
    if os.path.exists(bak_file):

        # 重置 
        reset_err = executeResetMaster(db)
        if reset_err:
            print('重置master失败: ' + reset_err)
        if channel_name != '':
            doFullSyncUserImportContentForChannel(bak_file, channel_name)

        pwd = pSqliteDb('config').where('id=?', (1,)).getField('mysql_root')
        sock = getSocketFile()
        sync_db_import_arg = mw.quote(sync_db_import) if sync_db_import != '' else ''

        if is_exist_pv:
            my_import_cmd = getServerDir() + '/bin/mysql -S ' + sock + ' -uroot -p' + mw.quote(pwd) + ' ' + sync_db_import_arg
            my_import_cmd = "pv -t -p " + mw.quote(bak_file) + '|' + my_import_cmd
            print(my_import_cmd)
            os.system(my_import_cmd)
        else:
            my_import_cmd = getServerDir() + '/bin/mysql -S ' + sock + ' -uroot -p' + mw.quote(pwd) + ' ' + sync_db_import_arg + ' < ' + mw.quote(bak_file)
            print(my_import_cmd)
            mw.execShell(my_import_cmd)

        my_import_cmd = getServerDir() + '/bin/mysql -S ' + sock + ' -uroot -p' + mw.quote(pwd) + \
            ' ' + sync_db_import_arg + ' < ' + mw.quote(bak_file)
        mw.execShell(my_import_cmd)

    db.query("start " + slave_name)
    if channel_name != '':
        # 多通道用 FOR CHANNEL 启动(MySQL 不支持 START ALL SLAVES)
        db.query("start " + slave_name + " for channel " + mw.sqlValue(channel_name))
    time_all_e = time.time()
    cos = time_all_e - time_all_s
    writeDbSyncStatus({'code': 6, 'msg': '总耗时:'+str(int(cos))+'秒,从库重启完成...', 'progress': 100})

    if os.path.exists(bak_file):
        mw.deleteFile(bak_file)

    return True


def doFullSyncSSH(version=''):

    args = mw.getPluginArgs()
    data = mw.checkPluginArgs(args, ['db', 'sign'])
    if not data[0]:
        return data[1]

    sync_db = args['db']
    sync_sign = args['sign']

    db = pMysqlDb()

    id_rsa_conn = pSqliteDb('slave_id_rsa')
    if sync_sign != '':
        data = id_rsa_conn.field('ip,port,db_user,id_rsa').where(
            'ip=?', (sync_sign,)).find()
    else:
        data = id_rsa_conn.field('ip,port,db_user,id_rsa').find()

    SSH_PRIVATE_KEY = "/tmp/mysql_sync_id_rsa.txt"
    id_rsa = data['id_rsa'].replace('\\n', '\n')
    mw.writeFile(SSH_PRIVATE_KEY, id_rsa)

    ip = data["ip"]
    master_port = data['port']
    db_user = data['db_user']
    print("master ip:", ip)

    writeDbSyncStatus({'code': 0, 'msg': '开始同步...', 'progress': 0})

    import paramiko
    paramiko.util.log_to_file('paramiko.log')
    ssh = paramiko.SSHClient()

    print(SSH_PRIVATE_KEY)
    if not os.path.exists(SSH_PRIVATE_KEY):
        writeDbSyncStatus({'code': 0, 'msg': '需要配置SSH......', 'progress': 0})
        return 'fail'

    try:
        # ssh.load_system_host_keys()
        mw.execShell("chmod 600 " + SSH_PRIVATE_KEY)
        key = paramiko.RSAKey.from_private_key_file(SSH_PRIVATE_KEY)
        ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        print(ip, master_port)

        # pkey=key
        # key_filename=SSH_PRIVATE_KEY
        ssh.connect(hostname=ip, port=int(master_port),
                    username='root', pkey=key)
    except Exception as e:
        print(str(e))
        writeDbSyncStatus(
            {'code': 0, 'msg': 'SSH配置错误:' + str(e), 'progress': 0})
        return 'fail'

    writeDbSyncStatus({'code': 0, 'msg': '登录Master成功...', 'progress': 5})

    dbname = args['db']
    cmd = "cd /www/server/mdserver-web && . bin/activate && python3 " + \
        getSPluginDir() + "/index.py dump_mysql_data {\"db\":" + mw.quote(dbname) + "}"
    print(cmd)
    stdin, stdout, stderr = ssh.exec_command(cmd)
    result = stdout.read()
    result = result.decode('utf-8')
    if result.strip() == 'ok':
        writeDbSyncStatus({'code': 1, 'msg': '主服务器备份完成...', 'progress': 30})
    else:
        writeDbSyncStatus(
            {'code': 1, 'msg': '主服务器备份失败...:' + str(result), 'progress': 100})
        return 'fail'

    print("同步文件", "start")
    # cmd = 'scp -P' + str(master_port) + ' -i ' + SSH_PRIVATE_KEY + \
    #     ' root@' + ip + ':/tmp/dump.sql.gz /tmp'
    t = ssh.get_transport()
    sftp = paramiko.SFTPClient.from_transport(t)
    copy_status = sftp.get("/tmp/dump.sql.gz", "/tmp/dump.sql.gz")
    print("同步信息:", copy_status)
    print("同步文件", "end")
    if copy_status == None:
        writeDbSyncStatus({'code': 2, 'msg': '数据同步本地完成...', 'progress': 40})

    cmd = 'cd /www/server/mdserver-web && . bin/activate && python3 ' + \
        getSPluginDir() + \
        '/index.py get_master_rep_slave_user_cmd {"username":' + \
        mw.quote(db_user) + ',"db":""}'
    stdin, stdout, stderr = ssh.exec_command(cmd)
    result = stdout.read()
    result = result.decode('utf-8')
    cmd_data = json.loads(result)

    db.query('stop ' + getSlaveNameByVer(version))
    writeDbSyncStatus({'code': 3, 'msg': '停止从库完成...', 'progress': 45})

    cmd = cmd_data['data']['cmd']
    # 保证同步IP一致
    if cmd.find('SOURCE_HOST') > -1:
        cmd = re.sub(r"SOURCE_HOST='(.*?)'",
                     "SOURCE_HOST='" + ip + "'", cmd, 1)

    if cmd.find('MASTER_HOST') > -1:
        cmd = re.sub(r"MASTER_HOST='(.*?)'",
                     "MASTER_HOST='" + ip + "'", cmd, 1)

    db.query(cmd)
    uinfo = cmd_data['data']['info']
    ps = uinfo['username'] + "|" + uinfo['password']
    id_rsa_conn.where('ip=?', (ip,)).setField('ps', ps)
    writeDbSyncStatus({'code': 4, 'msg': '刷新从库同步信息完成...', 'progress': 50})

    pwd = pSqliteDb('config').where('id=?', (1,)).getField('mysql_root')
    root_dir = getServerDir()
    msock = root_dir + "/mysql.sock"
    mw.execShell("cd /tmp && gzip -d dump.sql.gz")
    cmd = root_dir + "/bin/mysql -S " + msock + \
        " -uroot -p" + mw.quote(pwd) + " < /tmp/dump.sql"

    print(cmd)
    import_data = mw.execShell(cmd)
    if import_data[0] == '':
        print(import_data[1])
        writeDbSyncStatus({'code': 5, 'msg': '导入数据完成...', 'progress': 90})
    else:
        print(import_data[0])
        writeDbSyncStatus({'code': 5, 'msg': '导入数据失败...', 'progress': 100})
        return 'fail'

    # "start slave user='{}' password='{}';".format(uinfo['username'], uinfo['password'])

    db.query("start " + getSlaveNameByVer(version))
    writeDbSyncStatus({'code': 6, 'msg': '从库重启完成...', 'progress': 100})

    mw.deleteFile(SSH_PRIVATE_KEY)
    os.system("rm -rf /tmp/dump.sql")
    return True


def fullSync(version=''):
    args = mw.getPluginArgs()
    data = mw.checkPluginArgs(args, ['db', 'begin'])
    if not data[0]:
        return data[1]

    status_file = asyncTmpfile()
    if args['begin'] == '1':
        return launchFullSyncWorker(args['db'], sign)

    if os.path.exists(status_file):
        c = mw.readFile(status_file)
        tmp = json.loads(c)
        if tmp['code'] == 1:
            sys_dump_sql = "/tmp/dump.sql"
            if os.path.exists(sys_dump_sql):
                dump_size = os.path.getsize(sys_dump_sql)
                tmp['msg'] = tmp['msg'] + ":" + "同步文件:" + mw.toSize(dump_size)
            c = json.dumps(tmp)

        # if tmp['code'] == 6:
        #     os.remove(status_file)
        return c

    return json.dumps({'code': 0, 'msg': '点击开始,开始同步!', 'progress': 0})


def installPreInspection(version):
    return 'ok'


def uninstallPreInspection(version):
    data_dir = getDataDir()
    if not os.path.exists(data_dir):
        return 'ok'
    stop(version)

    # if mw.isDebugMode():
    #     return 'ok'

    from utils.plugin import plugin as MwPlugin
    MwPlugin.instance().removeIndex(getPluginName(), version)
    
    return "请手动删除MySQL-COMMUNITY[{}]<br/> rm -rf {}".format(version, getServerDir())

if __name__ == "__main__":
    func = sys.argv[1]
    version = '5.6'
    version_pl = getServerDir() + "/version.pl"
    if os.path.exists(version_pl):
        version = mw.readFile(version_pl).strip()

    if func == 'status':
        print(status(version))
    elif func == 'start':
        print(start(version))
    elif func == 'stop':
        print(stop(version))
    elif func == 'restart':
        print(restart(version))
    elif func == 'reload':
        print(reload(version))
    elif func == 'initd_status':
        print(initdStatus())
    elif func == 'initd_install':
        print(initdInstall())
    elif func == 'initd_uninstall':
        print(initdUinstall())
    elif func == 'install_pre_inspection':
        print(installPreInspection(version))
    elif func == 'uninstall_pre_inspection':
        print(uninstallPreInspection(version))
    elif func == 'run_info':
        print(runInfo(version))
    elif func == 'db_status':
        print(myDbStatus(version))
    elif func == 'set_db_status':
        print(setDbStatus(version))
    elif func == 'conf':
        print(getConf())
    elif func == 'bin_log':
        print(binLog(version))
    elif func == 'binlog_list':
        print(binLogList())
    elif func == 'clean_bin_log':
        print(cleanBinLog())
    elif func == 'error_log':
        print(getErrorLog())
    elif func == 'show_log':
        print(getShowLogFile())
    elif func == 'my_db_pos':
        print(getMyDbPos())
    elif func == 'set_db_pos':
        print(setMyDbPos(version))
    elif func == 'my_port':
        print(getMyPort())
    elif func == 'set_my_port':
        print(setMyPort())
    elif func == 'init_pwd':
        print(initMysqlPwd())
    elif func == 'root_pwd':
        print(rootPwd())
    elif func == 'get_db_list':
        print(getDbList())
    elif func == 'get_table_list':
        print(getTableList())
    elif func == 'set_db_backup':
        print(setDbBackup())
    elif func == 'import_db_backup':
        print(importDbBackup())
    elif func == 'import_db_backup_progress':
        print(importDbBackupProgress())
    elif func == 'import_db_backup_progress_bar':
        print(importDbBackupProgressBar())
    elif func == 'get_db_backup_progress':
        print(getDbBackupProgress())
    elif func == 'set_db_import':
        print(setDbImport())
    elif func == 'get_db_import_progress':
        print(getDbImportProgress())
    elif func == 'import_db_backup_cmd':
        print(importDbBackupCmd())
    elif func == 'import_db_external':
        print(importDbExternal())
    elif func == 'import_db_external_progress':
        print(importDbExternalProgress())
    elif func == 'import_db_external_progress_bar':
        print(importDbExternalProgressBar())
    elif func == 'delete_db_backup':
        print(deleteDbBackup())
    elif func == 'get_db_backup_list':
        print(getDbBackupList())
    elif func == 'get_db_backup_import_list':
        print(getDbBackupImportList())
    elif func == 'add_db':
        print(addDb())
    elif func == 'del_db':
        print(delDb())
    elif func == 'sync_get_databases':
        print(syncGetDatabases())
    elif func == 'sync_to_databases':
        print(syncToDatabases())
    elif func == 'set_root_pwd':
        print(setRootPwd(version))
    elif func == 'set_user_pwd':
        print(setUserPwd(version))
    elif func == 'get_db_access':
        print(getDbAccess())
    elif func == 'set_db_access':
        print(setDbAccess())
    elif func == 'fix_db_access':
        print(fixDbAccess(version))
    elif func == 'fix_db_access2':
        print(fixDbAccess2(version))
    elif func == 'set_db_rw':
        print(setDbRw(version))
    elif func == 'set_db_ps':
        print(setDbPs())
    elif func == 'get_db_info':
        print(getDbInfo())
    elif func == 'repair_table':
        print(repairTable())
    elif func == 'opt_table':
        print(optTable())
    elif func == 'alter_table':
        print(alterTable())
    elif func == 'get_total_statistics':
        print(getTotalStatistics())
    elif func == 'get_dbrun_mode':
        print(getDbrunMode(version))
    elif func == 'set_dbrun_mode':
        print(setDbrunMode(version))
    elif func == 'reset_master':
        print(resetMaster(version))
    elif func == 'get_masterdb_list':
        print(getMasterDbList(version))
    elif func == 'get_master_status':
        print(getMasterStatus(version))
    elif func == 'set_master_status':
        print(setMasterStatus(version))
    elif func == 'set_db_master':
        print(setDbMaster(version))
    elif func == 'set_db_slave':
        print(setDbSlave(version))
    elif func == 'set_dbmaster_access':
        print(setDbMasterAccess())
    elif func == 'get_master_rep_slave_list':
        print(getMasterRepSlaveList(version))
    elif func == 'add_master_rep_slave_user':
        print(addMasterRepSlaveUser(version))
    elif func == 'del_master_rep_slave_user':
        print(delMasterRepSlaveUser(version))
    elif func == 'update_master_rep_slave_user':
        print(updateMasterRepSlaveUser(version))
    elif func == 'get_master_rep_slave_user_cmd':
        print(getMasterRepSlaveUserCmd(version))
    elif func == 'get_slave_list':
        print(getSlaveList(version))
    elif func == 'try_slave_sync_bugfix':
        print(trySlaveSyncBugfix(version))
    elif func == 'get_slave_sync_cmd':
        print(getSlaveSyncCmd(version))
    elif func == 'get_slave_ssh_list':
        print(getSlaveSSHList(version))
    elif func == 'get_slave_ssh_by_ip':
        print(getSlaveSSHByIp(version))
    elif func == 'add_slave_ssh':
        print(addSlaveSSH(version))
    elif func == 'del_slave_ssh':
        print(delSlaveSSH(version))
    elif func == 'update_slave_ssh':
        print(updateSlaveSSH(version))
    elif func == 'get_slave_sync_user_list':
        print(getSlaveSyncUserList(version))
    elif func == 'get_slave_sync_user_by_ip':
        print(getSlaveSyncUserByIp(version))
    elif func == 'add_slave_sync_user':
        print(addSlaveSyncUser(version))
    elif func == 'del_slave_sync_user':
        print(delSlaveSyncUser(version))
    elif func == 'get_slave_sync_mode':
        print(getSlaveSyncMode(version))
    elif func == 'set_slave_sync_mode':
        print(setSlaveSyncMode(version))
    elif func == 'init_slave_status':
        print(initSlaveStatus(version))
    elif func == 'set_slave_status':
        print(setSlaveStatus(version))
    elif func == 'delete_slave':
        print(deleteSlave(version))
    elif func == 'full_sync':
        print(fullSync(version))
    elif func == 'do_full_sync':
        print(doFullSync(version))
    elif func == 'full_sync_cmd':
        print(fullSyncCmd())
    elif func == 'get_full_sync_progress':
        print(getFullSyncProgress())
    elif func == 'exec_full_sync':
        print(execFullSync())
    elif func == 'dump_mysql_data':
        print(dumpMysqlData(version))
    elif func == 'sync_database_repair':
        print(syncDatabaseRepair())
    elif func == 'sync_database_repair_log':
        print(syncDatabaseRepairLog())
    else:
        print('error')
