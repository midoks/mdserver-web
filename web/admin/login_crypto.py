# coding:utf-8

# ---------------------------------------------------------------------------------
# MW-Linux面板
# ---------------------------------------------------------------------------------
# copyright (c) 2018-∞(https://github.com/midoks/mdserver-web) All rights reserved.
# ---------------------------------------------------------------------------------
# Author: midoks <midoks@163.com>
# ---------------------------------------------------------------------------------

# 登录加密: RSA 私钥加密后存 option 表(login_crypto_keys), 登录页仅下发公钥
# 对称加密密钥由 option.secret_key 派生, 故 DB 泄漏也拿不到明文私钥
# 内存作为 DB 镜像缓存, 轮换时同步更新 DB
# 支持多 worker: 每个 worker 从 option 表读同一套密钥
# 密钥: 首次启动生成, 运行期间每 30 分钟轮换(保留上一把), 页面凭证 5 分钟过期

import base64
import hashlib
import json
import secrets
import threading
import time

from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa

import thisdb

ROTATE_SECONDS = 30 * 60
VALID_SECONDS = 5 * 60

_OPTION_KEY = 'login_crypto_keys'

_lock = threading.Lock()
_current = None
_prev = None
_master_cipher = None


def _getMasterCipher():
    """从 option.secret_key 派生 Fernet 实例, 用于加密/解密 RSA 私钥 PEM"""
    global _master_cipher
    if _master_cipher is None:
        secret = thisdb.getOption('secret_key')
        if not secret:
            # 面板未初始化时 fallback(单 worker 临时可用)
            secret = secrets.token_hex(24)
        key = base64.urlsafe_b64encode(hashlib.sha256(secret.encode()).digest())
        _master_cipher = Fernet(key)
    return _master_cipher


def _encryptPriv(priv_pem):
    """用 master key 加密 RSA 私钥 PEM"""
    return _getMasterCipher().encrypt(priv_pem.encode()).decode()


def _decryptPriv(token):
    """解密 DB 中的私钥 token, 返回 PEM 字符串"""
    return _getMasterCipher().decrypt(token.encode()).decode()


def _loadKeysFromDB():
    """从 option 表加载密钥到内存"""
    global _current, _prev
    raw = thisdb.getOption(_OPTION_KEY)
    if not raw:
        _current = None
        _prev = None
        return
    try:
        data = json.loads(raw)
        cur = data.get('current')
        if cur:
            priv_pem = _decryptPriv(cur['priv_enc'])
            # n/e 可能缺失(旧数据或格式变化), 从私钥重新推导
            if 'n' not in cur or 'e' not in cur:
                priv_key = serialization.load_pem_private_key(priv_pem.encode(), password=None)
                nums = priv_key.public_key().public_numbers()
                n_bytes = nums.n.to_bytes((nums.n.bit_length() + 7) // 8, 'big')
                cur['n'] = base64.b64encode(n_bytes).decode()
                cur['e'] = nums.e
            _current = {
                'kid': cur['kid'],
                'priv': priv_pem,
                'n': cur['n'],
                'e': cur['e'],
                'created': cur.get('created', int(time.time())),
            }
        else:
            _current = None

        prv = data.get('prev')
        if prv:
            priv_pem = _decryptPriv(prv['priv_enc'])
            if 'n' not in prv or 'e' not in prv:
                priv_key = serialization.load_pem_private_key(priv_pem.encode(), password=None)
                nums = priv_key.public_key().public_numbers()
                n_bytes = nums.n.to_bytes((nums.n.bit_length() + 7) // 8, 'big')
                prv['n'] = base64.b64encode(n_bytes).decode()
                prv['e'] = nums.e
            _prev = {
                'kid': prv['kid'],
                'priv': priv_pem,
                'n': prv['n'],
                'e': prv['e'],
                'created': prv.get('created', int(time.time())),
            }
        else:
            _prev = None
    except Exception:
        # DB 数据损坏时重置, 避免卡死
        _current = None
        _prev = None


def _saveKeysToDB():
    """把当前密钥加密后存到 option 表"""
    data = {'current': None, 'prev': None}
    if _current:
        data['current'] = {
            'kid': _current['kid'],
            'priv_enc': _encryptPriv(_current['priv']),
            'n': _current['n'],
            'e': _current['e'],
            'created': _current['created'],
        }
    if _prev:
        data['prev'] = {
            'kid': _prev['kid'],
            'priv_enc': _encryptPriv(_prev['priv']),
            'n': _prev['n'],
            'e': _prev['e'],
            'created': _prev['created'],
        }
    thisdb.setOption(_OPTION_KEY, json.dumps(data, separators=(',', ':')))


def _newKey():
    private_key = rsa.generate_private_key(
        public_exponent=65537,
        key_size=2048)
    private_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption()).decode()
    numbers = private_key.public_key().public_numbers()
    n_bytes = numbers.n.to_bytes((numbers.n.bit_length() + 7) // 8, 'big')
    return {
        'kid': secrets.token_hex(8),
        'priv': private_pem,
        'n': base64.b64encode(n_bytes).decode(),
        'e': numbers.e,
        'created': int(time.time()),
    }


def _getKeys():
    """获取当前密钥; 超过 30 分钟自动轮换(保留上一把); 数据源为 option 表"""
    global _current, _prev
    with _lock:
        now = int(time.time())

        # 首次调用从 DB 加载
        if _current is None:
            _loadKeysFromDB()

        if _current is None:
            # DB 也没有, 生成新的并落盘
            _current = _newKey()
            _prev = None
            _saveKeysToDB()
        elif now - _current['created'] >= ROTATE_SECONDS:
            # 轮换: 上一把降为 prev, 新的为 current, 同步落盘
            _prev = _current
            _current = _newKey()
            _saveKeysToDB()

        return _current, _prev


def getLoginKeyB64():
    """下发给登录页的公钥凭证: base64(JSON{kid,n,e,exp,rnd})"""
    try:
        current, _ = _getKeys()
        payload = {
            'kid': current['kid'],
            'n': current['n'],
            'e': current['e'],
            'exp': int(time.time()) + VALID_SECONDS,
            # 随机数: 保证每次刷新页面下发的 key 都不一样
            'rnd': secrets.token_hex(8),
        }
        return base64.b64encode(
            json.dumps(payload, separators=(',', ':')).encode()).decode()
    except Exception:
        return ''


def decryptLogin(key_b64, cipher_b64):
    """按页面凭证中的 kid 找到私钥并解密登录信息"""
    key_b64 = (key_b64 or '').strip()
    cipher_b64 = (cipher_b64 or '').strip()

    try:
        meta = json.loads(base64.b64decode(key_b64))
        kid = str(meta['kid'])
        expire = int(meta['exp'])
    except Exception:
        raise ValueError('登录密钥无效,请刷新页面重试!')

    if int(time.time()) > expire:
        raise ValueError('登录密钥已过期,请刷新页面重试!')

    current, prev = _getKeys()
    key = None
    if current['kid'] == kid:
        key = current
    elif prev is not None and prev['kid'] == kid:
        key = prev
    if key is None:
        raise ValueError('登录密钥已失效,请刷新页面重试!')

    try:
        private_key = serialization.load_pem_private_key(
            key['priv'].encode(), password=None)
        cipher = base64.b64decode(cipher_b64)
        plain = private_key.decrypt(cipher, padding.PKCS1v15())
        return plain.decode('utf-8')
    except Exception:
        raise ValueError('登录密钥解析失败,请刷新页面重试!')
