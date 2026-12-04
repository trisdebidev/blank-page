# Standard imports
from pathlib import Path

SQL_DIR = Path(__file__).resolve().parents[2] / 'sql'
INIT_SQL = (
    SQL_DIR / 'init_schema.sql',
    SQL_DIR / 'init_triggers.sql',
)


def statements(script: str):
    parsed = []
    current = []
    i = 0
    length = len(script)
    while i < length:
        if script.startswith('--', i):
            i = _skip_line_comment(script, i, current)
            continue
        if script.startswith('/*', i):
            i = _skip_block_comment(script, i, current)
            continue
        opened = _quote_at(script, i)
        if opened is not None:
            i = _take_quote(script, opened[0], current, opened[1])
            continue
        if script[i] == '"':
            i = _take_identifier(script, i, current)
            continue
        tag = _dollar_tag(script, i)
        if tag:
            i = _take_dollar(script, i, current, tag)
            continue
        if script[i] == ';':
            _keep(parsed, current)
            current = []
            i += 1
            continue
        current.append(script[i])
        i += 1
    _keep(parsed, current)
    return parsed


def init_statements():
    parsed = []
    for path in INIT_SQL:
        parsed.extend(statements(path.read_text()))
    return parsed


def _quote_at(script, index):
    if script[index] == "'":
        return index, False
    if not _starts_token(script, index):
        return None
    if index + 1 < len(script) and script[index + 1] == "'" and script[index] in 'EeBbXxNn':
        return index, script[index] in 'Ee'
    if script[index] in 'Uu' and script.startswith("&'", index + 1):
        return index, False
    return None


def _starts_token(script, index):
    if index == 0:
        return True
    previous = script[index - 1]
    return not (previous.isalnum() or previous == '_')


def _take_quote(script, index, current, escape):
    length = len(script)
    while index < length and script[index] != "'":
        current.append(script[index])
        index += 1
    if index >= length:
        return index
    current.append("'")
    index += 1
    while index < length:
        if escape and script[index] == '\\' and index + 1 < length:
            current.append(script[index:index + 2])
            index += 2
            continue
        current.append(script[index])
        if script[index] == "'" and index + 1 < length and script[index + 1] == "'":
            current.append(script[index + 1])
            index += 2
            continue
        if script[index] == "'":
            return index + 1
        index += 1
    return index


def _take_identifier(script, index, current):
    current.append(script[index])
    index += 1
    length = len(script)
    while index < length:
        current.append(script[index])
        if script[index] == '"' and index + 1 < length and script[index + 1] == '"':
            current.append(script[index + 1])
            index += 2
            continue
        if script[index] == '"':
            return index + 1
        index += 1
    return index


def _take_dollar(script, index, current, tag):
    end = script.find(tag, index + len(tag))
    if end == -1:
        current.append(script[index:])
        return len(script)
    current.append(script[index:end + len(tag)])
    return end + len(tag)


def _skip_line_comment(script, index, current):
    _space(current)
    newline = script.find('\n', index)
    if newline == -1:
        return len(script)
    return newline + 1


def _skip_block_comment(script, index, current):
    _space(current)
    end = script.find('*/', index + 2)
    if end == -1:
        return len(script)
    return end + 2


def _dollar_tag(script, index):
    if script[index] != '$':
        return None
    end = script.find('$', index + 1)
    if end == -1:
        return None
    body = script[index + 1:end]
    if any(character != '_' and not character.isalnum() for character in body):
        return None
    return script[index:end + 1]


def _space(current):
    if current and not current[-1].isspace():
        current.append(' ')


def _keep(parsed, current):
    statement = ''.join(current).strip()
    if statement:
        parsed.append(statement)
