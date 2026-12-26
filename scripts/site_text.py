"""讀取集中管理的網站文字，並把 {欄位名} 換成 data/campaign.json 的值。

`phase` 決定全站用哪一組活動文字；`phases` 只放已核准的文字。
切到沒有核准文字、或文字不齊的狀態時，建置直接失敗。
"""
import json, pathlib, re

DATA = pathlib.Path(__file__).resolve().parents[1] / 'data'
# 常見問題要跟著狀態改答案時，在該狀態加 faqAnswers：{"題目": "新答案"}。
# 每個狀態都要寫齊這些欄位。MAY_BE_EMPTY 裡的欄位不需要顯示時填空字串。
PHASE_FIELDS = ('homeTitle', 'nextTitle', 'listNote', 'couponDeadline', 'couponShort', 'couponReminder', 'nextListStatus')
MAY_BE_EMPTY = ('couponDeadline', 'couponShort', 'couponReminder', 'nextListStatus')


def _read(name):
    return json.loads((DATA / name).read_text(encoding='utf-8'))


def _fill(value, fields):
    if isinstance(value, dict):
        return {k: _fill(v, fields) for k, v in value.items()}
    if isinstance(value, list):
        return [_fill(v, fields) for v in value]
    return re.sub(r'\{(\w+)\}', lambda m: fields[m.group(1)], value)


def resolve_campaign(raw):
    """只回傳目前狀態的文字，其他狀態不會進到頁面或前端檔案。"""
    phase = raw.get('phase')
    text = raw.get('phases', {}).get(phase)
    if not text:
        raise SystemExit(f'CAMPAIGN PHASE FAILED: 狀態「{phase}」還沒有核准文字，請先補 data/campaign.json 的 phases')
    missing = [k for k in PHASE_FIELDS if k not in text or (not text[k].strip() and k not in MAY_BE_EMPTY)]
    if missing:
        raise SystemExit(f'CAMPAIGN PHASE FAILED: 狀態「{phase}」缺少文字：{"、".join(missing)}')
    merged = {**{k: v for k, v in raw.items() if k != 'phases'}, **text}
    return _fill(merged, merged)


def load_campaign():
    return resolve_campaign(_read('campaign.json'))


def load_guide():
    return _fill(_read('guide-2027.json'), load_campaign())
