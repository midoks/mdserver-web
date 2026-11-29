# coding:utf-8

# ---------------------------------------------------------------------------------
# MW-Linux面板
# ---------------------------------------------------------------------------------
# copyright (c) 2018-∞(https://github.com/midoks/mdserver-web) All rights reserved.
# ---------------------------------------------------------------------------------
# Author: midoks <midoks@163.com>
# ---------------------------------------------------------------------------------

# ---------------------------------------------------------------------------------
# 核心方法库 - 证书校验与本地 SSL 生成
# 说明: 由原 core/mw.py 拆分, 统一通过 core.mw 聚合导出, 使用方式保持不变
# ---------------------------------------------------------------------------------


import os
import time

def checkCert(certPath='ssl/certificate.pem'):
    # 验证证书
    openssl = '/usr/bin/openssl'
    if not os.path.exists(openssl):
        openssl = '/usr/local/openssl/bin/openssl'
    if not os.path.exists(openssl):
        openssl = 'openssl'
    certPem = readFile(certPath)
    s = "\n-----BEGIN CERTIFICATE-----"
    tmp = certPem.strip().split(s)
    for tmp1 in tmp:
        if tmp1.find('-----BEGIN CERTIFICATE-----') == -1:
            tmp1 = s + tmp1
        writeFile(certPath, tmp1)
        result = execShell(openssl + " x509 -in " +
                           quote(certPath) + " -noout -subject")
        if result[1].find('-bash:') != -1:
            return True
        if len(result[1]) > 2:
            return False
        if result[0].find('error:') != -1:
            return False
    return True


def getSslCrt():
    if os.path.exists('/etc/ssl/certs/ca-certificates.crt'):
        return '/etc/ssl/certs/ca-certificates.crt'
    if os.path.exists('/etc/pki/tls/certs/ca-bundle.crt'):
        return '/etc/pki/tls/certs/ca-bundle.crt'
    return ''


