"""阿里云百炼下线模型的替换（2026-12，按官网公告：2026-10-10 已下线、2027-01-19 / 2027-03-01 将下线）。

- bailian_models 的替换表（含快照名）；只在地址是百炼时换。
- 兼容模式语音识别：qwen3-asr-flash → qwen-audio-3.1-asr-flash，它没有 OpenAI 兼容接口，走百炼原生接口。
- 翻译、画面识别、百炼实时识别框、测试按钮、热词模型、网页拿到的表。
"""
from __future__ import annotations

import base64
from pathlib import Path

import pytest

import bailian_models as bm

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize('kind, old, new', [
    ('llm', 'qwen3.5-flash', 'qwen3.7-flash'),
    ('llm', 'qwen3.5-flash-2026-02-23', 'qwen3.7-flash'),       # 快照
    ('llm', 'qwen-flash', 'qwen3.8-flash'),
    ('llm', 'qwen-plus', 'qwen3.7-plus'),
    ('llm', 'qwen-plus-2025-07-14', 'qwen3.7-plus'),
    ('llm', 'qwen3.5-plus', 'qwen3.8-flash'),
    ('llm', 'qwen-turbo', 'qwen3.7-flash'),
    ('llm', 'qwen-mt-turbo', 'qwen-mt-flash'),
    ('llm', 'qwen3.7-flash', 'qwen3.7-flash'),                  # 现在的默认不动
    ('llm', 'qwen3.7-flash-2026-07-15', 'qwen3.7-flash-2026-07-15'),
    ('llm', 'deepseek-v4-flash', 'deepseek-v4-flash'),
    ('ocr', 'qwen-vl-ocr-latest', 'qwen3.5-ocr'),
    ('ocr', 'qwen-vl-ocr-1028', 'qwen3.5-ocr'),
    ('ocr', 'qwen-vl-max', 'qwen3.5-ocr'),
    ('ocr', 'qwen-vl-ocr', 'qwen-vl-ocr'),                      # 稳定版没下线（国际版还要用它）
    ('ocr', 'qwen-vl-ocr-2025-11-20', 'qwen-vl-ocr-2025-11-20'),
    ('ocr', 'qwen3.5-ocr', 'qwen3.5-ocr'),
    ('asr', 'qwen3-asr-flash', 'qwen-audio-3.1-asr-flash'),
    ('asr', 'qwen3-asr-flash-2026-02-10', 'qwen-audio-3.1-asr-flash'),
    ('asr', 'qwen3-asr-flash-realtime', 'qwen-audio-3.1-asr-flash-streaming'),
    ('asr', 'qwen-audio-3.1-asr-flash', 'qwen-audio-3.1-asr-flash'),
    ('asr', 'whisper-1', 'whisper-1'),
    ('realtime', 'qwen-audio-3.0-asr-flash-streaming', 'qwen-audio-3.1-asr-flash-streaming'),
    ('realtime', 'paraformer-realtime-v2', 'qwen-audio-3.1-asr-flash-streaming'),
    ('realtime', 'qwen-audio-3.1-asr-flash-streaming', 'qwen-audio-3.1-asr-flash-streaming'),
])
def test_replacement_table(kind, old, new):
    assert bm.replacement(kind, old) == new


def test_defaults_not_retired():
    for kind, model in (('llm', bm.DEFAULT_LLM), ('ocr', bm.DEFAULT_OCR), ('asr', bm.DEFAULT_ASR_HTTP),
                        ('realtime', bm.DEFAULT_ASR_REALTIME)):
        assert bm.replacement(kind, model) == model
    # 替换成的模型自己不能又在下线表里
    for kind, table in bm.RETIRED.items():
        for target in table.values():
            assert target.lower() not in table, (kind, target)


