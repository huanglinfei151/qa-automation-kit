"""framework：自动化测试框架核心包。

分层：
    config/    配置加载（YAML + 环境变量）
    api/       接口客户端（requests 封装）
    pages/     UI 页面对象（Playwright Page Object）
    fixtures/  pytest 夹具（服务、客户端、页面对象）
    utils/     日志、数据加载、断言
"""

__version__ = "1.0.0"