def getCertName(certPath):
    if not os.path.exists(certPath):
        return None
    
    result = {}
    
    # 优先使用 cryptography 库（更现代、更稳定）
    try:
        from cryptography import x509
        from cryptography.hazmat.backends import default_backend
        
        cert_data = readFile(certPath)
        if not cert_data:
            return None
            
        cert = x509.load_pem_x509_certificate(cert_data.encode() if isinstance(cert_data, str) else cert_data, default_backend())
        
        # 取颁发者名称
        issuer = cert.issuer
        result['issuer'] = ''
        # 尝试获取 CN (Common Name)
        for attr in issuer:
            if attr.oid == x509.oid.NameOID.COMMON_NAME:
                result['issuer'] = attr.value
                break
        # 如果没有 CN，尝试获取 O (Organization)
        if not result['issuer']:
            for attr in issuer:
                if attr.oid == x509.oid.NameOID.ORGANIZATION_NAME:
                    result['issuer'] = attr.value
                    break
        
        # 取到期时间（兼容新旧版本）
        if hasattr(cert, 'not_valid_after_utc'):
            result['notAfter'] = strfDate(cert.not_valid_after_utc.strftime('%Y%m%d%H%M%S'))
        else:
            result['notAfter'] = strfDate(cert.not_valid_after.strftime('%Y%m%d%H%M%S'))
        # 取申请时间（兼容新旧版本）
        if hasattr(cert, 'not_valid_before_utc'):
            result['notBefore'] = strfDate(cert.not_valid_before_utc.strftime('%Y%m%d%H%M%S'))
        else:
            result['notBefore'] = strfDate(cert.not_valid_before.strftime('%Y%m%d%H%M%S'))
        
        # 取可选名称 (SAN)
        result['dns'] = []
        try:
            san_ext = cert.extensions.get_extension_for_oid(x509.oid.ExtensionOID.SUBJECT_ALTERNATIVE_NAME)
            san_names = san_ext.value.get_values_for_type(x509.DNSName)
            result['dns'] = san_names
        except:
            pass
        
        # 取主要认证名称
        subject = cert.subject
        result['subject'] = ''
        for attr in subject:
            if attr.oid == x509.oid.NameOID.COMMON_NAME:
                result['subject'] = attr.value
                break
        
        if not result['subject']:
            if result['dns']:
                result['subject'] = result['dns'][0]
        
        if not result['dns']:
            if result['subject']:
                result['dns'].append(result['subject'])
        
        # 计算剩余天数
        result['endtime'] = int(int(time.mktime(time.strptime(
            result['notAfter'], "%Y-%m-%d")) - time.time()) / 86400)
        
        return result
        
    except Exception as e:
        writeFileLog(f"getCertName cryptography error: {e}")
    
    # 如果 cryptography 失败，尝试使用旧的 OpenSSL 方式
    try:
        import OpenSSL
        x509 = OpenSSL.crypto.load_certificate(OpenSSL.crypto.FILETYPE_PEM, readFile(certPath))
        
        # 取产品名称
        issuer = x509.get_issuer()
        result['issuer'] = ''
        if hasattr(issuer, 'CN'):
            result['issuer'] = issuer.CN
        if not result['issuer']:
            is_key = [b'0', '0']
            issue_comp = issuer.get_components()
            if len(issue_comp) == 1:
                is_key = [b'CN', 'CN']
            for iss in issue_comp:
                if iss[0] in is_key:
                    result['issuer'] = iss[1].decode()
                    break
        if not result['issuer']:
            if hasattr(issuer, 'O'):
                result['issuer'] = issuer.O
        
        # 取到期时间
        result['notAfter'] = strfDate(bytes.decode(x509.get_notAfter())[:-1])
        # 取申请时间
        result['notBefore'] = strfDate(bytes.decode(x509.get_notBefore())[:-1])
        
        # 取可选名称
        result['dns'] = []
        for i in range(x509.get_extension_count()):
            s_name = x509.get_extension(i)
            if s_name.get_short_name() in [b'subjectAltName', 'subjectAltName']:
                s_dns = str(s_name).split(',')
                for d in s_dns:
                    result['dns'].append(d.split(':')[1])
        
        subject = x509.get_subject().get_components()
        # 取主要认证名称
        if len(subject) == 1:
            result['subject'] = subject[0][1].decode()
        else:
            if not result['dns']:
                for sub in subject:
                    if sub[0] == b'CN':
                        result['subject'] = sub[1].decode()
                        break
                if 'subject' in result:
                    result['dns'].append(result['subject'])
            else:
                result['subject'] = result['dns'][0]
        
        # 计算剩余天数
        result['endtime'] = int(int(time.mktime(time.strptime(
            result['notAfter'], "%Y-%m-%d")) - time.time()) / 86400)
        
        return result
        
    except Exception as e:
        writeFileLog(getTracebackInfo())
        return None


def createLocalSSL():
    pdir = getPanelDir()
    local_dir = pdir+'/ssl/local'
    if not os.path.exists(local_dir):
        execShell('mkdir -p ' + local_dir)

    # 自签证书
    # if os.path.exists('ssl/local/input.pl'):
    #     return True

    client_ip = getClientIp()

    import OpenSSL
    key = OpenSSL.crypto.PKey()
    key.generate_key(OpenSSL.crypto.TYPE_RSA, 2048)
    cert = OpenSSL.crypto.X509()
    cert.set_serial_number(0)
    
    if client_ip == '127.0.0.1':
        cert.get_subject().CN = '127.0.0.1'
    else:
        cert.get_subject().CN = getLocalIp()
    
    cert.set_issuer(cert.get_subject())
    cert.gmtime_adj_notBefore(0)
    cert.gmtime_adj_notAfter(86400 * 3650)
    cert.set_pubkey(key)
    cert.sign(key, 'md5')
    cert_ca = OpenSSL.crypto.dump_certificate(OpenSSL.crypto.FILETYPE_PEM, cert)
    private_key = OpenSSL.crypto.dump_privatekey(OpenSSL.crypto.FILETYPE_PEM, key)
    if len(cert_ca) > 100 and len(private_key) > 100:
        writeFile(local_dir+'/cert.pem', cert_ca, 'wb+')
        writeFile(local_dir+'/private.pem', private_key, 'wb+')
        return True
    return False
