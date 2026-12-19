import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from abiextract.cli import main, render_json
from abiextract.keccak import keccak256
from abiextract.model import AbiExtractError, extract_abi

TRANSFER_ABI = [
    {
        'type': 'function',
        'name': 'transfer',
        'inputs': [
            {'name': 'to', 'type': 'address'},
            {'name': 'amount', 'type': 'uint256'},
        ],
        'outputs': [{'name': '', 'type': 'bool'}],
    },
    {
        'type': 'event',
        'name': 'Transfer',
        'inputs': [
            {'indexed': True, 'name': 'from', 'type': 'address'},
            {'indexed': True, 'name': 'to', 'type': 'address'},
            {'indexed': False, 'name': 'value', 'type': 'uint256'},
        ],
    },
]


class KeccakTest(unittest.TestCase):
    def test_known_selector(self):
        self.assertEqual(
            keccak256(b'transfer(address,uint256)').hex()[:8], 'a9059cbb'
        )

    def test_known_event_topic(self):
        topic = keccak256(b'Transfer(address,address,uint256)').hex()
        self.assertEqual(
            topic,
            'ddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef',
        )


class ModelTest(unittest.TestCase):
    def test_extracts_function_and_event(self):
        result = extract_abi(TRANSFER_ABI)
        self.assertEqual(len(result.selectors), 1)
        self.assertEqual(result.selectors[0].signature, 'transfer(address,uint256)')
        self.assertEqual(result.selectors[0].digest, '0xa9059cbb')
        self.assertEqual(len(result.topics), 1)
        self.assertEqual(result.topics[0].signature, 'Transfer(address,address,uint256)')

    def test_tuple_signature(self):
        abi = [
            {
                'type': 'function',
                'name': 'submit',
                'inputs': [
                    {
                        'type': 'tuple[]',
                        'components': [
                            {'name': 'account', 'type': 'address'},
                            {'name': 'amount', 'type': 'uint256'},
                        ],
                    }
                ],
            }
        ]
        result = extract_abi(abi)
        self.assertEqual(result.selectors[0].signature, 'submit((address,uint256)[])')

    def test_rejects_non_array(self):
        with self.assertRaises(AbiExtractError):
            extract_abi({})


class CliTest(unittest.TestCase):
    def _write_abi(self, directory):
        path = Path(directory) / 'token.abi.json'
        path.write_text(json.dumps(TRANSFER_ABI), encoding='utf-8')
        return path

    def test_text_selectors(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self._write_abi(tmp)
            output = io.StringIO()
            with redirect_stdout(output):
                code = main([str(path), '--selectors'])
        self.assertEqual(code, 0)
        self.assertIn('0xa9059cbb  transfer(address,uint256)', output.getvalue())
        self.assertNotIn('Transfer', output.getvalue())

    def test_json_topics(self):
        result = extract_abi(TRANSFER_ABI)
        payload = json.loads(render_json(result, False, True, True))
        self.assertEqual(payload['topics'][0]['topic'][:10], '0xddf252ad')

    def test_invalid_json_exits_one(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'broken.abi.json'
            path.write_text('{', encoding='utf-8')
            errors = io.StringIO()
            with redirect_stderr(errors):
                code = main([str(path)])
        self.assertEqual(code, 1)
        self.assertIn('invalid JSON', errors.getvalue())

    def test_defaults_to_both_groups(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self._write_abi(tmp)
            output = io.StringIO()
            with redirect_stdout(output):
                code = main([str(path)])
        self.assertEqual(code, 0)
        text = output.getvalue()
        self.assertIn('transfer(address,uint256)', text)
        self.assertIn('Transfer(address,address,uint256)', text)


if __name__ == '__main__':
    unittest.main()
