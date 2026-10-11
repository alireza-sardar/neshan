"""Parse sitemap URL sets and indexes, including legacy XML namespaces."""

import xml.etree.ElementTree as ET


def parse_sitemap(text):
    root = ET.fromstring(text.lstrip("\ufeff \t\r\n"))
    is_index = root.tag.rsplit("}", 1)[-1] == "sitemapindex"
    return is_index, [el.text.strip() for el in root.iter()
                      if el.tag.rsplit("}", 1)[-1] == "loc" and el.text]
