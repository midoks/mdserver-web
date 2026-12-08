# coding: utf-8

# ---------------------------------------------------------------------------------
# MW-Linux面板
# ---------------------------------------------------------------------------------
# copyright (c) 2018-∞(https://github.com/midoks/mdserver-web) All rights reserved.
# ---------------------------------------------------------------------------------
# Author: midoks <midoks@163.com>
# ---------------------------------------------------------------------------------

# ---------------------------------------------------------------------------------
# sqlite3操作
# ---------------------------------------------------------------------------------

import os
import sys
import sqlite3
import threading

import core.mw as mw

def getPanelDir():
    return mw.getPanelDir()

def getTracebackInfo():
    return mw.getTracebackInfo()

# 线程级连接池: 同一线程内复用连接, 避免每次查询都重新打开数据库
_CONN_POOL = threading.local()
_CONN_POOL_MAX = 8

# 表字段缓存: 避免每次 SELECT * 都执行 PRAGMA table_info
_FIELD_CACHE = {}

# 并发上限: 同一时刻执行 SQL 的线程数
# 与 plugin.py 的 _PLUGIN_STATUS_SEM 同一思路, 用信号量限制并发,
# 避免请求线程 + 后台任务线程同时争抢 sqlite 锁, 造成整体排队变慢
_DB_MAX_CONCURRENCY = 4
_DB_SEM = threading.Semaphore(_DB_MAX_CONCURRENCY)

def _getConnPool():
    pool = getattr(_CONN_POOL, 'conns', None)
    if pool is None:
        pool = {}
        _CONN_POOL.conns = pool
    return pool

def _clearFieldCache():
    _FIELD_CACHE.clear()