def test_only_bailian_urls_replaced():
    assert bm.replace_for_url('llm', 'qwen-plus', 'https://dashscope.aliyuncs.com/compatible-mode/v1') == 'qwen3.7-plus'
    assert bm.replace_for_url('llm', 'qwen-plus', 'https://dashscope-intl.aliyuncs.com/compatible-mode/v1') == 'qwen3.7-plus'
    assert bm.replace_for_url('llm', 'qwen-plus', 'https://openrouter.ai/api/v1') == 'qwen-plus'


class _Resp:
    def __init__(self, data, status=200):
        self.status_code = status
        self._data = data
        self.text = ''
        self.headers = {'Content-Type': 'application/json'}

    def json(self):
        return self._data


class _CB:
    def __init__(self):
        self.results, self.errors = [], []

    def on_session_started(self):
        pass

    def on_session_stopped(self):
        pass

    def on_result(self, event):
        self.results.append(event.text)

    def on_error(self, exc):
        self.errors.append(str(exc))


def test_compat_asr_retired_model_uses_native_api(monkeypatch, capsys):
    import requests
    from speech_recognizers.custom_openai_speech_recognizer import CustomSttRecognizer
    calls = []

    def fake_post(url, **kw):
        calls.append((url, kw))
        return _Resp({'output': {'text': '你好世界', 'sentence': {}}, 'usage': {'duration': 1}})

    monkeypatch.setattr(requests, 'post', fake_post)
    cb = _CB()
    rec = CustomSttRecognizer(cb, base_url='https://dashscope.aliyuncs.com/compatible-mode/v1', api_key='k',
                              model='qwen3-asr-flash', source_language='zh-CN')
    assert 'qwen3-asr-flash 已被阿里云下线或即将下线，改用 qwen-audio-3.1-asr-flash' in capsys.readouterr().out
    rec.start()
    rec.send_audio_frame(b'\x00\x00' * 16000)
    rec.stop()
    assert cb.results == ['你好世界'] and not cb.errors
    url, kw = calls[0]
    assert url == 'https://dashscope.aliyuncs.com/api/v1/services/aigc/multimodal-generation/generation'
    body = kw['json']
    assert body['model'] == 'qwen-audio-3.1-asr-flash'
    part = body['input']['messages'][0]['content'][0]
    assert part['type'] == 'input_audio' and part['input_audio']['data'].startswith('data:audio/wav;base64,')
    assert base64.b64decode(part['input_audio']['data'].split(',', 1)[1])[:4] == b'RIFF'
    assert body['parameters'] == {'format': 'wav', 'sample_rate': '16000', 'language_hints': ['zh']}
    assert kw['headers']['Authorization'] == 'Bearer k'


def test_native_url_for_intl_and_other_models(monkeypatch):
    import requests
    from speech_recognizers import custom_openai_speech_recognizer as co
    assert co.dashscope_native_asr_url('https://dashscope-intl.aliyuncs.com/compatible-mode/v1') == \
        'https://dashscope-intl.aliyuncs.com/api/v1/services/aigc/multimodal-generation/generation'
    assert co.uses_dashscope_native_asr('https://dashscope.aliyuncs.com/compatible-mode/v1', 'qwen-audio-3.1-asr-flash')
    assert not co.uses_dashscope_native_asr('https://dashscope.aliyuncs.com/compatible-mode/v1', 'qwen-audio-3.1-asr-flash-streaming')
    assert not co.uses_dashscope_native_asr('https://api.openai.com/v1', 'qwen-audio-3.1-asr-flash')
    urls = []
    monkeypatch.setattr(requests, 'post', lambda url, **kw: urls.append(url) or _Resp({'choices': [{'message': {'content': 'hi'}}]}))
    _, text = co.transcribe_via_chat('https://dashscope.aliyuncs.com/compatible-mode/v1', 'k', 'whisper-like', b'RIFF')
    assert urls[-1].endswith('/compatible-mode/v1/chat/completions') and text == 'hi'


