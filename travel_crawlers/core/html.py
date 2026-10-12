"""Shared bounded HTML tree; no agency selectors or transport dependencies."""
import html
import re
from html.parser import HTMLParser
from travel_crawlers.core.serialization import SECRET

class HTMLStructureError(ValueError):
    pass

VOID = set("area base br col embed hr img input link meta param source track wbr".split())


class Node:
    def __init__(self, tag="root", attrs=(), parent=None):
        self.tag, self.attrs, self.parent, self.children = tag, dict(attrs), parent, []

    def walk(self):
        for child in self.children:
            if isinstance(child, Node):
                yield child
                yield from child.walk()

    def matches(self, pattern):
        attrs = re.findall(r'\[([\w-]+)(?:(\^=|\*=|=)["\']?([^"\']*?)["\']?)?\]', pattern)
        pattern = re.sub(r'\[[^]]+\]', '', pattern)
        tag = re.match(r'^[\w*-]+', pattern)
        if tag and tag[0] != '*' and self.tag != tag[0]:
            return False
        for op, value in re.findall(r'([.#])([\w-]+)', pattern):
            if op == '#' and self.attrs.get('id') != value:
                return False
            if op == '.' and value not in (self.attrs.get('class') or '').split():
                return False
        for key, op, value in attrs:
            actual = self.attrs.get(key)
            if actual is None:
                return False
            if op == '=' and actual != value or op == '^=' and not actual.startswith(value) or op == '*=' and value not in actual:
                return False
        return True

    def closest(self, pattern):
        current = self
        while current:
            if any(current.matches(p.strip()) for p in pattern.split(',')):
                return current
            current = current.parent
        return None

    def all(self, selector):
        patterns = [p.strip().split() for p in selector.split(',')]
        result = []
        for node in self.walk():
            for parts in patterns:
                if not node.matches(parts[-1]):
                    continue
                ancestor, i = node.parent, len(parts)-2
                while ancestor and i >= 0:
                    if ancestor.matches(parts[i]):
                        i -= 1
                    ancestor = ancestor.parent
                if i < 0:
                    result.append(node)
                    break
        return result

    def one(self, selector):
        return next(iter(self.all(selector)), None)

    def text(self, skip=()):
        def parts(node):
            for child in node.children:
                if isinstance(child, str):
                    yield child
                elif child.tag not in skip and not any(child.matches(p) for p in skip):
                    yield from parts(child)
        return re.sub(r'\s+', ' ', ''.join(parts(self))).strip()

    def raw_text(self):
        return ''.join(c if isinstance(c,str) else c.raw_text() for c in self.children)

    def serialize(self, *, sanitize=False):
        if sanitize and self.tag == 'script' and not self.attrs.get('src'):
            return ''
        attrs = dict(self.attrs)
        if sanitize:
            attrs = {k: ('<redacted>' if SECRET.search(k) else v) for k, v in attrs.items()
                     if not k.startswith('on') and k != 'srcdoc' and not
                     (k in {'src', 'href'} and str(v).lower().startswith('javascript:'))}
            if self.tag == 'input':
                attrs.pop('value', None)
        opening = '<'+self.tag+''.join(' '+k+'="'+html.escape(v or '', quote=True)+'"' for k,v in attrs.items())+'>'
        children = '' if sanitize and self.tag in {'script', 'textarea'} else ''.join(
            html.escape(c, quote=False) if isinstance(c, str) else c.serialize(sanitize=sanitize) for c in self.children)
        return opening+children+('' if self.tag in VOID else '</'+self.tag+'>') if self.tag != 'root' else children


class Document(HTMLParser):
    structure_error = HTMLStructureError
    def __init__(self, body):
        super().__init__(convert_charrefs=True)
        self.root = Node()
        self.stack, self.count = [self.root], 0
        self.feed(body)
        self.close()

    def handle_starttag(self, tag, attrs):
        self.count += 1
        if self.count > 100000 or len(self.stack) > 150:
            raise self.structure_error('html_structure_limit')
        # Browser optional-end-tag behavior used by list/table content.
        if tag in {'li', 'p', 'tr', 'td', 'th', 'option'} and self.stack[-1].tag == tag:
            self.stack.pop()
        node = Node(tag, [(k, v or '') for k,v in attrs], self.stack[-1])
        self.stack[-1].children.append(node)
        if tag not in VOID:
            self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        for i in range(len(self.stack)-1, 0, -1):
            if self.stack[i].tag == tag:
                del self.stack[i:]
                break

    def handle_data(self, data):
        self.stack[-1].children.append(data)
