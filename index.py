import main
import push
import config
import main_multi
from loghelper import drain_push_message
from error import CookieError, StokenError


def main_handler(event: dict, context: dict):
    config.serverless = True
    try:
        status_code, push_message = main.main()
    except (CookieError, StokenError) as exc:
        status_code = 1
        error_message = "账号 Cookie 出错！" if isinstance(exc, CookieError) else "账号 Stoken 出错！"
        push_message = "\n".join(filter(None, [drain_push_message(), error_message]))
    push.push(status_code, push_message)
    print("云函数测试支持！")
    return 0


def main_handler_mulit(event: dict, context: dict):
    config.serverless = True
    # 多用户需要传递True表示自动执行，不需要手动进行确认
    main_multi.main_multi(True)
    print("云函数多用户测试支持！")
    return 0
