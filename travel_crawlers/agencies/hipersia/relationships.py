"""Capture-local ownership in observed authored sections and price tables.

DOM paths identify evidence within a capture, never a permanent source identity.
"""
import re

from travel_crawlers.normalization import DIGITS

HOTEL_CLAUSE = re.compile(r'^(\d+)\s*شب اقامت در\s*(.+?)\s*هتل\s*([1-5])\s*ستاره\s+(.+)$')
ACCOMMODATION_HEADING = re.compile(r'ترکیب هتل|گزینه اقامت|گزینه هتل|پکیج اقامت')
MAX_COLUMNS = 20
MAX_ROWS = 1000


def selector(node):
    parts = []
    while node and node.tag != 'root':
        if node.attrs.get('id') == 'serviceContent':
            parts.append('#serviceContent')
            break
        siblings = [c for c in node.parent.children if hasattr(c, 'tag') and c.tag == node.tag]
        parts.append(f'{node.tag}:nth-of-type({siblings.index(node) + 1})')
        node = node.parent
    return ' > '.join(reversed(parts))


def nearest(node, choices):
    while node:
        if node in choices:
            return node
        node = node.parent
    return None


def reference(key, node, parent, ordinal):
    return {'key': key, 'published_id': node.attrs.get('id') or None,
            'parent_key': parent, 'ordinal': ordinal, 'selector': selector(node)}


def hotel_member(node, line, key, parent, ordinal):
    member = {**reference(key, node, parent, ordinal), 'text': line, 'status': 'unknown',
              'name': None, 'city': None, 'stars': None, 'nights': None, 'meal_plan': None}
    m = HOTEL_CLAUSE.fullmatch(line.translate(DIGITS))
    if m:
        name = re.sub(r'\s*\(OR SAME\)\s*', '', m[4], flags=re.I).strip()
        meal = re.search(r'\s*[|؛]\s*(?:وعده غذایی|پذیرایی)\s*[:：]\s*(.+)$', name)
        if meal:
            member['meal_plan'] = meal[1].strip()
            name = name[:meal.start()].strip()
        if name and not re.search(r'نامشخص|اعلام می|\.{3}|\sیا\s', name):
            member.update(name=name, city=m[2].strip(), stars=int(m[3]), nights=int(m[1]), status='complete')
    return member


