# coding: utf-8
#-----------------------------
# 网站备份工具
#-----------------------------

import sys
import os
import time
import re
import subprocess
import tempfile

if sys.platform != 'darwin':
    os.chdir('/www/server/mdserver-web')

web_dir = os.getcwd() + "/web"
if os.path.exists(web_dir):
    sys.path.append(web_dir)
    os.chdir(web_dir)

import core.mw as mw
import core.db as db

'''
DEBUG:
python3 /www/server/mdserver-web/plugins/mysql-community/scripts/backup.py  database admin 3
'''
class backupTools:

    def getDbBackupList(self,dbname=''):
        bkDir = mw.getFatherDir() + '/backup/database/mysql-community'
        if not os.path.isdir(bkDir):
            return []
        blist = os.listdir(bkDir)
        r = []

        bname = 'db_' + dbname + '_' + time.strftime('%Y', time.localtime())
        blen = len(bname)
        for x in blist:
            fbstr = x[0:blen]
            if fbstr == bname:
                r.append(x)
        # 文件名按时间戳命名,排序后即为时间顺序(旧->新)
        r.sort()
        return r

    def getConf(self, mtype='mysql'):
        path = mw.getServerDir() + '/' + mtype + '/etc/my.cnf'
        return path

    def makeTmpMyConf(self):
        conf_file = mw.getServerDir() + '/mysql-community/etc/my.cnf'
        content = mw.readFile(conf_file)
        with tempfile.NamedTemporaryFile(mode='w+', suffix='.cnf', delete=False) as f:
            f.write(content)
            # 确保内容写入磁盘
            f.flush()
            f.seek(0)
            return f.name

    # 数据库密码处理
    def mypass(self, root, conf_file):
        subprocess.run(["sed", "-i", "_bak", "/user=root/d", conf_file],
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        subprocess.run(["sed", "-i", "_bak", "/password=/d", conf_file],
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE)

        conf_file_bak = conf_file+'_bak'
        if os.path.exists(conf_file_bak):
            os.unlink(conf_file_bak)


        mycnf = mw.readFile(conf_file)
        src_dump = "[mysqldump]\n"
        sub_dump = src_dump + "user=root\npassword=\"{}\"\n".format(root)
        if not mycnf:
            return False
        mycnf = mycnf.replace(src_dump, sub_dump)
        if len(mycnf) > 100:
            mw.writeFile(conf_file, mycnf)
        return True

    def recognizeDbMode(self, mtype='mysql'):
        conf = self.getConf(mtype)
        # print(conf)
        con = mw.readFile(conf)
        rep = r"!include %s/(.*)?\.cnf" % (mw.getServerDir() +'/'+ mtype +"/etc/mode",)
        mode = 'none'
        try:
            data = re.findall(rep, con, re.M)
            mode = data[0]
        except Exception as e:
            pass
        return mode

    def backupDatabase(self, params, count):
        params_args = params.split("@")
        name = params_args[0]
        table_name = ''
        if len(params_args) > 1:
            table_name = params_args[1]

        backup_name = name
        if table_name != '':
            backup_name = name+'@'+table_name

        db_path = mw.getServerDir() + '/mysql-community'
        db_name = 'mysql'
        find_name = mw.M('databases').dbPos(db_path, 'mysql').where(
            'name=?', (name,)).getField('name')
        startTime = time.time()
        if not find_name:
            endDate = time.strftime('%Y/%m/%d %X', time.localtime())
            log = "数据库[" + name + "]不存在!"
            print("★[" + endDate + "] " + log)
            print("----------------------------------------------------------------------------")
            return

        backup_path = mw.getFatherDir() + '/backup/database/mysql-community'
        if not os.path.exists(backup_path):
            mw.execShell("mkdir -p " + backup_path)

        filename = backup_path + "/db_" + backup_name + "_" + \
            time.strftime('%Y%m%d_%H%M%S', time.localtime()) + ".sql.gz"

        mysql_root = mw.M('config').dbPos(db_path, db_name).where("id=?", (1,)).getField('mysql_root')

        my_cnf = self.makeTmpMyConf()
        self.mypass(mysql_root, my_cnf)

        option = ' --set-gtid-purged=off '
        cmd = db_path + "/bin/mysqldump --defaults-file=" + my_cnf + " " + option + "  --single-transaction -q --default-character-set=utf8mb4 " + mw.quote(name) + " | gzip > " + mw.quote(filename)
        if table_name != '':
            cmd = db_path + "/bin/mysqldump --defaults-file=" + my_cnf + " " + option + "  --single-transaction -q --default-character-set=utf8mb4 " + mw.quote(name) + " " + mw.quote(table_name) + " | gzip > " + mw.quote(filename)
        
        # print(cmd)
        os.system(cmd)
        # mw.execShell(cmd)

        # 删除临时配置文件
        if os.path.exists(my_cnf):
            os.unlink(my_cnf)

        if not os.path.exists(filename):
            endDate = time.strftime('%Y/%m/%d %X', time.localtime())
            log = "数据库[" + name + "]备份失败!"
            print("★[" + endDate + "] " + log)
            print("----------------------------------------------------------------------------")
            return


        endDate = time.strftime('%Y/%m/%d %X', time.localtime())
        outTime = time.time() - startTime
        
        log = "数据库[" + backup_name + "]备份成功,用时[" + str(round(outTime, 2)) + "]秒"
        mw.writeLog('计划任务', log)
        print("★[" + endDate + "] " + log)
        print("|---保留最新的[" + count + "]份备份")
        print("|---文件名:" + filename)

        backups = self.getDbBackupList(backup_name)
        # 清理多余备份
        num = len(backups) - int(count)
        if num > 0:
            for backup in backups:
                try:
                    os.remove(backup_path + "/" + backup)
                except OSError:
                    pass
                num -= 1
                print("|---已清理过期文件：" + backup)
                if num < 1:
                    break


    def backupDatabaseAll(self, save):
        db_path = mw.getServerDir() + '/mysql-community'
        db_name = 'mysql'
        databases = mw.M('databases').dbPos(db_path, db_name).field('name').select()
        for database in databases:
            self.backupDatabase(database['name'], save)


if __name__ == "__main__":
    backup = backupTools()
    type = sys.argv[1]
    if type == 'database':
        if sys.argv[2].startswith('ALL@'):
            backup.backupDatabaseAll(sys.argv[3])
        else:
            backup.backupDatabase(sys.argv[2], sys.argv[3])
