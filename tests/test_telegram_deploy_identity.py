"""Fabricated deployment identity configuration; no real env, API, user or job access."""
import asyncio
import contextlib
import hashlib
import hmac
import io
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.parse import parse_qs

from scripts import check_telegram_public, check_telegram_tours_public
from scripts.telegram_deploy_identity import load_deploy_config, sign_deployment_init_data, TEST_USER_ID_KEY


class DeployIdentityTests(unittest.TestCase):
    def test_loader_reads_only_required_private_fields_and_unquotes_values(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'synthetic.env'
            path.write_text('# comment\nTELEGRAM_BOT_TOKEN="synthetic-token"\n'
                            + TEST_USER_ID_KEY + "='42'\nUNRELATED_VALUE=ignored\n")
            self.assertEqual(load_deploy_config(path), {
                'TELEGRAM_BOT_TOKEN': 'synthetic-token', TEST_USER_ID_KEY: '42'})

    def test_unreadable_file_has_clear_value_free_error(self):
        with patch.object(Path, 'read_text', side_effect=PermissionError('PRIVATE-SENTINEL')):
            with self.assertRaises(RuntimeError) as caught:
                load_deploy_config()
        self.assertIn('private deployment configuration', str(caught.exception))
        self.assertNotIn('PRIVATE-SENTINEL', str(caught.exception))

    def test_configured_identity_and_existing_signature_protocol(self):
        config = {'TELEGRAM_BOT_TOKEN': 'synthetic-token', TEST_USER_ID_KEY: '42'}
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err), patch(
                'scripts.telegram_deploy_identity.time.time', return_value=1000):
            params = {key: values[0] for key, values in parse_qs(sign_deployment_init_data(config)).items()}
        self.assertEqual(out.getvalue()+err.getvalue(), '')
        self.assertEqual(json.loads(params['user']), {'id': 42, 'first_name': 'Deployment test'})
        self.assertEqual(params['auth_date'], '1000')
        signature = params.pop('hash')
        key = hmac.new(b'WebAppData', b'synthetic-token', hashlib.sha256).digest()
        expected = hmac.new(key, '\n'.join(f'{k}={v}' for k,v in sorted(params.items())).encode(), hashlib.sha256).hexdigest()
        self.assertEqual(signature, expected)
        config[TEST_USER_ID_KEY] = '73'
        changed = parse_qs(sign_deployment_init_data(config))
        self.assertEqual(json.loads(changed['user'][0])['id'], 73)

    def test_missing_or_invalid_identity_never_uses_legacy_fallback_or_echoes_values(self):
        for value in (None, '', '0', '-42', '4.2', 'PRIVATE-SENTINEL', '۴۲', ' 42'):
            config = {'TELEGRAM_BOT_TOKEN': 'synthetic-token'}
            if value is not None:
                config[TEST_USER_ID_KEY] = value
            with self.subTest(case='absent' if value is None else 'invalid'), patch.dict(
                    'os.environ', {'MINIAPP_TEST_USER_ID': '73'}):
                with self.assertRaises(RuntimeError) as caught:
                    sign_deployment_init_data(config)
                self.assertIn(TEST_USER_ID_KEY, str(caught.exception))
                self.assertNotIn('PRIVATE-SENTINEL', str(caught.exception))

    def test_missing_token_names_only_key(self):
        with self.assertRaisesRegex(RuntimeError, 'TELEGRAM_BOT_TOKEN is required'):
            sign_deployment_init_data({TEST_USER_ID_KEY: '42'})

    def test_tours_authentication_uses_private_loader(self):
        config = {'TELEGRAM_BOT_TOKEN': 'synthetic-token', TEST_USER_ID_KEY: '42'}
        with patch.object(check_telegram_tours_public, 'load_deploy_config', return_value=config):
            params = parse_qs(check_telegram_tours_public.authentication())
        self.assertEqual(json.loads(params['user'][0])['id'], 42)

    def test_both_mains_fail_before_files_or_network_when_identity_is_missing(self):
        for module in (check_telegram_public, check_telegram_tours_public):
            with self.subTest(module=module.__name__), patch.object(
                    module, 'load_deploy_config', return_value={'TELEGRAM_BOT_TOKEN': 'synthetic-token'}), patch.object(
                    Path, 'read_text') as read, patch.object(module, 'ClientSession') as session:
                with self.assertRaisesRegex(RuntimeError, TEST_USER_ID_KEY):
                    asyncio.run(module.main())
                read.assert_not_called()
                session.assert_not_called()

    def test_ignored_locations_without_creating_runtime_files(self):
        paths = ['.worktrees/synthetic/HEAD', 'var/synthetic.sqlite3', '.env', '.env.production', '.venv/lib/synthetic']
        result = subprocess.run(['git', 'check-ignore', '--no-index', '--stdin'],
                                input='\n'.join(paths)+'\n', text=True, capture_output=True, check=True)
        self.assertEqual(result.stdout.splitlines(), paths)


if __name__ == '__main__':
    unittest.main()