def capture(root):
    nodes = list(root.walk())
    authored = [n for n in nodes if n.tag == 'section' and n.has('mt-5') and
                any(getattr(c, 'tag', '') in ('p', 'ul', 'ol') for c in n.children)]
    author_set = set(authored)
    author_keys = {n: f'authored:{i}' for i, n in enumerate(authored)}
    groups, accommodations = [], []
    explicit = {}
    for i, owner in enumerate(authored):
        key = author_keys[owner]
        headings = [n for n in owner.children if getattr(n, 'tag', '') in ('h2', 'h3', 'h4')]
        heading = '\n'.join(n.text() for n in headings)
        parent_key = author_keys.get(nearest(owner.parent, author_set), 'service')
        narrative = []
        for child in owner.children:
            if not hasattr(child, 'tag'):
                if child.strip():
                    narrative.append(child.strip())
                continue
            if child in author_set or child.tag == 'table' or any(n.tag == 'table' for n in child.walk()):
                continue
            narrative.append(child.text(lines=True))
        field_text = '\n'.join(s for s in narrative if s)
        group = {**reference(key, owner, parent_key, i), 'kind': 'authored_section',
                 'heading': heading, 'heading_ids': [n.attrs['id'] for n in headings if n.attrs.get('id')],
                 'text': owner.text(lines=True), 'field_text': field_text,
                 'condition_text': re.split(r'(?m)^برنامه سفر[^\n]*', field_text, maxsplit=1)[0],
                 'blocks': []}
        combined = bool(ACCOMMODATION_HEADING.search(heading))
        block_groups = []
        for node in owner.walk():
            if node.tag not in ('ul', 'ol', 'p') or nearest(node.parent, author_set) is not owner:
                continue
            # A list/paragraph is meaningful scope; nested members are not new combinations.
            p = node.parent
            nested = False
            while p is not owner:
                if p.tag in ('ul', 'ol', 'p'):
                    nested = True
                    break
                p = p.parent
            if nested:
                continue
            block_key = f'{key}/block:{len(group["blocks"])}'
            block = {**reference(block_key, node, key, len(group['blocks'])), 'tag': node.tag,
                     'text': node.text(lines=True)}
            group['blocks'].append(block)
            members = []
            leaves = [node] if node.tag == 'p' else [n for n in node.walk() if n.tag in ('li', 'p') and
                not any(c.tag in ('li', 'p') for c in n.walk())]
            for leaf in leaves:
                for line in leaf.text(lines=True).splitlines():
                    if 'شب اقامت در' in line:
                        members.append(hotel_member(leaf, line, f'{block_key}/member:{len(members)}', block_key, len(members)))
            if members:
                block_groups.append({**block, 'kind': 'accommodation', 'members': members})
        if combined and block_groups:
            members = [m for b in block_groups for m in b['members']]
            ac = {**reference(key + '/accommodation', owner, key, 0), 'kind': 'accommodation',
                  'text': '\n'.join(b['text'] for b in block_groups), 'members': members,
                  'selection_mode': 'choice' if 'گزینه' in heading else 'fixed'}
            for ordinal, member in enumerate(members):
                member['source_block_key'] = member['parent_key']
                member['parent_key'], member['ordinal'] = ac['key'], ordinal
            explicit[owner] = ac['key']
            accommodations.append(ac)
        else:
            for block in block_groups:
                block['selection_mode'] = 'fixed'
                accommodations.append(block)
        groups.append(group)
    for ac in accommodations:
        ac['member_count'] = len(ac['members'])
        ac['recognized_members'] = sum(m['status'] == 'complete' for m in ac['members'])
        ac['status'] = 'complete' if ac['recognized_members'] == ac['member_count'] else 'partial'
    tables, prices = [], []
    table_set = {n for n in nodes if n.tag == 'table'}
    for table in (n for n in nodes if n.tag == 'table'):
        rows = [n for n in table.walk('tr') if nearest(n.parent, table_set) is table]
        if not any(r.has('servicePriceRow') for r in rows):
            continue
        owner = nearest(table.parent, author_set)
        parent = author_keys.get(owner, 'service')
        key = f'table:{len(tables)}'
        record = {**reference(key, table, parent, len(tables)), 'kind': 'price_table',
                  'headers': [], 'rows': [], 'association_status': 'unknown'}
        targets = set(table.attrs.get('aria-labelledby', '').split()) | set(table.attrs.get('headers', '').split())
        if table.parent:
            targets.update(table.parent.attrs.get('aria-labelledby', '').split())
        referenced = [g for g in groups if targets & set([g['published_id'], *g['heading_ids']])]
        if targets:
            target = referenced[0]['key'] if len(referenced) == 1 else None
            if target:
                owner = next(n for n in authored if author_keys[n] == target)
            else:
                owner = None
        combination = explicit.get(owner)
        ac = next((g for g in accommodations if g['key'] == combination), None)
        record['referenced_ids'] = sorted(targets)
        record['authored_group_key'] = author_keys.get(owner)
        record['accommodation_group_key'] = combination
        if ac:
            record['association_status'] = ac['status']
        elif targets:
            record['association_status'] = 'partial'
        # Span ownership is a bounded logical grid, never page-wide positional joining.
        pending, headers, row_group, bad_grid, seen_price = {}, [], None, len(rows) > MAX_ROWS, False
        record['source_row_count'] = len(rows)
        record['omitted_rows'] = max(0, len(rows) - MAX_ROWS)
        for ri, row in enumerate(rows[:MAX_ROWS]):
            group_node = row.parent
            if group_node is not row_group:
                pending = {}
                # THEAD headers govern TBODY; separate bodies must not inherit each other's headers.
                headers = [h for h in record['headers'] if h.get('thead')]
                row_group = group_node
                seen_price = False
            physical = [n for n in row.children if getattr(n, 'tag', '') in ('td', 'th')]
            cells, logical = [], dict(pending)
            valid = not bad_grid
            col = 0
            for ci, cell in enumerate(physical):
                while col in logical:
                    col += 1
                valid_spans = True
                try:
                    rs, cs = int(cell.attrs.get('rowspan', '1')), int(cell.attrs.get('colspan', '1'))
                    if not 1 <= rs <= MAX_COLUMNS or not 1 <= cs <= MAX_COLUMNS or col + cs > MAX_COLUMNS:
                        raise ValueError()
                except ValueError:
                    valid = False
                    valid_spans = False
                    rs = cs = 1
                value = {**reference(f'{key}/physical-row:{ri}/cell:{ci}', cell, key, ci),
                         'text': cell.text(), 'rowspan': rs if valid_spans else None,
                         'colspan': cs if valid_spans else None, 'column': col,
                         'source_spans': {a: cell.attrs.get(a) for a in ('rowspan', 'colspan')},
                         'scope': cell.attrs.get('scope'),
                         'headers': cell.attrs.get('headers', '').split()}
                cells.append(value)
                for column in range(col, min(col + cs, MAX_COLUMNS)):
                    if column in logical:
                        valid = False
                    logical[column] = (value, rs)
                col += cs
            pending = {c: (v, left - 1) for c, (v, left) in logical.items() if left > 1}
            is_header = (not row.has('servicePriceRow') and (row.has('table-success') or
                row.has('boldFont') or any(n.tag == 'th' for n in physical) or group_node.tag == 'thead'))
            if is_header:
                if not valid:
                    bad_grid = True
                if seen_price:
                    headers = []
                    seen_price = False
                for cell in cells:
                    header = {**cell, 'thead': group_node.tag == 'thead'}
                    headers.append(header)
                    record['headers'].append(header)
                continue
            if not row.has('servicePriceRow'):
                continue
            seen_price = True
            rate = {**reference(f'{key}/row:{len(record["rows"])}', row, key, len(record['rows'])),
                    'label': '', 'price': '', 'basis': 'unknown', 'status': 'partial', 'cells': cells,
                    'header_keys': [], 'authored_group_key': record['authored_group_key'],
                    'accommodation_group_key': combination, 'association_status': record['association_status']}
            amount_headers = [h for h in headers if h['colspan'] is not None and h['scope'] not in ('row', 'rowgroup') and re.search(r'مبلغ|قیمت', h['text'])]
            amount = min(amount_headers, key=lambda h: h['colspan']) if amount_headers else None
            price_col = amount['column'] if amount else 1
            if amount and amount['colspan'] != 1:
                valid = False
            if valid and set(logical) == {0, 1} and price_col == 1 and logical[0][0] is not logical[1][0] and not any(
                    logical[0][0]['key'] == h['key'] for h in record['headers']):
                label, price = logical[0][0], logical[1][0]
                rate.update(label=label['text'], price=price['text'], status='complete' if price['text'] else 'partial',
                            label_cell_key=label['key'], price_cell_key=price['key'])
                scoped_headers = [h for h in headers if h['colspan'] is not None and h['scope'] not in ('row', 'rowgroup') and h['column'] <= price_col < h['column'] + h['colspan']]
                if price['headers']:
                    scoped_headers = [h for h in record['headers'] if h['published_id'] in price['headers'] and
                        h['colspan'] is not None and h['scope'] not in ('row', 'rowgroup')]
                    if len(scoped_headers) != len(set(price['headers'])):
                        rate['status'] = 'partial'
                        scoped_headers = []
                rate['header_keys'] = [h['key'] for h in scoped_headers]
                if any('هر نفر' in h['text'] for h in scoped_headers):
                    rate['basis'] = 'per_person'
            record['rows'].append(rate)
            prices.append(rate)
        record['extraction_status'] = 'partial' if bad_grid or any(r['status'] != 'complete' for r in record['rows']) else 'complete'
        tables.append(record)
    return {'authored_groups': groups, 'accommodation_groups': accommodations, 'price_tables': tables}, prices
