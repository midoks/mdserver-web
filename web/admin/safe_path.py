# coding:utf-8

# ---------------------------------------------------------------------------------
# MW-Linux面板
# ---------------------------------------------------------------------------------
# copyright (c) 2018-∞(https://github.com/midoks/mdserver-web) All rights reserved.
# ---------------------------------------------------------------------------------
# Author: midoks <midoks@163.com>
# ---------------------------------------------------------------------------------

# 强制安全路径: 开启后所有请求都必须以 /<admin_path> 为前缀

import re

from http import HTTPStatus

import thisdb

_OPTION = 'force_safe_path'

# 页面中的根路径引用(静态资源/链接/表单), 统一补安全前缀
_URL_ATTR_RE = re.compile(r'(?i)\b(href|src|action|poster)=([\'"])/(?!/)')
_URL_CSS_RE = re.compile(r'url\(([\'"]?)/(?!/)')


def isEnabled():
    data = thisdb.getOptionByJson(_OPTION, default={'open': False})
    return bool(data and data.get('open'))


def getPrefix():
    """强制安全路径生效时返回 '/<admin_path>', 否则返回空字符串"""
    if not isEnabled():
        return ''
    admin_path = (thisdb.getOption('admin_path', default='') or '').strip('/')
    if admin_path == '':
        return ''
    return '/' + admin_path


def _unauthorized_response(start_response):
    status = thisdb.getOption('unauthorized_status', default='0')
    if status and status != '0':
        try:
            code = int(status)
            reason = HTTPStatus(code).phrase
        except Exception:
            code, reason = 404, 'Not Found'
        start_response('%d %s' % (code, reason), [
            ('Content-Type', 'text/plain; charset=utf-8'),
            ('Content-Length', '0'),
        ])
    else:
        start_response('404 Not Found', [
            ('Content-Type', 'text/plain; charset=utf-8'),
            ('Content-Length', '0'),
        ])
    return [b'']


class SafePathMiddleware:
    """WSGI 中间件: 剥离安全路径前缀后再交给 Flask 路由"""

    def __init__(self, wsgi_app):
        self.wsgi_app = wsgi_app

    def __call__(self, environ, start_response):
        prefix = getPrefix()
        if prefix == '':
            return self.wsgi_app(environ, start_response)

        path = environ.get('PATH_INFO', '') or '/'
        script = environ.get('SCRIPT_NAME', '') or ''

        # print(path,script,prefix)
        if path == prefix:
            # 安全入口本身 -> 由 /<admin_path> 路由渲染登录页
            environ['SCRIPT_NAME'] = script + prefix
            environ['PATH_INFO'] = prefix
            return self.wsgi_app(environ, start_response)

        if path.startswith(prefix + '/'):
            environ['SCRIPT_NAME'] = script + prefix
            environ['PATH_INFO'] = path[len(prefix):] or '/'

            # print('environ', environ['PATH_INFO'],environ['SCRIPT_NAME'])
            return self.wsgi_app(environ, start_response)

        # 未携带安全路径前缀
        method = (environ.get('REQUEST_METHOD') or 'GET').upper()
        accept = environ.get('HTTP_ACCEPT', '') or ''

        if method in ('GET', 'HEAD') and 'text/html' in accept:
            # 页面访问未走安全路径: 交给 Flask 清空登录状态并提示
            environ['mw.safe_path_violation'] = '1'
            return self.wsgi_app(environ, start_response)

        if method in ('GET', 'HEAD'):
            # 静态资源/下载等: 仅跳转, 不影响登录状态
            location = prefix if path == '/' else prefix + path
            query = environ.get('QUERY_STRING', '')
            if query:
                location += '?' + query
            start_response('302 Found', [
                ('Location', location),
                ('Content-Type', 'text/html; charset=utf-8'),
                ('Content-Length', '0'),
            ])
            return [b'']

        return _unauthorized_response(start_response)


def rewriteResponse(response):
    """补齐响应中的根路径引用与重定向地址"""
    prefix = getPrefix()
    if prefix == '':
        return response

    location = response.headers.get('Location')
    if location and location.startswith('/') and not location.startswith('//'):
        if location != prefix and not location.startswith(prefix + '/') \
                and not location.startswith(prefix + '?'):
            response.headers['Location'] = prefix + location

    if getattr(response, 'direct_passthrough', False):
        return response

    ctype = (response.headers.get('Content-Type') or '').lower()
    if 'text/html' not in ctype:
        return response

    try:
        body = response.get_data(as_text=True)
    except Exception:
        return response
    if not body:
        return response

    # from flask import request
    # print('[safe_path]', request.method, request.script_root + request.path)
    # print(body)

    body = _URL_ATTR_RE.sub(lambda m: '%s=%s%s/' % (m.group(1), m.group(2), prefix), body)
    body = _URL_CSS_RE.sub(lambda m: 'url(%s%s/' % (m.group(1), prefix), body)
    response.set_data(body)
    return response
