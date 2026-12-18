"""Offline contract checks. No MIDAS installation or credentials required."""
import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import midas_cli as cli


class CommandTests(unittest.TestCase):
    def run_cli(self, *args, response=None, responses=None, exit_code=0):
        output = io.StringIO()
        with patch.object(sys, 'argv', ['midas_cli.py', *args]), \
                patch.object(cli, 'make_client') as client, \
                patch.object(cli, 'load_config', return_value={'mapi_key': 'fixture'}), \
                contextlib.redirect_stdout(output):
            client.return_value.request.return_value = response
            client.return_value.request.side_effect = responses
            if exit_code:
                with self.assertRaises(SystemExit) as result:
                    cli.main()
                self.assertEqual(result.exception.code, exit_code)
            else:
                cli.main()
        return output.getvalue()

    def test_preview_limits_rows_and_leaves_metadata_intact(self):
        rows = {'NODE': {'1': {'X': 0}, '2': {'X': 20}}, 'units': 'm'}
        data = json.loads(self.run_cli('--max', '1', 'get', '/db/node', response=rows))
        self.assertEqual(data['NODE'], {'1': {'X': 0}})
        self.assertEqual(data['_total'], 2)
        self.assertEqual(data['units'], 'm')
        self.assertEqual(len(rows['NODE']), 2)

    def test_export_is_not_a_preview(self):
        rows = {'Assign': {str(i): {'X': i} for i in range(506)}}
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / '节点.json'
            self.run_cli('--out', str(path), 'get', 'NODE', response=rows)
            self.assertEqual(json.loads(path.read_text(encoding='utf8')), rows)
        self.assertEqual(json.loads(self.run_cli('--raw', 'get', 'NODE', response=rows)), rows)

    def test_named_table_export_count(self):
        rows = {'NODE': {str(i): {'X': i} for i in range(506)}}
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'nodes.json'
            out = self.run_cli('--out', str(path), 'get', '/db/node', response=rows)
            self.assertIn('rows=506', out)
            self.assertEqual(json.loads(path.read_text(encoding='utf8')), rows)
        self.assertEqual(cli.count_rows(rows, 'NODE'), 506)

    def test_delete_keeps_results_after_one_request_fails(self):
        out = self.run_cli('del', 'node', '1, 2,3', exit_code=1,
                           responses=[{'deleted': 1}, RuntimeError('locked'), {'deleted': 3}])
        self.assertEqual(json.loads(out)['delete'], [
            {'id': '1', 'ok': True, 'resp': {'deleted': 1}},
            {'id': '2', 'ok': False, 'error': 'locked'},
            {'id': '3', 'ok': True, 'resp': {'deleted': 3}},
        ])

    def test_delete_failure_also_exports_json(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'deletes.json'
            out = self.run_cli('--out', str(path), 'del', 'NODE', '1,2', exit_code=1,
                               responses=[RuntimeError('busy'), {'error': 'not found'}])
            self.assertNotIn('OK', out)
            rows = json.loads(path.read_text(encoding='utf8'))['delete']
            self.assertEqual([row['ok'] for row in rows], [False, False])
            self.assertEqual(rows[1]['error'], 'not found')

    def test_delete_success(self):
        out = self.run_cli('del', 'NODE', '1,2', response={'deleted': True})
        self.assertEqual([row['ok'] for row in json.loads(out)['delete']], [True, True])

    def test_short_config_values_are_also_masked(self):
        self.assertNotIn('fixture', self.run_cli('opt'))

    def test_table_name_and_file_arguments(self):
        self.assertEqual(cli.table_name(' /db/node/ '), 'NODE')
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'test.json'
            path.write_text('{"名称":"主梁"}', encoding='utf8')
            self.assertEqual(cli.parse_json_arg('@' + str(path)), {'名称':'主梁'})


if __name__ == '__main__':
    unittest.main()
