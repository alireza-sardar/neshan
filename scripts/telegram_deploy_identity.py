"""Private identity/configuration for explicitly invoked deployment diagnostics."""
import hashlib
import hmac
import json
import re
import time
from pathlib import Path
from urllib.parse import urlencode

TEST_USER_ID_KEY = 'TELEGRAM_DEPLOY_TEST_USER_ID'


def load_deploy_config(path=None):
    path = path or Path.home() / '.config/neshan-telegram/bot.env'
    try:
        lines = Path(path).read_text().splitlines()
    except OSError:
        raise RuntimeError('Cannot read private deployment configuration: ~/.config/neshan-telegram/bot.env') from None
    config = {}
    for line in lines:
        key, separator, value = line.partition('=')
        key = key.strip()
        if separator and key in {'TELEGRAM_BOT_TOKEN', TEST_USER_ID_KEY}:
            value = value.strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in {'"', "'"}:
                value = value[1:-1]
            config[key] = value
    return config


def sign_deployment_init_data(config):
    raw = config.get(TEST_USER_ID_KEY, '')
    if not raw:
        raise RuntimeError(TEST_USER_ID_KEY + ' is required in ~/.config/neshan-telegram/bot.env')
    message = TEST_USER_ID_KEY + ' must be a positive decimal integer in private deployment configuration'
    if not isinstance(raw, str) or not re.fullmatch(r'[0-9]+', raw):
        raise RuntimeError(message)
    try:
        user_id = int(raw)
    except ValueError:
        raise RuntimeError(message) from None
    if user_id <= 0:
        raise RuntimeError(message)
    token = config.get('TELEGRAM_BOT_TOKEN')
    if not token:
        raise RuntimeError('TELEGRAM_BOT_TOKEN is required in private deployment configuration')
    data = {
        'auth_date': str(int(time.time())),
        'user': json.dumps({'id': user_id, 'first_name': 'Deployment test'}),
    }
    secret = hmac.new(b'WebAppData', token.encode(), hashlib.sha256).digest()
    data['hash'] = hmac.new(secret, '\n'.join(
        f'{key}={value}' for key, value in sorted(data.items())).encode(), hashlib.sha256).hexdigest()
    return urlencode(data)
