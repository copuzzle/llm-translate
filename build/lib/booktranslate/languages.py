"""Validated language identifiers shared by configuration, prompts and output metadata."""
import re

NAMES = {
    'zh-CN': 'Simplified Chinese', 'zh-TW': 'Traditional Chinese',
    'zh-Hans': 'Simplified Chinese', 'zh-Hant': 'Traditional Chinese',
    'en': 'English', 'fr': 'French', 'de': 'German', 'es': 'Spanish',
    'it': 'Italian', 'pt': 'Portuguese', 'ja': 'Japanese', 'ko': 'Korean',
    'ar': 'Arabic', 'he': 'Hebrew', 'fa': 'Persian', 'ru': 'Russian',
    'uk': 'Ukrainian', 'hi': 'Hindi', 'tr': 'Turkish', 'vi': 'Vietnamese',
    'th': 'Thai', 'id': 'Indonesian',
}


def language_tag(value='zh-CN'):
    """Accept language tags, not free-form instructions; normalize case for identity."""
    if not isinstance(value, str) or not re.fullmatch(r'[A-Za-z]{2,8}(?:-[A-Za-z0-9]{1,8})*', value):
        raise ValueError('target_language must be a language tag such as en, fr, ja or zh-CN')
    parts = value.split('-')
    return '-'.join([parts[0].lower()] + [p.title() if len(p) == 4 and p.isalpha()
                    else p.upper() if len(p) == 2 and p.isalpha() else p.lower()
                    for p in parts[1:]])


def language_name(value):
    tag = language_tag(value)
    return NAMES.get(tag, NAMES.get(tag.split('-')[0], 'language tag '+tag)) + ' ('+tag+')'


def direction(value):
    return 'rtl' if language_tag(value).split('-')[0] in {'ar', 'he', 'fa', 'ur', 'ps', 'yi', 'dv'} else 'ltr'


def has_letters(text):
    return any(c.isalpha() for c in text)


def notice(value, preview=False):
    if language_tag(value).split('-')[0] == 'zh':
        return '非官方机器辅助译稿，未经逐句人工校对。' + (' 预览包含未译内容。' if preview else '')
    return 'Unofficial machine-assisted translation; not fully proofread.' + (' Preview includes untranslated content.' if preview else '')


def font_family(value):
    tag = language_tag(value)
    if tag in {'zh-TW', 'zh-Hant', 'zh-HK'}:
        return '"Songti TC","Noto Serif CJK TC",serif'
    base = tag.split('-')[0]
    return {
        'zh': '"Songti SC","Noto Serif CJK SC",serif',
        'ja': '"Hiragino Mincho ProN","Noto Serif CJK JP",serif',
        'ko': '"AppleMyungjo","Noto Serif CJK KR",serif',
        'ar': '"Noto Naskh Arabic",serif',
        'fa': '"Noto Naskh Arabic",serif',
        'he': '"Noto Serif Hebrew",serif',
    }.get(base, '"Noto Serif",serif')
