"""Public robots rules with wildcard and longest-rule matching."""

import re
from urllib.parse import unquote, urlsplit


class PublicRobots:
    """Wildcard and end-anchor matching with longest-rule precedence."""

    def __init__(self):
        self.rules = []
        self.ready = False

    def parse(self, lines):
        self.rules = []
        agents = []
        in_rules = False
        for line in lines:
            line = line.split("#", 1)[0].strip()
            if ":" not in line:
                continue
            key, value = (s.strip() for s in line.split(":", 1))
            key = key.lower()
            if key == "user-agent":
                if in_rules:
                    agents = []
                    in_rules = False
                agents.append(value.lower())
            elif key in ("allow", "disallow"):
                in_rules = True
                if "*" not in agents or not value:
                    continue
                anchored = value.endswith("$")
                pattern = value[:-1] if anchored else value
                regex = "^" + ".*".join(re.escape(unquote(p)) for p in pattern.split("*"))
                if anchored:
                    regex += "$"
                self.rules.append((len(pattern.replace("*", "")), key == "allow", re.compile(regex)))
        self.ready = True

    def can_fetch(self, _agent, url):
        if not self.ready:
            return False
        parsed = urlsplit(url)
        path = unquote(parsed.path) + ("?" + parsed.query if parsed.query else "")
        matches = [(size, allowed) for size, allowed, pattern in self.rules if pattern.search(path)]
        return max(matches)[1] if matches else True
