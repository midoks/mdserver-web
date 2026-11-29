# coding:utf-8

# ---------------------------------------------------------------------------------
# MW-Linux面板
# ---------------------------------------------------------------------------------
# copyright (c) 2018-∞(https://github.com/midoks/mdserver-web) All rights reserved.
# ---------------------------------------------------------------------------------
# Author: midoks <midoks@163.com>
# ---------------------------------------------------------------------------------

# ---------------------------------------------------------------------------------
# 核心方法库统一入口
# 聚合 mw 包内各子模块, 保持 `import core.mw as mw` 的原有使用方式不变
# ---------------------------------------------------------------------------------

from . import (
    shell,
    path,
    file,
    osinfo,
    user,
    crypto,
    http,
    msg,
    log,
    time_utils,
    db,
    plugin,
    ssl,
    panel,
    web,
    ssh,
    notify,
)

_MODULES = (
    shell,
    path,
    file,
    osinfo,
    user,
    crypto,
    http,
    msg,
    log,
    time_utils,
    db,
    plugin,
    ssl,
    panel,
    web,
    ssh,
    notify,
)

# 汇总所有子模块公开方法(仅方法名, 不含下划线内部符号)
_PUBLIC = {}
for _mod in _MODULES:
    for _name in dir(_mod):
        if not _name.startswith('_'):
            _PUBLIC[_name] = getattr(_mod, _name)

# 导出到 core.mw, 兼容原有访问方式
globals().update(_PUBLIC)

# 回注到各子模块命名空间, 使子模块内部仍可按原函数名直接互调
for _mod in _MODULES:
    for _name, _obj in _PUBLIC.items():
        if _name not in _mod.__dict__:
            setattr(_mod, _name, _obj)

del _mod, _name, _obj
