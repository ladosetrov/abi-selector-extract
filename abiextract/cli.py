# Command-line interface for ABI selector and topic extraction.

import argparse
import json
import sys
from pathlib import Path

from .model import AbiExtractError, extract_abi


def load_abi(path):
    try:
        text = Path(path).read_text(encoding='utf-8')
    except OSError as exc:
        raise AbiExtractError(f'cannot read {path}: {exc}') from exc
    try:
        document = json.loads(text)
    except json.JSONDecodeError as exc:
        raise AbiExtractError(f'invalid JSON in {path}: {exc}') from exc
    return extract_abi(document)


def _selected(extraction, show_selectors, show_topics):
    rows = []
    if show_selectors:
        rows.extend(('selector', item) for item in extraction.selectors)
    if show_topics:
        rows.extend(('topic', item) for item in extraction.topics)
    return rows


def render_text(extraction, show_selectors, show_topics):
    return '\n'.join(
        f'{item.digest}  {item.signature}'
        for _, item in _selected(extraction, show_selectors, show_topics)
    )


def _item_payload(item, digest_key):
    return {
        'name': item.name,
        'signature': item.signature,
        'inputs': list(item.inputs),
        digest_key: item.digest,
    }


def render_json(extraction, show_selectors, show_topics, pretty):
    payload = {}
    if show_selectors:
        payload['selectors'] = [
            _item_payload(item, 'selector') for item in extraction.selectors
        ]
    if show_topics:
        payload['topics'] = [
            _item_payload(item, 'topic') for item in extraction.topics
        ]
    return json.dumps(payload, indent=2 if pretty else None, sort_keys=True)


def build_parser():
    parser = argparse.ArgumentParser(
        prog='abiextract',
        description='Extract function selectors and event topics from an ABI JSON file.',
    )
    parser.add_argument('abi_file', help='path to a JSON ABI array')
    parser.add_argument('--selectors', action='store_true', help='show function selectors')
    parser.add_argument('--topics', action='store_true', help='show event topics')
    parser.add_argument('--json', action='store_true', dest='as_json', help='print JSON')
    parser.add_argument('--pretty', action='store_true', help='indent JSON output')
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    show_selectors = args.selectors or not args.topics
    show_topics = args.topics or not args.selectors
    try:
        extraction = load_abi(args.abi_file)
    except AbiExtractError as exc:
        print(f'abiextract: {exc}', file=sys.stderr)
        return 1
    if args.as_json:
        print(render_json(extraction, show_selectors, show_topics, args.pretty))
    else:
        output = render_text(extraction, show_selectors, show_topics)
        if output:
            print(output)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
