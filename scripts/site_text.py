"""讀取集中管理的網站文字，並把 {欄位名} 換成 data/campaign.json 的值。"""
import json, pathlib, re

DATA = pathlib.Path(__file__).resolve().parents[1] / 'data'


def _read(name):
    return json.loads((DATA / name).read_text(encoding='utf-8'))


def _fill(value, fields):
    if isinstance(value, dict):
        return {k: _fill(v, fields) for k, v in value.items()}
    if isinstance(value, list):
        return [_fill(v, fields) for v in value]
    return re.sub(r'\{(\w+)\}', lambda m: fields[m.group(1)], value)


def load_campaign():
    raw = _read('campaign.json')
    return _fill(raw, raw)


def load_guide():
    return _fill(_read('guide-2027.json'), load_campaign())
