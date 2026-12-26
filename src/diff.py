from difflib import SequenceMatcher
from io import StringIO
import json
import re

from .model import yaml_parser


def serial(value):
    out = StringIO()
    yaml_parser().dump(value, out)
    return out.getvalue()


def changes(before, after, path="root"):
    if isinstance(before, dict) and isinstance(after, dict):
        for key in dict.fromkeys([*before, *after]):
            field = f"{after.get('id', path)}.{key}" if path != "root" else key
            if key in ("intro", "paragraphs", "bullets", "blocks"):
                yield from changes(before.get(key, []), after.get(key, []), field)
            elif key not in before or key not in after:
                yield field, "+" if key in after else "-", before.get(key), after.get(key)
            else:
                yield from changes(before[key], after[key], field)
    elif isinstance(before, list) and isinstance(after, list) and all(
            isinstance(i, dict) and "id" in i for i in before + after):
        old = {i["id"]: i for i in before}
        new = {i["id"]: i for i in after}
        x = [key for key in old if key in new]
        y = [key for key in new if key in old]
        same = {x[i+n] for i, j, size in SequenceMatcher(None, x, y, autojunk=False).get_matching_blocks()
                for n in range(size)}
        for key in dict.fromkeys([*old, *new]):
            field = f"{path}.{key}"
            if key not in old or key not in new:
                yield field, "+" if key in new else "-", old.get(key), new.get(key)
            else:
                if key not in same:
                    yield field, "verplaatst", x.index(key)+1, y.index(key)+1
                yield from changes(old[key], new[key], key)
    elif before != after:
        yield path, "gewijzigd", before, after


def describe(rows, show_values=True):
    for path, action, old, new in rows:
        print(action, path, json.dumps([old, new], ensure_ascii=False) if show_values else "")


def formatting(raw):
    """Compare comments and line ending conventions independently of edited values."""
    text = raw.decode("utf-8-sig")
    from ruamel.yaml.tokens import ScalarToken
    scalar_offsets = [(t.start_mark.index, t.end_mark.index) for t in yaml_parser().scan(text)
                      if isinstance(t, ScalarToken)]
    comments = []
    for match in re.finditer(r"(?m)(?<!\S)#.*$", text):
        if not any(a <= match.start() < b for a, b in scalar_offsets):
            comments.append(match.group().rstrip())
    return comments, "\r\n" in text, raw.startswith(b"\xef\xbb\xbf")