def test_api_test_button_uses_replacement(monkeypatch):
    import requests
    from ui import app as ui_app
    urls = []
    monkeypatch.setattr(requests, 'post', lambda url, **kw: urls.append((url, kw.get('json', {}).get('model'))) or _Resp({'output': {'text': ''}}))
    r = ui_app.app.test_client().post('/api/custom-api/test', json={
        'kind': 'asr', 'base_url': 'https://dashscope.aliyuncs.com/compatible-mode/v1', 'api_key': 'k', 'model': 'qwen3-asr-flash',
    }).get_json()
    assert r['success'] and r['model'] == 'qwen-audio-3.1-asr-flash'
    assert urls == [('https://dashscope.aliyuncs.com/api/v1/services/aigc/multimodal-generation/generation', 'qwen-audio-3.1-asr-flash')]
    urls.clear()
    r = ui_app.app.test_client().post('/api/custom-api/test', json={
        'kind': 'llm', 'base_url': 'https://dashscope.aliyuncs.com/compatible-mode/v1', 'api_key': 'k', 'model': 'qwen3.5-plus',
    }).get_json()
    assert r['model'] == 'qwen3.8-flash' and urls[0][1] == 'qwen3.8-flash'


def test_config_and_ocr_replaced(monkeypatch):
    import config
    import screen_translation as st
    from ui import app as ui_app
    for name in ('LLM_BASE_URL', 'LLM_MODEL', 'QWEN_AUDIO3_ASR_MODEL', 'SCREEN_OCR_MODEL', 'SCREEN_OCR_BASE_URL',
                 'USE_INTERNATIONAL_ENDPOINT', 'CONFIG_APPLIED_AT_MS'):
        monkeypatch.setattr(config, name, getattr(config, name, None), raising=False)
    ok, _, _ = ui_app.update_config({
        'translation': {'llm_base_url': 'https://dashscope.aliyuncs.com/compatible-mode/v1', 'llm_model': 'qwen-flash'},
        'asr': {'qwen_audio3_model': 'qwen3-asr-flash-realtime'},
    })
    assert ok
    assert config.LLM_MODEL == 'qwen3.8-flash'
    assert config.QWEN_AUDIO3_ASR_MODEL == 'qwen-audio-3.1-asr-flash-streaming'
    ui_app.update_config({'translation': {'llm_base_url': 'https://api.deepseek.com', 'llm_model': 'qwen-flash'}})
    assert config.LLM_MODEL == 'qwen-flash'                 # 别家的不动

    config.USE_INTERNATIONAL_ENDPOINT = False
    config.SCREEN_OCR_BASE_URL = ''
    config.SCREEN_OCR_MODEL = 'qwen-vl-max'
    assert st._ocr_model() == 'qwen3.5-ocr'
    config.SCREEN_OCR_MODEL = 'qwen-vl-ocr-latest'
    assert st._ocr_model() == 'qwen3.5-ocr'
    config.USE_INTERNATIONAL_ENDPOINT = True                 # 国际版没有 qwen3.5-ocr
    assert st._ocr_model() == 'qwen-vl-ocr'
    config.SCREEN_OCR_BASE_URL = 'https://api.openai.com/v1'
    config.SCREEN_OCR_MODEL = 'qwen-vl-max'
    assert st._ocr_model() == 'qwen-vl-max'


def test_page_gets_table_and_no_retired_names_left():
    from ui import app as ui_app
    html = ui_app.app.test_client().get('/').get_data(as_text=True)
    assert 'window.GL_BAILIAN_MODELS = {' in html and '"qwen3-asr-flash": "qwen-audio-3.1-asr-flash"' in html
    api_mode = (ROOT / 'ui' / 'static' / 'js' / 'api-mode.js').read_text(encoding='utf-8')
    assert 'window.GL_BAILIAN_MODELS' in api_mode and "swap('custom-api-model', 'asr')" in api_mode
    # 2026-10-10 已下线的 paraformer-realtime-v2 不再当热词的默认目标模型
    assert 'paraformer-realtime-v2' not in (ROOT / 'hot_words_manager.py').read_text(encoding='utf-8')
