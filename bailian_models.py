"""阿里云百炼（DashScope）的默认模型，和已下线 / 要下线的模型 → 替换成什么。

依据阿里云官网公告（2026-12 查的）：
- 2026-10-10 已下线：qwen-turbo、qwen-vl-max / qwen-vl-plus、qwen-mt-turbo、qwen-omni-turbo、
  qwen-vl-ocr-latest 和几个 qwen-vl-ocr 快照、paraformer-realtime-v1 / v2 等（notice 118177 / 118434 / 118331）。
- 2027-01-19 下线：qwen3.5-plus 及其快照 → qwen3.8-flash（notice 118728）。
- 2027-03-01 下线：qwen3-asr-flash、qwen3-asr-flash-realtime、qwen3-asr-flash-filetrans、qwen-audio-asr、
  qwen-audio-turbo → qwen-audio-3.1-asr-flash；qwen3.5-flash、qwen-flash → qwen3.8-flash；qwen-plus → qwen3.7-plus；
  qwen-max、qwen-long → qwen4-max；qwen3-vl-plus → qwen3.8-flash（notice 118917）。

用户自己填的模型名在这里换掉（只在地址是百炼的时候），浏览器里存的旧名字打开网页时也换（模板把这张表塞给页面）。
现在的默认模型都不在下线名单里。
"""
from __future__ import annotations

import re

DEFAULT_LLM = 'qwen3.7-flash'
DEFAULT_OCR = 'qwen3.5-ocr'
DEFAULT_ASR_REALTIME = 'qwen-audio-3.1-asr-flash-streaming'   # 百炼模式的实时识别（run-task 协议）
DEFAULT_ASR_HTTP = 'qwen-audio-3.1-asr-flash'                 # 兼容模式填百炼地址时的整句识别（原生 HTTP 接口）

# 种类 → {旧名字: 新名字}。快照（旧名字-2025-07-28 之类）按去掉日期后的名字查。
RETIRED: dict[str, dict[str, str]] = {
    'llm': {
        'qwen3.5-flash': DEFAULT_LLM,          # 1.1.1 及以前的默认
        'qwen-flash': 'qwen3.8-flash',
        'qwen-turbo': DEFAULT_LLM,
        'qwen-turbo-latest': DEFAULT_LLM,
        'qwen-plus': 'qwen3.7-plus',
        'qwen-plus-latest': 'qwen3.7-plus',
        'qwen3.5-plus': 'qwen3.8-flash',
        'qwen3.5-397b-a17b': 'qwen3.8-flash',
        'qwen3.5-122b-a10b': 'qwen3.8-flash',
        'qwen3.5-35b-a3b': 'qwen3.8-flash',
        'qwen3.5-27b': 'qwen3.8-27b',
        'qwen-max': 'qwen4-max',
        'qwen-long': 'qwen4-max',
        'qwen3-vl-plus': 'qwen3.8-flash',
        'qwen-mt-turbo': 'qwen-mt-flash',
    },
    'ocr': {
        'qwen-vl-ocr-latest': DEFAULT_OCR,
        'qwen-vl-ocr-1028': DEFAULT_OCR,
        'qwen-vl-ocr-2025-04-13': DEFAULT_OCR,
        'qwen-vl-ocr-2025-08-28': DEFAULT_OCR,
        'qwen-vl-max': DEFAULT_OCR,
        'qwen-vl-max-latest': DEFAULT_OCR,
        'qwen-vl-plus': DEFAULT_OCR,
        'qwen-vl-plus-latest': DEFAULT_OCR,
        'qwen3-vl-plus': DEFAULT_OCR,
    },
    # 兼容模式「语音识别」填百炼地址时（整句识别）
    'asr': {
        'qwen3-asr-flash': DEFAULT_ASR_HTTP,
        'qwen3-asr-flash-filetrans': DEFAULT_ASR_HTTP,
        'qwen-audio-asr': DEFAULT_ASR_HTTP,
        'qwen-audio-asr-latest': DEFAULT_ASR_HTTP,
        'qwen-audio-turbo': DEFAULT_ASR_HTTP,
        'qwen-audio-turbo-latest': DEFAULT_ASR_HTTP,
        'qwen3-asr-flash-realtime': DEFAULT_ASR_REALTIME,   # 名字里有 realtime，走实时识别
        'paraformer-realtime-v1': DEFAULT_ASR_REALTIME,
        'paraformer-realtime-v2': DEFAULT_ASR_REALTIME,
    },
    # 百炼模式的实时识别模型框
    'realtime': {
        'qwen-audio-3.0-asr-flash-streaming': DEFAULT_ASR_REALTIME,   # 1.1.1 及以前的默认（还没下线）
        'qwen3-asr-flash-realtime': DEFAULT_ASR_REALTIME,
        'paraformer-realtime-v1': DEFAULT_ASR_REALTIME,
        'paraformer-realtime-v2': DEFAULT_ASR_REALTIME,
        'qwen3-asr-flash': DEFAULT_ASR_REALTIME,
        'qwen-audio-3.0-asr-flash': DEFAULT_ASR_REALTIME,
        'qwen-audio-3.1-asr-flash': DEFAULT_ASR_REALTIME,      # 整句模型填进了实时识别框
    },
}

_SNAPSHOT = re.compile(r'^(?P<base>.+?)-(?:\d{4}-\d{2}-\d{2}|\d{4})(?:-us)?$')


def is_dashscope_url(url: str) -> bool:
    text = str(url or '').lower()
    return 'dashscope' in text and 'aliyuncs.com' in text


def replacement(kind: str, model: str) -> str:
    """下线了 / 要下线的模型换成替代的；不在表里原样返回。"""
    name = str(model or '').strip()
    table = RETIRED.get(kind) or {}
    key = name.lower()
    if key in table:
        return table[key]
    match = _SNAPSHOT.match(key)
    if match and match.group('base') in table:
        return table[match.group('base')]
    return name


def replace_for_url(kind: str, model: str, base_url: str) -> str:
    """只在地址是百炼的时候换（别家的同名模型不动）。"""
    return replacement(kind, model) if is_dashscope_url(base_url) else str(model or '').strip()


def table_for_page() -> dict:
    """塞给网页（window.GL_BAILIAN_MODELS）：默认模型和替换表。"""
    return {
        'defaults': {'llm': DEFAULT_LLM, 'ocr': DEFAULT_OCR, 'asr': DEFAULT_ASR_REALTIME, 'asr_http': DEFAULT_ASR_HTTP},
        'retired': RETIRED,
    }
