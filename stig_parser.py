import xml.etree.ElementTree as ET
import re


def _local_name(tag: str) -> str:
    """Return the local name of an XML tag (strip namespace)."""
    return tag.split('}')[-1] if '}' in tag else tag


def _collect_fix_texts(rule_elem):
    """Collect any descendant element text where the tag name contains 'fix'."""
    texts = []
    for el in rule_elem.iter():
        name = _local_name(el.tag).lower()
        if 'fix' in name and (el.text and el.text.strip()):
            texts.append(el.text.strip())
    return texts


def _split_commands_from_text(text: str,
                              split_on_semicolon: bool = True,
                              split_on_newline: bool = True,
                              handle_backslash: bool = True,
                              respect_quotes: bool = True):
    """Split a block of fix text into likely commands.

    Strategy:
    - Split on newlines and semicolons
    - Keep non-empty trimmed lines
    - Merge short lines into surrounding context when appropriate
    """
    # Normalize line endings and split into lines (if enabled)
    if split_on_newline:
        lines = re.split(r'\r\n|\r|\n', text)
    else:
        lines = [text]

    # Handle backslash continuations: join lines ending with '\\' with the following line
    joined_lines = []
    if handle_backslash:
        buf = ''
        for line in lines:
            line = line.rstrip()
            if buf:
                buf += ' ' + line
            else:
                buf = line
            if buf.endswith('\\'):
                buf = buf[:-1].rstrip()
                continue
            joined_lines.append(buf)
            buf = ''
        if buf:
            joined_lines.append(buf)
    else:
        joined_lines = [l.rstrip() for l in lines]

    cmds = []
    # If semicolon splitting disabled, each joined_line is a command candidate
    if not split_on_semicolon:
        for l in joined_lines:
            p2 = l.strip()
            if p2:
                cmds.append(p2)
        return cmds

    # If respect_quotes is True, avoid splitting semicolons inside quotes
    for l in joined_lines:
        if respect_quotes:
            parts = []
            cur = []
            in_double = False
            in_single = False
            for ch in l:
                if ch == '"' and not in_single:
                    in_double = not in_double
                    cur.append(ch)
                    continue
                if ch == "'" and not in_double:
                    in_single = not in_single
                    cur.append(ch)
                    continue
                if ch == ';' and not in_double and not in_single:
                    parts.append(''.join(cur))
                    cur = []
                    continue
                cur.append(ch)
            parts.append(''.join(cur))
        else:
            parts = l.split(';')

        for p in parts:
            p2 = p.strip()
            if p2:
                cmds.append(p2)

    return cmds


def parse_stig_xml(path: str,
                   split_on_semicolon: bool = True,
                   split_on_newline: bool = True,
                   handle_backslash: bool = True,
                   respect_quotes: bool = True):
    """Parse STIG XML and return a list of rule dicts.

    Each rule dict contains: 'id', 'title', 'description', 'fix_texts' (list of command strings).
    """
    tree = ET.parse(path)
    root = tree.getroot()

    rules = []
    for rule in root.findall('.//'):
        if _local_name(rule.tag).lower() != 'rule':
            continue

        rid = rule.get('id') or ''
        title_el = None
        desc_el = None
        # find Title and a description-like element robustly
        for child in rule:
            lname = _local_name(child.tag).lower()
            if lname == 'title' and title_el is None:
                title_el = child
            if lname in ('vulndiscussion', 'description', 'description') and desc_el is None:
                desc_el = child

        title = title_el.text.strip() if title_el is not None and title_el.text else ''
        description = desc_el.text.strip() if desc_el is not None and desc_el.text else ''

        fix_texts = []
        collected = _collect_fix_texts(rule)
        for t in collected:
            fix_texts.extend(_split_commands_from_text(t,
                                                     split_on_semicolon=split_on_semicolon,
                                                     split_on_newline=split_on_newline,
                                                     handle_backslash=handle_backslash,
                                                     respect_quotes=respect_quotes))

        rules.append({
            'id': rid,
            'title': title,
            'description': description,
            'fix_texts': fix_texts,
        })

    return rules


if __name__ == '__main__':
    import sys
    if len(sys.argv) > 1:
        p = sys.argv[1]
        rs = parse_stig_xml(p)
        for r in rs[:5]:
            print(r.get('id'), r.get('title'))
