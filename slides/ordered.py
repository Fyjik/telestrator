"""An ordered list on the board: a ranking, an agenda, votes, scores, a queue of ideas.

The board keeps the order, so that a hand can say what changes ("swap these two",
"this one to the top", "put it back") and never has to write the rest out again.
A row is {"id", "text"} and what belongs to it wherever it stands: "by", "value", "note" (its small
print), "maybe" (something proposed and not settled), "color", "done".
"""

import re

KEYS = {'by': 40, 'value': 24, 'note': 140, 'maybe': 40, 'color': 24, 'done': 0}
MOST, PAST = 40, 30
CHANGES = ('items', 'order', 'swap', 'move', 'drop', 'set', 'sort', 'back')


def words(value, most):
    return re.sub(r'\s+', ' ', str(value if value is not None else '')).strip()[:most]


def name_for(text, taken):
    """A short name from a row's own words, for a hand that gave it none."""
    base = '_'.join(re.findall(r'[a-z0-9]+', text.lower())[:2])[:18] or 'row'
    name, n = base, 2
    while name in taken:
        name, n = '%s%d' % (base, n), n + 1
    return name


def row(item, taken, old=None):
    if not isinstance(item, dict):
        item = {'text': item}
    new = dict(old or {})
    if 'text' in item or not old:
        new['text'] = words(item.get('text', item.get('name', item.get('label', ''))), 160)
    if not old:
        name = re.sub(r'[^\w-]', '_', words(item.get('id'), 24))
        new['id'] = name if name and name not in taken else name_for(new['text'], taken)
    for key in KEYS:
        if key in item:
            if item[key] in (None, '', False):
                new.pop(key, None)
            else:
                new[key] = True if key == 'done' else '?' if item[key] is True else words(item[key], KEYS[key])
    return new


def make(items):
    """Rows from what a hand wrote: plain words, or objects."""
    out = []
    for item in (items if isinstance(items, list) else [])[:MOST]:
        out.append(row(item, {r['id'] for r in out}))
    return out


def which(rows, name):
    """The place of the row meant: by its name, by its number on the board, or by the start of its words."""
    if isinstance(name, int) and not isinstance(name, bool):
        return name - 1 if 1 <= name <= len(rows) else None
    name = words(name, 80).rpartition('.')[2] or words(name, 80)
    for test in (lambda r: r['id'] == name, lambda r: r['id'].lower() == name.lower(), lambda r: r['text'].lower().startswith(name.lower())):
        hits = [i for i, r in enumerate(rows) if test(r)]
        if len(hits) == 1 and name:
            return hits[0]
    return which(rows, int(name)) if name.isdigit() else None


def place(to, at, n):
    """Where "to" is: a number counted from 1, top, bottom, up or down."""
    if isinstance(to, str) and to.strip().lstrip('-').isdigit():
        to = int(to)
    if isinstance(to, (int, float)) and not isinstance(to, bool):
        return max(0, min(n - 1, int(to) - 1))
    return {'top': 0, 'first': 0, 'bottom': n - 1, 'last': n - 1, 'up': max(0, at - 1), 'down': min(n - 1, at + 1)}.get(to)


def amount(r):
    m = re.search(r'-?\d[\d,]*\.?\d*', str(r.get('value', '')))
    return float(m.group().replace(',', '')) if m else float('-inf')


def change(rows, op, past=()):
    """The rows after an edit, the names of those it was about, and what could not be done."""
    rows, named, missed = [dict(r) for r in rows], [], []

    def find(name):
        i = which(rows, name)
        if i is None:
            missed.append(words(name, 30))
        return i

    if op.get('back') and past:
        steps = op['back'] if isinstance(op['back'], int) and not isinstance(op['back'], bool) else 1
        old = past[-min(max(1, steps), len(past))]
        named = [r['id'] for i, r in enumerate(old) if i >= len(rows) or rows[i]['id'] != r['id']]
        return [dict(r) for r in old], named, missed
    if op.get('back'):
        missed.append('an earlier order: this is the first')
    if isinstance(op.get('items'), list):     # the same rows again, some changed, some new; one left out goes
        new = []
        for item in op['items'][:MOST]:
            key = (item.get('id') or item.get('text')) if isinstance(item, dict) else item
            i = next((i for i, r in enumerate(rows) if str(key).strip().lower() in (r['id'].lower(), r['text'].lower())), None)     # by its name or its whole text: "Car" is not "Car park"
            old = rows[i] if i is not None and rows[i]['id'] not in {r['id'] for r in new} else None
            new.append(row(item if isinstance(item, dict) else ({} if old else item), {r['id'] for r in new} | {r['id'] for r in rows}, old))
        rows = new
    for item in (op.get('set') if isinstance(op.get('set'), list) else [op['set']] if isinstance(op.get('set'), dict) else []):
        if isinstance(item, dict):
            i = which(rows, item.get('id'))
            if i is not None:
                rows[i] = row(item, (), rows[i])
            elif len(rows) < MOST and item.get('text'):     # a row that is not there yet joins, at the end or where it says
                new = row(item, {r['id'] for r in rows})
                at = place(item.get('to'), len(rows), len(rows) + 1)
                rows.insert(len(rows) if at is None else at, new)
                named.append(new['id'])
            else:
                missed.append(words(item.get('id'), 30))
    gone = {find(name) for name in (op['drop'] if isinstance(op.get('drop'), list) else [op['drop']] if op.get('drop') is not None else [])}
    rows = [r for i, r in enumerate(rows) if i not in gone]
    if op.get('sort'):
        rows.sort(key=amount, reverse=op['sort'] not in ('low', 'up', 'ascending'))
    if isinstance(op.get('order'), list):
        front = [i for i in dict.fromkeys(find(name) for name in op['order']) if i is not None]
        rows = [rows[i] for i in front] + [r for i, r in enumerate(rows) if i not in front]
    pairs = op.get('swap')
    for pair in (pairs if isinstance(pairs, list) and pairs and isinstance(pairs[0], list) else [pairs] if pairs else []):
        if isinstance(pair, list) and len(pair) == 2:
            a, b = find(pair[0]), find(pair[1])
            if a is not None and b is not None:
                rows[a], rows[b] = rows[b], rows[a]
                named += [rows[a]['id'], rows[b]['id']]
    if op.get('move') is not None:
        i = find(op['move'])
        to = place(op.get('to'), i, len(rows)) if i is not None else None
        if to is not None:
            rows.insert(to, rows.pop(i))
            named.append(rows[to]['id'])
        elif i is not None:
            missed.append('"to": a number, top, bottom, up or down')
    return rows, list(dict.fromkeys(named)), missed


def told(rows):
    """The list as a hand reads it back."""
    says = (('by', ' (%s)'), ('value', ' = %s'), ('note', ' [%s]'), ('maybe', ' maybe: %s'), ('done', ', done'))
    return ['%d %s: %s' % (i + 1, r['id'], r['text']) + ''.join(s % r[k] if '%' in s else s for k, s in says if r.get(k)) for i, r in enumerate(rows)]


def at_odds(old, new):
    """A row whose value no longer fits where it stands, when the values ran in order until now."""
    fits = lambda a, b: amount(a) >= amount(b)
    runs = lambda rows, way: len(rows) > 2 and all(r.get('value') for r in rows) and all(fits(*(p if way else p[::-1])) for p in zip(rows, rows[1:]))
    way = runs(old, True)
    if not (way or runs(old, False)) or runs(new, way) or not all(r.get('value') for r in new):
        return None
    return ', '.join('%s %s' % (r['id'], r['value']) for r in new)