class Sql():
    #------------------------------
    # 数据库操作类 For sqlite3
    #------------------------------
    __DB_FILE = None            # 数据库文件
    __DB_CONN = None            # 数据库连接对象
    __DB_TABLE = ""             # 被操作的表名称
    __OPT_WHERE = ""            # where条件
    __OPT_LIMIT = ""            # limit条件
    __OPT_GROUP = ""            # group条件
    __OPT_ORDER = ""            # order条件
    __OPT_FIELD = "*"           # field条件
    __OPT_PARAM = ()            # where值

    __debug = False
    __POOLED = False            # 当前连接是否来自连接池

    # 并发配置
    CONN_TIMEOUT = 30.0         # 写锁等待时间(秒), 避免高并发下直接抛 database is locked
    BUSY_TIMEOUT = 30000        # PRAGMA busy_timeout(毫秒)

    def __init__(self):
        self.__DB_FILE = mw.getPanelDir()+'/data/panel.db'
        # self.__DB_FILE = mw.getPanelDataDir()+'/panel.db'

    def __getConn(self):
        if self.__DB_CONN is not None:
            if not self.__POOLED:
                return
            # 池化连接可能已被关闭/回收, 校验后失效则重新获取
            if _getConnPool().get(self.__DB_FILE) is self.__DB_CONN:
                return
            self.__DB_CONN = None
            self.__POOLED = False
        try:
            pool = _getConnPool()
            conn = pool.get(self.__DB_FILE)
            if conn is None:
                conn = self.__createConn()
                if len(pool) >= _CONN_POOL_MAX:
                    # 超出上限时淘汰最早建立的连接
                    old_file = next(iter(pool))
                    old_conn = pool.pop(old_file)
                    try:
                        old_conn.close()
                    except Exception:
                        pass
                pool[self.__DB_FILE] = conn
            else:
                # 清理上一次使用遗留的未提交事务, 避免占用写锁
                try:
                    if conn.in_transaction:
                        conn.rollback()
                except Exception:
                    pass
            self.__DB_CONN = conn
            self.__POOLED = True
        except Exception as ex:
            print(getTracebackInfo())
            raise

    def __createConn(self):
        conn = sqlite3.connect(self.__DB_FILE, timeout=self.CONN_TIMEOUT,
                               cached_statements=256)
        conn.text_factory = str
        # 初始化 PRAGMA 也要抢写锁(尤其 journal_mode=WAL), 同样纳入并发限制
        _DB_SEM.acquire()
        try:
            # 写锁被占用时等待, 而不是立即失败
            conn.execute("PRAGMA busy_timeout = %d" % self.BUSY_TIMEOUT)
            # WAL: 读写不互斥, 支持多进程/多线程并发读, 写入串行化
            journal_mode = 'delete'
            try:
                row = conn.execute("PRAGMA journal_mode = WAL").fetchone()
                if row:
                    journal_mode = str(row[0]).lower()
            except sqlite3.Error:
                pass
            # WAL 模式下 NORMAL 在保证一致性的同时减少刷盘次数
            if journal_mode == 'wal':
                conn.execute("PRAGMA synchronous = NORMAL")
        finally:
            _DB_SEM.release()
        return conn

    def __del__(self):
        # 池化连接由连接池持有, 不随对象销毁关闭
        try:
            if self.__DB_CONN is not None and not self.__POOLED:
                self.close()
        except Exception:
            pass

    def __detachConn(self):
        # 将连接从连接池摘除, 供需要修改连接状态(text_factory)的场景独占使用
        if self.__DB_CONN is not None and self.__POOLED:
            pool = _getConnPool()
            if pool.get(self.__DB_FILE) is self.__DB_CONN:
                del pool[self.__DB_FILE]
            self.__POOLED = False

    def changeTextFactoryToBytes(self):
        self.__getConn()
        self.__detachConn()
        self.__DB_CONN.text_factory = bytes
        return True

    def debug(self, debug=False):
        self.__debug = debug
        return self

    def autoTextFactory(self):
        self.__getConn()
        self.__detachConn()
        if sys.version_info[0] == 3:
            self.__DB_CONN.text_factory = lambda x: str(x, encoding="utf-8", errors='ignore')
        else:
            self.__DB_CONN.text_factory = lambda x: unicode(x, "utf-8", "ignore")

    def dbfile(self, name):
        db_file = getPanelDir()+'/data/' + name + '.db'
        if db_file != self.__DB_FILE:
            self.close()
            self.__DB_FILE = db_file
        return self

    def dbPos(self, path, name, suffix_name = 'db'):
        db_file = path + '/' + name + '.' + suffix_name
        if db_file != self.__DB_FILE:
            self.close()
            self.__DB_FILE = db_file
        return self

    def table(self, table):
        # 设置表名
        self.__DB_TABLE = table
        return self

    def where(self, where, param=()):
        # WHERE条件
        if where:
            self.__OPT_WHERE = " WHERE " + where
            self.__OPT_PARAM = param
        return self

    def andWhere(self, where, param):
        # WHERE条件
        if where:
            self.__OPT_WHERE = self.__OPT_WHERE + " and " + where
            # print(param)
            # print(self.__OPT_PARAM)
            self.__OPT_PARAM = self.__OPT_PARAM + param
        return self

    def order(self, order):
        # ORDER条件
        if len(order):
            self.__OPT_ORDER = " ORDER BY " + order
        else:
            self.__OPT_ORDER = ""
        return self

    def group(self, group):
        if len(group):
            self.__OPT_GROUP = " GROUP BY " + group
        else:
            self.__OPT_GROUP = ""
        return self

    def limit(self, limit):
        # LIMIT条件
        if len(limit):
            self.__OPT_LIMIT = " LIMIT " + limit
        else:
            self.__OPT_LIMIT = ""
        return self

    def field(self, field):
        # FIELD条件
        if len(field):
            self.__OPT_FIELD = field
        return self

    def __exec(self, sql, param=()):
        # 限制并发执行数: 超过 _DB_MAX_CONCURRENCY 的线程在此排队,
        # 而不是一起去抢 sqlite 的写锁/读锁
        _DB_SEM.acquire()
        try:
            return self.__DB_CONN.execute(sql, param)
        finally:
            _DB_SEM.release()

    def getDbField(self,name):
        key = (self.__DB_FILE, name)
        fields = _FIELD_CACHE.get(key)
        if fields is not None:
            return fields
        self.__getConn()
        sql = "PRAGMA table_info(%s)" % name
        result = self.__exec(sql)
        data = result.fetchall()

        fields = []
        for i in data:
            fields.append(i[1])
        _FIELD_CACHE[key] = fields
        return fields

    def getDbFieldString(self,name):
        fields = self.getDbField(name)
        return ','.join(fields)
        

    def select(self):
        # 查询数据集
        self.__getConn()
        try:
            sql = "SELECT " + self.__OPT_FIELD + " FROM " + self.__DB_TABLE + \
                self.__OPT_WHERE + self.__OPT_GROUP + self.__OPT_ORDER + self.__OPT_LIMIT

            if self.__debug:
                print(sql)
                print(self.__OPT_PARAM)
                
            result = self.__exec(sql, self.__OPT_PARAM)
            data = result.fetchall()
            if len(data) == 0:
                return data

            # 构造字典系列
            if self.__OPT_FIELD != "*":
                field = self.__OPT_FIELD.split(',')
            else:
                field = self.getDbField(self.__DB_TABLE)
            data = [dict(zip(field, row)) for row in data]
            self.__close()
            return data
        except Exception as ex:
            # return "error: " + str(ex)
            self.__rollback()
            return []

    def inquiry(self, input_field=''):
        # 查询数据集
        # 不清空查询参数
        self.__getConn()
        try:
            sql = "SELECT " + self.__OPT_FIELD + " FROM " + self.__DB_TABLE + \
                self.__OPT_WHERE + self.__OPT_GROUP + self.__OPT_ORDER + self.__OPT_LIMIT
            # if mw.isDebugMode():
            #     print(sql, self.__OPT_PARAM)
            result = self.__exec(sql, self.__OPT_PARAM)
            data = result.fetchall()
            # 构造字典系列
            if self.__OPT_FIELD != "*":

                if input_field != "":
                    field = input_field.split(',')
                else:
                    field = self.__OPT_FIELD.split(',')

                data = [dict(zip(field, row)) for row in data]
            else:
                # 将元组转换成列表
                tmp = map(list, data)
                data = tmp
                del(tmp)
            return data
        except Exception as ex:
            self.__rollback()
            return "error: " + str(ex)

    def getField(self, keyName):
        # 取回指定字段
        result = self.field(keyName).select()
        if len(result) == 1:
            return result[0][keyName]
        return None

    def setField(self, keyName, keyValue):
        # 更新指定字段
        return self.save(keyName, (keyValue,))

    def find(self):
        # 取一行数据
        result = self.limit("1").select()
        if len(result) == 1:
            return result[0]
        return None

    def count(self):
        # 取行数
        key = "COUNT(*)"
        data = self.field(key).select()
        try:
            return int(data[0][key])
        except:
            return 0

    def add(self, keys, param):
        # 插入数据
        self.__getConn()
        try:
            values = ""
            for key in keys.split(','):
                values += "?,"
            values = self.checkInput(values[0:len(values) - 1])
            sql = "INSERT INTO " + self.__DB_TABLE + \
                "(" + keys + ") " + "VALUES(" + values + ")"
            result = self.__exec(sql, param)
            last_id = result.lastrowid
            self.__close()
            self.__DB_CONN.commit()
            return last_id
        except Exception as ex:
            self.__rollback()
            print(str(ex))
            return 0

    # 插入数据
    def insert(self, pdata):
        if not pdata:
            return False
        keys, param = self.__format_pdata(pdata)
        return self.add(keys, param)

    # 更新数据
    def update(self, pdata):
        if not pdata:
            return False
        keys, param = self.__format_pdata(pdata)
        return self.save(keys, param)

    # 构造数据
    def __format_pdata(self, pdata):
        keys = pdata.keys()
        keys_str = ','.join(keys)
        param = []
        for k in keys:
            param.append(pdata[k])
        return keys_str, tuple(param)

    def checkInput(self, data):
        if not data:
            return data
        if type(data) != str:
            return data
        checkList = [
            {'d': '<', 'r': '＜'},
            {'d': '>', 'r': '＞'},
            {'d': '\'', 'r': '‘'},
            {'d': '"', 'r': '“'},
            {'d': '&', 'r': '＆'},
            {'d': '#', 'r': '＃'},
            {'d': '<', 'r': '＜'}
        ]
        for v in checkList:
            data = data.replace(v['d'], v['r'])
        return data

    def addAll(self, keys, param):
        # 插入数据
        self.__getConn()
        try:
            values = ""
            for key in keys.split(','):
                values += "?,"
            values = values[0:len(values) - 1]
            sql = "INSERT INTO " + self.__DB_TABLE + \
                "(" + keys + ") " + "VALUES(" + values + ")"
            result = self.__exec(sql, param)
            return True
        except Exception as ex:
            self.__rollback()
            return "error: " + str(ex)

    def executemany(self, sql, args):
        self.__getConn()
        _DB_SEM.acquire()
        try:
            self.__DB_CONN.executemany(sql, args)
        finally:
            _DB_SEM.release()
        self.__close()

    def commit(self):
        self.__getConn()
        self.__DB_CONN.commit()
        self.__close()

    def save(self, keys, param):
        # 更新数据
        self.__getConn()
        try:
            opt = ""
            for key in keys.split(','):
                opt += key + "=?,"
            opt = opt[0:len(opt) - 1]
            sql = "UPDATE " + self.__DB_TABLE + " SET " + opt + self.__OPT_WHERE

            if self.__debug:
                print(sql, param)

            # 处理拼接WHERE与UPDATE参数
            tmp = list(param)
            for arg in self.__OPT_PARAM:
                tmp.append(arg)
            self.__OPT_PARAM = tuple(tmp)
            result = self.__exec(sql, self.__OPT_PARAM)
            self.__close()
            self.__DB_CONN.commit()
            return result.rowcount
        except Exception as ex:
            self.__rollback()
            return "error: " + str(ex)

    def delete(self, id=None):
        # 删除数据
        self.__getConn()
        try:
            if id:
                self.__OPT_WHERE = " WHERE id=?"
                self.__OPT_PARAM = (id,)
            sql = "DELETE FROM " + self.__DB_TABLE + self.__OPT_WHERE
            result = self.__exec(sql, self.__OPT_PARAM)
            self.__close()
            self.__DB_CONN.commit()
            return result.rowcount
        except Exception as ex:
            self.__rollback()
            return "error: " + str(ex)

    def originExecute(self, sql, param=()):
        self.__getConn()
        try:
            result = self.__exec(sql, param)
            self.__DB_CONN.commit()
            if self.__isDDL(sql):
                _clearFieldCache()
            return result
        except Exception as ex:
            self.__rollback()
            return "error: " + str(ex)

    def execute(self, sql, param=()):
        # 执行SQL语句返回受影响行
        self.__getConn()
        # print sql, param
        try:
            result = self.__exec(sql, param)
            self.__DB_CONN.commit()
            if self.__isDDL(sql):
                _clearFieldCache()
            return result.rowcount
        except Exception as ex:
            self.__rollback()
            return "error: " + str(ex)

    def query(self, sql, param=()):
        # 执行SQL语句返回数据集
        self.__getConn()
        try:
            result = self.__exec(sql, param)
            # 将元组转换成列表
            # data = map(list, result)
            return result
        except Exception as ex:
            self.__rollback()
            return "error: " + str(ex)

    def create(self, name):
        # 创建数据表
        self.__getConn()
        import mw
        script = mw.readFile('data/' + name + '.sql')
        _DB_SEM.acquire()
        try:
            result = self.__DB_CONN.executescript(script)
        finally:
            _DB_SEM.release()
        self.__DB_CONN.commit()
        _clearFieldCache()
        return result.rowcount

    def fofile(self, filename):
        # 执行脚本
        self.__getConn()
        import mw
        script = mw.readFile(filename)
        _DB_SEM.acquire()
        try:
            result = self.__DB_CONN.executescript(script)
        finally:
            _DB_SEM.release()
        self.__DB_CONN.commit()
        _clearFieldCache()
        return result.rowcount

    def __isDDL(self, sql):
        if not isinstance(sql, str):
            return False
        head = sql.lstrip()[:6].upper()
        return head.startswith('CREATE') or head.startswith('ALTER') or head.startswith('DROP')

    def __close(self):
        # 清理条件属性
        self.__OPT_WHERE = ""
        self.__OPT_FIELD = "*"
        self.__OPT_GROUP = ""
        self.__OPT_ORDER = ""
        self.__OPT_LIMIT = ""
        self.__OPT_PARAM = ()

    def __rollback(self):
        # 异常时回滚, 避免未结束的事务长时间占用写锁
        try:
            if self.__DB_CONN is not None:
                self.__DB_CONN.rollback()
        except Exception:
            pass

    def close(self):
        # 释放资源
        if self.__DB_CONN is None:
            return
        if self.__POOLED:
            pool = _getConnPool()
            if pool.get(self.__DB_FILE) is self.__DB_CONN:
                del pool[self.__DB_FILE]
        try:
            self.__DB_CONN.close()
        except Exception:
            pass
        self.__DB_CONN = None
        self.__POOLED = False
