import collections
import os
import yaml
from copy import deepcopy

from loghelper import log

# 这个字段现在还没找好塞什么地方好，就先塞config这里了
serverless = False
# 提示需要更新config版本
update_config_need = False

config = {
    'enable': True, 'version': 16, "push": "", 'fork_calyver': True,
    'account': {'cookie': '', 'stuid': '', 'stoken': '', 'mid': ''},
    'device': {'name': 'Xiaomi MI 6', 'model': 'Mi 6', 'id': '', 'fp': ''},
    'mihoyobbs': {
        'enable': True, 'checkin': True, 'checkin_list': [5, 2]
    },
    'games': {
        'cn': {
            'enable': True,
            'useragent': 'Mozilla/5.0 (Linux; Android 12; Unspecified Device) AppleWebKit/537.36 (KHTML, like Gecko) '
                         'Version/4.0 Chrome/103.0.5060.129 Mobile Safari/537.36',
            'retries': 3,
            'genshin': {'checkin': True, 'black_list': []},
            'honkai2': {'checkin': False, 'black_list': []},
            'honkai3rd': {'checkin': False, 'black_list': []},
            'tears_of_themis': {'checkin': False, 'black_list': []},
            'honkai_sr': {'checkin': False, 'black_list': []},
            'zzz': {'checkin': False, 'black_list': []},
            'planet': {'checkin': False, 'black_list': []}
        },
        'os': {
            'enable': False, 'cookie': '', 'lang': 'zh-cn',
            'genshin': {'checkin': False, 'black_list': []},
            'honkai3rd': {'checkin': False, 'black_list': []},
            'tears_of_themis': {'checkin': False, 'black_list': []},
            'honkai_sr': {'checkin': False, 'black_list': []},
            'zzz': {'checkin': False, 'black_list': []},
            'planet': {'checkin': False, 'black_list': []}
        }
    },
    'cloud_games': {
        "cn": {
            "enable": False,
            "genshin": {'enable': False, 'token': ""},
            "zzz": {'enable': False, 'token': ""}
        },
        "os": {
            "enable": False, 'lang': 'zh-cn',
            "genshin": {'enable': False, 'token': ""}
        }
    },
    'competition': {
        'enable': False,
        'genius_invokation': {'enable': False, 'account': [], 'checkin': False, 'weekly': False}
    },
    'web_activity': {'enable': False, 'activities': []}
}
config_raw = deepcopy(config)

path = os.path.dirname(os.path.realpath(__file__)) + "/config"
if os.getenv("AutoMihoyoBBS_config_path") is not None:
    path = os.getenv("AutoMihoyoBBS_config_path")
config_prefix = os.getenv("AutoMihoyoBBS_config_prefix")
if config_prefix is None:
    config_prefix = ""
config_Path = f"{path}/{config_prefix}config.yaml"


def copy_config():
    return deepcopy(config_raw)


def config_v13_update(data: dict):
    global update_config_need
    update_config_need = True
    new_config = deepcopy(data)

    # 确保版本号更新为14
    new_config['version'] = 14
    new_config['device']['fp'] = config['device'].get('fp', '')

    log.info("config 已升级到：14")
    return new_config


def update_v14_update(data: dict):
    global update_config_need
    update_config_need = True
    new_config = deepcopy(data)
    new_config['version'] = 15
    new_config['web_activity'] = {'enable': False, 'activities': []}
    log.info("config 已升级到：15")
    return new_config


def update_v15_update(data: dict):
    global  update_config_need
    update_config_need = True
    new_config = deepcopy(data)
    new_config['version'] = 16
    new_config['games']['cn']['planet'] = {'checkin': False, 'black_list': []}
    new_config['games']['os']['planet'] = {'checkin': False, 'black_list': []}
    log.info("config 已升级到：16")
    return new_config


def upgrade_fork_calyver(data: dict):
    """只处理下游差异；不改变上游版本号，不覆盖账号及自定义设置。"""
    result = deepcopy(data)
    # 下游移除了帖子任务；保留上游其余结构。
    for key in ('read', 'like', 'cancel_like', 'share'):
        result.setdefault('mihoyobbs', {}).pop(key, None)
    # 历史下游已占用 version=16，但当时还没有 planet。
    for region in ('cn', 'os'):
        planet = result.setdefault('games', {}).setdefault(region, {}).setdefault('planet', {})
        planet.setdefault('checkin', False)
        planet.setdefault('black_list', [])
    result['fork_calyver'] = True
    return result


def load_config(p_path=None):
    global config, update_config_need
    update_config_need = False
    p_path = p_path or config_Path
    with open(p_path, "r", encoding='utf-8') as f:
        data = yaml.load(f, Loader=yaml.FullLoader)
    if not isinstance(data, dict) or type(data.get('version')) is not int:
        raise ValueError('配置必须包含整数 version，不会覆盖原文件')
    if data['version'] not in range(13, config_raw['version'] + 1):
        raise ValueError('不支持的配置版本：仅支持上游版本 13–16，不会覆盖原文件')

    original = deepcopy(data)
    if data['version'] == 13:
        data.setdefault('device', deepcopy(config_raw['device']))
        data = config_v13_update(data)
    if data['version'] == 14:
        data = update_v14_update(data)
    if data['version'] == 15:
        data = update_v15_update(data)

    # 上游升级函数保持原样；兼容层保护它们会覆盖的已有用户字段。
    if original['version'] == 13:
        data['device']['fp'] = original.get('device', {}).get('fp', '')
    elif 'fp' in original.get('device', {}):
        data['device']['fp'] = original['device']['fp']
    if 'web_activity' in original:
        data['web_activity'] = deepcopy(original['web_activity'])
    for region in ('cn', 'os'):
        existing = original.get('games', {}).get(region, {}).get('planet')
        if isinstance(existing, dict):
            data['games'][region]['planet'] = deepcopy(existing)

    # 也修复上一版已写入 true 却保留废弃字段的配置。
    obsolete = any(key in data.get('mihoyobbs', {})
                   for key in ('read', 'like', 'cancel_like', 'share'))
    if data.get('fork_calyver') is not True or obsolete:
        data = upgrade_fork_calyver(data)
        update_config_need = True
    if update_config_need:
        save_config(p_path=p_path, p_config=data)
    data['account']['cookie'] = str(data['account']['cookie']).rstrip(' ')
    config = data
    log.info("Config 加载完毕")
    return data


def save_config(p_path=None, p_config=None):
    global serverless
    if serverless:
        log.info("云函数执行，无法保存")
        return None
    if not p_path:
        p_path = config_Path
    if not p_config:
        p_config = config
    serialized = yaml.dump(p_config, Dumper=yaml.Dumper, sort_keys=False)
    try:
        with open(p_path, "w", encoding="utf-8") as f:
            f.write(serialized)
    except OSError:
        serverless = True
        log.exception("Config 保存失败")
        raise
    else:
        log.info("Config 保存完毕")


def clear_stoken():
    global config
    if serverless:
        log.info("云函数执行，无法保存")
        return None
    config["account"]["mid"] = ""
    config["account"]["stuid"] = ""
    config["account"]["stoken"] = "StokenError"
    log.info("Stoken 已删除")
    save_config()


def clear_cookie():
    global config
    if serverless:
        log.info("云函数执行，无法保存")
        return None
    config["account"]["cookie"] = "CookieError"
    log.info(f"Cookie 已删除")
    save_config()


def disable_games(region: str = "cn"):
    global config
    if serverless:
        log.info("云函数执行，无法保存")
        return None
    config['games'][region]['enable'] = False
    log.info(f"游戏签到（{region}）已关闭")
    save_config()


def clear_cookie_cloudgame_genshin():
    global config
    if serverless:
        log.info("云函数执行，无法保存")
        return None
    config['cloud_games']['cn']['genshin']["enable"] = False
    config['cloud_games']['cn']['genshin']['token'] = ""
    log.info("国服云原神 Cookie 删除完毕")
    save_config()


def clear_cookie_cloudgame_genshin_os():
    global config
    if serverless:
        log.info("云函数执行，无法保存")
        return None
    config['cloud_games']['os']['genshin']["enable"] = False
    config['cloud_games']['os']['genshin']['token'] = ""
    log.info("国际服云原神 Cookie 删除完毕")
    save_config()


def clear_cookie_cloudgame_zzz():
    global config
    if serverless:
        log.info("云函数执行，无法保存")
        return None
    config['cloud_games']['cn']['zzz']["enable"] = False
    config['cloud_games']['cn']['zzz']['token'] = ""
    log.info("国服云绝区零 Cookie 删除完毕")
    save_config()


if __name__ == "__main__":
    # 初始化配置文件
    # try:
    #     account_cookie = config['account']['cookie']
    #     config = load_config()
    #     config['account']['cookie'] = account_cookie
    # except OSError:
    #     pass
    # save_config()
    # update_config()
    pass
